from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, Header

from app.ai.config_loader import resolve_approach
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
from app.ai.lang.detect import detect_language, normalize_lang_code
from app.ai.registry import execute_with_fallback
from app.ai.routes._helpers import AIRouteContext, parse_ref_now
from app.ai.safety.redact import redact_sensitive_text
from app.ai.schemas.insurance import (
    InsuranceChecklistRequest,
    InsuranceChecklistResponse,
    InsuranceClaimForm,
    InsuranceIntakeRequest,
    InsuranceIntakeResponse,
    InsuranceSummaryRequest,
    InsuranceSummaryResponse,
)


def register_insurance_routes(router: APIRouter, ctx: AIRouteContext) -> None:
    @router.post("/insurance/intake", response_model=InsuranceIntakeResponse)
    async def insurance_intake(
        req: InsuranceIntakeRequest,
        x_saathi_approach: str | None = Header(default=None),
    ) -> InsuranceIntakeResponse:
        red = redact_sensitive_text(req.utterance)
        now_ist = parse_ref_now(req.reference_now_ist)
        lang = (
            detect_language(red.text)
            if req.language in ("auto", "")
            else normalize_lang_code(req.language)
        )
        primary, fallback = resolve_approach(
            "insurance",
            ctx.selected_cfg,
            is_live_provider=ctx.is_live(),
            override=x_saathi_approach,
            allow_override=ctx.allow_override,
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
            return _wrap_single(
                extract_insurance_i1_rules(red.text, now_ist=now_ist, source=req.source)
            )

        async def _i2():
            return _wrap_single(
                await extract_insurance_i2_llm(
                    red.text, ctx.ai_provider, now_ist=now_ist, source=req.source
                )
            )

        async def _i3():
            return _wrap_single(
                await extract_insurance_i3_ner_llm(
                    red.text, ctx.ai_provider, now_ist=now_ist, source=req.source
                )
            )

        async def _i4():
            return await run_insurance_intake_i4_slot_loop(
                red.text,
                language=lang,
                current_form=req.current_form,
                turn_index=req.turn_index,
                provider=ctx.ai_provider,
                now_ist=now_ist,
                source=req.source,
            )

        async def _i5():
            return await run_insurance_intake_i5_react(
                red.text,
                language=lang,
                current_form=req.current_form,
                turn_index=req.turn_index,
                provider=ctx.ai_provider,
                now_ist=now_ist,
                source=req.source,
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
            meta=ctx.meta(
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
            meta=ctx.meta(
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
        text, verified, used_fb = await build_insurance_summary(req.form, lang, ctx.ai_provider)
        return InsuranceSummaryResponse(
            summary_text=text,
            numbers_dates_verified=verified,
            used_template_fallback=used_fb,
            is_simulated=True,
            meta=ctx.meta(
                approach="summary_verified",
                language=lang,
                latency_ms=(time.perf_counter() - t0) * 1000,
                deterministic_only=used_fb,
            ),
        )

    # ------------------------------------------------------------------
    # 6. Fraud / Suraksha: Emergency, Analyze, Screenshot, Complaint, Quiz
    # ------------------------------------------------------------------
