from __future__ import annotations

import time

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from app.ai.config_loader import resolve_approach
from app.ai.lang.detect import detect_language, normalize_lang_code
from app.ai.loan.explain import explain_loan_e1_template, explain_loan_e2_verified_llm
from app.ai.loan.kfs import (
    compute_kfs_verification_status,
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
    simulate_combined_whatif_deterministic,
)
from app.ai.registry import execute_with_fallback
from app.ai.routes._helpers import AIRouteContext, get_persona
from app.ai.safety.redact import redact_sensitive_text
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
from app.database.session import get_db


def register_loan_routes(router: APIRouter, ctx: AIRouteContext) -> None:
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
        lang = (
            detect_language(red.text)
            if (language in ("auto", "") and red.text)
            else normalize_lang_code(language)
        )
        primary, fallback = resolve_approach(
            "kfs",
            ctx.selected_cfg,
            is_live_provider=ctx.is_live(),
            override=x_saathi_approach,
            allow_override=ctx.allow_override,
        )

        if file_bytes is not None:

            async def _k4_ocr():
                f, m, iss, _ = await extract_kfs_k4_ocr(
                    file_bytes, file_mime, ctx.ai_provider if ctx.is_live() else None
                )
                return f, m, iss

            async def _k4_mm():
                return await extract_kfs_k4_multimodal(file_bytes, file_mime, ctx.ai_provider)

            res = await execute_with_fallback(
                "K4_multimodal"
                if (x_saathi_approach == "K4_multimodal" and ctx.is_live())
                else "K4_ocr",
                "K4_ocr",
                {"K4_ocr": _k4_ocr, "K4_multimodal": _k4_mm},
            )
            fields, missing, issues = res.output
        else:

            async def _k1():
                return extract_kfs_k1_rules(red.text)

            async def _k2():
                return await extract_kfs_k2_llm(red.text, ctx.ai_provider)

            async def _k3():
                return await extract_kfs_k3_validated(red.text, ctx.ai_provider)

            res = await execute_with_fallback(primary, fallback, {"K1": _k1, "K2": _k2, "K3": _k3})
            fields, missing, issues = res.output

        return KFSExtractResponse(
            fields=fields,
            missing_fields=missing,
            validation_issues=issues,
            verification_status=compute_kfs_verification_status(fields, issues),
            arithmetic_verified=(len(issues) == 0),
            is_simulated=True,
            meta=ctx.meta(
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
            "explain",
            ctx.selected_cfg,
            is_live_provider=ctx.is_live(),
            override=x_saathi_approach,
            allow_override=ctx.allow_override,
        )

        async def _e1():
            txt, gl = explain_loan_e1_template(req.verified_facts, lang)
            return txt, gl, True, False

        async def _e2():
            return await explain_loan_e2_verified_llm(req.verified_facts, lang, ctx.ai_provider)

        res = await execute_with_fallback(primary, fallback, {"E1": _e1, "E2": _e2})
        expl, glossary, verified, used_fb = res.output
        return LoanExplainResponse(
            explanation=expl,
            glossary=glossary,
            numbers_verified=verified,
            used_template_fallback=used_fb or res.degraded,
            is_simulated=True,
            meta=ctx.meta(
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
        lang = (
            detect_language(red.text)
            if req.language in ("auto", "")
            else normalize_lang_code(req.language)
        )
        persona = get_persona(db)
        avg_daily = req.avg_daily_earnings_paise or persona.avg_daily_earnings_paise
        weekly = req.weekly_earnings_paise or persona.weekly_earnings_paise
        emi = req.upcoming_emi_paise or persona.upcoming_emi_paise
        cash_before = req.cash_before_emi_paise or persona.cash_before_emi_paise

        primary, fallback = resolve_approach(
            "whatif",
            ctx.selected_cfg,
            is_live_provider=ctx.is_live(),
            override=x_saathi_approach,
            allow_override=ctx.allow_override,
        )

        async def _w1():
            return parse_whatif_w1_rules(red.text, lang)

        async def _w2():
            return await parse_whatif_w2_llm(red.text, lang, ctx.ai_provider)

        async def _w3():
            return await parse_whatif_w3_hybrid(red.text, lang, ctx.ai_provider)

        res = await execute_with_fallback(primary, fallback, {"W1": _w1, "W2": _w2, "W3": _w3})
        scenarios = res.output

        needs_clar = any(s.needs_clarification for s in scenarios)
        clar_q = next(
            (s.clarification_question for s in scenarios if s.clarification_question), None
        )
        sim_results, combined_res = simulate_combined_whatif_deterministic(
            scenarios,
            avg_daily_earnings_paise=avg_daily,
            weekly_earnings_paise=weekly,
            upcoming_emi_paise=emi,
            cash_before_emi_paise=cash_before,
        )
        explanation = (
            clar_q
            if (needs_clar and not sim_results and clar_q)
            else format_whatif_explanation(sim_results, lang, combined_res)
        )
        return LoanWhatIfResponse(
            scenarios=scenarios,
            results=sim_results,
            combined_result=combined_res,
            explanation=explanation,
            numbers_verified=True,
            needs_clarification=needs_clar,
            clarification_question=clar_q,
            is_simulated=True,
            meta=ctx.meta(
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
            meta=ctx.meta(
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
            "teachback",
            ctx.selected_cfg,
            is_live_provider=ctx.is_live(),
            override=x_saathi_approach,
            allow_override=ctx.allow_override,
        )

        async def _t1():
            return grade_teachback_t1_deterministic(red.text, req.expected_items, lang)

        async def _t2():
            return await grade_teachback_t2_llm(red.text, req.expected_items, lang, ctx.ai_provider)

        async def _t3():
            return await grade_teachback_t3_hybrid(
                red.text, req.expected_items, lang, ctx.ai_provider
            )

        res = await execute_with_fallback(primary, fallback, {"T1": _t1, "T2": _t2, "T3": _t3})
        items_out = res.output
        passed = bool(items_out) and all(i.status == "correct" for i in items_out)
        summary = " ".join(i.feedback for i in items_out)
        return TeachBackGradeResponse(
            results=items_out,
            overall_passed=passed,
            summary_feedback=summary,
            is_simulated=True,
            meta=ctx.meta(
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
            meta=ctx.meta(
                approach="verify_q",
                language=lang,
                latency_ms=(time.perf_counter() - t0) * 1000,
                deterministic_only=True,
            ),
        )

    # ------------------------------------------------------------------
    # 5. Insurance: Intake, Checklist, Summary
    # ------------------------------------------------------------------
