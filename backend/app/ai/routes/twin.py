from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.lang.detect import normalize_lang_code
from app.ai.routes._helpers import AIRouteContext, get_persona
from app.ai.schemas.fraud import (
    TwinImpactRequest,
    TwinImpactResponse,
)
from app.ai.twin import build_twin_impact_explanation, compute_twin_impact_deterministic
from app.database.session import get_db


def register_twin_routes(router: APIRouter, ctx: AIRouteContext) -> None:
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
        persona = get_persona(db)
        computed = compute_twin_impact_deterministic(
            avg_daily_earnings_paise=persona.avg_daily_earnings_paise,
            cash_before_emi_paise=persona.cash_before_emi_paise,
            upcoming_emi_paise=persona.upcoming_emi_paise,
            fraud_loss_paise=req.fraud_loss_paise,
            accident_downtime_days=req.accident_downtime_days,
            savings_buffer_paise=req.savings_buffer_paise,
        )
        expl, verified = await build_twin_impact_explanation(req, computed, ctx.ai_provider)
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
            meta=ctx.meta(
                approach="twin_deterministic",
                language=lang,
                latency_ms=(time.perf_counter() - t0) * 1000,
                deterministic_only=not ctx.is_live(),
            ),
        )
