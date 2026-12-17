from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.ai.config_loader import load_selected_config, resolve_approach
from app.ai.fraud.analyze import (
    analyze_fraud_f1_rules,
    analyze_fraud_f2_tfidf,
    analyze_fraud_f3_embedding,
    analyze_fraud_f4_llm,
    analyze_fraud_f5_hybrid_rules_llm,
    analyze_fraud_f6_hybrid_ml_llm,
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
from app.ai.insurance.checklist import build_insurance_checklist
from app.ai.insurance.intake import (
    MAX_CLARIFICATION_TURNS,
    compute_missing_fields,
    extract_insurance_i1_rules,
    extract_insurance_i2_llm,
    extract_insurance_i3_ner_llm,
    generate_next_question,
    merge_form_fields,
    run_insurance_intake_i4_slot_loop,
    run_insurance_intake_i5_react,
)
from app.ai.insurance.summary import build_insurance_summary
from app.ai.intent.router_service import (
    INTENT_TO_ROUTE,
    route_intent_embedding,
    route_intent_hybrid,
    route_intent_llm,
    route_intent_rules,
    route_intent_tfidf,
)
from app.ai.lang.datetime_norm import IST
from app.ai.lang.detect import detect_language, normalize_lang_code
from app.ai.loan.explain import explain_loan_e1_template, explain_loan_e2_verified_llm
from app.ai.loan.kfs import (
    extract_kfs_k1_rules,
    extract_kfs_k2_llm,
    extract_kfs_k3_validated,
    extract_kfs_k4_multimodal,
    extract_kfs_k4_ocr,
)
from app.ai.loan.teachback import (
    generate_generic_verify_question,
    generate_teachback_questions,
    grade_teachback_t1_deterministic,
    grade_teachback_t2_llm,
    grade_teachback_t3_hybrid,
)
from app.ai.loan.whatif import (
    format_whatif_explanation,
    parse_whatif_w1_rules,
    parse_whatif_w2_llm,
    parse_whatif_w3_hybrid,
    simulate_emi_shortfall_deterministic,
)
from app.ai.registry import execute_with_fallback
from app.ai.safety.redact import PIIRedactingLogFilter, redact_sensitive_text
from app.ai.schemas.common import CapabilitiesResponse, ResponseMeta, SelectedConfig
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
    TwinImpactRequest,
    TwinImpactResponse,
)
from app.ai.schemas.insurance import (
    InsuranceChecklistRequest,
    InsuranceChecklistResponse,
    InsuranceClaimForm,
    InsuranceIntakeRequest,
    InsuranceIntakeResponse,
    InsuranceSummaryRequest,
    InsuranceSummaryResponse,
)
from app.ai.schemas.intent_speech import (
    IntentRouteRequest,
    IntentRouteResponse,
    SpeechSynthesizeRequest,
    SpeechSynthesizeResponse,
    SpeechTranscribeResponse,
)
from app.ai.schemas.loan import (
    GenericVerifyQuestionRequest,
    GenericVerifyQuestionResponse,
    KFSExtractResponse,
    LoanExplainRequest,
    LoanExplainResponse,
    LoanWhatIfRequest,
    LoanWhatIfResponse,
    TeachBackGradeRequest,
    TeachBackGradeResponse,
    TeachBackQuestionRequest,
    TeachBackQuestionResponse,
)
from app.ai.speech.service import synthesize_speech, transcribe_audio
from app.ai.twin import build_twin_impact_explanation, compute_twin_impact_deterministic
from app.cases.models import DemoUser
from app.core.config import Settings
from app.database.seed import DEMO_USER_ID, seed_demo_data
from app.database.session import get_db
from app.services.ai.base import AIProvider, SpeechProvider

logger = logging.getLogger("app.ai")
if not any(isinstance(f, PIIRedactingLogFilter) for f in logger.filters):
    logger.addFilter(PIIRedactingLogFilter())


def _parse_ref_now(iso_str: str | None) -> datetime:
    if iso_str:
        try:
            dt = datetime.fromisoformat(iso_str)
            return dt.astimezone(IST) if dt.tzinfo else dt.replace(tzinfo=IST)
        except ValueError:
            pass
    return datetime.now(IST)


def _get_persona(db: Session) -> DemoUser:
    user = db.get(DemoUser, DEMO_USER_ID)
    if user is None:
        seed_demo_data(db)
        user = db.get(DemoUser, DEMO_USER_ID)
    assert user is not None
    return user


def build_ai_router(
    ai_provider: AIProvider,
    speech_provider: SpeechProvider,
    settings: Settings,
) -> APIRouter:
    router = APIRouter(prefix="/ai", tags=["ai"])
    selected_cfg: SelectedConfig = load_selected_config(settings.ai_selected_config_path or None)
    allow_override = settings.environment.strip().lower() == "development"

    def _meta(
        *,
        approach: str,
        language: str,
        latency_ms: float,
        degraded: bool = False,
        redactions: list[str] | None = None,
        use_speech: bool = False,
        deterministic_only: bool = False,
    ) -> ResponseMeta:
        if deterministic_only:
            return ResponseMeta(
                provider="deterministic",
                model="rules-v1",
                is_mock=False,
                approach=approach,
                degraded=degraded,
                latency_ms=round(latency_ms, 2),
                language=language,
                redactions=redactions or [],
            )
        pm = speech_provider.metadata() if use_speech else ai_provider.metadata()
        return ResponseMeta(
            provider=pm.provider_name,
            model=pm.model_name,
            is_mock=pm.is_mock,
            approach=approach,
            degraded=degraded,
            latency_ms=round(latency_ms, 2),
            language=language,
            redactions=redactions or [],
        )

    def _is_live() -> bool:
        return not ai_provider.metadata().is_mock

    # ------------------------------------------------------------------
    # 1. Capabilities
    # ------------------------------------------------------------------
    @router.get("/capabilities", response_model=CapabilitiesResponse)
    async def get_capabilities() -> CapabilitiesResponse:
        t0 = time.perf_counter()
        ai_m = ai_provider.metadata()
        sp_m = speech_provider.metadata()
        return CapabilitiesResponse(
            ai_provider_mode="mock" if ai_m.is_mock else settings.ai_provider_mode,
            speech_provider_mode="mock" if sp_m.is_mock else settings.speech_provider_mode,
            ai_model=ai_m.model_name,
            speech_model=sp_m.model_name,
            supported_languages=["en", "hi", "mr", "hinglish", "romanized_mr"],
            selected_approaches=selected_cfg.tasks,
            benchmark_summary_hash=selected_cfg.benchmark_summary_hash,
            is_simulated=True,
            meta=_meta(
                approach="capabilities",
                language="en",
                latency_ms=(time.perf_counter() - t0) * 1000,
                deterministic_only=True,
            ),
        )

    # ------------------------------------------------------------------
    # 2. Intent Router
    # ------------------------------------------------------------------
    @router.post("/intent/route", response_model=IntentRouteResponse)
    async def route_intent(
        req: IntentRouteRequest,
        x_saathi_approach: str | None = Header(default=None),
    ) -> IntentRouteResponse:
        red = redact_sensitive_text(req.utterance)
        lang = detect_language(red.text) if req.language in ("auto", "") else normalize_lang_code(req.language)
        primary, fallback = resolve_approach(
            "intent", selected_cfg, is_live_provider=_is_live(), override=x_saathi_approach, allow_override=allow_override
        )

        async def _rules():
            return route_intent_rules(red.text)

        async def _tfidf():
            return route_intent_tfidf(red.text)

        async def _emb():
            return route_intent_embedding(red.text)

        async def _llm():
            return await route_intent_llm(red.text, ai_provider)

        async def _hybrid():
            return await route_intent_hybrid(red.text, ai_provider)

        res = await execute_with_fallback(
            primary,
            fallback,
            {
                "rules": _rules,
                "tfidf_lr": _tfidf,
                "embedding_lr": _emb,
                "llm": _llm,
                "hybrid_rules_llm": _hybrid,
            },
        )
        label, em_flag, signals = res.output
        return IntentRouteResponse(
            intent=label,
            emergency_triggered=em_flag,
            matched_signals=signals,
            target_route=INTENT_TO_ROUTE[label],
            meta=_meta(
                approach=res.approach_used,
                language=lang,
                latency_ms=res.latency_ms,
                degraded=res.degraded,
                redactions=red.categories,
                deterministic_only=res.approach_used in ("rules", "tfidf_lr", "embedding_lr"),
            ),
        )

    # ------------------------------------------------------------------
    # 3. Speech Transcribe & Synthesize
    # ------------------------------------------------------------------
    @router.post("/speech/transcribe", response_model=SpeechTranscribeResponse)
    async def speech_transcribe(
        audio: UploadFile = File(...),
        language_hint: str = Form("auto"),
        x_saathi_approach: str | None = Header(default=None),
    ) -> SpeechTranscribeResponse:
        audio_bytes = await audio.read()
        mime = audio.content_type or "audio/wav"
        apply_post = x_saathi_approach != "S2"
        out = await transcribe_audio(
            audio_bytes,
            mime,
            language_hint,
            speech_provider,
            apply_postprocessing=apply_post,
        )
        return SpeechTranscribeResponse(
            transcript=out.transcript,
            raw_transcript=out.raw_transcript,
            detected_language=out.detected_language,
            confidence=out.confidence,
            normalized_amounts_paise=out.normalized_amounts_paise,
            provider=out.provider,
            meta=_meta(
                approach="S1" if apply_post else "S2",
                language=out.detected_language,
                latency_ms=out.latency_ms,
                redactions=out.redactions,
                use_speech=True,
            ),
        )

    @router.post("/speech/synthesize", response_model=SpeechSynthesizeResponse)
    async def speech_synthesize(req: SpeechSynthesizeRequest) -> SpeechSynthesizeResponse:
        b64, audio_obj, red_cats = await synthesize_speech(req.text, req.language, speech_provider)
        return SpeechSynthesizeResponse(
            audio_base64=b64,
            mime_type=audio_obj.mime_type,
            language=audio_obj.language,
            meta=_meta(
                approach="tts",
                language=audio_obj.language,
                latency_ms=audio_obj.latency_ms,
                redactions=red_cats,
                use_speech=True,
            ),
        )

    # ------------------------------------------------------------------
    # 4. Loan: KFS Extract, Explain, What-If, Teach-Back
    # ------------------------------------------------------------------
    @router.post("/loan/kfs/extract", response_model=KFSExtractResponse)
    async def loan_kfs_extract(
        request: Request,
        x_saathi_approach: str | None = Header(default=None),
    ) -> KFSExtractResponse:
        content_type = request.headers.get("content-type", "")
        text_input = ""
        file_bytes: bytes | None = None
        file_mime = ""
        language = "auto"

        if "multipart/form-data" in content_type:
            form = await request.form()
            language = str(form.get("language", "auto"))
            text_input = str(form.get("text", "") or "")
            upload = form.get("file")
            if upload is not None and hasattr(upload, "read"):
                file_bytes = await upload.read()  # type: ignore[union-attr]
                file_mime = getattr(upload, "content_type", "") or "application/pdf"
        else:
            body = await request.json()
            text_input = str(body.get("text", "") or "")
            language = str(body.get("language", "auto"))

        if not text_input and not file_bytes:
            raise HTTPException(status_code=422, detail="Provide KFS text or a PDF/image file.")

        red = redact_sensitive_text(text_input)
        lang = detect_language(red.text) if (language in ("auto", "") and red.text) else normalize_lang_code(language)
        primary, fallback = resolve_approach(
            "kfs", selected_cfg, is_live_provider=_is_live(), override=x_saathi_approach, allow_override=allow_override
        )

        if file_bytes is not None:
            async def _k4_ocr():
                f, m, iss, _ = await extract_kfs_k4_ocr(file_bytes, file_mime, ai_provider if _is_live() else None)
                return f, m, iss

            async def _k4_mm():
                return await extract_kfs_k4_multimodal(file_bytes, file_mime, ai_provider)

            res = await execute_with_fallback(
                "K4_multimodal" if (x_saathi_approach == "K4_multimodal" and _is_live()) else "K4_ocr",
                "K4_ocr",
                {"K4_ocr": _k4_ocr, "K4_multimodal": _k4_mm},
            )
            fields, missing, issues = res.output
        else:
            async def _k1():
                return extract_kfs_k1_rules(red.text)

            async def _k2():
                return await extract_kfs_k2_llm(red.text, ai_provider)

            async def _k3():
                return await extract_kfs_k3_validated(red.text, ai_provider)

            res = await execute_with_fallback(
                primary, fallback, {"K1": _k1, "K2": _k2, "K3": _k3}
            )
            fields, missing, issues = res.output

        return KFSExtractResponse(
            fields=fields,
            missing_fields=missing,
            validation_issues=issues,
            arithmetic_verified=(len(issues) == 0),
            is_simulated=True,
            meta=_meta(
                approach=res.approach_used,
                language=lang,
                latency_ms=res.latency_ms,
                degraded=res.degraded,
                redactions=red.categories,
                deterministic_only=res.approach_used == "K1",
            ),
        )

    @router.post("/loan/explain", response_model=LoanExplainResponse)
    async def loan_explain(
        req: LoanExplainRequest,
        x_saathi_approach: str | None = Header(default=None),
    ) -> LoanExplainResponse:
        lang = normalize_lang_code(req.language)
        primary, fallback = resolve_approach(
            "explain", selected_cfg, is_live_provider=_is_live(), override=x_saathi_approach, allow_override=allow_override
        )

        async def _e1():
            txt, gl = explain_loan_e1_template(req.verified_facts, lang)
            return txt, gl, True, False

        async def _e2():
            return await explain_loan_e2_verified_llm(req.verified_facts, lang, ai_provider)

        res = await execute_with_fallback(primary, fallback, {"E1": _e1, "E2": _e2})
        expl, glossary, verified, used_fb = res.output
        return LoanExplainResponse(
            explanation=expl,
            glossary=glossary,
            numbers_verified=verified,
            used_template_fallback=used_fb or res.degraded,
            is_simulated=True,
            meta=_meta(
                approach=res.approach_used,
                language=lang,
                latency_ms=res.latency_ms,
                degraded=res.degraded,
                deterministic_only=res.approach_used == "E1",
            ),
        )

    @router.post("/loan/whatif", response_model=LoanWhatIfResponse)
    async def loan_whatif(
        req: LoanWhatIfRequest,
        db: Session = Depends(get_db),
        x_saathi_approach: str | None = Header(default=None),
    ) -> LoanWhatIfResponse:
        red = redact_sensitive_text(req.utterance)
        lang = detect_language(red.text) if req.language in ("auto", "") else normalize_lang_code(req.language)
        persona = _get_persona(db)
        avg_daily = req.avg_daily_earnings_paise or persona.avg_daily_earnings_paise
        weekly = req.weekly_earnings_paise or persona.weekly_earnings_paise
        emi = req.upcoming_emi_paise or persona.upcoming_emi_paise
        cash_before = req.cash_before_emi_paise or persona.cash_before_emi_paise

        primary, fallback = resolve_approach(
            "whatif", selected_cfg, is_live_provider=_is_live(), override=x_saathi_approach, allow_override=allow_override
        )

        async def _w1():
            return parse_whatif_w1_rules(red.text, lang)

        async def _w2():
            return await parse_whatif_w2_llm(red.text, lang, ai_provider)

        async def _w3():
            return await parse_whatif_w3_hybrid(red.text, lang, ai_provider)

        res = await execute_with_fallback(primary, fallback, {"W1": _w1, "W2": _w2, "W3": _w3})
        scenarios = res.output

        needs_clar = any(s.needs_clarification for s in scenarios)
        clar_q = next((s.clarification_question for s in scenarios if s.clarification_question), None)
        sim_results = [
            simulate_emi_shortfall_deterministic(
                s,
                avg_daily_earnings_paise=avg_daily,
                weekly_earnings_paise=weekly,
                upcoming_emi_paise=emi,
                cash_before_emi_paise=cash_before,
            )
            for s in scenarios
            if not s.needs_clarification
        ]
        explanation = clar_q if (needs_clar and not sim_results and clar_q) else format_whatif_explanation(sim_results, lang)
        return LoanWhatIfResponse(
            scenarios=scenarios,
            results=sim_results,
            explanation=explanation,
            numbers_verified=True,
            needs_clarification=needs_clar,
            clarification_question=clar_q,
            is_simulated=True,
            meta=_meta(
                approach=res.approach_used,
                language=lang,
                latency_ms=res.latency_ms,
                degraded=res.degraded,
                redactions=red.categories,
                deterministic_only=res.approach_used == "W1",
            ),
        )

    @router.post("/loan/teachback/question", response_model=TeachBackQuestionResponse)
    async def loan_teachback_question(req: TeachBackQuestionRequest) -> TeachBackQuestionResponse:
        t0 = time.perf_counter()
        lang = normalize_lang_code(req.language)
        q_text, items = generate_teachback_questions(req.verified_facts, lang)
        return TeachBackQuestionResponse(
            question_text=q_text,
            items=items,
            is_simulated=True,
            meta=_meta(
                approach="teachback_q",
                language=lang,
                latency_ms=(time.perf_counter() - t0) * 1000,
                deterministic_only=True,
            ),
        )

    @router.post("/loan/teachback/grade", response_model=TeachBackGradeResponse)
    async def loan_teachback_grade(
        req: TeachBackGradeRequest,
        x_saathi_approach: str | None = Header(default=None),
    ) -> TeachBackGradeResponse:
        red = redact_sensitive_text(req.user_answer)
        lang = normalize_lang_code(req.language)
        primary, fallback = resolve_approach(
            "teachback", selected_cfg, is_live_provider=_is_live(), override=x_saathi_approach, allow_override=allow_override
        )

        async def _t1():
            return grade_teachback_t1_deterministic(red.text, req.expected_items, lang)

        async def _t2():
            return await grade_teachback_t2_llm(red.text, req.expected_items, lang, ai_provider)

        async def _t3():
            return await grade_teachback_t3_hybrid(red.text, req.expected_items, lang, ai_provider)

        res = await execute_with_fallback(primary, fallback, {"T1": _t1, "T2": _t2, "T3": _t3})
        items_out = res.output
        passed = bool(items_out) and all(i.status == "correct" for i in items_out)
        summary = " ".join(i.feedback for i in items_out)
        return TeachBackGradeResponse(
            results=items_out,
            overall_passed=passed,
            summary_feedback=summary,
            is_simulated=True,
            meta=_meta(
                approach=res.approach_used,
                language=lang,
                latency_ms=res.latency_ms,
                degraded=res.degraded,
                redactions=red.categories,
                deterministic_only=res.approach_used == "T1",
            ),
        )

    @router.post("/verify/question", response_model=GenericVerifyQuestionResponse)
    async def verify_question(req: GenericVerifyQuestionRequest) -> GenericVerifyQuestionResponse:
        t0 = time.perf_counter()
        lang = normalize_lang_code(req.language)
        q_text, items = generate_generic_verify_question(req.module, req.context, lang)
        return GenericVerifyQuestionResponse(
            module=req.module,
            question_text=q_text,
            optional=True,
            blocks_emergency=False,
            items=items,
            meta=_meta(
                approach="verify_q",
                language=lang,
                latency_ms=(time.perf_counter() - t0) * 1000,
                deterministic_only=True,
            ),
        )

    # ------------------------------------------------------------------
    # 5. Insurance: Intake, Checklist, Summary
    # ------------------------------------------------------------------
    @router.post("/insurance/intake", response_model=InsuranceIntakeResponse)
    async def insurance_intake(
        req: InsuranceIntakeRequest,
        x_saathi_approach: str | None = Header(default=None),
    ) -> InsuranceIntakeResponse:
        red = redact_sensitive_text(req.utterance)
        now_ist = _parse_ref_now(req.reference_now_ist)
        lang = detect_language(red.text) if req.language in ("auto", "") else normalize_lang_code(req.language)
        primary, fallback = resolve_approach(
            "insurance", selected_cfg, is_live_provider=_is_live(), override=x_saathi_approach, allow_override=allow_override
        )
        base = req.current_form or InsuranceClaimForm()

        def _wrap_single(extracted: InsuranceClaimForm) -> dict[str, Any]:
            updated = merge_form_fields(base, extracted)
            m_req, m_opt = compute_missing_fields(updated)
            turns = req.turn_index + 1
            ready = (not m_req) or (turns >= MAX_CLARIFICATION_TURNS)
            return {
                "updated_form": updated,
                "missing_required": m_req,
                "missing_optional": m_opt,
                "next_question": None if ready else generate_next_question(m_req, lang),
                "ready_for_review": ready,
                "turns_used": min(turns, MAX_CLARIFICATION_TURNS),
                "manual_entry_fields": m_req if turns >= MAX_CLARIFICATION_TURNS else [],
                "language": lang,
            }

        async def _i1():
            return _wrap_single(extract_insurance_i1_rules(red.text, now_ist=now_ist, source=req.source))

        async def _i2():
            return _wrap_single(await extract_insurance_i2_llm(red.text, ai_provider, now_ist=now_ist, source=req.source))

        async def _i3():
            return _wrap_single(await extract_insurance_i3_ner_llm(red.text, ai_provider, now_ist=now_ist, source=req.source))

        async def _i4():
            return await run_insurance_intake_i4_slot_loop(
                red.text, language=lang, current_form=req.current_form, turn_index=req.turn_index,
                provider=ai_provider, now_ist=now_ist, source=req.source,
            )

        async def _i5():
            return await run_insurance_intake_i5_react(
                red.text, language=lang, current_form=req.current_form, turn_index=req.turn_index,
                provider=ai_provider, now_ist=now_ist, source=req.source,
            )

        res = await execute_with_fallback(
            primary, fallback, {"I1": _i1, "I2": _i2, "I3": _i3, "I4": _i4, "I5": _i5}
        )
        out = res.output
        return InsuranceIntakeResponse(
            updated_form=out["updated_form"],
            missing_required=out["missing_required"],
            missing_optional=out["missing_optional"],
            next_question=out["next_question"],
            ready_for_review=out["ready_for_review"],
            turns_used=out["turns_used"],
            max_turns=MAX_CLARIFICATION_TURNS,
            manual_entry_fields=out["manual_entry_fields"],
            is_simulated=True,
            meta=_meta(
                approach=res.approach_used,
                language=out["language"],
                latency_ms=res.latency_ms,
                degraded=res.degraded,
                redactions=red.categories,
                deterministic_only=res.approach_used == "I1",
            ),
        )

    @router.post("/insurance/checklist", response_model=InsuranceChecklistResponse)
    async def insurance_checklist(req: InsuranceChecklistRequest) -> InsuranceChecklistResponse:
        t0 = time.perf_counter()
        lang = normalize_lang_code(req.language)
        policy_name, items = build_insurance_checklist(req.form, lang)
        return InsuranceChecklistResponse(
            policy_name=policy_name,
            items=items,
            is_simulated=True,
            meta=_meta(
                approach="policy_rules",
                language=lang,
                latency_ms=(time.perf_counter() - t0) * 1000,
                deterministic_only=True,
            ),
        )

    @router.post("/insurance/summary", response_model=InsuranceSummaryResponse)
    async def insurance_summary(req: InsuranceSummaryRequest) -> InsuranceSummaryResponse:
        t0 = time.perf_counter()
        lang = normalize_lang_code(req.language)
        text, verified, used_fb = await build_insurance_summary(req.form, lang, ai_provider)
        return InsuranceSummaryResponse(
            summary_text=text,
            numbers_dates_verified=verified,
            used_template_fallback=used_fb,
            is_simulated=True,
            meta=_meta(
                approach="summary_verified",
                language=lang,
                latency_ms=(time.perf_counter() - t0) * 1000,
                deterministic_only=used_fb,
            ),
        )

    # ------------------------------------------------------------------
    # 6. Fraud / Suraksha: Emergency, Analyze, Screenshot, Complaint, Quiz
    # ------------------------------------------------------------------
    @router.get("/fraud/emergency-content", response_model=EmergencyContentResponse)
    async def fraud_emergency_content(language: str = "hinglish") -> EmergencyContentResponse:
        t0 = time.perf_counter()
        lang = normalize_lang_code(language)
        content = get_emergency_guidance(lang)
        return EmergencyContentResponse(
            content=content,
            triggers_version="1.0",
            meta=_meta(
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
        red = redact_sensitive_text(req.text)
        primary, fallback = resolve_approach(
            "fraud_text", selected_cfg, is_live_provider=_is_live(), override=x_saathi_approach, allow_override=allow_override
        )

        # Emergency check runs immediately & offline; never blocked by LLM
        em_immediate = detect_emergency(red.text)
        if em_immediate.emergency and not (allow_override and x_saathi_approach in ("F4", "F5")):
            t0 = time.perf_counter()
            out = analyze_fraud_f1_rules(red.text, req.language)
            return FraudAnalyzeResponse(
                risk_tier=out["risk_tier"],
                incident_category=out["incident_category"],
                scam_type=out["scam_type"],
                emergency=True,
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
                needs_more_info=False,
                clarifying_question=None,
                injection_detected=out["injection_detected"],
                is_simulated=True,
                meta=_meta(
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
            return await analyze_fraud_f4_llm(red.text, ai_provider, req.language)

        async def _f5():
            return await analyze_fraud_f5_hybrid_rules_llm(red.text, ai_provider, req.language)

        async def _f6():
            return await analyze_fraud_f6_hybrid_ml_llm(red.text, ai_provider, req.language)

        res = await execute_with_fallback(
            primary,
            fallback,
            {"F1": _f1, "F2": _f2, "F3": _f3, "F4": _f4, "F5": _f5, "F6": _f6},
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
            meta=_meta(
                approach=res.approach_used,
                language=out["language"],
                latency_ms=res.latency_ms,
                degraded=res.degraded,
                redactions=red.categories,
                deterministic_only=res.approach_used in ("F1", "F2", "F3"),
            ),
        )

    @router.post("/fraud/screenshot", response_model=FraudScreenshotResponse)
    async def fraud_screenshot(
        image: UploadFile = File(...),
        language: str = Form("auto"),
        x_saathi_approach: str | None = Header(default=None),
    ) -> FraudScreenshotResponse:
        img_bytes = await image.read()
        mime = image.content_type or "image/png"
        primary, fallback = resolve_approach(
            "fraud_screenshot", selected_cfg, is_live_provider=_is_live(), override=x_saathi_approach, allow_override=allow_override
        )

        async def _x1():
            return await analyze_screenshot_x1_ocr(img_bytes, language)

        async def _x2():
            return await analyze_screenshot_x2_multimodal(img_bytes, mime, ai_provider, language)

        async def _x3():
            return await analyze_screenshot_x3_reconciled(img_bytes, mime, ai_provider, language)

        res = await execute_with_fallback(primary, fallback, {"X1": _x1, "X2": _x2, "X3": _x3})
        out = res.output
        return FraudScreenshotResponse(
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
            extracted_text=out.get("extracted_text", ""),
            ocr_engine=out.get("ocr_engine", "tesseract"),
            is_simulated=True,
            meta=_meta(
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
        red = redact_sensitive_text(req.utterance)
        now_ist = _parse_ref_now(req.reference_now_ist)
        lang = detect_language(red.text) if req.language in ("auto", "") else normalize_lang_code(req.language)
        primary, fallback = resolve_approach(
            "complaint_extract", selected_cfg, is_live_provider=_is_live(), override=x_saathi_approach, allow_override=allow_override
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
            return _wrap_c(await extract_complaint_c2_llm(red.text, ai_provider, now_ist=now_ist))

        async def _c3():
            return await run_complaint_extract_c3_slot_loop(
                red.text, language=lang, current_form=req.current_form, turn_index=req.turn_index,
                provider=ai_provider, now_ist=now_ist,
            )

        res = await execute_with_fallback(primary, fallback, {"C1": _c1, "C2": _c2, "C3": _c3})
        out = res.output
        return ComplaintExtractResponse(
            updated_form=out["updated_form"],
            timeline=out["timeline"],
            missing_fields=out["missing_fields"],
            next_question=out["next_question"],
            ready_for_review=out["ready_for_review"],
            turns_used=out["turns_used"],
            max_turns=3,
            emergency=out["emergency"],
            emergency_guidance=out["emergency_guidance"],
            is_simulated=True,
            meta=_meta(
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
            "complaint_draft", selected_cfg, is_live_provider=_is_live(), override=x_saathi_approach, allow_override=allow_override
        )

        async def _d1():
            loc, en, ch = draft_complaint_d1_template(req.form, lang, req.complainant_name)
            return loc, en, ch, True, False

        async def _d2():
            return await draft_complaint_d2_verified_llm(req.form, lang, req.complainant_name, ai_provider)

        res = await execute_with_fallback(primary, fallback, {"D1": _d1, "D2": _d2})
        loc_d, en_d, checklist, verified, used_fb = res.output
        return ComplaintDraftResponse(
            localized_draft=loc_d,
            english_draft=en_d,
            evidence_checklist=checklist,
            numbers_verified=verified,
            used_template_fallback=used_fb or res.degraded,
            is_simulated=True,
            meta=_meta(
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
            meta=_meta(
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
            provider=ai_provider,
        )
        return FraudQuizResponse(
            questions=qs,
            is_simulated=True,
            meta=_meta(
                approach="quiz_llm" if req.use_llm_paraphrase and _is_live() else "quiz_static",
                language=lang,
                latency_ms=(time.perf_counter() - t0) * 1000,
                deterministic_only=not (req.use_llm_paraphrase and _is_live()),
            ),
        )

    # ------------------------------------------------------------------
    # 7. Digital Twin Cross-Module Impact
    # ------------------------------------------------------------------
    @router.post("/twin/impact", response_model=TwinImpactResponse)
    async def twin_impact(
        req: TwinImpactRequest,
        db: Session = Depends(get_db),
    ) -> TwinImpactResponse:
        if not req.user_consented:
            raise HTTPException(
                status_code=400,
                detail="Explicit user_consented=true is required to reuse persona data across modules.",
            )
        t0 = time.perf_counter()
        persona = _get_persona(db)
        computed = compute_twin_impact_deterministic(
            avg_daily_earnings_paise=persona.avg_daily_earnings_paise,
            cash_before_emi_paise=persona.cash_before_emi_paise,
            upcoming_emi_paise=persona.upcoming_emi_paise,
            fraud_loss_paise=req.fraud_loss_paise,
            accident_downtime_days=req.accident_downtime_days,
            savings_buffer_paise=req.savings_buffer_paise,
        )
        expl, verified = await build_twin_impact_explanation(req, computed, ai_provider)
        lang = normalize_lang_code(req.language)
        return TwinImpactResponse(
            avg_daily_earnings_paise=int(computed["avg_daily_earnings_paise"]),
            cash_before_emi_paise=int(computed["cash_before_emi_paise"]),
            upcoming_emi_paise=int(computed["upcoming_emi_paise"]),
            fraud_loss_paise=int(computed["fraud_loss_paise"]),
            downtime_earnings_lost_paise=int(computed["downtime_earnings_lost_paise"]),
            total_impact_paise=int(computed["total_impact_paise"]),
            projected_cash_after_impact_paise=int(computed["projected_cash_after_impact_paise"]),
            emi_shortfall_paise=int(computed["emi_shortfall_paise"]),
            days_of_earnings_lost=float(computed["days_of_earnings_lost"]),
            explanation=expl,
            numbers_verified=verified,
            is_simulated=True,
            meta=_meta(
                approach="twin_deterministic",
                language=lang,
                latency_ms=(time.perf_counter() - t0) * 1000,
                deterministic_only=not _is_live(),
            ),
        )

    return router
