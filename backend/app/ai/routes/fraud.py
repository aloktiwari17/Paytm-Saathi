from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, File, Form, Header, UploadFile

from app.ai.lang.tokens import Transcript
from app.ai.config_loader import resolve_approach
from app.ai.fraud.analyze import (
    analyze_fraud_f1_rules,
    analyze_fraud_f2_tfidf,
    analyze_fraud_f3_embedding,
    analyze_fraud_f4_llm,
    analyze_fraud_f5_hybrid_rules_llm,
    analyze_fraud_f6_hybrid_ml_llm,
    analyze_fraud_offline_ensemble,
)
from app.ai.fraud.complaint_draft import (
    draft_complaint_d1_template,
    draft_complaint_d2_verified_llm,
)
from app.ai.fraud.complaint_extract import (
    build_complaint_timeline,
    compute_missing_complaint_fields,
    extract_complaint_c1_rules,
    extract_complaint_c2_llm,
    generate_complaint_next_question,
    merge_complaint_forms,
    run_complaint_extract_c3_slot_loop,
)
from app.ai.fraud.emergency import detect_emergency, get_emergency_guidance
from app.ai.fraud.quiz import get_fraud_quiz
from app.ai.fraud.screenshot import (
    analyze_screenshot_x1_ocr,
    analyze_screenshot_x2_multimodal,
    analyze_screenshot_x3_reconciled,
)
from app.ai.lang.detect import detect_language, normalize_lang_code
from app.ai.registry import execute_with_fallback
from app.ai.routes._helpers import AIRouteContext, parse_ref_now
from app.ai.safety.redact import redact_sensitive_text
from app.ai.schemas.fraud import (
    ComplaintDraftRequest,
    ComplaintDraftResponse,
    ComplaintExtractRequest,
    ComplaintExtractResponse,
    EmergencyContentResponse,
    FraudAnalyzeRequest,
    FraudAnalyzeResponse,
    FraudComplaintForm,
    FraudQuizRequest,
    FraudQuizResponse,
    FraudScreenshotResponse,
)


def register_fraud_routes(router: APIRouter, ctx: AIRouteContext) -> None:
    @router.get("/fraud/emergency-content", response_model=EmergencyContentResponse)
    async def fraud_emergency_content(language: str = "hinglish") -> EmergencyContentResponse:
        t0 = time.perf_counter()
        lang = normalize_lang_code(language)
        content = get_emergency_guidance(lang)
        return EmergencyContentResponse(
            content=content,
            triggers_version=detect_emergency("").triggers_version,
            meta=ctx.meta(
                approach="rules_offline",
                language=content.language,
                latency_ms=(time.perf_counter() - t0) * 1000,
                deterministic_only=True,
            ),
        )

    @router.post("/fraud/analyze", response_model=FraudAnalyzeResponse)
    async def fraud_analyze(
        req: FraudAnalyzeRequest,
        x_saathi_approach: str | None = Header(default=None),
    ) -> FraudAnalyzeResponse:
        return await assess_incident(req, ctx, x_saathi_approach)

    @router.post("/fraud/screenshot", response_model=FraudScreenshotResponse)
    async def fraud_screenshot(
        image: UploadFile = File(...),
        language: str = Form("auto"),
        x_saathi_approach: str | None = Header(default=None),
    ) -> FraudScreenshotResponse:
        img_bytes = await image.read()
        mime = image.content_type or "image/png"
        primary, fallback = resolve_approach(
            "fraud_screenshot",
            ctx.selected_cfg,
            is_live_provider=ctx.is_live(),
            override=x_saathi_approach,
            allow_override=ctx.allow_override,
        )

        async def _x1():
            return await analyze_screenshot_x1_ocr(img_bytes, language)

        async def _x2():
            return await analyze_screenshot_x2_multimodal(
                img_bytes, mime, ctx.ai_provider, language
            )

        async def _x3():
            return await analyze_screenshot_x3_reconciled(
                img_bytes, mime, ctx.ai_provider, language
            )

        res = await execute_with_fallback(primary, fallback, {"X1": _x1, "X2": _x2, "X3": _x3})
        out = res.output
        return FraudScreenshotResponse(
            risk_tier=out["risk_tier"],
            incident_category=out["incident_category"],
            scam_type=out["scam_type"],
            emergency=out["emergency"],
            emergency_reasons=em_immediate.matched_reasons,
            emergency_guidance=get_emergency_guidance(req.language),
            red_flags=out["red_flags"],
            money_already_lost=out["money_already_lost"],
            payment_authorized_by_user=out["payment_authorized_by_user"],
            amount_requested_paise=out["amount_requested_paise"],
            promised_amount_paise=out["promised_amount_paise"],
            impersonated_entity=out["impersonated_entity"],
            channel=out["channel"],
            recommended_actions=out["recommended_actions"],
            needs_more_info=out["needs_more_info"],
            clarifying_question=out["clarifying_question"],
            injection_detected=out["injection_detected"],
            extracted_text=out.get("extracted_text", ""),
            ocr_engine=out.get("ocr_engine", "tesseract"),
            is_simulated=True,
            meta=ctx.meta(
                approach=res.approach_used,
                language=out["language"],
                latency_ms=res.latency_ms,
                degraded=res.degraded,
                redactions=out.get("redactions", []),
                deterministic_only=res.approach_used == "X1",
            ),
        )

    @router.post("/fraud/complaint/extract", response_model=ComplaintExtractResponse)
    async def fraud_complaint_extract(
        req: ComplaintExtractRequest,
        x_saathi_approach: str | None = Header(default=None),
    ) -> ComplaintExtractResponse:
        red = redact_sensitive_text(Transcript(req.utterance).text)
        now_ist = parse_ref_now(req.reference_now_ist)
        lang = (
            detect_language(red.text)
            if req.language in ("auto", "")
            else normalize_lang_code(req.language)
        )
        primary, fallback = resolve_approach(
            "complaint_extract",
            ctx.selected_cfg,
            is_live_provider=ctx.is_live(),
            override=x_saathi_approach,
            allow_override=ctx.allow_override,
        )
        base = req.current_form or FraudComplaintForm()
        em = detect_emergency(red.text)

        def _wrap_c(extracted: FraudComplaintForm) -> dict[str, Any]:
            updated = merge_complaint_forms(base, extracted)
            missing = compute_missing_complaint_fields(updated)
            turns = req.turn_index + 1
            ready = (not missing) or (turns >= 3)
            return {
                "updated_form": updated,
                "timeline": build_complaint_timeline(updated),
                "missing_fields": missing,
                "next_question": None if ready else generate_complaint_next_question(missing, lang),
                "ready_for_review": ready,
                "turns_used": min(turns, 3),
                "emergency": em.emergency,
                "emergency_guidance": get_emergency_guidance(lang) if em.emergency else None,
                "language": lang,
            }

        async def _c1():
            return _wrap_c(extract_complaint_c1_rules(red.text, now_ist=now_ist))

        async def _c2():
            return _wrap_c(
                await extract_complaint_c2_llm(red.text, ctx.ai_provider, now_ist=now_ist)
            )

        async def _c3():
            return await run_complaint_extract_c3_slot_loop(
                red.text,
                language=lang,
                current_form=req.current_form,
                turn_index=req.turn_index,
                provider=ctx.ai_provider,
                now_ist=now_ist,
            )

        res = await execute_with_fallback(primary, fallback, {"C1": _c1, "C2": _c2, "C3": _c3})
        out = res.output
        return ComplaintExtractResponse(
            updated_form=out["updated_form"],
            timeline=out["timeline"],
            missing_fields=out["missing_fields"],
            next_question=out["next_question"],
            ready_for_review=not out["missing_fields"],
            turns_used=out["turns_used"],
            max_turns=3,
            emergency=out["emergency"],
            emergency_guidance=out["emergency_guidance"],
            is_simulated=True,
            meta=ctx.meta(
                approach=res.approach_used,
                language=out["language"],
                latency_ms=res.latency_ms,
                degraded=res.degraded,
                redactions=red.categories,
                deterministic_only=res.approach_used == "C1",
            ),
        )

    @router.post("/fraud/complaint/draft", response_model=ComplaintDraftResponse)
    async def fraud_complaint_draft(
        req: ComplaintDraftRequest,
        x_saathi_approach: str | None = Header(default=None),
    ) -> ComplaintDraftResponse:
        lang = normalize_lang_code(req.language)
        primary, fallback = resolve_approach(
            "complaint_draft",
            ctx.selected_cfg,
            is_live_provider=ctx.is_live(),
            override=x_saathi_approach,
            allow_override=ctx.allow_override,
        )

        async def _d1():
            loc, en, ch = draft_complaint_d1_template(req.form, lang, req.complainant_name)
            return loc, en, ch, True, False

        async def _d2():
            return await draft_complaint_d2_verified_llm(
                req.form, lang, req.complainant_name, ctx.ai_provider
            )

        res = await execute_with_fallback(primary, fallback, {"D1": _d1, "D2": _d2})
        loc_d, en_d, checklist, verified, used_fb = res.output
        return ComplaintDraftResponse(
            localized_draft=loc_d,
            english_draft=en_d,
            evidence_checklist=checklist,
            numbers_verified=verified,
            used_template_fallback=used_fb or res.degraded,
            is_simulated=True,
            meta=ctx.meta(
                approach=res.approach_used,
                language=lang,
                latency_ms=res.latency_ms,
                degraded=res.degraded,
                deterministic_only=res.approach_used == "D1",
            ),
        )

    @router.get("/fraud/quiz", response_model=FraudQuizResponse)
    async def fraud_quiz_get(
        language: str = "hinglish",
        count: int = 3,
        scam_type: str | None = None,
    ) -> FraudQuizResponse:
        t0 = time.perf_counter()
        lang = normalize_lang_code(language)
        qs = await get_fraud_quiz(language=lang, count=min(max(1, count), 5), scam_type=scam_type)
        return FraudQuizResponse(
            questions=qs,
            is_simulated=True,
            meta=ctx.meta(
                approach="quiz_static",
                language=lang,
                latency_ms=(time.perf_counter() - t0) * 1000,
                deterministic_only=True,
            ),
        )

    @router.post("/fraud/quiz", response_model=FraudQuizResponse)
    async def fraud_quiz_post(req: FraudQuizRequest) -> FraudQuizResponse:
        t0 = time.perf_counter()
        lang = normalize_lang_code(req.language)
        qs = await get_fraud_quiz(
            language=lang,
            count=req.count,
            scam_type=req.scam_type,
            use_llm_paraphrase=req.use_llm_paraphrase,
            provider=ctx.ai_provider,
        )
        return FraudQuizResponse(
            questions=qs,
            is_simulated=True,
            meta=ctx.meta(
                approach="quiz_llm" if req.use_llm_paraphrase and ctx.is_live() else "quiz_static",
                language=lang,
                latency_ms=(time.perf_counter() - t0) * 1000,
                deterministic_only=not (req.use_llm_paraphrase and ctx.is_live()),
            ),
        )

    # ------------------------------------------------------------------
    # 7. Digital Twin Cross-Module Impact
    # ------------------------------------------------------------------


async def assess_incident(
    req: FraudAnalyzeRequest, ctx: AIRouteContext, x_saathi_approach: str | None = None
) -> FraudAnalyzeResponse:
    """Shared checker and ticket classification, including emergency and provider fallback."""
    red = redact_sensitive_text(Transcript(req.text).text)
    primary, fallback = resolve_approach(
        "fraud_text",
        ctx.selected_cfg,
        is_live_provider=ctx.is_live(),
        override=x_saathi_approach,
        allow_override=ctx.allow_override,
    )

    # Emergency check runs immediately & offline; never blocked by LLM
    em_immediate = detect_emergency(req.text)
    if not em_immediate.emergency:
        em_immediate = detect_emergency(red.text)
    if em_immediate.emergency:
        t0 = time.perf_counter()
        out = analyze_fraud_f1_rules(red.text, req.language)
        return FraudAnalyzeResponse(
            risk_tier="HIGH_RISK",
            incident_category=out["incident_category"],
            scam_type=out["scam_type"],
            emergency=True,
            emergency_reasons=em_immediate.matched_reasons,
            emergency_guidance=get_emergency_guidance(req.language),
            red_flags=out["red_flags"],
            money_already_lost=out["money_already_lost"],
            payment_authorized_by_user=out["payment_authorized_by_user"],
            amount_requested_paise=out["amount_requested_paise"],
            promised_amount_paise=out["promised_amount_paise"],
            impersonated_entity=out["impersonated_entity"],
            channel=out["channel"],
            recommended_actions=out["recommended_actions"],
            needs_more_info=False,
            clarifying_question=None,
            injection_detected=out["injection_detected"],
            is_simulated=True,
            meta=ctx.meta(
                approach="emergency_fast_path",
                language=out["language"],
                latency_ms=(time.perf_counter() - t0) * 1000,
                redactions=red.categories,
                deterministic_only=True,
            ),
        )

    async def _f1():
        return analyze_fraud_f1_rules(red.text, req.language)

    async def _f2():
        return analyze_fraud_f2_tfidf(red.text, req.language)

    async def _f3():
        return analyze_fraud_f3_embedding(red.text, req.language)

    async def _f4():
        return await analyze_fraud_f4_llm(red.text, ctx.ai_provider, req.language)

    async def _f5():
        return await analyze_fraud_f5_hybrid_rules_llm(red.text, ctx.ai_provider, req.language)

    async def _f6():
        return await analyze_fraud_f6_hybrid_ml_llm(red.text, ctx.ai_provider, req.language)

    async def _f_ens():
        return analyze_fraud_offline_ensemble(red.text, req.language)

    res = await execute_with_fallback(
        primary,
        fallback,
        {
            "F1": _f1,
            "F2": _f2,
            "F3": _f3,
            "F4": _f4,
            "F5": _f5,
            "F6": _f6,
            "F_ENSEMBLE": _f_ens,
        },
    )
    out = res.output
    return FraudAnalyzeResponse(
        risk_tier=out["risk_tier"],
        incident_category=out["incident_category"],
        scam_type=out["scam_type"],
        emergency=out["emergency"],
        emergency_reasons=out["emergency_reasons"],
        emergency_guidance=out["emergency_guidance"],
        red_flags=out["red_flags"],
        money_already_lost=out["money_already_lost"],
        payment_authorized_by_user=out["payment_authorized_by_user"],
        amount_requested_paise=out["amount_requested_paise"],
        promised_amount_paise=out["promised_amount_paise"],
        impersonated_entity=out["impersonated_entity"],
        channel=out["channel"],
        recommended_actions=out["recommended_actions"],
        needs_more_info=out["needs_more_info"],
        clarifying_question=out["clarifying_question"],
        injection_detected=out["injection_detected"],
        is_simulated=True,
        meta=ctx.meta(
            approach=res.approach_used,
            language=out["language"],
            latency_ms=res.latency_ms,
            degraded=res.degraded,
            redactions=red.categories,
            deterministic_only=res.approach_used
            in ("F1", "F2", "F3", "F3_tfidf_svd_lr", "F3_multilingual_embed_lr", "F_ENSEMBLE"),
        ),
    )
