"""Fictional, dated evaluation assumptions. No connection to rider records."""
from datetime import datetime
from app.ai.loan.cashflow import plan_for
from app.ai.schemas.loan import BalanceInputs


def example_budget(*, scheduled=5, nonwork_cost=31000):
    return dict(balance_as_of="2027-01-03T08:00:00+05:30",due_date="2027-01-10",
                upcoming_emi_paise=270000,current_balance_paise=310000,
                balance_confirmed=True,planned_workdays=scheduled,
                income_per_workday_paise=85000,workday_expenses_paise=48000,
                nonworkday_expenses_paise=nonwork_cost,other_income_paise=0,
                other_obligations_paise=42000,excludes_target_emi=True,estimate_source="synthetic_example")


def simulation_args(budget):
    fields=dict(budget)
    observed=datetime.fromisoformat(fields.pop("balance_as_of"))
    due=fields.pop("due_date")
    emi=fields.pop("upcoming_emi_paise")
    return dict(plan=plan_for(BalanceInputs(**fields),observed,due),upcoming_emi_paise=emi)
