"""Independent checks of literal fields in the multilingual demo summaries.

These validators never trust flags returned by a generator. They deliberately
reject reordered or unsupported number formats rather than guessing semantics.
"""
from __future__ import annotations

import re
import unicodedata
from decimal import Decimal
from typing import Any

_AMOUNT = re.compile(r"(?:₹|Rs\.?|INR)\s*(\d+(?:,\d{2,3})*(?:\.\d+)?)", re.I)
_DATE = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)")
_TIME = re.compile(r"(?<!\d)\d{1,2}:\d{2}(?!\d)")
_RATE = re.compile(r"(\d+(?:\.\d+)?)\s*%")
_DURATION = re.compile(r"(\d+)\s*(?:months?|mahine|महीने|महिन्यांसाठी)", re.I)
_REFERENCE = re.compile(r"(?:Masked transaction reference|मास्क्ड ट्रांजैक्शन रेफरेंस|मास्क्ड ट्रान्झॅक्शन रेफरन्स):\s*([^।\n]+?)(?:।|\.(?=\s|$))", re.I)
_COUNTERPARTY = re.compile(r"(?:Counterparty(?: identifier)?|काउंटरपार्टी|समोरचा पक्ष):\s*([^।\n]+?)(?:।|\.(?=\s|$))", re.I)


def _ascii(text: str) -> str:
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)


def _money(text: str) -> list[Decimal]:
    return [Decimal(s.replace(",", "")) * 100 for s in _AMOUNT.findall(text)]


def _optional(value: Any) -> list:
    return [] if value is None or value == "" else [value]


def loan_faithful(text: str, facts: dict) -> bool:
    """Check the E1 field order, units, amounts, rate, date and source terms."""
    text = _ascii(text)
    for field in ("lender_name", "cooling_off_period"):
        if facts.get(field):
            value = _ascii(str(facts[field]))
            if value not in text:
                return False
            text = text.replace(value, "", 1)
    keys = ("principal_paise", "emi_paise", "total_repayment_paise",
            "total_interest_paise", "processing_fee_paise")
    amounts = [facts[k] for k in keys if facts.get(k) is not None]
    if not amounts or _money(text) != amounts:
        return False
    if _DATE.findall(text) != _optional(facts.get("first_due_date")):
        return False
    duration = facts.get("tenure_months")
    if duration is None:
        duration = facts.get("num_instalments")
    if [int(n) for n in _DURATION.findall(text)] != _optional(duration):
        return False
    # APR and the annual interest rate are not interchangeable disclosures.
    if [Decimal(n) for n in _RATE.findall(text)] != [Decimal(str(n)) for n in _optional(facts.get("apr_pct"))]:
        return False
    for pattern in (_AMOUNT, _DATE, _DURATION, _RATE):
        text = pattern.sub("", text)
    return not re.search(r"[\d₹@]", text)


def complaint_faithful(text: str, form: Any) -> bool:
    """Exact comparisons against the source form include masked identifiers."""
    text = _ascii(text)
    for pattern, field in ((_REFERENCE, "masked_transaction_ref"),
                           (_COUNTERPARTY, "counterparty_identifier")):
        value = getattr(form, field).value
        expected = _ascii(str(value)) if value else "not yet provided"
        if pattern.findall(text) != [expected]:
            return False
        text = pattern.sub("", text)
    if _money(text) != _optional(form.amount_paise.value):
        return False
    if _DATE.findall(text) != _optional(form.incident_date.value):
        return False
    if _TIME.findall(text) != _optional(form.incident_time.value):
        return False
    for pattern in (_AMOUNT, _DATE, _TIME):
        text = pattern.sub("", text)
    return not re.search(r"[\d₹@]", text)
