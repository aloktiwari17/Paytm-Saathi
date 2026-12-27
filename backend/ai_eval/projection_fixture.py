"""Fictional, dated evaluation assumptions. No connection to rider records."""
from datetime import datetime, timedelta
from app.insurance import IST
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



def session_budget(balance=340000, *, days=1, rate=120000):
    """Synthetic pending earnings and bills that cancel in the baseline."""
    return dict(
        current_balance_paise=balance, balance_confirmed=True,
        planned_workdays=days, income_per_workday_paise=rate,
        workday_expenses_paise=0, nonworkday_expenses_paise=0,
        other_income_paise=0, other_obligations_paise=days * rate,
        excludes_target_emi=True, estimate_source="synthetic_example",
    )


def api_budget():
    """Seven days of estimated work before a fictional debit, in IST."""
    return dict(
        **session_budget(days=7, rate=85000),
        due_date=(datetime.now(IST).date() + timedelta(days=7)).isoformat(),
        upcoming_emi_paise=270000,
    )
