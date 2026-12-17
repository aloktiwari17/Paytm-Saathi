from __future__ import annotations

import json

from app.ai.lang.detect import normalize_lang_code
from app.ai.lang.i18n import get_localized_string
from app.ai.safety.evidence import extract_numeric_values, verify_numbers_in_text
from app.ai.schemas.insurance import InsuranceClaimForm
from app.services.ai.base import AIProvider, AIProviderUnavailableError


def build_insurance_summary_template(form: InsuranceClaimForm, language: str = "hinglish") -> str:
    lang = normalize_lang_code(language)
    date_v = form.incident_date.value or "date not provided"
    time_v = form.incident_time.value or "time not provided"
    loc_v = form.location.value or "location not provided"
    desc_v = form.incident_description.value or "incident details pending"
    inj_v = (
        f"Yes ({form.injury_body_part.value or 'body part not specified'})"
        if form.injury_occurred.value is True
        else ("No" if form.injury_occurred.value is False else "not specified")
    )
    veh_v = form.vehicle_damage.value or "not specified"

    templates = {
        "en": (
            f"Claim summary: Incident on {date_v} at {time_v} near {loc_v}. "
            f"Details: {desc_v}. Injury reported: {inj_v}. Vehicle damage: {veh_v}. "
            "Please review and edit any field marked for confirmation."
        ),
        "hinglish": (
            f"Aapke claim ka summary: {date_v} ko {time_v} baje {loc_v} ke paas incident hua. "
            f"Details: {desc_v}. Chot: {inj_v}. Gadi ka nuksaan: {veh_v}. "
            "Kripya confirmation wale fields ek baar check kar lein."
        ),
        "hi": (
            f"आपके क्लेम का सारांश: {date_v} को {time_v} बजे {loc_v} के पास घटना हुई। "
            f"विवरण: {desc_v}। चोट: {inj_v}। वाहन नुकसान: {veh_v}। "
            "कृपया पुष्टि वाले फ़ील्ड एक बार जांच लें।"
        ),
        "mr": (
            f"तुमच्या क्लेमचा सारांश: {date_v} रोजी {time_v} वाजता {loc_v} जवळ अपघात झाला. "
            f"तपशील: {desc_v}. दुखापत: {inj_v}. वाहनाचे नुकसान: {veh_v}. "
            "कृपया खात्री आवश्यक असलेले तपशील एकदा तपासा."
        ),
    }
    return get_localized_string(templates, lang)


async def build_insurance_summary(
    form: InsuranceClaimForm,
    language: str = "hinglish",
    provider: AIProvider | None = None,
) -> tuple[str, bool, bool]:
    """Generate localized spoken-style read-back summary with number/date verification."""
    lang = normalize_lang_code(language)
    fallback = build_insurance_summary_template(form, lang)
    if provider is None or provider.metadata().is_mock:
        return fallback, True, True

    facts = {
        k: getattr(form, k).value
        for k in InsuranceClaimForm.model_fields
        if k != "schema_version" and getattr(form, k).value is not None
    }
    allowed: set[float] = set()
    for v in facts.values():
        if isinstance(v, (int, float)):
            allowed.add(float(v))
        elif isinstance(v, str):
            for n in extract_numeric_values(v):
                allowed.add(n)

    try:
        res = await provider.generate_text(
            f"Write a brief, natural spoken-style read-back summary in {lang} of this accident claim draft. "
            "Use ONLY the facts provided. Never invent dates, times, injuries, or medical diagnoses.",
            json.dumps(facts, ensure_ascii=False),
            temperature=0.1,
            max_tokens=220,
        )
        ok, _ = verify_numbers_in_text(res.text, allowed)
        if ok and res.text.strip():
            return res.text.strip(), True, False
    except AIProviderUnavailableError:
        pass
    return fallback, True, True
