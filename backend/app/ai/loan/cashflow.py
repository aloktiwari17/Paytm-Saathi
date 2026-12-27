"""Pure, dated EMI projections. Only pending flows before the IST due day count."""
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

from app.insurance import IST
from app.ai.schemas.loan import BalanceInputs, WhatIfScenarioResult


class MissingPlan(ValueError):
    pass


def plan_for(inputs: BalanceInputs, observed: datetime, due: str | None):
    if observed.tzinfo is None:
        raise MissingPlan("balance_as_of")
    observed = observed.astimezone(IST)
    if inputs.current_balance_paise is None or inputs.balance_confirmed is not True:
        raise MissingPlan("current_balance_paise")
    try:
        debit = date.fromisoformat(due)
    except (TypeError, ValueError):
        raise MissingPlan("due_date") from None
    days = (debit - observed.date()).days
    if not 0 <= days <= 366:
        raise MissingPlan("due_date")
    if inputs.planned_workdays is None or inputs.planned_workdays > days:
        raise MissingPlan("planned_workdays")
    if inputs.other_income_paise is None:
        raise MissingPlan("other_income_paise")
    if inputs.other_obligations_paise is None or not inputs.excludes_target_emi:
        raise MissingPlan("other_obligations_paise")
    if not days and (inputs.other_income_paise or inputs.other_obligations_paise):
        raise MissingPlan("due_date")
    return dict(inputs.model_dump(include=set(BalanceInputs.model_fields)),version=2,
                balance_as_of=observed.isoformat(),due_date=debit.isoformat(),calendar_days=days)


def product(count, unit):
    if count == 0:
        return 0
    return None if unit is None else count*unit


def forecast(changes, emi, plan):
    if plan.get("version") != 2 or not plan.get("balance_confirmed") or not plan.get("excludes_target_emi"):
        raise MissingPlan("current_balance_paise")
    if not emi or emi<0 or not changes or any(c.needs_clarification for c in changes):
        raise MissingPlan("scenario")
    cash=plan["current_balance_paise"]
    observed=datetime.fromisoformat(plan["balance_as_of"])
    days=(date.fromisoformat(plan["due_date"])-observed.astimezone(IST).date()).days
    if days!=plan["calendar_days"] or days<0 or plan["planned_workdays"]>days:
        raise MissingPlan("due_date")
    planned=plan["planned_workdays"]
    rate=plan["income_per_workday_paise"]
    work_cost=plan["workday_expenses_paise"]
    rest_cost=plan["nonworkday_expenses_paise"]
    other=plan["other_income_paise"]
    bills=plan["other_obligations_paise"]
    missed=0
    for c in changes:
        if c.scope=="days_off" or c.days_off is not None:
            if (c.scope!="days_off" or not c.days_off or c.days_off<0
                    or c.percentage_change is not None or c.delta_amount_paise):
                raise MissingPlan("days_off")
            missed+=c.days_off
    if missed>planned:
        raise MissingPlan("days_off")
    worked=planned-missed
    rest=days-worked
    earnings=product(worked,rate)
    work_spend=product(worked,work_cost)
    rest_spend=product(rest,rest_cost)
    if earnings is None:
        raise MissingPlan("income_per_workday_paise")
    if work_spend is None:
        raise MissingPlan("workday_expenses_paise")
    if rest_spend is None:
        raise MissingPlan("nonworkday_expenses_paise")
    income_change=expense_change=0
    for c in changes:
        if c.scope=="days_off":
            continue
        amount=c.delta_amount_paise
        if amount<0 or (not days and (amount or c.percentage_change is not None)):
            raise MissingPlan("scenario")
        if c.percentage_change is not None:
            pct=Decimal(str(c.percentage_change))
            if not pct.is_finite() or not 0<=pct<=100 or amount:
                raise MissingPlan("percentage")
            span=min(days,{"day":1,"week":7,"month":30}[c.period])
            if span<days and worked and rest:
                # No dated shifts: the number of paid days in this subperiod is unknown.
                raise MissingPlan("affected_workdays")
            base=earnings if c.scope=="earnings" else work_spend+rest_spend
            amount=int((Decimal(base)*span*pct/(days*100)).quantize(Decimal(1),rounding=ROUND_HALF_UP))
        signed=amount if c.direction=="increase" else -amount
        if c.scope=="expense":
            expense_change-=signed  # direction describes the impact on available funds
        else:
            income_change+=signed
    income=earnings+other+income_change
    spend=work_spend+rest_spend+expense_change
    if earnings+income_change<0 or spend<0:
        raise MissingPlan("scenario")
    projected=cash+income-spend-bills
    after=projected-emi
    # Counterfactuals are optional diagnostics. Never subtract lost pay from cash.
    baseline_terms=(product(planned,rate),product(planned,work_cost),product(days-planned,rest_cost))
    baseline=None
    if None not in baseline_terms:
        pay,work,off=baseline_terms
        baseline=cash+pay+other-work-off-bills
    return WhatIfScenarioResult(
        current_balance_paise=cash,balance_as_of=plan["balance_as_of"],due_date=plan["due_date"],
        calendar_days=days,planned_workdays=planned,scenario_workdays=worked,scenario_nonworkdays=rest,
        estimated_work_income_paise=earnings,estimated_income_paise=income,
        workday_spending_paise=work_spend,nonworkday_spending_paise=rest_spend,
        estimated_expenditure_paise=spend,other_income_paise=other,other_obligations_paise=bills,
        foregone_income_paise=product(missed,rate),baseline_projected_balance_paise=baseline,
        scenario_difference_paise=None if baseline is None else projected-baseline,
        projected_balance_paise=projected,upcoming_emi_paise=emi,projected_after_emi_paise=after,
        shortfall_paise=max(0,-after),surplus_paise=max(0,after),can_pay_emi=after>=0,
        estimate_source=plan["estimate_source"])
