from __future__ import annotations

import json

from app.ai.lang.detect import normalize_lang_code
from app.ai.lang.i18n import get_localized_string
from app.ai.safety.evidence import extract_numeric_values, verify_numbers_in_text
from app.ai.safety.redact import redact_sensitive_text
from app.ai.schemas.fraud import EvidenceChecklistItem, FraudComplaintForm
from app.services.ai.base import AIProvider, AIProviderUnavailableError


def build_evidence_checklist(
    form: FraudComplaintForm,
    language: str = "hinglish",
) -> list[EvidenceChecklistItem]:
    """Build dynamic evidence checklist (done/missing) from confirmed complaint fields."""
    lang = normalize_lang_code(language)
    ev_text = str(form.evidence_available.value or "").lower()

    def _item(
        code: str, labels: dict[str, str], done: bool, hints: dict[str, str]
    ) -> EvidenceChecklistItem:
        return EvidenceChecklistItem(
            code=code,
            label=get_localized_string(labels, lang),
            status="done" if done else "missing",
            hint=get_localized_string(hints, lang),
        )

    return [
        _item(
            "MASKED_TXN_REF",
            {
                "en": "Masked Transaction Reference / UTR",
                "hinglish": "Masked Transaction Reference / UTR",
                "hi": "मास्क्ड ट्रांजैक्शन रेफरेंस / यूटीआर",
                "mr": "मास्क केलेला ट्रान्झॅक्शन रेफरन्स / यूटीआर",
            },
            bool(form.masked_transaction_ref.value),
            {
                "en": "Copy the UTR/RRN from your UPI app or bank SMS (never share PIN/OTP).",
                "hinglish": "UPI app ya bank SMS se UTR/RRN number note karein (PIN/OTP mat likhein).",
                "hi": "यूपीआई ऐप या बैंक एसएमएस से यूटीआर नंबर नोट करें।",
                "mr": "यूपीआय अ‍ॅप किंवा बँक एसएमएसमधून यूटीआर नंबर नोंदवा.",
            },
        ),
        _item(
            "MESSAGE_OR_PAYMENT_SCREENSHOT",
            {
                "en": "Screenshot of Message / Payment Receipt",
                "hinglish": "Message ya Payment Receipt ka Screenshot",
                "hi": "मैसेज या पेमेंट रसीद का स्क्रीनशॉट",
                "mr": "मेसेज किंवा पेमेंट पावतीचा स्क्रीनशॉट",
            },
            "screenshot" in ev_text,
            {
                "en": "Keep screenshots of the WhatsApp/SMS message, QR code, and UPI receipt.",
                "hinglish": "WhatsApp/SMS, QR code aur payment receipt ka screenshot save rakhein.",
                "hi": "व्हाट्सएप/एसएमएस और भुगतान रसीद का स्क्रीनशॉट सुरक्षित रखें।",
                "mr": "व्हॉट्सअ‍ॅप/एसएमएस आणि पेमेंट पावतीचा स्क्रीनशॉट जपून ठेवा.",
            },
        ),
        _item(
            "BANK_COMPLAINT_REF",
            {
                "en": "Bank / UPI Support Ticket Reference",
                "hinglish": "Bank / UPI Support Complaint Number",
                "hi": "बैंक / यूपीआई सपोर्ट शिकायत नंबर",
                "mr": "बँक / यूपीआय सपोर्ट तक्रार क्रमांक",
            },
            form.bank_already_contacted.value is True,
            {
                "en": "Contact your bank via its official app/card-back helpline and save the ticket number.",
                "hinglish": "Bank ke official number par call karke complaint number note karein.",
                "hi": "बैंक के आधिकारिक नंबर पर कॉल करके शिकायत संख्या नोट करें।",
                "mr": "बँकेच्या अधिकृत नंबरवर कॉल करून तक्रार क्रमांक नोंदवा.",
            },
        ),
        _item(
            "HELPLINE_1930_ACK",
            {
                "en": "1930 / cybercrime.gov.in Acknowledgement",
                "hinglish": "1930 / cybercrime.gov.in Acknowledgement Number",
                "hi": "1930 / cybercrime.gov.in पावती संख्या",
                "mr": "1930 / cybercrime.gov.in पावती क्रमांक",
            },
            form.helpline_1930_called.value is True,
            {
                "en": "Report on 1930 or https://cybercrime.gov.in and note the acknowledgement ID.",
                "hinglish": "1930 ya https://cybercrime.gov.in par report karke acknowledgement ID save karein.",
                "hi": "1930 या https://cybercrime.gov.in पर रिपोर्ट करके पावती संख्या सुरक्षित रखें।",
                "mr": "1930 किंवा https://cybercrime.gov.in वर तक्रार करून पावती क्रमांक जतन करा.",
            },
        ),
    ]


def draft_complaint_d1_template(
    form: FraudComplaintForm,
    language: str = "hinglish",
    complainant_name: str = "Ramesh Kumar",
) -> tuple[str, str, list[EvidenceChecklistItem]]:
    """D1: Deterministic first-person localized + English complaint draft grounded only in confirmed fields."""
    lang = normalize_lang_code(language)
    amt = (
        f"₹{int(form.amount_paise.value) // 100:,}"
        if isinstance(form.amount_paise.value, int)
        else "an unspecified amount"
    )
    date_v = str(form.incident_date.value or "date to be confirmed")
    time_v = str(form.incident_time.value or "time to be confirmed")
    itype = str(form.incident_type.value or "financial fraud / payment dispute")
    channel = str(form.channel.value or "unspecified channel")
    pmode = str(form.payment_mode.value or "unspecified payment mode")
    ref_v = str(form.masked_transaction_ref.value or "not yet provided")
    cp_v = str(form.counterparty_identifier.value or "not yet provided")
    auth_en = (
        "I did NOT authorize this transaction."
        if form.user_initiated_payment.value is False
        else (
            "I initiated the payment under deception/mistake."
            if form.user_initiated_payment.value is True
            else "Authorization status to be confirmed."
        )
    )
    resolution = str(form.desired_resolution.value or "investigation and reversal/refund")

    english_draft = redact_sensitive_text(
        f"To the Grievance / Nodal Officer,\n\n"
        f"My name is {complainant_name}. I am submitting a complaint regarding {itype} "
        f"involving {amt} on {date_v} at {time_v} via {channel} (payment mode: {pmode}). "
        f"{auth_en} Masked transaction reference: {ref_v}. Counterparty identifier: {cp_v}. "
        f"I request prompt {resolution} as per applicable guidelines.\n\n"
        f"Regards,\n{complainant_name} (Draft prepared via Saathi Simulation)"
    ).text

    localized_templates = {
        "en": english_draft,
        "hinglish": (
            f"Grievance / Nodal Officer ko,\n\n"
            f"Mera naam {complainant_name} hai. Main {itype} ke baare mein shikayat darj kar raha/rahi hoon. "
            f"{date_v} ko {time_v} baje {channel} ke zariye {amt} ka transaction hua (payment mode: {pmode}). "
            f"Masked transaction reference: {ref_v}. Counterparty: {cp_v}. "
            f"Kripya jaldi jaanch karke {resolution} mein madad karein.\n\n"
            f"Dhanyavaad,\n{complainant_name} (Saathi Simulation Draft)"
        ),
        "hi": (
            f"शिकायत / नोडल अधिकारी को,\n\n"
            f"मेरा नाम {complainant_name} है। मैं {itype} के संबंध में शिकायत दर्ज कर रहा/रही हूँ। "
            f"{date_v} को {time_v} बजे {channel} के माध्यम से {amt} का लेन-देन हुआ (भुगतान माध्यम: {pmode})। "
            f"मास्क्ड ट्रांजैक्शन रेफरेंस: {ref_v}। काउंटरपार्टी: {cp_v}। "
            f"कृपया शीघ्र जांच कर {resolution} की कार्रवाई करें।\n\n"
            f"धन्यवाद,\n{complainant_name} (साथी सिमुलेशन ड्राफ्ट)"
        ),
        "mr": (
            f"तक्रार निवारण / नोडल अधिकारी यांना,\n\n"
            f"माझे नाव {complainant_name} आहे. मी {itype} बाबत तक्रार नोंदवत आहे. "
            f"{date_v} रोजी {time_v} वाजता {channel} द्वारे {amt} चा व्यवहार झाला (पेमेंट पद्धत: {pmode}). "
            f"मास्क्ड ट्रान्झॅक्शन रेफरन्स: {ref_v}. समोरचा पक्ष: {cp_v}. "
            f"कृपया त्वरित चौकशी करून {resolution} साठी मदत करावी.\n\n"
            f"धन्यवाद,\n{complainant_name} (साथी सिम्युलेशन ड्राफ्ट)"
        ),
    }
    loc_draft = redact_sensitive_text(get_localized_string(localized_templates, lang)).text
    checklist = build_evidence_checklist(form, lang)
    return loc_draft, english_draft, checklist


async def draft_complaint_d2_verified_llm(
    form: FraudComplaintForm,
    language: str,
    complainant_name: str,
    provider: AIProvider,
) -> tuple[str, str, list[EvidenceChecklistItem], bool, bool]:
    """D2: LLM complaint draft with numeric/date post-verifier and fallback to D1."""
    lang = normalize_lang_code(language)
    d1_loc, d1_en, checklist = draft_complaint_d1_template(form, lang, complainant_name)
    if provider.metadata().is_mock:
        return d1_loc, d1_en, checklist, True, True

    facts = {
        k: getattr(form, k).value
        for k in FraudComplaintForm.model_fields
        if k != "schema_version" and getattr(form, k).value is not None
    }
    if isinstance(facts.get("amount_paise"), int):
        facts["amount_inr"] = int(facts["amount_paise"]) // 100
    facts["complainant_name"] = complainant_name

    allowed: set[float] = set()
    for v in facts.values():
        if isinstance(v, (int, float)):
            allowed.add(float(v))
        elif isinstance(v, str):
            for n in extract_numeric_values(v):
                allowed.add(n)

    try:
        res = await provider.generate_text(
            f"Write a concise, clear first-person bank/cybercrime complaint draft in {lang} "
            "using ONLY the confirmed facts in the JSON below. "
            "Never add unstated dates, amounts, references, OTPs, or legal promises.",
            json.dumps(facts, ensure_ascii=False),
            temperature=0.1,
            max_tokens=360,
        )
        safe_loc = redact_sensitive_text(res.text).text
        ok, _ = verify_numbers_in_text(safe_loc, allowed)
        if ok and safe_loc.strip():
            return safe_loc.strip(), d1_en, checklist, True, False
    except AIProviderUnavailableError:
        pass

    return d1_loc, d1_en, checklist, True, True
