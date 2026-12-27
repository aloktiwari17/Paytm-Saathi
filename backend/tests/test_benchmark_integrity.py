"""Mutating one literal must fail independently of generator flags."""
import pytest

from ai_eval.faithfulness import complaint_faithful, loan_faithful
from app.ai.fraud.complaint_draft import draft_complaint_d1_template
from app.ai.loan.explain import explain_loan_e1_template
from app.ai.schemas.fraud import FraudComplaintForm


@pytest.mark.parametrize("lang", ["en", "hi", "mr", "hinglish"])
def test_loan_literal_verifier(lang):
    facts = dict(lender_name="Demo Finance", principal_paise=1000000, emi_paise=270000,
                 total_repayment_paise=1080000, total_interest_paise=80000, apr_pct=12.4,
                 processing_fee_paise=0, tenure_months=4, first_due_date="2027-01-10",
                 cooling_off_period="3 days")
    text, _ = explain_loan_e1_template(facts, lang)
    assert loan_faithful(text, facts)
    assert loan_faithful(text.replace("2,700", "२,७००"), facts)
    for before, after in [("2,700", "2,701"), ("12.4%", "11.4%"),
                          ("2027-01-10", "2027-10-01"), ("₹0", ""), ("3 days", "5 days")]:
        assert not loan_faithful(text.replace(before, after), facts)
    assert not loan_faithful(text + " 555", facts)
    assert not loan_faithful(text.replace("10,000", "tmp").replace("2,700", "10,000").replace("tmp", "2,700"), facts)


@pytest.mark.parametrize("lang", ["en", "hi", "mr", "hinglish"])
def test_complaint_literal_verifier(lang):
    form = FraudComplaintForm()
    form.amount_paise.value = 500000
    form.incident_date.value = "2026-12-17"
    form.incident_time.value = "10:30"
    form.masked_transaction_ref.value = "XXXX8452"
    form.counterparty_identifier.value = "DEMO-PAYEE"
    local, english, _ = draft_complaint_d1_template(form, lang)
    for text in (local, english):
        assert complaint_faithful(text, form)
        for token in ("5,000", "2026-12-17", "10:30", "XXXX8452", "DEMO-PAYEE"):
            assert not complaint_faithful(text.replace(token, "other"), form)
        assert not complaint_faithful(text + " ₹123", form)
        assert not complaint_faithful(text + " bogus@upi", form)
