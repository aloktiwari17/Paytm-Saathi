from __future__ import annotations

import asyncio
import json
import re
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

from app.ai.insurance.checklist import load_policy_sim
from app.ai.lang.asr_post import match_mumbai_locality, postprocess_asr_text
from app.ai.lang.datetime_norm import normalize_datetime
from app.ai.lang.detect import detect_language, normalize_lang_code
from app.ai.lang.i18n import get_localized_string
from app.ai.safety.evidence import verify_evidence_span
from app.ai.safety.injection import UNTRUSTED_DATA_SYSTEM_RULE, wrap_untrusted_text
from app.ai.schemas.common import ExtractedField
from app.ai.schemas.insurance import InsuranceClaimForm
from app.services.ai.base import AIProvider

MAX_CLARIFICATION_TURNS = 3

_BODY_PARTS: list[tuple[str, str]] = [
    (r"(?i)\b(?:hand|haath|hath|wrist|finger|palm|हाथ|हात)\b", "hand"),
    (r"(?i)\b(?:leg|pair|paya|knee|ghutna|ankle|foot|पैर|पाय|गुडघा)\b", "leg"),
    (r"(?i)\b(?:arm|baaju|elbow|kohni|shoulder|kandha|बाँह|खांदा)\b", "arm/shoulder"),
    (r"(?i)\b(?:head|sir|sar|forehead|सिर|डोके)\b", "head"),
    (r"(?i)\b(?:back|kamar|peeth|कमर|पाठ)\b", "back"),
    (r"(?i)\b(?:face|chehra|chin|चेहरा)\b", "face"),
]

_VEHICLE_DAMAGE_PATTERNS: list[tuple[str, str]] = [
    (
        r"(?i)(?:\b(?:mirror\s+(?:toot|broken|tut|damaged|futla)|side\s+mirror)\b|शीशा\s+टूट|आरसा\s+तुट)",
        "mirror broken",
    ),
    (r"(?i)(?:\bheadlight\s+(?:toot|broken|damaged)\b|हेडलाइट)", "headlight broken"),
    (r"(?i)\b(?:handle\s*(?:bar)?\s*(?:bend|bent|toot|mud|damaged))\b", "handlebar bent"),
    (
        r"(?i)\b(?:scratch(?:es)?|dent|mudguard|bumper|fairing|panel\s+damage|खरोंच)\b",
        "body panel scratch/dent",
    ),
    (r"(?i)\b(?:tyre|tire|wheel|rim|puncture|टायर)\b", "wheel/tyre damage"),
    (
        r"(?i)\b(?:major\s+damage|badly\s+damaged|engine\s+damage|chassis|total\s+loss|bada\s+nuksaan)\b",
        "major vehicle damage",
    ),
    (
        r"(?i)\b(?:no\s+(?:vehicle\s+)?damage|gadi\s+theek\s+hai|bike\s+safe|koi\s+nuksaan\s+nahi|नुकसान\s+नहीं)\b",
        "none",
    ),
]

_VEHICLE_TYPES: list[tuple[str, str]] = [
    (r"(?i)\b(?:bike|motorcycle|two[\s-]?wheeler|बाइक|बाईक|दुचाकी)\b", "two-wheeler/bike"),
    (r"(?i)\b(?:scooter|scooty|activa|स्कूटर|स्कूटी)\b", "scooter"),
    (r"(?i)\b(?:auto|rickshaw|ऑटो|रिक्षा)\b", "auto-rickshaw"),
    (r"(?i)\b(?:car|cab|taxi|कार)\b", "car"),
    (r"(?i)\b(?:cycle|bicycle|साइकिल)\b", "bicycle"),
]

_FIELD_QUESTIONS: dict[str, dict[str, str]] = {
    "incident_date": {
        "en": "On what date did the accident happen?",
        "hinglish": "Yeh accident kis tarikh ko hua tha?",
        "hi": "यह दुर्घटना किस तारीख को हुई थी?",
        "mr": "हा अपघात कोणत्या तारखेला झाला?",
    },
    "incident_time": {
        "en": "Around what time did the accident happen (morning, afternoon, evening, or night)?",
        "hinglish": "Accident lagbhag kitne baje hua tha (subah, dopahar, shaam ya raat)?",
        "hi": "दुर्घटना लगभग कितने बजे हुई थी (सुबह, दोपहर, शाम या रात)?",
        "mr": "अपघात अंदाजे किती वाजता झाला (सकाळी, दुपारी, संध्याकाळी की रात्री)?",
    },
    "location": {
        "en": "Where did the accident happen (nearest station, road, or landmark)?",
        "hinglish": "Accident kahan hua tha (koi paas ka station, road ya landmark)?",
        "hi": "दुर्घटना कहाँ हुई थी (कोई नज़दीकी स्टेशन, सड़क या लैंडमार्क)?",
        "mr": "अपघात नेमका कुठे झाला (जवळचे स्टेशन, रस्ता किंवा लँडमार्क)?",
    },
    "incident_description": {
        "en": "Briefly describe how the accident happened.",
        "hinglish": "Thoda bataiye ki accident kaise hua?",
        "hi": "कृपया संक्षेप में बताएं कि दुर्घटना कैसे हुई?",
        "mr": "अपघात कसा झाला ते थोडक्यात सांगाल का?",
    },
    "injury_occurred": {
        "en": "Did you suffer any injury? If yes, which body part?",
        "hinglish": "Kya aapko koi chot lagi hai? Agar haan, toh kis hisse mein?",
        "hi": "क्या आपको कोई चोट लगी है? यदि हाँ, तो किस हिस्से में?",
        "mr": "तुम्हाला काही दुखापत झाली आहे का? असल्यास कोणत्या भागाला?",
    },
    "vehicle_damage": {
        "en": "Was your vehicle damaged? If yes, what parts were damaged?",
        "hinglish": "Kya aapki gadi ko koi nuksaan hua hai (jaise mirror, headlight ya body)?",
        "hi": "क्या आपके वाहन को कोई नुकसान हुआ है (जैसे मिरर, हेडलाइट या बॉडी)?",
        "mr": "तुमच्या वाहनाचे काही नुकसान झाले आहे का (जसे आरसा, हेडलाइट किंवा बॉडी)?",
    },
}


def compute_missing_fields(form: InsuranceClaimForm) -> tuple[list[str], list[str]]:
    policy = load_policy_sim()
    req_names: list[str] = policy.get("required_fields", [])
    opt_names: list[str] = policy.get("optional_fields", [])
    missing_req = [
        f for f in req_names if getattr(form, f).value is None or getattr(form, f).value == ""
    ]
    missing_opt = [
        f for f in opt_names if getattr(form, f).value is None or getattr(form, f).value == ""
    ]
    return missing_req, missing_opt


def merge_form_fields(
    base: InsuranceClaimForm,
    updates: InsuranceClaimForm,
) -> InsuranceClaimForm:
    """Merge non-null updates into base form without overwriting user-edited or already-confirmed fields."""
    merged = base.model_copy(deep=True)
    for field_name in InsuranceClaimForm.model_fields:
        if field_name == "schema_version":
            continue
        cur: ExtractedField = getattr(merged, field_name)
        upd: ExtractedField = getattr(updates, field_name)
        if upd.value is None or upd.value == "":
            continue
        if cur.source == "user_edit" and cur.value is not None:
            continue
        if cur.value is None or cur.value == "" or cur.needs_confirmation:
            setattr(merged, field_name, upd)
    return merged


def generate_next_question(missing_required: list[str], language: str) -> str | None:
    if not missing_required:
        return None
    lang = normalize_lang_code(language)
    # Ask for up to 2 missing required fields at once to stay concise within 3 turns
    target = missing_required[:2]
    qs = [get_localized_string(_FIELD_QUESTIONS[f], lang) for f in target if f in _FIELD_QUESTIONS]
    return " ".join(qs) if qs else None


def extract_insurance_i1_rules(
    utterance: str,
    *,
    now_ist: datetime,
    source: str = "speech",
) -> InsuranceClaimForm:
    """I1: Deterministic rules + regex + date/time/Mumbai-locality toolkit."""
    cleaned = postprocess_asr_text(utterance)
    low = cleaned.lower()
    form = InsuranceClaimForm()

    # 1. Date & time
    dt = normalize_datetime(cleaned, now_ist=now_ist)
    if dt.date_iso:
        form.incident_date = ExtractedField(
            value=dt.date_iso,
            evidence=dt.source_span,
            confidence_flag="ok",
            needs_confirmation=dt.needs_confirmation,
            source=source,  # type: ignore[arg-type]
        )
    if dt.time_24h:
        form.incident_time = ExtractedField(
            value=dt.time_24h,
            evidence=dt.source_span,
            confidence_flag="ok",
            needs_confirmation=(dt.ambiguity_reason == "ambiguous_am_pm"),
            source=source,  # type: ignore[arg-type]
        )

    # 2. Location (Mumbai gazetteer + generic "near/ke paas/जवळ" phrase)
    loc_hit = match_mumbai_locality(cleaned)
    if loc_hit:
        form.location = ExtractedField(
            value=loc_hit[0],
            evidence=loc_hit[1],
            confidence_flag="ok",
            needs_confirmation=False,
            source=source,  # type: ignore[arg-type]
        )
    else:
        _NON_PLACE_TOKENS = {
            "accident",
            "hua",
            "hui",
            "huya",
            "gaya",
            "gayi",
            "slip",
            "skid",
            "skidded",
            "fall",
            "fell",
            "crash",
            "crashed",
            "hit",
            "collision",
            "injury",
            "injured",
            "chot",
            "dukhapat",
            "bike",
            "scooter",
            "scooty",
            "car",
            "auto",
            "rickshaw",
            "delivery",
            "order",
            "swiggy",
            "zomato",
            "blinkit",
            "raat",
            "rat",
            "subah",
            "shaam",
            "dopahar",
            "kal",
            "aaj",
            "parso",
            "today",
            "yesterday",
            "night",
            "morning",
            "evening",
            "afternoon",
            "time",
            "baje",
            "vajta",
            "work",
            "kaam",
            "home",
            "ghar",
            "jagah",
            "naam",
            "pata",
            "nahi",
            "highway",
            "road",
            "mein",
            "par",
        }
        m_loc = re.search(
            r"(?i)\b(?:near|at|outside|beside|opposite)\s+([A-Za-z][A-Za-z0-9\s-]{2,30}?)(?=[.,]|$|\s+(?:my|meri|majhi|bike|scooter|while|during|when|par|pe|mein|aur|ani|and))",
            cleaned,
        )
        if not m_loc:
            m_loc = re.search(
                r"(?i)\b([A-Za-z][A-Za-z0-9\s-]{2,26}?)\s+(?:ke\s+paas|ke\s+samne|ke\s+bahar|javal|jawal)\b",
                cleaned,
            )
        if m_loc:
            cand_val = m_loc.group(1).strip()
            cand_ev = m_loc.group(0).strip()
            toks = [t.lower() for t in re.findall(r"[A-Za-z]+", cand_val)]
            # Reject event descriptors, generic nouns, or ungrounded spans
            has_real_place_word = any(t not in _NON_PLACE_TOKENS and len(t) >= 3 for t in toks)
            is_event_phrase = bool(toks) and all(t in _NON_PLACE_TOKENS for t in toks)
            if (
                has_real_place_word
                and not is_event_phrase
                and verify_evidence_span(cand_ev, utterance, asr_normalized_text=cleaned)
            ):
                form.location = ExtractedField(
                    value=cand_val,
                    evidence=cand_ev,
                    confidence_flag="ok",
                    needs_confirmation=True,
                    source=source,  # type: ignore[arg-type]
                )

    # 3. Incident description (only if incident action/event words appear)
    incident_cues = (
        "slip",
        "skid",
        "fall",
        "fell",
        "crash",
        "hit",
        "collision",
        "accident",
        "apghat",
        "ghasarli",
        "फिसल",
        "गिर",
        "टक्कर",
        "दुर्घटना",
        "अपघात",
        "घसरली",
        "धडक",
    )
    if any(c in low for c in incident_cues):
        snippet = cleaned[:220]
        form.incident_description = ExtractedField(
            value=snippet,
            evidence=snippet,
            confidence_flag="ok",
            needs_confirmation=False,
            source=source,  # type: ignore[arg-type]
        )

    # 4. Injury + body part + user-reported severity
    m_no_inj = re.search(
        r"(?i)(?:\b(?:no\s+injur(?:y|ies)|not\s+injured|koi\s+chot\s+nahi|chot\s+nahi|safe\s+hoon)\b|कोणतीही\s+दुखापत\s+(?:झाली\s+)?नाही|दुखापत\s+(?:झाली\s+)?नाही|चोट\s+नहीं|जखम\s+नाही)",
        cleaned,
    )
    if m_no_inj:
        form.injury_occurred = ExtractedField(
            value=False,
            evidence=m_no_inj.group(0),
            confidence_flag="ok",
            source=source,  # type: ignore[arg-type]
        )
    else:
        m_inj = re.search(
            r"(?i)(?:\b(?:injur(?:y|ed)|chot|hurt|wound|bruise|bruised|fracture|bleed(?:ing)?|sprain(?:ed)?|pain|kharoch|swelling|sujan)\b|चोट|दुखापत|जखम|फ्रॅक्चर|सूजन|दर्द|खरचट|हाताला\s+लाग|पायाला\s+लाग|payala\s+lagla|hatavar\s+kharoch)",
            cleaned,
        )
        if m_inj:
            form.injury_occurred = ExtractedField(
                value=True,
                evidence=m_inj.group(0),
                confidence_flag="ok",
                source=source,  # type: ignore[arg-type]
            )
        for pat, part in _BODY_PARTS:
            m_bp = re.search(pat, cleaned)
            if m_bp:
                form.injury_body_part = ExtractedField(
                    value=part,
                    evidence=m_bp.group(0),
                    confidence_flag="ok",
                    source=source,  # type: ignore[arg-type]
                )
                if form.injury_occurred.value is None:
                    form.injury_occurred = ExtractedField(
                        value=True,
                        evidence=m_bp.group(0),
                        confidence_flag="ok",
                        source=source,  # type: ignore[arg-type]
                    )
                break

    m_sev = re.search(
        r"(?i)\b(minor|mild|small|halki|thodi|severe|serious|heavy|zyada|deep|गंभीर|हल्की|थोडी)\b",
        cleaned,
    )
    if m_sev and form.injury_occurred.value is True:
        form.injury_severity_user_reported = ExtractedField(
            value=m_sev.group(1).lower(),
            evidence=m_sev.group(0),
            confidence_flag="ok",
            source=source,  # type: ignore[arg-type]
        )

    # 5. Vehicle damage & vehicle type
    dmg_hits: list[str] = []
    dmg_ev: list[str] = []
    for pat, label in _VEHICLE_DAMAGE_PATTERNS:
        m_d = re.search(pat, cleaned)
        if m_d:
            dmg_hits.append(label)
            dmg_ev.append(m_d.group(0))
    if dmg_hits:
        form.vehicle_damage = ExtractedField(
            value=", ".join(dict.fromkeys(dmg_hits)),
            evidence="; ".join(dmg_ev),
            confidence_flag="ok",
            source=source,  # type: ignore[arg-type]
        )

    for pat, vtype in _VEHICLE_TYPES:
        m_v = re.search(pat, cleaned)
        if m_v:
            form.vehicle_type = ExtractedField(
                value=vtype,
                evidence=m_v.group(0),
                confidence_flag="ok",
                source=source,  # type: ignore[arg-type]
            )
            break

    # 6. Third party, police/FIR, hospital, witnesses
    m_tp_no = re.search(
        r"(?i)\b(?:no\s+third\s+party|koi\s+aur\s+nahi|khud\s+hi|self\s+slip|nobody\s+else)\b",
        cleaned,
    )
    m_tp_yes = re.search(
        r"(?i)\b(?:third\s+party|car\s+hit|auto\s+hit|truck|bus\s+hit|dusri\s+gadi|another\s+vehicle|गाड़ी\s+ने\s+टक्कर|कारने\s+धडक)\b",
        cleaned,
    )
    if m_tp_no:
        form.third_party_involved = ExtractedField(
            value=False, evidence=m_tp_no.group(0), source=source
        )  # type: ignore[arg-type]
    elif m_tp_yes:
        form.third_party_involved = ExtractedField(
            value=True, evidence=m_tp_yes.group(0), source=source
        )  # type: ignore[arg-type]

    m_fir = re.search(
        r"(?i)\b(?:police|fir|f\.i\.r\.|thana|police\s+station|पुलिस|पोलीस)\b", cleaned
    )
    if m_fir:
        neg = bool(re.search(r"(?i)\b(?:no\s+police|no\s+fir|fir\s+nahi|police\s+nahi)\b", cleaned))
        form.police_fir_mentioned = ExtractedField(
            value=not neg, evidence=m_fir.group(0), source=source
        )  # type: ignore[arg-type]

    m_hosp = re.search(
        r"(?i)\b(?:hospital|clinic|doctor|bandage|x-?ray|dressing|treatment|अस्पताल|डॉक्टर|हॉस्पिटल)\b",
        cleaned,
    )
    if m_hosp:
        neg = bool(
            re.search(
                r"(?i)\b(?:no\s+hospital|hospital\s+nahi|doctor\s+ke\s+paas\s+nahi)\b", cleaned
            )
        )
        form.hospital_treatment_mentioned = ExtractedField(
            value=not neg, evidence=m_hosp.group(0), source=source
        )  # type: ignore[arg-type]

    m_wit = re.search(
        r"(?i)\b(?:witness|watchman|shopkeeper|passerby|chashmdeed|गवाह|साक्षीदार)\b", cleaned
    )
    if m_wit:
        form.witnesses = ExtractedField(
            value=m_wit.group(0), evidence=m_wit.group(0), source=source
        )  # type: ignore[arg-type]

    return form


class _LLMInsuranceExtraction(BaseModel):
    incident_date_text: str | None = None
    incident_date_evidence: str | None = None
    incident_time_text: str | None = None
    incident_time_evidence: str | None = None
    location: str | None = None
    location_evidence: str | None = None
    incident_description: str | None = None
    incident_description_evidence: str | None = None
    injury_occurred: bool | None = None
    injury_evidence: str | None = None
    injury_body_part: str | None = None
    injury_body_part_evidence: str | None = None
    injury_severity_user_reported: str | None = None
    injury_severity_evidence: str | None = None
    vehicle_damage: str | None = None
    vehicle_damage_evidence: str | None = None
    vehicle_type: str | None = None
    vehicle_type_evidence: str | None = None
    third_party_involved: bool | None = None
    third_party_evidence: str | None = None
    police_fir_mentioned: bool | None = None
    police_fir_evidence: str | None = None
    hospital_treatment_mentioned: bool | None = None
    hospital_evidence: str | None = None
    witnesses: str | None = None
    witnesses_evidence: str | None = None


def _validated_llm_to_form(
    data: _LLMInsuranceExtraction,
    source_text: str,
    *,
    now_ist: datetime,
    source: str = "speech",
) -> InsuranceClaimForm:
    """Convert LLM output to InsuranceClaimForm, dropping any field whose evidence is NOT grounded in source_text."""
    form = InsuranceClaimForm()

    def _assign(name: str, val: Any, ev: str | None, needs_conf: bool = False) -> None:
        if val is None or val == "":
            return
        if not verify_evidence_span(ev, source_text):
            return  # Reject ungrounded / hallucinated field!
        setattr(
            form,
            name,
            ExtractedField(
                value=val,
                evidence=ev,
                confidence_flag="ok",
                needs_confirmation=needs_conf,
                source=source,  # type: ignore[arg-type]
            ),
        )

    # Resolve date/time deterministically from the extracted text span
    if data.incident_date_text or data.incident_time_text:
        combined = " ".join(x for x in (data.incident_date_text, data.incident_time_text) if x)
        dt = normalize_datetime(combined, now_ist=now_ist)
        if dt.date_iso and verify_evidence_span(
            data.incident_date_evidence or data.incident_date_text, source_text
        ):
            form.incident_date = ExtractedField(
                value=dt.date_iso,
                evidence=data.incident_date_evidence or data.incident_date_text,
                needs_confirmation=dt.needs_confirmation,
                source=source,  # type: ignore[arg-type]
            )
        if dt.time_24h and verify_evidence_span(
            data.incident_time_evidence or data.incident_time_text, source_text
        ):
            form.incident_time = ExtractedField(
                value=dt.time_24h,
                evidence=data.incident_time_evidence or data.incident_time_text,
                needs_confirmation=(dt.ambiguity_reason == "ambiguous_am_pm"),
                source=source,  # type: ignore[arg-type]
            )

    _assign("location", data.location, data.location_evidence)
    _assign("incident_description", data.incident_description, data.incident_description_evidence)
    _assign("injury_occurred", data.injury_occurred, data.injury_evidence)
    _assign("injury_body_part", data.injury_body_part, data.injury_body_part_evidence)
    _assign(
        "injury_severity_user_reported",
        data.injury_severity_user_reported,
        data.injury_severity_evidence,
    )
    _assign("vehicle_damage", data.vehicle_damage, data.vehicle_damage_evidence)
    _assign("vehicle_type", data.vehicle_type, data.vehicle_type_evidence)
    _assign("third_party_involved", data.third_party_involved, data.third_party_evidence)
    _assign("police_fir_mentioned", data.police_fir_mentioned, data.police_fir_evidence)
    _assign(
        "hospital_treatment_mentioned", data.hospital_treatment_mentioned, data.hospital_evidence
    )
    _assign("witnesses", data.witnesses, data.witnesses_evidence)
    return form


async def extract_insurance_i2_llm(
    utterance: str,
    provider: AIProvider,
    *,
    now_ist: datetime,
    source: str = "speech",
) -> InsuranceClaimForm:
    """I2: Single-shot few-shot LLM structured extraction with evidence verification."""
    cleaned = postprocess_asr_text(utterance)
    system = (
        f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
        "Extract accident insurance claim fields from the gig worker's utterance (English, Hindi, Marathi, or Hinglish). "
        "STRICT RULES:\n"
        "1. NEVER invent or guess any field. If not explicitly stated, set it to null.\n"
        "2. For every non-null field, provide an exact verbatim quote in *_evidence copied from the utterance.\n"
        "3. Never make a medical judgment; only record injury_severity_user_reported if the user explicitly used a severity word.\n"
        "Example: 'Kal shaam 7 baje Andheri station ke paas delivery karte waqt meri bike slip ho gayi. Mere haath mein injury hui aur bike ka mirror toot gaya.' -> "
        "incident_date_text='Kal', incident_time_text='shaam 7 baje', location='Andheri station', "
        "incident_description='delivery karte waqt meri bike slip ho gayi', injury_occurred=true, "
        "injury_body_part='hand', vehicle_damage='mirror broken', vehicle_type='bike'."
    )
    res = await provider.generate_structured(
        system,
        wrap_untrusted_text(cleaned),
        _LLMInsuranceExtraction,
        temperature=0.0,
        max_tokens=768,
    )
    return _validated_llm_to_form(res.data, cleaned, now_ist=now_ist, source=source)


def _run_rule_gazetteer_ner(utterance: str, now_ist: datetime) -> dict[str, Any]:
    """Lightweight multilingual NER pass for dates, times, Mumbai places, body parts, and vehicles."""
    i1 = extract_insurance_i1_rules(utterance, now_ist=now_ist)
    entities: dict[str, Any] = {}
    for k in (
        "incident_date",
        "incident_time",
        "location",
        "injury_body_part",
        "vehicle_type",
        "vehicle_damage",
    ):
        ef: ExtractedField = getattr(i1, k)
        if ef.value is not None:
            entities[k] = {"value": ef.value, "span": ef.evidence}
    return entities


async def extract_insurance_i3_ner_llm(
    utterance: str,
    provider: AIProvider,
    *,
    now_ist: datetime,
    source: str = "speech",
) -> InsuranceClaimForm:
    """I3: NER pass (gazetteer + date/time/body-part NER) -> LLM maps entities to fields."""
    cleaned = postprocess_asr_text(utterance)
    ner_entities = _run_rule_gazetteer_ner(cleaned, now_ist)
    i1_form = extract_insurance_i1_rules(cleaned, now_ist=now_ist, source=source)
    if provider.metadata().is_mock:
        return i1_form

    system = (
        f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
        "You are given an utterance and pre-extracted NER entities (dates, times, places, body parts, vehicles). "
        "Map them into the accident claim schema. NEVER invent unstated fields; quote verbatim evidence from the utterance."
    )
    user_msg = (
        f"NER Entities:\n{json.dumps(ner_entities, ensure_ascii=False)}\n\n"
        f"Utterance:\n{wrap_untrusted_text(cleaned)}"
    )
    res = await provider.generate_structured(
        system,
        user_msg,
        _LLMInsuranceExtraction,
        temperature=0.0,
        max_tokens=768,
    )
    llm_form = _validated_llm_to_form(res.data, cleaned, now_ist=now_ist, source=source)
    return merge_form_fields(i1_form, llm_form)


async def run_insurance_intake_i4_slot_loop(
    utterance: str,
    *,
    language: str,
    current_form: InsuranceClaimForm | None,
    turn_index: int,
    provider: AIProvider,
    now_ist: datetime,
    source: str = "speech",
) -> dict[str, Any]:
    """I4: Bounded slot-filling loop (I2 + deterministic validator + date resolver + targeted question, max 3 turns)."""
    lang = detect_language(utterance) if language in ("auto", "") else normalize_lang_code(language)
    base = current_form or InsuranceClaimForm()

    i1_extracted = extract_insurance_i1_rules(utterance, now_ist=now_ist, source=source)
    if provider.metadata().is_mock:
        extracted = i1_extracted
    else:
        i2_extracted = await extract_insurance_i2_llm(
            utterance, provider, now_ist=now_ist, source=source
        )
        extracted = merge_form_fields(i1_extracted, i2_extracted)

    updated = merge_form_fields(base, extracted)
    missing_req, missing_opt = compute_missing_fields(updated)
    turns_used = turn_index + 1

    if not missing_req or turns_used >= MAX_CLARIFICATION_TURNS:
        return {
            "updated_form": updated,
            "missing_required": missing_req,
            "missing_optional": missing_opt,
            "next_question": None,
            "ready_for_review": not missing_req,
            "turns_used": min(turns_used, MAX_CLARIFICATION_TURNS),
            "manual_entry_fields": missing_req if turns_used >= MAX_CLARIFICATION_TURNS else [],
            "language": lang,
        }

    next_q = generate_next_question(missing_req, lang)
    return {
        "updated_form": updated,
        "missing_required": missing_req,
        "missing_optional": missing_opt,
        "next_question": next_q,
        "ready_for_review": False,
        "turns_used": turns_used,
        "manual_entry_fields": [],
        "language": lang,
    }


class _ReActStep(BaseModel):
    thought: str
    action: Literal[
        "extract_fields",
        "normalize_date",
        "normalize_amount",
        "check_policy_missing",
        "ask_user",
        "fill_form",
    ]
    action_input: str = ""


async def run_insurance_intake_i5_react(
    utterance: str,
    *,
    language: str,
    current_form: InsuranceClaimForm | None,
    turn_index: int,
    provider: AIProvider,
    now_ist: datetime,
    source: str = "speech",
    max_steps: int = 6,
    timeout_s: float = 12.0,
) -> dict[str, Any]:
    """I5: Bounded ReAct agent with 6 tools, hard step cap (6), total timeout, and guaranteed termination."""
    lang = detect_language(utterance) if language in ("auto", "") else normalize_lang_code(language)
    working_form = (current_form or InsuranceClaimForm()).model_copy(deep=True)
    turns_used = turn_index + 1

    async def _react_loop() -> dict[str, Any]:
        nonlocal working_form
        scratchpad: list[str] = []
        missing_req, missing_opt = compute_missing_fields(working_form)

        for _step in range(max_steps):
            if provider.metadata().is_mock:
                # Deterministic bounded execution path for offline/mock tests
                extracted = extract_insurance_i1_rules(utterance, now_ist=now_ist, source=source)
                working_form = merge_form_fields(working_form, extracted)
                missing_req, missing_opt = compute_missing_fields(working_form)
                break

            system = (
                f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
                "You are a ReAct agent filling an accident insurance claim form. "
                "Available actions: extract_fields, normalize_date, normalize_amount, check_policy_missing, ask_user, fill_form. "
                "Always finish with 'ask_user' (if required fields are missing and turn < 3) or 'fill_form' (if ready)."
            )
            prompt = (
                f"Utterance: {wrap_untrusted_text(utterance)}\n"
                f"Turn: {turns_used}/{MAX_CLARIFICATION_TURNS}\n"
                f"Current missing required: {missing_req}\n"
                f"Trace:\n" + "\n".join(scratchpad[-4:])
            )
            step_res = await provider.generate_structured(
                system,
                prompt,
                _ReActStep,
                temperature=0.0,
                max_tokens=200,
            )
            act = step_res.data.action
            if act == "extract_fields":
                i1 = extract_insurance_i1_rules(utterance, now_ist=now_ist, source=source)
                i2 = await extract_insurance_i2_llm(
                    utterance, provider, now_ist=now_ist, source=source
                )
                working_form = merge_form_fields(working_form, merge_form_fields(i1, i2))
                missing_req, missing_opt = compute_missing_fields(working_form)
                scratchpad.append(f"extract_fields -> missing={missing_req}")
            elif act == "normalize_date":
                dt = normalize_datetime(step_res.data.action_input or utterance, now_ist=now_ist)
                if dt.date_iso and working_form.incident_date.value is None:
                    working_form.incident_date = ExtractedField(
                        value=dt.date_iso,
                        evidence=dt.source_span,
                        needs_confirmation=dt.needs_confirmation,
                        source=source,  # type: ignore[arg-type]
                    )
                if dt.time_24h and working_form.incident_time.value is None:
                    working_form.incident_time = ExtractedField(
                        value=dt.time_24h,
                        evidence=dt.source_span,
                        needs_confirmation=(dt.ambiguity_reason == "ambiguous_am_pm"),
                        source=source,  # type: ignore[arg-type]
                    )
                scratchpad.append(f"normalize_date -> {dt.date_iso} {dt.time_24h}")
            elif act == "normalize_amount":
                scratchpad.append("normalize_amount -> checked")
            elif act == "check_policy_missing":
                missing_req, missing_opt = compute_missing_fields(working_form)
                scratchpad.append(f"check_policy_missing -> {missing_req}")
            elif act in ("ask_user", "fill_form"):
                if not scratchpad:
                    # Ensure extraction always ran before terminating
                    i1 = extract_insurance_i1_rules(utterance, now_ist=now_ist, source=source)
                    working_form = merge_form_fields(working_form, i1)
                missing_req, missing_opt = compute_missing_fields(working_form)
                break

        # Final deterministic safety net: always ensure rules extraction was applied
        i1_net = extract_insurance_i1_rules(utterance, now_ist=now_ist, source=source)
        working_form = merge_form_fields(working_form, i1_net)
        missing_req, missing_opt = compute_missing_fields(working_form)

        if not missing_req or turns_used >= MAX_CLARIFICATION_TURNS:
            return {
                "updated_form": working_form,
                "missing_required": missing_req,
                "missing_optional": missing_opt,
                "next_question": None,
                "ready_for_review": not missing_req,
                "turns_used": min(turns_used, MAX_CLARIFICATION_TURNS),
                "manual_entry_fields": missing_req if turns_used >= MAX_CLARIFICATION_TURNS else [],
                "language": lang,
            }
        return {
            "updated_form": working_form,
            "missing_required": missing_req,
            "missing_optional": missing_opt,
            "next_question": generate_next_question(missing_req, lang),
            "ready_for_review": False,
            "turns_used": turns_used,
            "manual_entry_fields": [],
            "language": lang,
        }

    try:
        return await asyncio.wait_for(_react_loop(), timeout=timeout_s)
    except TimeoutError:
        # Guaranteed termination on timeout using deterministic extraction
        i1 = extract_insurance_i1_rules(utterance, now_ist=now_ist, source=source)
        working_form = merge_form_fields(working_form, i1)
        missing_req, missing_opt = compute_missing_fields(working_form)
        ready = (not missing_req) or (turns_used >= MAX_CLARIFICATION_TURNS)
        return {
            "updated_form": working_form,
            "missing_required": missing_req,
            "missing_optional": missing_opt,
            "next_question": None if ready else generate_next_question(missing_req, lang),
            "ready_for_review": not missing_req,
            "turns_used": min(turns_used, MAX_CLARIFICATION_TURNS),
            "manual_entry_fields": missing_req if turns_used >= MAX_CLARIFICATION_TURNS else [],
            "language": lang,
        }
