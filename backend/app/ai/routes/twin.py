from datetime import datetime
from fastapi import APIRouter,HTTPException
from app.ai.loan.cashflow import MissingPlan
from app.ai.loan.whatif import format_whatif_explanation
from app.ai.routes._helpers import AIRouteContext
from app.ai.schemas.fraud import TwinImpactRequest,TwinImpactResponse
from app.ai.twin import compute_twin_impact_deterministic
from app.insurance import IST


def register_twin_routes(router: APIRouter, ctx: AIRouteContext) -> None:
    @router.post("/twin/impact",response_model=TwinImpactResponse)
    async def twin_impact(req:TwinImpactRequest):
        if not req.user_consented:
            raise HTTPException(400,"Explicit consent required")
        try:
            result=compute_twin_impact_deterministic(req,datetime.now(IST))
        except MissingPlan as exc:
            raise HTTPException(422,detail={"clarification_field":str(exc)}) from None
        return TwinImpactResponse(**result.model_dump(),fraud_loss_paise=req.fraud_loss_paise,
            loss_already_in_balance=req.loss_already_in_balance,
            explanation=format_whatif_explanation([result],req.language),
            meta=ctx.meta(approach="twin_deterministic",language=req.language,
                          latency_ms=0,deterministic_only=True))
