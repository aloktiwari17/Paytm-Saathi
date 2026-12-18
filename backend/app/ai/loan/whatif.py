from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel

from app.ai.lang.detect import normalize_lang_code
from app.ai.lang.i18n import get_localized_string
from app.ai.lang.numbers import extract_all_amounts_paise, parse_number_words
from app.ai.safety.injection import UNTRUSTED_DATA_SYSTEM_RULE, wrap_untrusted_text
from app.ai.schemas.loan import WhatIfParams, WhatIfScenarioResult
from app.services.ai.base import AIProvider

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

_DECREASE_CUES = (
    "kam",
    "ghat",
    "gir",
    "drop",
    "less",
    "down",
    "reduce",
    "loss",
    "lost",
    "fall",
    "nahi kiya",
    "nahi kar",
    "chhutti",
    "chutti",
    "off",
    "sick",
    "bimar",
    "barish",
    "rain",
    "कम",
    "घट",
    "कमी",
    "नहीं किया",
    "सुट्टी",
    "बंद",
    "expense",
    "kharcha",
    "खर्च",
    "repair",
)
_INCREASE_CUES = (
    "jyada",
    "zyada",
    "badh",
    "extra",
    "bonus",
    "more",
    "increase",
    "higher",
    "up",
    "ज़्यादा",
    "ज्यादा",
    "बढ़",
    "जास्त",
    "वाढ",
)


def simulate_emi_shortfall_deterministic(
    params: WhatIfParams,
    *,
    avg_daily_earnings_paise: int,
    weekly_earnings_paise: int,
    upcoming_emi_paise: int,
    cash_before_emi_paise: int,
) -> WhatIfScenarioResult:
    """Pure Python deterministic EMI shortfall simulator.

    Seed example: cash_before_emi=₹3,400 (340000), reduction=₹1,200 (120000),
    upcoming_emi=₹2,700 (270000) -> projected_cash=₹2,200, shortfall=₹500.
    """
    delta_paise = params.delta_amount_paise

    if params.scope == "days_off" and params.days_off is not None:
        delta_paise = params.days_off * avg_daily_earnings_paise
    elif params.percentage_change is not None and delta_paise == 0:
        base = (
            avg_daily_earnings_paise
            if params.period == "day"
            else (weekly_earnings_paise if params.period == "week" else weekly_earnings_paise * 4)
        )
        delta_paise = int(round(base * (params.percentage_change / 100.0)))

    signed_delta = -delta_paise if params.direction == "decrease" else delta_paise
    projected_cash = cash_before_emi_paise + signed_delta
    shortfall = max(0, upcoming_emi_paise - projected_cash)
    surplus = max(0, projected_cash - upcoming_emi_paise)
    days_eq = (
        round(abs(signed_delta) / avg_daily_earnings_paise, 2)
        if avg_daily_earnings_paise > 0
        else 0.0
    )

    return WhatIfScenarioResult(
        available_cash_before_paise=cash_before_emi_paise,
        delta_applied_paise=signed_delta,
        projected_cash_paise=projected_cash,
        upcoming_emi_paise=upcoming_emi_paise,
        shortfall_paise=shortfall,
        surplus_paise=surplus,
        can_pay_emi=(shortfall == 0),
        days_of_earnings_equivalent=days_eq,
    )


def _parse_single_clause_w1(clause: str, lang: str) -> WhatIfParams:
    ascii_clause = clause.translate(DEVANAGARI_DIGITS)
    low = ascii_clause.lower()

    # Period
    period: Literal["day", "week", "month"] = "week"
    if re.search(r"(?i)\b(month|mahine|mahina|महीने|महिना)\b", low):
        period = "month"
    elif re.search(r"(?i)\b(day|din|roz|daily|दिन|दिवस)\b", low) and not re.search(
        r"(?i)\b(\d+|ek|do|teen|char|paanch|एक|दो|तीन|चार|पाच)\s*(?:din|days?|दिवस)\s*(?:kaam|work|off|chhutti|बंद|नहीं)",
        low,
    ):
        period = "day"

    # Direction
    has_inc = any(c in low for c in _INCREASE_CUES)
    has_dec = any(c in low for c in _DECREASE_CUES)
    direction: Literal["decrease", "increase"] = (
        "increase" if (has_inc and not has_dec) else "decrease"
    )

    # 1. Check days off ("2 din kaam nahi kiya", "3 days off", "दोन दिवस काम केले नाही")
    m_days = re.search(
        r"(?i)(?:(\d+)\s*(?:din|days?|divas|दिवस|दिन)\s*(?:kaam\s+nahi|kam\s+nahi|chutti|chhutti|leave|off|nahi\s+kaam|band|delivery\s+band|का[मं]\s+नहीं|छुट्टी|काम\s+बंद|काम\s+केले\s+नाही|सुट्टी|डिलिव्हरी\s+केली\s+नाही|sutti|kam\s+band)|(?:cannot\s+work\s+for|miss(?:ed)?|take|off\s+for)\s+(\d+)\s*days?)",
        clause,
    )
    if m_days:
        raw_d = m_days.group(1) or m_days.group(2) or "1"
        days = int(raw_d) if raw_d.isdigit() else int(round(parse_number_words(raw_d) or 1))
        return WhatIfParams(
            delta_amount_paise=0,
            direction="decrease",
            period="week",
            scope="days_off",
            days_off=max(1, days),
        )

    # 2. Check percentage ("20% kam", "15 percent drop")
    m_pct = re.search(r"(?i)(\d+(?:\.\d+)?)\s*(?:%|percent|प्रतिशत|टक्के)", ascii_clause)
    if m_pct:
        pct = float(m_pct.group(1))
        return WhatIfParams(
            delta_amount_paise=0,
            direction=direction,
            period=period,
            scope="earnings",
            percentage_change=pct,
        )

    # 3. Check explicit monetary amount
    amounts = extract_all_amounts_paise(clause)
    if amounts:
        scope: Literal["earnings", "expense", "days_off"] = (
            "expense"
            if any(k in low for k in ("kharcha", "expense", "repair", "bill", "खर्च"))
            else "earnings"
        )
        return WhatIfParams(
            delta_amount_paise=amounts[0].amount_paise,
            direction="decrease" if scope == "expense" else direction,
            period=period,
            scope=scope,
        )

    # 3b. Bare currency-less amount right before a change/expense cue (e.g. "1200 kam kamaya")
    m_bare = re.search(
        r"(?i)\b(\d{3,6})\s*(?:kam|ghat|less|drop|down|extra|jyada|zyada|badh|kharcha|expense|bill)\b",
        ascii_clause,
    )
    if m_bare:
        val_paise = int(m_bare.group(1)) * 100
        scope2: Literal["earnings", "expense", "days_off"] = (
            "expense"
            if any(k in low for k in ("kharcha", "expense", "repair", "bill", "खर्च"))
            else "earnings"
        )
        return WhatIfParams(
            delta_amount_paise=val_paise,
            direction="decrease" if scope2 == "expense" else direction,
            period=period,
            scope=scope2,
        )

    # Ambiguous — ask clarification
    clarify_map = {
        "en": "By how much (in ₹, %, or days off) do you expect your earnings to change?",
        "hinglish": "Aapki kamai kitne rupaye, kitne percent, ya kitne din kam hone ki baat kar rahe hain?",
        "hi": "आपकी कमाई कितने रुपये, कितने प्रतिशत, या कितने दिन कम होने की संभावना है?",
        "mr": "तुमची कमाई किती रुपये, किती टक्के किंवा किती दिवस कमी होण्याची शक्यता आहे?",
    }
    return WhatIfParams(
        needs_clarification=True,
        clarification_question=get_localized_string(clarify_map, lang),
    )


def simulate_combined_whatif_deterministic(
    params_list: list[WhatIfParams],
    *,
    avg_daily_earnings_paise: int,
    weekly_earnings_paise: int,
    upcoming_emi_paise: int,
    cash_before_emi_paise: int,
) -> tuple[list[WhatIfScenarioResult], WhatIfScenarioResult | None]:
    """Simulate each scenario individually AND compute combined additive effect when >= 2 valid scenarios exist.

    Compounding rule (documented in docs/ai-integration.md):
    When a user states combined income/expense shocks (e.g. '20% kam kamaya aur 2 din kaam nahi kiya'),
    each shock's signed paise delta is computed against the persona's baseline earnings and then summed
    additively (combined_delta = sum(r.delta_applied_paise)) onto cash_before_emi_paise.
    """
    individual = [
        simulate_emi_shortfall_deterministic(
            p,
            avg_daily_earnings_paise=avg_daily_earnings_paise,
            weekly_earnings_paise=weekly_earnings_paise,
            upcoming_emi_paise=upcoming_emi_paise,
            cash_before_emi_paise=cash_before_emi_paise,
        )
        for p in params_list
        if not p.needs_clarification
    ]
    if len(individual) < 2:
        return individual, None
    total_delta = sum(r.delta_applied_paise for r in individual)
    projected_cash = cash_before_emi_paise + total_delta
    shortfall = max(0, upcoming_emi_paise - projected_cash)
    surplus = max(0, projected_cash - upcoming_emi_paise)
    days_eq = (
        round(abs(total_delta) / avg_daily_earnings_paise, 2)
        if avg_daily_earnings_paise > 0
        else 0.0
    )
    combined = WhatIfScenarioResult(
        available_cash_before_paise=cash_before_emi_paise,
        delta_applied_paise=total_delta,
        projected_cash_paise=projected_cash,
        upcoming_emi_paise=upcoming_emi_paise,
        shortfall_paise=shortfall,
        surplus_paise=surplus,
        can_pay_emi=(shortfall == 0),
        days_of_earnings_equivalent=days_eq,
    )
    return individual, combined


def parse_whatif_w1_rules(utterance: str, language: str = "hinglish") -> list[WhatIfParams]:
    """W1: Rules + number/date toolkit parser supporting single, alternative, and combined ('aur'/'and') scenarios."""
    lang = normalize_lang_code(language)
    # 1. Split explicit alternative/combined connectors
    parts = re.split(
        r"(?i)(?:\b(?:ya\s+phir|or\s+if|ya\s+agar|alternatively|and\s+also|and|aur|plus)\b|और|आणि|;|\+)",
        utterance,
    )
    parts = [p.strip() for p in parts if p.strip()]
    if not parts:
        parts = [utterance]
    parsed = [_parse_single_clause_w1(p, lang) for p in parts]
    # Keep resolved clauses; if all resolved drop any trailing filler clause that only had question words ("toh kya EMI bhar paunga?")
    resolved = [p for p in parsed if not p.needs_clarification]
    if resolved:
        return resolved
    return [parsed[0]]


class _LLMWhatIfItem(BaseModel):
    delta_amount_rupees: float = 0.0
    direction: Literal["decrease", "increase"] = "decrease"
    period: Literal["day", "week", "month"] = "week"
    scope: Literal["earnings", "expense", "days_off"] = "earnings"
    percentage_change: float | None = None
    days_off: int | None = None
    needs_clarification: bool = False
    clarification_question: str | None = None


class _LLMWhatIfOutput(BaseModel):
    scenarios: list[_LLMWhatIfItem]


async def parse_whatif_w2_llm(
    utterance: str,
    language: str,
    provider: AIProvider,
) -> list[WhatIfParams]:
    """W2: LLM structured extraction of what-if simulation parameters."""
    system = (
        f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
        "Parse the user's income/expense what-if question into structured parameters for a deterministic EMI simulator. "
        "NEVER compute the EMI shortfall yourself. Extract delta_amount_rupees, direction (decrease/increase), "
        "period (day/week/month), scope (earnings/expense/days_off), percentage_change, or days_off. "
        "If no amount, percentage, or days-off number is stated, set needs_clarification=true."
    )
    res = await provider.generate_structured(
        system,
        wrap_untrusted_text(utterance),
        _LLMWhatIfOutput,
        temperature=0.0,
        max_tokens=256,
    )
    out: list[WhatIfParams] = []
    for item in res.data.scenarios:
        out.append(
            WhatIfParams(
                delta_amount_paise=int(round(abs(item.delta_amount_rupees) * 100)),
                direction=item.direction,
                period=item.period,
                scope=item.scope,
                percentage_change=item.percentage_change,
                days_off=item.days_off,
                needs_clarification=item.needs_clarification,
                clarification_question=item.clarification_question,
            )
        )
    return out or parse_whatif_w1_rules(utterance, language)


async def parse_whatif_w3_hybrid(
    utterance: str,
    language: str,
    provider: AIProvider,
) -> list[WhatIfParams]:
    """W3: Rules first (W1); invoke LLM only for unresolved/ambiguous clauses."""
    scenarios = parse_whatif_w1_rules(utterance, language)
    if all(not s.needs_clarification for s in scenarios) or provider.metadata().is_mock:
        return scenarios
    return await parse_whatif_w2_llm(utterance, language, provider)


def format_whatif_explanation(
    results: list[WhatIfScenarioResult],
    language: str,
    combined_result: WhatIfScenarioResult | None = None,
) -> str:
    """Deterministic localized explanation of computed what-if EMI simulation results."""
    lang = normalize_lang_code(language)
    if not results:
        return ""
    r = combined_result or results[0]
    proj_rs = r.projected_cash_paise // 100
    emi_rs = r.upcoming_emi_paise // 100
    short_rs = r.shortfall_paise // 100
    surp_rs = r.surplus_paise // 100

    if r.can_pay_emi:
        tpl = {
            "en": f"You will have ₹{proj_rs:,} left against your ₹{emi_rs:,} EMI, so you can cover it with ₹{surp_rs:,} remaining.",
            "hinglish": f"Is hisaab se aapke paas ₹{proj_rs:,} bachenge aur EMI ₹{emi_rs:,} hai, toh aap EMI bhar payenge aur ₹{surp_rs:,} bach jayenge.",
            "hi": f"इस हिसाब से आपके पास ₹{proj_rs:,} बचेंगे और ईएमआई ₹{emi_rs:,} है, इसलिए आप ईएमआई भर पाएंगे और ₹{surp_rs:,} बच जाएंगे।",
            "mr": f"या हिशोबाने तुमच्याकडे ₹{proj_rs:,} राहतील आणि हप्ता ₹{emi_rs:,} आहे, त्यामुळे तुम्ही हप्ता भरू शकाल आणि ₹{surp_rs:,} शिल्लक राहतील.",
        }
    else:
        tpl = {
            "en": f"You will have ₹{proj_rs:,} left against your ₹{emi_rs:,} EMI, leaving a shortfall of ₹{short_rs:,}.",
            "hinglish": f"Is hisaab se aapke paas ₹{proj_rs:,} bachenge jabki EMI ₹{emi_rs:,} hai — yani ₹{short_rs:,} ka shortfall hoga.",
            "hi": f"इस हिसाब से आपके पास ₹{proj_rs:,} बचेंगे जबकि ईएमआई ₹{emi_rs:,} है — यानी ₹{short_rs:,} की कमी पड़ेगी।",
            "mr": f"या हिशोबाने तुमच्याकडे ₹{proj_rs:,} राहतील तर हप्ता ₹{emi_rs:,} आहे — म्हणजे ₹{short_rs:,} कमी पडतील.",
        }
    return get_localized_string(tpl, lang)
