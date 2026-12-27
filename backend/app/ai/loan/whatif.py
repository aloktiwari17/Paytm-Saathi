from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel

from app.ai.lang.tokens import Transcript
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


def simulate_emi_shortfall_deterministic(params: WhatIfParams, *, upcoming_emi_paise: int,
                                         plan: dict) -> WhatIfScenarioResult:
    from .cashflow import forecast
    return forecast([params],upcoming_emi_paise,plan)


def ambiguous_budget_text(text: str) -> bool:
    """Keep amounts that describe the snapshot, target debit or regular costs out of deltas."""
    clean=Transcript(text).text.casefold()
    amount=r"(?:₹|rs\.?|inr)?\s*\d[\d,.]*"
    target=r"(?:\bemi\b|ईएमआई|किस्त|हप्ता|install?ment)"
    return bool(re.search(
        rf"{target}\s*(?:is|of|का|की|है|=|:)?\s*{amount}|"
        rf"{amount}\s*(?:rupees|रुपये|ki|ka)?\s*{target}|"
        r"(?:current balance|cash in hand|available balance|balance is|आज की राशि|उपलब्ध शिल्लक|"
        r"already paid|already deducted|पहले ही|आधीच|pehle hi)\s*.*(?:₹|\d)",clean))


def _parse_single_clause_w1(clause: str, lang: str) -> WhatIfParams:
    tokens = Transcript(clause)
    ascii_clause = tokens.text
    low = ascii_clause.lower()
    expense=tokens.has_any(("kharcha","kharch","expense","expenses","repair","bill","spend",
                            "spending","spent","cost","costs","खर्च","खर्चा","बिल","रिपेयर","रिपेअर"))
    if low.strip(" .?!।") in ("no change","no changes","baseline","कोई बदलाव नहीं","बदल नाही","koi change nahi"):
        return WhatIfParams(delta_amount_paise=0)


    # Period
    period: Literal["day", "week", "month"] = "week"
    if tokens.has_any(("month","monthly","mahine","mahina","महीने","महिना","महिन्यात")):
        period = "month"
    elif tokens.has_any(("day","din","roz","daily","दिन","दिवस")) and not re.search(
        r"(?i)\b(\d+|ek|do|teen|char|paanch|एक|दो|तीन|चार|पाच)\s*(?:din|days?|दिवस)\s*(?:kaam|work|off|chhutti|बंद|नहीं)", low
    ):
        period = "day"

    # Direction
    has_inc = tokens.has_any((*_INCREASE_CUES,"increased","increases","badhe","badhi","बढ़े","वाढली","वाढले","वाढेल"))
    has_dec = tokens.has_any((*_DECREASE_CUES,"decrease","decreased","reduced","lower","drops","घटे","घटली"))
    direction: Literal["decrease", "increase"] = "increase" if (has_inc and not has_dec) else "decrease"

    # 1. Check days off ("2 din kaam nahi kiya", "3 days off", "दोन दिवस काम केले नाही")
    day_words={"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7,
               "ek":1,"do":2,"teen":3,"char":4,"paanch":5,"एक":1,"दो":2,"दोन":2,
               "तीन":3,"चार":4,"पांच":5,"पाच":5,"सहा":6,"सात":7}
    day_text=re.sub(r"(?<!\w)("+"|".join(day_words)+r")(?=\s+(?:din|days?|divas|दिवस|दिन))",
                    lambda m:str(day_words[m[1]]),low)
    m_days = re.search(
        r"(?i)(?:(\d+)\s*(?:din|days?|divas|दिवस|दिन)\s*(?:kaam\s+(?:nahi|nahin|nhi)|kam\s+nahi|chutti|chhutti|leave|off|nahi\s+kaam|band|delivery\s+band|का[मं]\s+नहीं|छुट्टी|काम\s+बंद|काम\s+केले\s+नाही|सुट्टी|डिलिव्हरी\s+केली\s+नाही|sutti|kaam\s+band|kam\s+band)|(?:cannot\s+work\s+for|miss(?:ed)?|take|off\s+for)\s+(\d+)\s*days?)",
        day_text,
    )
    if not m_days:
        m_days=re.search(r"(?:(?:won.t|cannot|can.t|unable to|not)\s+work\s+(?:for\s+)?(\d+)\s+days?|(\d+)\s+days?\s+(?:without work|off work|not working))",day_text)
    if m_days:
        if re.search(r"₹|%|(?:\d+)\s*(?:rs|rupees|रुपये)",day_text,re.I):
            # A balance, daily cost or EMI in the same clause is not another loss.
            # Route it through the explicit budget fields before calculating.
            return WhatIfParams(needs_clarification=True)
        raw_d = m_days.group(1) or m_days.group(2) or "1"
        days = int(raw_d) if raw_d.isdigit() else int(round(parse_number_words(raw_d) or 1))
        return WhatIfParams(
            delta_amount_paise=0,
            direction="decrease",
            period="week",
            scope="days_off",
            days_off=days if days else None,
            needs_clarification=days==0,
        )

    if (has_inc and has_dec) or (not expense and not has_inc and not has_dec):
        return WhatIfParams(needs_clarification=True)
    # 2. Check percentage ("20% kam", "15 percent drop")
    m_pct = re.search(r"(?i)(\d+(?:\.\d+)?)\s*(?:%|percent|प्रतिशत|टक्के)", ascii_clause)
    if m_pct:
        pct = float(m_pct.group(1))
        return WhatIfParams(
            delta_amount_paise=0,
            direction=("increase" if has_dec else "decrease") if expense else direction,
            period=period,
            scope="expense" if expense else "earnings",
            percentage_change=pct,
        )

    # 3. Check explicit monetary amount
    amounts = extract_all_amounts_paise(clause)
    if len(amounts)>1:
        return WhatIfParams(delta_amount_paise=0,direction="decrease",period=period,
                             scope="earnings",needs_clarification=True)
    if amounts:
        scope: Literal["earnings", "expense", "days_off"] = (
            "expense" if expense else "earnings"
        )
        return WhatIfParams(
            delta_amount_paise=amounts[0].amount_paise,
            direction=("increase" if has_dec and not has_inc else "decrease") if scope == "expense" else direction,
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
            if expense
            else "earnings"
        )
        return WhatIfParams(
            delta_amount_paise=val_paise,
            direction=("increase" if has_dec and not has_inc else "decrease") if scope2 == "expense" else direction,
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
    params_list: list[WhatIfParams], *, upcoming_emi_paise: int, plan: dict,
    alternatives: bool = False,
) -> tuple[list[WhatIfScenarioResult], WhatIfScenarioResult | None]:
    from .cashflow import forecast
    if len(params_list)>1 and not alternatives:
        # A combined scenario can be knowable even if individual counterfactuals
        # are not (e.g. all shifts cancelled, unknown pay per shift).
        return [],forecast(params_list,upcoming_emi_paise,plan)
    return [forecast([p],upcoming_emi_paise,plan) for p in params_list],None


ALTERNATIVE = r"(?i)(?<!\w)(?:or(?:\s+if)?|ya(?:\s+phir|\s+agar)?|alternatively|या|किंवा|अथवा)(?!\w)"
ADDITIVE = r"(?i)(?:\b(?:and\s+also|and|aur|plus)\b|और|आणि|;|\+)"
SPLIT = re.compile("(?:"+ALTERNATIVE[4:]+")|(?:"+ADDITIVE[4:]+")",re.I)


def relation(text):
    if not re.search(ALTERNATIVE,text):
        return "combined"
    return "ambiguous" if re.search(ADDITIVE,text) else "alternatives"


def parse_whatif_w1_rules(utterance: str, language: str = "hinglish") -> list[WhatIfParams]:
    """W1: Rules + number/date toolkit parser supporting single, alternative, and combined ('aur'/'and') scenarios."""
    lang = normalize_lang_code(language)
    if ambiguous_budget_text(utterance):
        return [WhatIfParams(needs_clarification=True)]
    # Corrections replace a previous assumption. Alternatives are exclusive.
    utterance = re.split(r"(?i)(?:actually|instead|mera matlab|मेरा मतलब|माझा अर्थ|सुधारणा|बल्कि)\s*[:,]?\s*", utterance)[-1]
    parts = re.split(SPLIT,utterance)
    parts = [p.strip() for p in parts if p.strip()]
    if not parts:
        parts = [utterance]
    parsed = [_parse_single_clause_w1(p, lang) for p in parts]
    # Keep resolved clauses; if all resolved drop any trailing filler clause that only had question words ("toh kya EMI bhar paunga?")
    resolved = [p for p in parsed if not p.needs_clarification]
    if resolved:
        unresolved = [p for part,p in zip(parts,parsed) if p.needs_clarification and
                      (relation(utterance)!="combined" or re.search(r"(?i)\d|₹|expense|income|lost|off|less|kam|kharch|खर्च|कमाई|कमी|नुकसान",part))]
        return unresolved or resolved
    return [parsed[0]]


class _LLMWhatIfItem(BaseModel):
    model_config = {"extra":"forbid"}
    delta_amount_rupees: float | None = None
    direction: Literal["decrease","increase"] | None = None
    period: Literal["day","week","month"] | None = None
    scope: Literal["earnings","expense","days_off"] | None = None
    percentage_change: float | None = None
    days_off: int | None = None
    needs_clarification: bool = False
    clarification_question: str | None = None


class _LLMWhatIfOutput(BaseModel):
    model_config = {"extra":"forbid"}
    scenarios: list[_LLMWhatIfItem]


async def parse_whatif_w2_llm(
    utterance: str,
    language: str,
    provider: AIProvider,
) -> list[WhatIfParams]:
    """W2: LLM structured extraction of what-if simulation parameters."""
    if ambiguous_budget_text(utterance):
        return [WhatIfParams(needs_clarification=True)]
    system = (
        f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
        "Parse the user's income/expense what-if question into structured parameters for a deterministic EMI simulator. "
        "NEVER compute the EMI shortfall yourself. Extract delta_amount_rupees, direction (decrease/increase), "
        "period (day/week/month), scope (earnings/expense/days_off), percentage_change, or days_off. "
        "Return only changes. Current balance is an immutable, timestamped observation. "
        "Never return projected balances, assumed workdays, historical averages or the target EMI as changes. "
        "Use needs_clarification if a change overlaps another assumption. "
        "Direction is the effect on cash. A higher expense decreases cash. Never calculate missed pay. "
        "Set unused numeric fields to null. For missed work set only days_off. Do not use balances, regular spending or EMI as changes. "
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
        axes=(item.delta_amount_rupees,item.percentage_change,item.days_off)
        if (item.needs_clarification or sum(x is not None for x in axes)!=1
                or (item.days_off is None and (item.direction is None or item.scope not in ("expense","earnings")))
                or (item.percentage_change is not None and item.period is None)
                or (item.delta_amount_rupees is not None and item.delta_amount_rupees<0)):
            return [WhatIfParams(needs_clarification=True)]
        out.append(
            WhatIfParams(
                delta_amount_paise=int(round(item.delta_amount_rupees*100)) if item.delta_amount_rupees is not None else 0,
                direction=item.direction if item.days_off is None else "decrease",
                period=item.period or "week",
                scope=item.scope if item.days_off is None else "days_off",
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


def format_whatif_explanation(results, language, combined_result=None):
    if combined_result is None and not results:
        return ""
    r=combined_result or results[0]
    lang=normalize_lang_code(language)
    def t(en,hi,mr,mix):
        return {"hi":hi,"mr":mr,"hinglish":mix}.get(lang,en)
    def money(value):
        return f"₹{value/100:,.2f}"
    lines=[
        t("Confirmed liquid balance","पुष्ट उपलब्ध राशि","पुष्टी केलेली शिल्लक","Confirmed balance")
        +f" ({r.balance_as_of[:16].replace('T',' ')} IST) {money(r.current_balance_paise)}.",
        t("Estimated income","अनुमानित आय","अंदाजित उत्पन्न","Estimated kamai")
        +f" +{money(r.estimated_income_paise)}.",
        t("Estimated expenses","अनुमानित खर्च","अंदाजित खर्च","Estimated kharch")
        +f" −{money(r.estimated_expenditure_paise)}.",
        t("Other bills","अन्य बिल","इतर देणी","Baaki bills")
        +f" −{money(r.other_obligations_paise)}.",
        t("Projected before EMI","किस्त से पहले अनुमानित शेष","हप्त्यापूर्वी अंदाजित शिल्लक","EMI se pehle ka estimate")
        +f" ({r.due_date}) {money(r.projected_balance_paise)}.",
        f"EMI {money(r.upcoming_emi_paise)}.",
    ]
    if r.estimate_source=="synthetic_example":
        lines.insert(0,t("Fictional example.","काल्पनिक उदाहरण।","काल्पनिक उदाहरण.","Demo example."))
    elif r.estimate_source=="history_assisted":
        lines.insert(0,t("Based on historical estimates.","पुराने आँकड़ों का अनुमान।","जुन्या नोंदींवर आधारित अंदाज.","History se estimate."))
    if r.can_pay_emi:
        lines.append(t("Estimated remainder","अनुमानित बचत","अंदाजित उर्वरित रक्कम","Bachne ka estimate")
                     +" "+money(r.surplus_paise))
    else:
        lines.append(t("Estimated gap including any prior deficit","पहले की कमी सहित अनुमानित अंतर",
                       "आधीच्या तुटीसह अंदाजित कमतरता","Pehle ki kami samet estimated gap")
                     +" "+money(r.shortfall_paise))
    return " ".join(lines)
