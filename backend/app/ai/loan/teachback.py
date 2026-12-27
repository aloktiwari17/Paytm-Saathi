from __future__ import annotations

import re
from datetime import datetime
from app.ai.lang.tokens import Transcript
from typing import Literal

from pydantic import BaseModel

from app.ai.lang.datetime_norm import IST, normalize_datetime
from app.ai.lang.detect import normalize_lang_code
from app.ai.lang.i18n import get_localized_string
from app.ai.lang.numbers import extract_all_amounts_paise, parse_amount_to_paise
from app.ai.safety.injection import UNTRUSTED_DATA_SYSTEM_RULE, wrap_untrusted_text
from app.ai.schemas.loan import (
    TeachBackGradeItem,
    TeachBackQuestionItem,
)
from app.services.ai.base import AIProvider


def generate_teachback_questions(
    verified_facts: dict[str, int | float | str | None],
    language: str,
) -> tuple[str, list[TeachBackQuestionItem]]:
    """Generate friendly comprehension-check questions from verified KFS facts."""
    lang = normalize_lang_code(language)
    items: list[TeachBackQuestionItem] = []

    total_repay = verified_facts.get("total_repayment_paise")
    if isinstance(total_repay, int) and total_repay > 0:
        items.append(
            TeachBackQuestionItem(
                item_id="tb_total_repayment",
                field="total_repayment_paise",
                prompt=get_localized_string(
                    {
                        "en": "How much total money do you need to repay?",
                        "hinglish": "Total kitne paise wapas karne hain?",
                        "hi": "कुल कितने पैसे वापस करने हैं?",
                        "mr": "एकूण किती पैसे परत करायचे आहेत?",
                    },
                    lang,
                ),
                expected_value=total_repay,
            )
        )

    first_due = verified_facts.get("first_due_date")
    if isinstance(first_due, str) and first_due.strip():
        items.append(
            TeachBackQuestionItem(
                item_id="tb_first_due_date",
                field="first_due_date",
                prompt=get_localized_string(
                    {
                        "en": "When is your first EMI due?",
                        "hinglish": "Pehli EMI kab hai?",
                        "hi": "पहली ईएमआई कब है?",
                        "mr": "पहिला हप्ता कधी आहे?",
                    },
                    lang,
                ),
                expected_value=first_due.strip(),
            )
        )

    if not items and isinstance(verified_facts.get("emi_paise"), int):
        items.append(
            TeachBackQuestionItem(
                item_id="tb_emi",
                field="emi_paise",
                prompt=get_localized_string(
                    {
                        "en": "What is your monthly EMI amount?",
                        "hinglish": "Aapki har mahine ki EMI kitni hai?",
                        "hi": "आपकी मासिक ईएमआई कितनी है?",
                        "mr": "तुमचा मासिक हप्ता किती आहे?",
                    },
                    lang,
                ),
                expected_value=int(verified_facts["emi_paise"]),  # type: ignore[arg-type]
            )
        )

    q_text = get_localized_string(
        {
            "en": "Just to make sure everything is clear: " + " ".join(i.prompt for i in items),
            "hinglish": "Ek baar pakka kar lete hain: " + " ".join(i.prompt for i in items),
            "hi": "आइए एक बार पक्का कर लें: " + " ".join(i.prompt for i in items),
            "mr": "एकदा खात्री करून घेऊया: " + " ".join(i.prompt for i in items),
        },
        lang,
    )
    return q_text, items


def _gentle_feedback(
    status: str, field: str, expected: int | str, lang: str
) -> tuple[str, str | None]:
    exp_str = (
        f"₹{expected // 100:,}"
        if (isinstance(expected, int) and field.endswith("_paise"))
        else str(expected)
    )
    if status == "correct":
        fb = get_localized_string(
            {
                "en": f"Spot on! You got {exp_str} right.",
                "hinglish": f"Bilkul sahi! Aapne {exp_str} sahi samjha.",
                "hi": f"बिल्कुल सही! आपने {exp_str} सही समझा।",
                "mr": f"अगदी बरोबर! तुम्ही {exp_str} बरोबर समजून घेतले.",
            },
            lang,
        )
        return fb, None
    if status == "incorrect":
        fb = get_localized_string(
            {
                "en": f"Almost there — according to the document, it is {exp_str}.",
                "hinglish": f"Koi baat nahi — document ke hisaab se yeh {exp_str} hai.",
                "hi": f"कोई बात नहीं — दस्तावेज़ के अनुसार यह {exp_str} है।",
                "mr": f"काही हरकत नाही — कागदपत्रानुसार हे {exp_str} आहे.",
            },
            lang,
        )
        hint = get_localized_string(
            {
                "en": f"Check the summary box where it lists {exp_str}.",
                "hinglish": f"Summary mein likha hai {exp_str}, ek baar phir dekh lein.",
                "hi": f"सारांश में {exp_str} लिखा है, एक बार फिर देख लें।",
                "mr": f"सारांशात {exp_str} लिहिले आहे, एकदा पुन्हा पहा.",
            },
            lang,
        )
        return fb, hint

    fb = get_localized_string(
        {
            "en": f"Could you share that once more? For reference, the document states {exp_str}.",
            "hinglish": f"Thoda saaf nahi samajh aaya — document ke hisaab se yeh {exp_str} hai.",
            "hi": f"थोड़ा स्पष्ट नहीं समझ आया — दस्तावेज़ के अनुसार यह {exp_str} है।",
            "mr": f"थोडे स्पष्ट समजले नाही — कागदपत्रानुसार हे {exp_str} आहे.",
        },
        lang,
    )
    return fb, f"Expected: {exp_str}"


def grade_teachback_t1_deterministic(
    user_answer: str,
    expected_items: list[TeachBackQuestionItem],
    language: str,
    *,
    now_ist: datetime | None = None,
) -> list[TeachBackGradeItem]:
    """T1: Deterministic teach-back grader using the number & datetime normalization toolkit."""
    lang = normalize_lang_code(language)
    ref_now = now_ist or datetime(2026, 12, 18, 12, 0, tzinfo=IST)
    stripped = Transcript(user_answer).text.strip()
    # Do not let date digits count as a second amount. Multiple dates or
    # negated, alternative answers must be clarified before scoring.
    dates = re.compile(r"(?<!\d)(?:\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}|\d{1,2}\s+(?:jan\w*|feb\w*|mar\w*|apr\w*|may|jun\w*|jul\w*|aug\w*|sep\w*|oct\w*|nov\w*|dec\w*|जनवरी|जानेवारी|फरवरी|फेब्रुवारी|मार्च|अप्रैल|एप्रिल|मई|मे|जून|जुलाई|जुलै|अगस्त|ऑगस्ट|सितंबर|सप्टेंबर|अक्टूबर|ऑक्टोबर|नवंबर|नोव्हेंबर|दिसंबर|डिसेंबर)(?:\s+\d{4})?)(?!\d)",re.I)
    ambiguous = len(dates.findall(stripped))>1 or bool(re.search(
        r"(?i)(?:^|\s)(?:or|not|maybe|ya|nahi|या|किंवा|नहीं|नाही|शायद|कदाचित)(?=\s|$)", stripped))
    money_text = dates.sub(" ",stripped)
    date_span=normalize_datetime(stripped,now_ist=ref_now).source_span
    if date_span and date_span in money_text and normalize_datetime(date_span,now_ist=ref_now).date_iso:
        money_text=money_text.replace(date_span," ",1)

    extracted_amounts = [a.amount_paise for a in extract_all_amounts_paise(money_text)]
    if not extracted_amounts:
        single = parse_amount_to_paise(money_text)
        if single:
            extracted_amounts = [single.amount_paise]

    norm_dt = normalize_datetime(stripped, now_ist=ref_now)
    results: list[TeachBackGradeItem] = []

    for item in expected_items:
        if not stripped or ambiguous:
            status: Literal["correct", "incorrect", "unclear"] = "unclear"
        elif item.field.endswith("_paise") and isinstance(item.expected_value, int):
            expected_paise = item.expected_value
            numeric = re.findall(r"(?<!\d)\d[\d,]*(?:\.\d+)?", money_text)
            if len(set(extracted_amounts)) != 1 or len(set(numeric)) > 1:
                status = "unclear"
            elif extracted_amounts[0] == expected_paise:
                status = "correct"
            else:
                status = "incorrect"
        elif "date" in item.field and isinstance(item.expected_value, str):
            exp_dt = normalize_datetime(item.expected_value, now_ist=ref_now)
            if norm_dt.needs_confirmation and not item.expected_value in stripped:
                status = "unclear"
            elif norm_dt.date_iso is None:
                # Also check direct substring match on date
                if item.expected_value.lower() in stripped.lower():
                    status = "correct"
                else:
                    status = "unclear"
            elif exp_dt.date_iso and norm_dt.date_iso == exp_dt.date_iso:
                status = "correct"
            else:
                status = "incorrect"
        else:
            status = (
                "correct" if str(item.expected_value).lower() in stripped.lower() else "unclear"
            )

        fb, hint = _gentle_feedback(status, item.field, item.expected_value, lang)
        results.append(
            TeachBackGradeItem(
                item_id=item.item_id,
                field=item.field,
                status=status,
                feedback=fb,
                reexplain_hint=hint,
            )
        )

    return results


class _LLMGradeItem(BaseModel):
    item_id: str
    status: Literal["correct", "incorrect", "unclear"]


class _LLMGradeOutput(BaseModel):
    grades: list[_LLMGradeItem]


async def grade_teachback_t2_llm(
    user_answer: str,
    expected_items: list[TeachBackQuestionItem],
    language: str,
    provider: AIProvider,
) -> list[TeachBackGradeItem]:
    """T2: LLM judge for teach-back grading."""
    lang = normalize_lang_code(language)
    if not user_answer.strip():
        return grade_teachback_t1_deterministic(user_answer, expected_items, lang)

    expected_desc = "\n".join(
        f"- item_id={i.item_id}, field={i.field}, expected={i.expected_value}"
        for i in expected_items
    )
    system = (
        f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
        "Grade whether the user's answer correctly recalls each expected loan fact. "
        "Note: fields ending in _paise are stored in paise (divide by 100 for rupees). "
        "Return status 'correct', 'incorrect', or 'unclear' per item_id. Be strict on wrong digits."
    )
    res = await provider.generate_structured(
        system,
        f"Expected:\n{expected_desc}\n\nUser answer:\n{wrap_untrusted_text(user_answer)}",
        _LLMGradeOutput,
        temperature=0.0,
        max_tokens=256,
    )
    by_id = {g.item_id: g.status for g in res.data.grades}
    results: list[TeachBackGradeItem] = []
    for item in expected_items:
        st = by_id.get(item.item_id, "unclear")
        fb, hint = _gentle_feedback(st, item.field, item.expected_value, lang)
        results.append(
            TeachBackGradeItem(
                item_id=item.item_id,
                field=item.field,
                status=st,
                feedback=fb,
                reexplain_hint=hint,
            )
        )
    return results


async def grade_teachback_t3_hybrid(
    user_answer: str,
    expected_items: list[TeachBackQuestionItem],
    language: str,
    provider: AIProvider,
    *,
    now_ist: datetime | None = None,
) -> list[TeachBackGradeItem]:
    """T3: Deterministic first (T1); invoke LLM only for items marked 'unclear'."""
    t1_results = grade_teachback_t1_deterministic(
        user_answer, expected_items, language, now_ist=now_ist
    )
    unclear_items = [
        item
        for item, res in zip(expected_items, t1_results, strict=True)
        if res.status == "unclear"
    ]
    if not unclear_items or not user_answer.strip() or provider.metadata().is_mock:
        return t1_results

    llm_grades = await grade_teachback_t2_llm(user_answer, unclear_items, language, provider)
    llm_by_id = {g.item_id: g for g in llm_grades}
    return [llm_by_id.get(r.item_id, r) for r in t1_results]


def generate_generic_verify_question(
    module: Literal["loan", "insurance", "fraud"],
    context: dict[str, object],
    language: str,
) -> tuple[str, list[str]]:
    """Generate optional, non-blocking comprehension/verification questions for any module."""
    lang = normalize_lang_code(language)
    if module == "insurance":
        pending = context.get("pending_documents") or ["vehicle RC", "incident photos"]
        q = get_localized_string(
            {
                "en": "Before submitting your claim draft, which required documents are still pending?",
                "hinglish": "Claim draft submit karne se pehle, kaunse zaroori documents abhi pending hain?",
                "hi": "क्लेम ड्राफ्ट जमा करने से पहले कौन से ज़रूरी दस्तावेज़ अभी बाकी हैं?",
                "mr": "क्लेम ड्राफ्ट सबमिट करण्यापूर्वी कोणती आवश्यक कागदपत्रे अजून बाकी आहेत?",
            },
            lang,
        )
        return q, [str(x) for x in pending] if isinstance(pending, list) else []

    if module == "fraud":
        q = get_localized_string(
            {
                "en": "Have you contacted your bank's official helpline or called 1930 yet? (Optional — emergency help is always available immediately.)",
                "hinglish": "Kya aapne apne bank ke official number ya 1930 par baat ki hai? (Optional hai — emergency madad turant available hai.)",
                "hi": "क्या आपने अपने बैंक के आधिकारिक नंबर या 1930 पर संपर्क किया है? (वैकल्पिक — आपातकालीन मदद तुरंत उपलब्ध है।)",
                "mr": "तुम्ही तुमच्या बँकेच्या अधिकृत नंबरवर किंवा 1930 वर संपर्क साधला आहे का? (पर्यायी — आपत्कालीन मदत नेहमी उपलब्ध आहे.)",
            },
            lang,
        )
        return q, ["bank_contacted", "helpline_1930_called"]

    # Default: loan
    q = get_localized_string(
        {
            "en": "Can you confirm your monthly EMI amount and first due date?",
            "hinglish": "Kya aap apni monthly EMI aur pehli due date confirm kar sakte hain?",
            "hi": "क्या आप अपनी मासिक ईएमआई और पहली तारीख की पुष्टि कर सकते हैं?",
            "mr": "तुम्ही तुमचा मासिक हप्ता आणि पहिली तारीख निश्चित करू शकता का?",
        },
        lang,
    )
    return q, ["emi_paise", "first_due_date"]
