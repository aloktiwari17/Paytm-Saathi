from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def _to_ascii_digits(text: str) -> str:
    return text.translate(DEVANAGARI_DIGITS)


def _luhn_check(digits: str) -> bool:
    if not digits.isdigit() or not (13 <= len(digits) <= 19):
        return False
    total = 0
    reverse_digits = digits[::-1]
    for idx, ch in enumerate(reverse_digits):
        n = int(ch)
        if idx % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


@dataclass
class RedactionResult:
    text: str
    categories: list[str] = field(default_factory=list)

    @property
    def redacted(self) -> bool:
        return bool(self.categories)


# Patterns compiled on ASCII-normalized digit view while replacing in original string via spans.
_OTP_PATTERNS = [
    re.compile(
        r"(?i)\b(otp|o\.t\.p\.|one[\s-]?time[\s-]?pass(?:word|code)?|verification\s+code|ओटीपी|ओ\.टी\.पी\.)"
        r"(\s*(?:is|hai|he|was|tha|कोड|:|=|-|no\.?|number)?\s*)([0-9०-९]{4,8})\b"
    ),
    re.compile(
        r"(?i)\b([0-9०-९]{4,8})\s+(is\s+your\s+|mera\s+|apka\s+|aapka\s+)?(otp|o\.t\.p\.|ओटीपी)\b"
    ),
]

_UPI_PIN_PATTERNS = [
    re.compile(
        r"(?i)\b((?:upi\s*)?pin|mpin|m-pin|atm\s*pin|cvv|cvc|passcode|password|पासवर्ड|पिन|यूपीआई\s*पिन)"
        r"(\s*(?:is|hai|he|was|tha|:|=|-)?\s*)([0-9०-९]{3,8}|[A-Za-z0-9@#$%^&*!]{6,20})(?=\s|$|[.,;!?])"
    ),
    re.compile(
        r"(?i)\b([0-9०-९]{4,6})\s+(?:is\s+my\s+|mera\s+)?((?:upi\s*)?pin|mpin|पिन)\b"
    ),
]

# Card candidates: 13-19 digits with optional spaces or hyphens
_CARD_CANDIDATE_RE = re.compile(
    r"(?<![0-9०-९₹])([0-9०-९]{4}[\s-]?[0-9०-९]{4}[\s-]?[0-9०-९]{4}[\s-]?[0-9०-९]{1,7})(?![0-9०-९])"
)

# Aadhaar: 12 digits, optionally grouped 4-4-4, not preceded by currency symbol
_AADHAAR_CONTEXT_RE = re.compile(
    r"(?i)\b(aadhaar|aadhar|uidai|आधार)(\s*(?:no\.?|number|card|num|:|=|-|is|hai)?\s*)"
    r"([0-9०-९]{4}[\s-]?[0-9०-९]{4}[\s-]?[0-9०-९]{4})\b"
)
_AADHAAR_BARE_RE = re.compile(
    r"(?<![0-9०-९₹$])([2-9२-९][0-9०-९]{3}[\s-][0-9०-९]{4}[\s-][0-9०-९]{4}|[2-9२-९][0-9०-९]{11})(?![0-9०-९])"
)

# PAN: 5 letters + 4 digits + 1 letter
_PAN_RE = re.compile(r"\b([A-Z]{5}[0-9]{4}[A-Z])\b")

# IFSC + account number or explicit bank account number (9-18 digits)
_IFSC_RE = re.compile(r"\b([A-Z]{4}0[A-Z0-9]{6})\b")
_BANK_ACCOUNT_CONTEXT_RE = re.compile(
    r"(?i)\b((?:bank\s+)?(?:a/c|acct|account|खाता|खाते)(\s*(?:no\.?|number|num|नंबर|क्रमांक|:|=|-|is|hai)?\s*))"
    r"([0-9०-९]{9,18})\b"
)

# Indian mobile numbers: optional +91/0 prefix + 10 digits starting 6-9
_PHONE_RE = re.compile(
    r"(?<![0-9०-९₹])(?:\+?91[\s-]?)?([6-9६-९][0-9०-९]{4}[\s-]?[0-9०-९]{3})([0-9०-९]{2})(?![0-9०-९])"
)

# Helpline numbers that must never be redacted
_SAFE_SHORT_NUMBERS = {"1930", "112", "100", "108", "181", "1098"}


def _looks_like_date_or_currency(text: str, start: int, end: int) -> bool:
    before = text[max(0, start - 6) : start].lower()
    after = text[end : min(len(text), end + 10)].lower()
    if any(tok in before for tok in ("₹", "rs.", "rs ", "inr", "rupee", "रुपये", "रुपए")):
        return True
    if re.match(r"^\s*(?:/-|rupees|rs\b|inr\b|paise|रुपये|रुपए|हज़ार|हजार|लाख)", after):
        return True
    # Date check like 2026-12-17 or 17/12/2026
    if start > 0 and text[start - 1] in "/-" and end < len(text) and text[end] in "/-":
        return True
    return False


def redact_sensitive_text(text: str) -> RedactionResult:
    """Redact OTP, UPI PIN, passwords, card numbers, Aadhaar, PAN, bank accounts, and phone numbers.

    Returns redacted text and sorted unique list of redacted categories (never the raw values).
    Currency amounts (₹2,500) and dates are preserved.
    """
    if not text:
        return RedactionResult(text=text, categories=[])

    categories: set[str] = set()
    out = text

    # 1. OTPs
    def _sub_otp_1(m: re.Match[str]) -> str:
        val_ascii = _to_ascii_digits(m.group(3))
        if val_ascii in _SAFE_SHORT_NUMBERS:
            return m.group(0)
        categories.add("OTP")
        return f"{m.group(1)}{m.group(2)}[REDACTED_OTP]"

    def _sub_otp_2(m: re.Match[str]) -> str:
        val_ascii = _to_ascii_digits(m.group(1))
        if val_ascii in _SAFE_SHORT_NUMBERS:
            return m.group(0)
        categories.add("OTP")
        mid = m.group(2) or ""
        return f"[REDACTED_OTP] {mid}{m.group(3)}"

    out = _OTP_PATTERNS[0].sub(_sub_otp_1, out)
    out = _OTP_PATTERNS[1].sub(_sub_otp_2, out)

    # 2. UPI PIN / MPIN / CVV / Passwords
    def _sub_pin_1(m: re.Match[str]) -> str:
        label = m.group(1).lower()
        cat = "PASSWORD" if ("pass" in label or "पासवर्ड" in label) else "UPI_PIN"
        if "cvv" in label or "cvc" in label:
            cat = "CARD_CVV"
        categories.add(cat)
        return f"{m.group(1)}{m.group(2)}[REDACTED_{cat}]"

    def _sub_pin_2(m: re.Match[str]) -> str:
        categories.add("UPI_PIN")
        return f"[REDACTED_UPI_PIN] {m.group(2)}"

    out = _UPI_PIN_PATTERNS[0].sub(_sub_pin_1, out)
    out = _UPI_PIN_PATTERNS[1].sub(_sub_pin_2, out)

    # 3. Payment card numbers (Luhn-aware, 13-19 digits)
    def _sub_card(m: re.Match[str]) -> str:
        if _looks_like_date_or_currency(out, m.start(), m.end()):
            return m.group(0)
        digits = re.sub(r"\D", "", _to_ascii_digits(m.group(1)))
        if _luhn_check(digits):
            categories.add("CARD_NUMBER")
            return f"[REDACTED_CARD_XXXX{digits[-4:]}]"
        return m.group(0)

    out = _CARD_CANDIDATE_RE.sub(_sub_card, out)

    # 4. Aadhaar (explicit context first, then bare 12-digit starting 2-9)
    def _sub_aadhaar_ctx(m: re.Match[str]) -> str:
        categories.add("AADHAAR")
        return f"{m.group(1)}{m.group(2)}[REDACTED_AADHAAR]"

    def _sub_aadhaar_bare(m: re.Match[str]) -> str:
        if _looks_like_date_or_currency(out, m.start(), m.end()):
            return m.group(0)
        digits = re.sub(r"\D", "", _to_ascii_digits(m.group(1)))
        if len(digits) == 12:
            categories.add("AADHAAR")
            return "[REDACTED_AADHAAR]"
        return m.group(0)

    out = _AADHAAR_CONTEXT_RE.sub(_sub_aadhaar_ctx, out)
    out = _AADHAAR_BARE_RE.sub(_sub_aadhaar_bare, out)

    # 5. PAN
    def _sub_pan(m: re.Match[str]) -> str:
        categories.add("PAN")
        return "[REDACTED_PAN]"

    out = _PAN_RE.sub(_sub_pan, out)

    # 6. Bank account number (explicit context or paired with IFSC)
    has_ifsc = bool(_IFSC_RE.search(out))

    def _sub_bank_acct(m: re.Match[str]) -> str:
        digits = re.sub(r"\D", "", _to_ascii_digits(m.group(3)))
        categories.add("BANK_ACCOUNT")
        return f"{m.group(1)}[REDACTED_ACCOUNT_XX{digits[-2:]}]"

    out = _BANK_ACCOUNT_CONTEXT_RE.sub(_sub_bank_acct, out)

    if has_ifsc:
        # Also mask standalone 11-18 digit numbers appearing near an IFSC code
        def _sub_ifsc_acct(m: re.Match[str]) -> str:
            if _looks_like_date_or_currency(out, m.start(), m.end()):
                return m.group(0)
            digits = _to_ascii_digits(m.group(1))
            categories.add("BANK_ACCOUNT")
            return f"[REDACTED_ACCOUNT_XX{digits[-2:]}]"

        out = re.sub(r"(?<![0-9०-९])([0-9०-९]{11,18})(?![0-9०-९])", _sub_ifsc_acct, out)

    # 7. Phone numbers (keep last 2 digits)
    def _sub_phone(m: re.Match[str]) -> str:
        if _looks_like_date_or_currency(out, m.start(), m.end()):
            return m.group(0)
        last2 = _to_ascii_digits(m.group(2))
        categories.add("PHONE")
        return f"[REDACTED_PHONE_XX{last2}]"

    out = _PHONE_RE.sub(_sub_phone, out)

    return RedactionResult(text=out, categories=sorted(categories))


def redact_dict(payload: Any) -> tuple[Any, list[str]]:
    """Recursively redact strings inside a dict/list payload."""
    cats: set[str] = set()

    def _walk(obj: Any) -> Any:
        if isinstance(obj, str):
            res = redact_sensitive_text(obj)
            cats.update(res.categories)
            return res.text
        if isinstance(obj, list):
            return [_walk(x) for x in obj]
        if isinstance(obj, dict):
            return {k: _walk(v) for k, v in obj.items()}
        return obj

    cleaned = _walk(payload)
    return cleaned, sorted(cats)


class PIIRedactingLogFilter(logging.Filter):
    """Logging filter ensuring no raw OTP, PIN, card, Aadhaar, PAN, or phone hits logs."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_sensitive_text(record.msg).text
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    redact_sensitive_text(a).text if isinstance(a, str) else a
                    for a in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: redact_sensitive_text(v).text if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
        return True
