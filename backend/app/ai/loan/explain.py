from __future__ import annotations

import json

from app.ai.lang.detect import normalize_lang_code
from app.ai.lang.i18n import get_localized_string
from app.ai.safety.evidence import verify_numbers_in_text
from app.ai.schemas.loan import GlossaryItem
from app.services.ai.base import AIProvider, AIProviderUnavailableError

_GLOSSARY: dict[str, dict[str, str]] = {
    "EMI": {
        "en": "Equated Monthly Instalment: the fixed amount you pay every month until the loan ends.",
        "hinglish": "EMI ka matlab har mahine dene wali fixed kist, jab tak loan poora na ho jaye.",
        "hi": "ईएमआई का मतलब हर महीने चुकाई जाने वाली तय किस्त है।",
        "mr": "ईएमआय म्हणजे कर्ज संपेपर्यंत दरमहा भरायचा ठराविक हप्ता.",
    },
    "APR": {
        "en": "Annual Percentage Rate: the true yearly cost of the loan including interest and upfront fees.",
        "hinglish": "APR loan ki asli saalana lagat hai — isme interest ke saath processing fee aur charges bhi shamil hote hain.",
        "hi": "एपीआर लोन की असली सालाना लागत है, जिसमें ब्याज के साथ प्रोसेसिंग फीस भी शामिल होती है।",
        "mr": "एपीआर म्हणजे व्याज आणि इतर शुल्कांसह कर्जाचा खरा वार्षिक खर्च.",
    },
    "Processing Fee": {
        "en": "One-time fee charged by the lender to set up your loan.",
        "hinglish": "Loan shuru karne ke liye lender dwara li jane wali ek-baar ki fees.",
        "hi": "लोन शुरू करने के लिए एक बार ली जाने वाली फीस।",
        "mr": "कर्ज सुरू करण्यासाठी एकदाच आकारले जाणारे शुल्क.",
    },
    "Penal Charge": {
        "en": "Extra charge applied if an EMI is paid late (never compounded as interest).",
        "hinglish": "EMI late bharne par lagne wala extra charge.",
        "hi": "किस्त देर से भरने पर लगने वाला अतिरिक्त शुल्क।",
        "mr": "हप्ता उशिरा भरल्यास लागणारे अतिरिक्त दंड शुल्क.",
    },
    "Foreclosure": {
        "en": "Closing your loan early by paying the remaining balance before the schedule ends.",
        "hinglish": "Samay se pehle poora bacha hua loan chuka kar band karwana.",
        "hi": "समय से पहले पूरा बचा हुआ लोन चुकाकर बंद करना।",
        "mr": "मुदतीपूर्वी संपूर्ण बाकी कर्ज भरून कर्ज बंद करणे.",
    },
    "Cooling-off Period": {
        "en": "Short window after taking the loan when you can exit without foreclosure penalty by returning principal + proportionate APR.",
        "hinglish": "Loan lene ke baad kuch dinon ka samay jisme aap bina extra penalty ke loan cancel kar sakte hain.",
        "hi": "लोन लेने के बाद कुछ दिनों की अवधि, जिसमें बिना अतिरिक्त जुर्माने के लोन रद्द किया जा सकता है।",
        "mr": "कर्ज घेतल्यानंतरचा काही दिवसांचा कालावधी ज्यात अतिरिक्त दंडाशिवाय कर्ज रद्द करता येते.",
    },
}


def get_loan_glossary(language: str) -> list[GlossaryItem]:
    lang = normalize_lang_code(language)
    return [
        GlossaryItem(term=term, explanation=get_localized_string(defs, lang))
        for term, defs in _GLOSSARY.items()
    ]


def _fmt_inr(paise_or_val: int | float | str | None) -> str:
    if paise_or_val is None:
        return "not mentioned"
    if isinstance(paise_or_val, (int, float)):
        return f"₹{int(round(paise_or_val / 100)):,}"
    return str(paise_or_val)


def explain_loan_e1_template(
    verified_facts: dict[str, int | float | str | None],
    language: str,
) -> tuple[str, list[GlossaryItem]]:
    """E1: Deterministic localized plain-language explanation grounded only in verified facts."""
    lang = normalize_lang_code(language)
    lender = str(verified_facts.get("lender_name") or "Lender")
    principal = _fmt_inr(verified_facts.get("principal_paise"))
    emi = _fmt_inr(verified_facts.get("emi_paise"))
    total_repay = _fmt_inr(verified_facts.get("total_repayment_paise"))
    total_int = _fmt_inr(verified_facts.get("total_interest_paise"))
    proc_fee = _fmt_inr(verified_facts.get("processing_fee_paise"))
    tenure = verified_facts.get("tenure_months") or verified_facts.get("num_instalments") or "—"
    apr = verified_facts.get("apr_pct") or verified_facts.get("annual_interest_rate_pct") or "—"
    first_due = verified_facts.get("first_due_date") or "not mentioned"
    cooling = verified_facts.get("cooling_off_period") or "not mentioned"

    templates = {
        "en": (
            f"Loan summary from {lender}: You borrow {principal} for {tenure} months. "
            f"Your monthly EMI is {emi}, starting {first_due}. "
            f"In total you repay {total_repay} (interest {total_int}, processing fee {proc_fee}, APR {apr}%). "
            f"Cooling-off period: {cooling}."
        ),
        "hinglish": (
            f"{lender} ke is loan mein aapko {principal} milte hain {tenure} mahine ke liye. "
            f"Har mahine ki EMI {emi} hai, aur pehli EMI {first_due} ko hai. "
            f"Kul milakar aapko {total_repay} wapas karne honge (interest {total_int}, processing fee {proc_fee}, APR {apr}%). "
            f"Cooling-off period: {cooling}."
        ),
        "hi": (
            f"{lender} के इस लोन में आपको {tenure} महीने के लिए {principal} मिलते हैं। "
            f"आपकी मासिक ईएमआई {emi} है और पहली किस्त {first_due} को है। "
            f"कुल मिलाकर आपको {total_repay} वापस करने होंगे (ब्याज {total_int}, प्रोसेसिंग फीस {proc_fee}, एपीआर {apr}%)। "
            f"कूलिंग-ऑफ अवधि: {cooling}।"
        ),
        "mr": (
            f"{lender} च्या या कर्जात तुम्हाला {tenure} महिन्यांसाठी {principal} मिळतात. "
            f"तुमचा मासिक हप्ता {emi} आहे आणि पहिला हप्ता {first_due} ला आहे. "
            f"एकूण तुम्हाला {total_repay} परत करावे लागतील (व्याज {total_int}, प्रक्रिया शुल्क {proc_fee}, एपीआर {apr}%). "
            f"कूलिंग-ऑफ कालावधी: {cooling}."
        ),
    }
    text = get_localized_string(templates, lang)
    return text, get_loan_glossary(lang)


def _allowed_numbers_from_facts(verified_facts: dict[str, int | float | str | None]) -> set[float]:
    allowed: set[float] = set()
    for key, val in verified_facts.items():
        if isinstance(val, (int, float)):
            allowed.add(float(val))
            if key.endswith("_paise"):
                allowed.add(round(float(val) / 100.0, 2))
                allowed.add(float(int(round(val / 100))))
        elif isinstance(val, str):
            from app.ai.safety.evidence import extract_numeric_values

            for n in extract_numeric_values(val):
                allowed.add(n)
    return allowed


async def explain_loan_e2_verified_llm(
    verified_facts: dict[str, int | float | str | None],
    language: str,
    provider: AIProvider,
) -> tuple[str, list[GlossaryItem], bool, bool]:
    """E2: LLM explanation constrained to verified facts + number post-verifier -> fallback to E1.

    Returns (explanation, glossary, numbers_verified, used_template_fallback).
    """
    lang = normalize_lang_code(language)
    fallback_text, glossary = explain_loan_e1_template(verified_facts, lang)
    if provider.metadata().is_mock:
        return fallback_text, glossary, True, True

    # Convert paise fields to rupees in the prompt view so the LLM writes human INR
    readable_facts: dict[str, object] = {}
    for k, v in verified_facts.items():
        if v is None:
            continue
        if k.endswith("_paise") and isinstance(v, (int, float)):
            readable_facts[k.replace("_paise", "_inr")] = int(round(v / 100))
        else:
            readable_facts[k] = v

    system = (
        f"Explain this loan Key Facts Statement in simple, friendly {lang} for an Indian gig worker. "
        "Keep sentences short (under 18 words each). "
        "STRICT RULE: Use ONLY the exact numbers present in the JSON facts below. "
        "Never invent clauses, fees, dates, or new numbers."
    )
    try:
        res = await provider.generate_text(
            system,
            json.dumps(readable_facts, ensure_ascii=False),
            temperature=0.1,
            max_tokens=320,
        )
        allowed = _allowed_numbers_from_facts(verified_facts)
        ok, _ = verify_numbers_in_text(res.text, allowed)
        if ok and res.text.strip():
            return res.text.strip(), glossary, True, False
    except AIProviderUnavailableError:
        pass

    return fallback_text, glossary, True, True
