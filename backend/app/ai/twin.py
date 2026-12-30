"""Use the same reviewed budget for fraud impact and EMI projections."""
from datetime import datetime

from app.ai.loan.cashflow import forecast, plan_for
from app.ai.schemas.fraud import TwinImpactRequest
from app.ai.schemas.loan import WhatIfParams, WhatIfScenarioResult


def compute_twin_impact_deterministic(
    req: TwinImpactRequest, observed: datetime
) -> WhatIfScenarioResult:
    plan = plan_for(req, observed, req.due_date)
    changes = []
    if req.missed_planned_workdays:
        changes.append(WhatIfParams(scope="days_off", days_off=req.missed_planned_workdays))
    # A loss already reflected in today's confirmed funds has no future cash flow.
    if req.fraud_loss_paise and not req.loss_already_in_balance:
        changes.append(WhatIfParams(scope="expense", direction="decrease",
                                    delta_amount_paise=req.fraud_loss_paise))
    return forecast(changes or [WhatIfParams()], req.upcoming_emi_paise, plan)
