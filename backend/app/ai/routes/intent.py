from __future__ import annotations

import time

from fastapi import APIRouter, Header

from app.ai.lang.tokens import Transcript
from app.ai.config_loader import resolve_approach
from app.ai.intent.router_service import (
    INTENT_TO_ROUTE,
    route_intent_embedding,
    route_intent_hybrid,
    route_intent_llm,
    route_intent_multilingual_embed,
    route_intent_rules,
    route_intent_tfidf,
)
from app.ai.lang.detect import detect_language, normalize_lang_code
from app.ai.registry import execute_with_fallback
from app.ai.routes._helpers import AIRouteContext, load_hard_set_headlines
from app.ai.safety.redact import redact_sensitive_text
from app.ai.schemas.common import CapabilitiesResponse
from app.ai.schemas.intent_speech import (
    IntentRouteRequest,
    IntentRouteResponse,
)


def register_intent_routes(router: APIRouter, ctx: AIRouteContext) -> None:
    @router.get("/capabilities", response_model=CapabilitiesResponse)
    async def get_capabilities() -> CapabilitiesResponse:
        t0 = time.perf_counter()
        ai_m = ctx.ai_provider.metadata()
        sp_m = ctx.speech_provider.metadata()
        return CapabilitiesResponse(
            ai_provider_mode="mock" if ai_m.is_mock else ctx.settings.ai_provider_mode,
            speech_provider_mode="mock" if sp_m.is_mock else ctx.settings.speech_provider_mode,
            ai_model=ai_m.model_name,
            speech_model=sp_m.model_name,
            supported_languages=["en", "hi", "mr", "hinglish", "romanized_mr"],
            selected_approaches=ctx.selected_cfg.tasks,
            benchmark_summary_hash=ctx.selected_cfg.benchmark_summary_hash,
            independent_hard_set_summary=load_hard_set_headlines(),
            is_simulated=True,
            meta=ctx.meta(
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
        red = redact_sensitive_text(Transcript(req.utterance).text)
        lang = (
            detect_language(red.text)
            if req.language in ("auto", "")
            else normalize_lang_code(req.language)
        )
        from app.ai.fraud.emergency import detect_emergency
        urgent = detect_emergency(req.utterance)
        if urgent.emergency:
            signals=urgent.matched_codes
            label="FRAUD_LOST_MONEY" if any(c in signals for c in
                ("UNAUTHORIZED_DEBIT_REPORTED","PAID_FRAUDSTER_ALREADY")) else "FRAUD_CHECK"
            return IntentRouteResponse(intent=label,emergency_triggered=True,matched_signals=signals,
                target_route="/suraksha/complaint",meta=ctx.meta(approach="emergency_fast_path",
                language=lang,latency_ms=0,deterministic_only=True))
        primary, fallback = resolve_approach(
            "intent",
            ctx.selected_cfg,
            is_live_provider=ctx.is_live(),
            override=x_saathi_approach,
            allow_override=ctx.allow_override,
        )

        async def _rules():
            return route_intent_rules(red.text)

        async def _tfidf():
            return route_intent_tfidf(red.text)

        async def _emb():
            return route_intent_embedding(red.text)

        async def _m_emb():
            return route_intent_multilingual_embed(red.text)

        async def _llm():
            return await route_intent_llm(red.text, ctx.ai_provider)

        async def _hybrid():
            return await route_intent_hybrid(red.text, ctx.ai_provider)

        res = await execute_with_fallback(
            primary,
            fallback,
            {
                "rules": _rules,
                "tfidf_lr": _tfidf,
                "embedding_lr": _emb,
                "tfidf_svd_lr": _emb,
                "multilingual_embed_lr": _m_emb,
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
            meta=ctx.meta(
                approach=res.approach_used,
                language=lang,
                latency_ms=res.latency_ms,
                degraded=res.degraded,
                redactions=red.categories,
                deterministic_only=res.approach_used
                in ("rules", "tfidf_lr", "embedding_lr", "tfidf_svd_lr", "multilingual_embed_lr"),
            ),
        )

    # ------------------------------------------------------------------
    # 3. Speech Transcribe & Synthesize
    # ------------------------------------------------------------------
