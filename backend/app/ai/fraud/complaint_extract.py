from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.ai.fraud.emergency import detect_emergency, get_emergency_guidance
from app.ai.lang.asr_post import postprocess_asr_text
from app.ai.lang.datetime_norm import normalize_datetime
from app.ai.lang.detect import detect_language, normalize_lang_code
from app.ai.lang.i18n import get_localized_string
from app.ai.lang.numbers import extract_all_amounts_paise
from app.ai.safety.evidence import verify_evidence_span
from app.ai.safety.injection import UNTRUSTED_DATA_SYSTEM_RULE, wrap_untrusted_text
from app.ai.safety.redact import redact_sensitive_text
from app.ai.schemas.common import ExtractedField
from app.ai.schemas.fraud import FraudComplaintForm, TimelineStep
from app.services.ai.base import AIProvider

MAX_COMPLAINT_TURNS = 3

REQUIRED_COMPLAINT_FIELDS = [
    "incident_type",
    "amount_paise",
    "incident_date",
    "channel",
    "payment_mode",
    "user_initiated_payment",
]

# Safe localized follow-up questions — strictly NEVER asks for OTP, UPI PIN, CVV, Aadhaar, or password!
_COMPLAINT_QUESTIONS: dict[str, dict[str, str]] = {
    "incident_type": {
        "en": "What type of incident happened (unauthorized debit, scam payment, failed UPI, or wrong transfer)?",
        "hinglish": "Kis tarah ka incident hua (bina ijazat paise kate, scam payment, failed UPI, ya galat transfer)?",
        "hi": "किस तरह की घटना हुई (बिना अनुमति पैसे कटे, धोखाधड़ी भुगतान, फेल यूपीआई, या गलत ट्रांसफर)?",
        "mr": "कोणत्या प्रकारची घटना घडली (परवानगीशिवाय पैसे कापले, फसवणूक, फेल यूपीआय, की चुकीचे ट्रान्सफर)?",
    },
    "amount_paise": {
        "en": "What was the exact amount involved (in ₹)?",
        "hinglish": "Kitne rupaye ka transaction tha?",
        "hi": "कितने रुपये का लेन-देन था?",
        "mr": "किती रुपयांचा व्यवहार होता?",
    },
    "incident_date": {
        "en": "On what date (and approximate time) did this happen?",
        "hinglish": "Yeh kis tarikh aur lagbhag kitne baje hua tha?",
        "hi": "यह किस तारीख और लगभग कितने बजे हुआ था?",
        "mr": "हे कोणत्या तारखेला आणि अंदाजे किती वाजता घडले?",
    },
    "channel": {
        "en": "Through which channel did the contact happen (Phone call, SMS, WhatsApp, or UPI/QR)?",
        "hinglish": "Yeh kis madhyam se hua (Phone call, SMS, WhatsApp, ya UPI/QR)?",
        "hi": "यह किस माध्यम से हुआ (फोन कॉल, एसएमएस, व्हाट्सएप, या यूपीआई/क्यूआर)?",
        "mr": "हे कोणत्या माध्यमातून झाले (फोन कॉल, एसएमएस, व्हॉट्सअ‍ॅप, की यूपीआय/क्यूआर)?",
    },
    "payment_mode": {
        "en": "Which payment mode was used (UPI, debit/credit card, or bank transfer)?",
        "hinglish": "Payment kis tarike se hua (UPI, card, ya bank transfer)?",
        "hi": "भुगतान किस माध्यम से हुआ (यूपीआई, कार्ड, या बैंक ट्रांसफर)?",
        "mr": "पेमेंट कोणत्या पद्धतीने झाले (यूपीआय, कार्ड, की बँक ट्रान्सफर)?",
    },
    "user_initiated_payment": {
        "en": "Did you initiate the payment yourself, or was money deducted without your action?",
        "hinglish": "Kya payment aapne khud kiya tha, ya aapke bina kiye paise kat gaye?",
        "hi": "क्या भुगतान आपने खुद किया था, या बिना आपकी अनुमति के पैसे कट गए?",
        "mr": "पेमेंट तुम्ही स्वतः केले होते का, की तुमच्या नकळत पैसे कापले गेले?",
    },
}


def _mask_txn_ref(raw: str) -> str:
    clean = re.sub(r"\s+", "", raw)
    if len(clean) <= 4:
        return "XXXX"
    return f"XXXX{clean[-4:]}"


def _mask_counterparty(raw: str) -> str:
    # Mask UPI ID or phone while keeping structure
    if "@" in raw:
        user, handle = raw.split("@", 1)
        prefix = user[:2] if len(user) >= 2 else "x"
        return f"{prefix}***@{handle}"
    return redact_sensitive_text(raw).text


def compute_missing_complaint_fields(form: FraudComplaintForm) -> list[str]:
    return [
        f
        for f in REQUIRED_COMPLAINT_FIELDS
        if getattr(form, f).value is None or getattr(form, f).value == ""
    ]


def merge_complaint_forms(base: FraudComplaintForm, upd: FraudComplaintForm) -> FraudComplaintForm:
    merged = base.model_copy(deep=True)
    for name in FraudComplaintForm.model_fields:
        if name == "schema_version":
            continue
        cur: ExtractedField = getattr(merged, name)
        new: ExtractedField = getattr(upd, name)
        if new.value is None or new.value == "":
            continue
        if cur.source == "user_edit" and cur.value is not None:
            continue
        if cur.value is None or cur.value == "" or cur.needs_confirmation:
            setattr(merged, name, new)
    return merged


def build_complaint_timeline(form: FraudComplaintForm) -> list[TimelineStep]:
    steps: list[TimelineStep] = []
    when_str = (
        " ".join(str(x) for x in (form.incident_date.value, form.incident_time.value) if x)
        or "Date/time pending"
    )
    order = 1

    if form.channel.value or form.impersonated_entity.value:
        who = (
            f" (impersonating {form.impersonated_entity.value})"
            if form.impersonated_entity.value
            else ""
        )
        ch = form.channel.value or "unknown channel"
        steps.append(
            TimelineStep(
                order=order, timestamp_or_when=when_str, event=f"Contact received via {ch}{who}."
            )
        )
        order += 1

    if form.amount_paise.value is not None or form.incident_type.value:
        amt = (
            f"₹{int(form.amount_paise.value) // 100:,}"
            if isinstance(form.amount_paise.value, int)
            else "unspecified amount"
        )
        mode = form.payment_mode.value or "payment"
        itype = form.incident_type.value or "incident"
        steps.append(
            TimelineStep(
                order=order, timestamp_or_when=when_str, event=f"{itype} of {amt} via {mode}."
            )
        )
        order += 1

    if form.bank_already_contacted.value is True:
        steps.append(
            TimelineStep(
                order=order, timestamp_or_when="Post-incident", event="Bank/UPI support contacted."
            )
        )
        order += 1
    if form.helpline_1930_called.value is True:
        steps.append(
            TimelineStep(
                order=order,
                timestamp_or_when="Post-incident",
                event="1930 cybercrime helpline called.",
            )
        )
        order += 1
    return steps


def extract_complaint_c1_rules(
    utterance: str,
    *,
    now_ist: datetime,
) -> FraudComplaintForm:
    """C1: Deterministic rules + normalization toolkit for complaint extraction."""
    safe_text = redact_sensitive_text(postprocess_asr_text(utterance)).text
    low = safe_text.lower()
    form = FraudComplaintForm()

    # Incident type
    itype_rules = [
        (
            r"(?i)(?:unauthorized|bina\s+bataye|maine\s+payment\s+nahi\s+kiya|परवानगीशिवाय)",
            "unauthorized_debit",
        ),
        (r"(?i)(?:qr|collect\s+request|क्यूआर)", "qr_collect_scam"),
        (r"(?i)(?:kyc|link|phishing|केवाईसी)", "fake_kyc_scam"),
        (r"(?i)(?:anydesk|teamviewer|quicksupport|screen\s*shar)", "remote_access_scam"),
        (r"(?i)(?:bonus|incentive|advance\s+fee|lottery|बोनस)", "advance_fee_scam"),
        (r"(?i)(?:failed|stuck|deducted\s+but\s+not\s+received)", "payment_failed_deducted"),
        (r"(?i)(?:wrong\s+transfer|galat\s+upi|galat\s+account)", "wrong_transfer"),
        (r"(?i)(?:duplicate\s+emi|do\s+baar\s+emi)", "duplicate_emi_debit"),
        (r"(?i)(?:scam|fraud|dhoka|thagi|fasavnuk|धोखा|फसवणूक)", "deception_fraud"),
    ]
    for pat, label in itype_rules:
        m = re.search(pat, safe_text)
        if m:
            form.incident_type = ExtractedField(value=label, evidence=m.group(0))
            break

    # Amount
    amts = extract_all_amounts_paise(safe_text)
    if amts:
        form.amount_paise = ExtractedField(value=amts[0].amount_paise, evidence=amts[0].source_span)

    # Date & time
    dt = normalize_datetime(safe_text, now_ist=now_ist)
    if dt.date_iso:
        form.incident_date = ExtractedField(
            value=dt.date_iso,
            evidence=dt.source_span,
            needs_confirmation=dt.needs_confirmation,
        )
    if dt.time_24h:
        form.incident_time = ExtractedField(
            value=dt.time_24h,
            evidence=dt.source_span,
            needs_confirmation=(dt.ambiguity_reason == "ambiguous_am_pm"),
        )

    # Channel
    for pat, ch in [
        (r"(?i)\bwhatsapp\b|व्हाट्सएप|व्हॉट्सअ‍ॅप", "WhatsApp"),
        (r"(?i)\b(?:qr\s*code|upi\s*collect|collect\s*request)\b", "UPI/QR"),
        (r"(?i)\b(?:call|caller|phone\s*call)\b|कॉल", "Call"),
        (r"(?i)\b(?:sms|text\s*message|link)\b|एसएमएस", "SMS"),
    ]:
        m = re.search(pat, safe_text)
        if m:
            form.channel = ExtractedField(value=ch, evidence=m.group(0))
            break

    # Impersonated entity
    for brand in (
        "Paytm",
        "Zomato",
        "Swiggy",
        "Blinkit",
        "Ola",
        "Uber",
        "Rapido",
        "SBI",
        "HDFC",
        "ICICI",
        "RBI",
        "NPCI",
    ):
        m = re.search(rf"(?i)\b{brand}\b", safe_text)
        if m:
            form.impersonated_entity = ExtractedField(value=brand, evidence=m.group(0))
            break

    # Payment mode
    for pat, pm in [
        (r"(?i)\b(?:upi|gpay|phonepe|paytm\s+upi|bhim)\b|यूपीआई", "UPI"),
        (r"(?i)\b(?:debit\s*card|credit\s*card|atm\s*card|card)\b|कार्ड", "Card"),
        (r"(?i)\b(?:imps|neft|rtgs|bank\s*transfer|net\s*banking)\b", "Bank Transfer"),
    ]:
        m = re.search(pat, safe_text)
        if m:
            form.payment_mode = ExtractedField(value=pm, evidence=m.group(0))
            break

    # User initiated payment
    m_unauth = re.search(
        r"(?i)(?:maine\s+(?:payment|pay|transfer)\s+nahi\s+kiya|did\s+not\s+(?:authorize|pay|make)|bina\s+mere|without\s+my\s+permission|परवानगीशिवाय)",
        safe_text,
    )
    m_init = re.search(
        r"(?i)(?:maine\s+(?:khud\s+)?(?:pay|paid|bhej|transfer|scan|diya)|i\s+(?:paid|sent|transferred|scanned))",
        safe_text,
    )
    if m_unauth:
        form.user_initiated_payment = ExtractedField(value=False, evidence=m_unauth.group(0))
    elif m_init:
        form.user_initiated_payment = ExtractedField(value=True, evidence=m_init.group(0))

    # Transaction reference (auto-masked)
    m_utr = re.search(
        r"(?i)\b(?:utr|rrn|txn|ref(?:erence)?)\s*(?:no\.?|id|:|#)?\s*([A-Z0-9]{8,22})\b", safe_text
    )
    if m_utr:
        form.masked_transaction_ref = ExtractedField(
            value=_mask_txn_ref(m_utr.group(1)),
            evidence=f"ref {_mask_txn_ref(m_utr.group(1))}",
        )

    # Counterparty identifier (UPI handle, auto-masked)
    m_upi = re.search(r"\b([a-zA-Z0-9._-]{2,}@[a-zA-Z]{2,})\b", safe_text)
    if m_upi:
        masked = _mask_counterparty(m_upi.group(1))
        form.counterparty_identifier = ExtractedField(value=masked, evidence=masked)

    # Evidence available
    ev_items: list[str] = []
    for cue, label in [
        ("screenshot", "screenshot"),
        ("sms", "bank/UPI SMS"),
        ("call log", "call log"),
        ("recording", "call recording"),
        ("statement", "bank statement"),
    ]:
        if cue in low:
            ev_items.append(label)
    if ev_items:
        form.evidence_available = ExtractedField(
            value=", ".join(ev_items), evidence=", ".join(ev_items)
        )

    # Bank contacted / 1930 called
    m_bank = re.search(
        r"(?i)(?:bank\s+(?:ko\s+)?(?:call|contact|inform|complaint)|called\s+(?:the\s+)?bank)",
        safe_text,
    )
    if m_bank:
        neg = bool(
            re.search(
                r"(?i)(?:not\s+yet|nahi\s+kiya|haven't)\s+.*bank|bank\s+.*(?:nahi\s+kiya|not\s+contacted)",
                safe_text,
            )
        )
        form.bank_already_contacted = ExtractedField(value=not neg, evidence=m_bank.group(0))

    m_1930 = re.search(r"(?i)(?:1930)", safe_text)
    if m_1930:
        neg = bool(re.search(r"(?i)(?:not|nahi)\s+.*1930|1930\s+.*(?:nahi|not)", safe_text))
        form.helpline_1930_called = ExtractedField(value=not neg, evidence=m_1930.group(0))

    # Desired resolution
    m_res = re.search(
        r"(?i)\b(refund|reversal|money\s+back|paise\s+wapas|freeze|block\s+account|पैसे\s+वापस|परतावा)\b",
        safe_text,
    )
    if m_res:
        form.desired_resolution = ExtractedField(value=m_res.group(0), evidence=m_res.group(0))

    return form


class _LLMComplaintExtraction(BaseModel):
    incident_type: str | None = None
    incident_type_evidence: str | None = None
    amount_rupees: float | None = None
    amount_evidence: str | None = None
    incident_date_text: str | None = None
    incident_date_evidence: str | None = None
    incident_time_text: str | None = None
    incident_time_evidence: str | None = None
    channel: str | None = None
    channel_evidence: str | None = None
    impersonated_entity: str | None = None
    impersonated_entity_evidence: str | None = None
    payment_mode: str | None = None
    payment_mode_evidence: str | None = None
    user_initiated_payment: bool | None = None
    user_initiated_evidence: str | None = None
    bank_already_contacted: bool | None = None
    helpline_1930_called: bool | None = None
    desired_resolution: str | None = None


async def extract_complaint_c2_llm(
    utterance: str,
    provider: AIProvider,
    *,
    now_ist: datetime,
) -> FraudComplaintForm:
    """C2: Single-shot LLM structured complaint extraction with evidence verification."""
    safe_text = redact_sensitive_text(postprocess_asr_text(utterance)).text
    if provider.metadata().is_mock:
        return extract_complaint_c1_rules(safe_text, now_ist=now_ist)

    system = (
        f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
        "Extract structured fraud/payment complaint fields from the user's utterance. "
        "NEVER invent unstated fields; return null for missing fields. "
        "Provide verbatim evidence quotes copied from the utterance. Never ask for or store OTP/PIN/CVV."
    )
    res = await provider.generate_structured(
        system,
        wrap_untrusted_text(safe_text),
        _LLMComplaintExtraction,
        temperature=0.0,
        max_tokens=512,
    )
    d = res.data
    form = FraudComplaintForm()

    def _set(name: str, val: Any, ev: str | None) -> None:
        if val is None or val == "":
            return
        if not verify_evidence_span(ev, safe_text):
            return
        setattr(form, name, ExtractedField(value=val, evidence=ev))

    _set("incident_type", d.incident_type, d.incident_type_evidence)
    if d.amount_rupees is not None and verify_evidence_span(d.amount_evidence, safe_text):
        form.amount_paise = ExtractedField(
            value=int(round(d.amount_rupees * 100)),
            evidence=d.amount_evidence,
        )
    if d.incident_date_text or d.incident_time_text:
        dt = normalize_datetime(
            " ".join(x for x in (d.incident_date_text, d.incident_time_text) if x),
            now_ist=now_ist,
        )
        if dt.date_iso and verify_evidence_span(
            d.incident_date_evidence or d.incident_date_text, safe_text
        ):
            form.incident_date = ExtractedField(
                value=dt.date_iso,
                evidence=d.incident_date_evidence or d.incident_date_text,
                needs_confirmation=dt.needs_confirmation,
            )
        if dt.time_24h and verify_evidence_span(
            d.incident_time_evidence or d.incident_time_text, safe_text
        ):
            form.incident_time = ExtractedField(
                value=dt.time_24h,
                evidence=d.incident_time_evidence or d.incident_time_text,
                needs_confirmation=(dt.ambiguity_reason == "ambiguous_am_pm"),
            )

    _set("channel", d.channel, d.channel_evidence)
    _set("impersonated_entity", d.impersonated_entity, d.impersonated_entity_evidence)
    _set("payment_mode", d.payment_mode, d.payment_mode_evidence)
    _set("user_initiated_payment", d.user_initiated_payment, d.user_initiated_evidence)
    return form


def generate_complaint_next_question(missing_fields: list[str], language: str) -> str | None:
    if not missing_fields:
        return None
    lang = normalize_lang_code(language)
    qs = [
        get_localized_string(_COMPLAINT_QUESTIONS[f], lang)
        for f in missing_fields[:2]
        if f in _COMPLAINT_QUESTIONS
    ]
    return " ".join(qs) if qs else None


async def run_complaint_extract_c3_slot_loop(
    utterance: str,
    *,
    language: str,
    current_form: FraudComplaintForm | None,
    turn_index: int,
    provider: AIProvider,
    now_ist: datetime,
) -> dict[str, Any]:
    """C3: Bounded slot-filling loop (max 3 turns) sharing the I4 bounded design."""
    lang = detect_language(utterance) if language in ("auto", "") else normalize_lang_code(language)
    em = detect_emergency(utterance)
    base = current_form or FraudComplaintForm()

    c1 = extract_complaint_c1_rules(utterance, now_ist=now_ist)
    if provider.metadata().is_mock:
        extracted = c1
    else:
        c2 = await extract_complaint_c2_llm(utterance, provider, now_ist=now_ist)
        extracted = merge_complaint_forms(c1, c2)

    updated = merge_complaint_forms(base, extracted)
    missing = compute_missing_complaint_fields(updated)
    turns_used = turn_index + 1
    ready = (not missing) or (turns_used >= MAX_COMPLAINT_TURNS)

    return {
        "updated_form": updated,
        "timeline": build_complaint_timeline(updated),
        "missing_fields": missing,
        "next_question": None if ready else generate_complaint_next_question(missing, lang),
        "ready_for_review": not missing,
        "turns_used": min(turns_used, MAX_COMPLAINT_TURNS),
        "emergency": em.emergency,
        "emergency_guidance": get_emergency_guidance(lang) if em.emergency else None,
        "language": lang,
    }
