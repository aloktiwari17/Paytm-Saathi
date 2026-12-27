from __future__ import annotations

import re
from .tokens import Transcript
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


@dataclass
class NormalizedDateTime:
    date_iso: str | None = None  # YYYY-MM-DD
    time_24h: str | None = None  # HH:MM
    iso_value: str | None = None  # YYYY-MM-DDTHH:MM:00+05:30 or YYYY-MM-DD
    confidence: float = 0.0
    needs_confirmation: bool = False
    ambiguity_reason: str | None = None
    source_span: str | None = None


_WEEKDAYS: dict[str, int] = {
    "monday": 0,
    "mon": 0,
    "somvar": 0,
    "somvaar": 0,
    "सोमवार": 0,
    "tuesday": 1,
    "tue": 1,
    "mangalvar": 1,
    "mangalvaar": 1,
    "मंगलवार": 1,
    "मंगळवार": 1,
    "wednesday": 2,
    "wed": 2,
    "budhvar": 2,
    "budhvaar": 2,
    "बुधवार": 2,
    "thursday": 3,
    "thu": 3,
    "guruvar": 3,
    "guruvaar": 3,
    "गुरुवार": 3,
    "friday": 4,
    "fri": 4,
    "shukravar": 4,
    "shukravaar": 4,
    "शुक्रवार": 4,
    "saturday": 5,
    "sat": 5,
    "shanivar": 5,
    "shanivaar": 5,
    "शनिवार": 5,
    "sunday": 6,
    "sun": 6,
    "ravivar": 6,
    "ravivaar": 6,
    "रविवार": 6,
}

_MONTHS: dict[str, int] = {
    "jan": 1,
    "january": 1,
    "जनवरी": 1,
    "जानेवारी": 1,
    "feb": 2,
    "february": 2,
    "फरवरी": 2,
    "फेब्रुवारी": 2,
    "mar": 3,
    "march": 3,
    "मार्च": 3,
    "apr": 4,
    "april": 4,
    "अप्रैल": 4,
    "एप्रिल": 4,
    "may": 5,
    "मई": 5,
    "मे": 5,
    "jun": 6,
    "june": 6,
    "जून": 6,
    "jul": 7,
    "july": 7,
    "जुलाई": 7,
    "जुलै": 7,
    "aug": 8,
    "august": 8,
    "अगस्त": 8,
    "ऑगस्ट": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "सितंबर": 9,
    "सप्टेंबर": 9,
    "oct": 10,
    "october": 10,
    "अक्टूबर": 10,
    "ऑक्टोबर": 10,
    "nov": 11,
    "november": 11,
    "नवंबर": 11,
    "नोव्हेंबर": 11,
    "dec": 12,
    "december": 12,
    "दिसंबर": 12,
    "डिसेंबर": 12,
}

# Period of day cues for resolving 12h clock times
_MORNING_CUES = ("subah", "savere", "morning", "सुबह", "सवेरे", "सकाळी", "sakali")
_AFTERNOON_CUES = ("dopahar", "afternoon", "दोपहर", "दुपारी", "dupari")
_EVENING_CUES = ("shaam", "sham", "evening", "शाम", "संध्याकाळी", "sandhyakali")
_NIGHT_CUES = ("raat", "rat", "night", "रात", "रात्री", "ratri")

_EXPLICIT_DMY_RE = re.compile(r"\b([0-3]?[0-9])[/.-]([01]?[0-9])[/.-](20[0-9]{2}|[0-9]{2})\b")
_EXPLICIT_ISO_RE = re.compile(r"\b(20[0-9]{2})-([01][0-9])-([0-3][0-9])\b")
_DAY_MONTH_RE = re.compile(
    r"(?i)\b([0-3]?[0-9])(?:st|nd|rd|th)?\s+"
    r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
    r"aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|"
    r"जनवरी|फरवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|अक्टूबर|नवंबर|दिसंबर|"
    r"जानेवारी|फेब्रुवारी|एप्रिल|मे|जुलै|ऑगस्ट|सप्टेंबर|ऑक्टोबर|नोव्हेंबर|डिसेंबर)"
    r"(?:\s*,?\s*(20[0-9]{2}))?\b"
)

_TIME_AMPM_RE = re.compile(r"(?i)\b([01]?[0-9])(?::([0-5][0-9]))?\s*(a\.?m\.?|p\.?m\.?)\b")
_TIME_24H_RE = re.compile(r"\b([01]?[0-9]|2[0-3]):([0-5][0-9])\b")
_TIME_BAJE_RE = re.compile(
    r"(?i)(?:(?P<period>subah|savere|morning|dopahar|afternoon|shaam|sham|evening|raat|rat|night|"
    r"sakali|dupari|sandhyakali|ratri|सुबह|दोपहर|शाम|रात|सकाळी|दुपारी|संध्याकाळी|रात्री)\s*(?:ke|ko|la|च्या|ला)?\s*)?"
    r"(?P<hour>[01]?[0-9]|2[0-3])(?::(?P<minute>[0-5][0-9]))?\s*"
    r"(?:(?:baje|baja|vajta|wajta)\b|बजे|वाजता)"
)


def _detect_period(text_low: str) -> str | None:
    if any(c in text_low for c in _EVENING_CUES):
        return "evening"
    if any(c in text_low for c in _NIGHT_CUES):
        return "night"
    if any(c in text_low for c in _AFTERNOON_CUES):
        return "afternoon"
    if any(c in text_low for c in _MORNING_CUES):
        return "morning"
    return None


def _apply_period(hour: int, period: str | None) -> tuple[int, bool]:
    """Convert 12h hour using period cue. Returns (hour_24, is_ambiguous)."""
    if hour >= 13:
        return hour, False
    if period in ("evening", "night"):
        if hour == 12:
            return 0 if period == "night" else 12, False
        return (hour + 12) % 24, False
    if period == "afternoon":
        if 1 <= hour <= 5:
            return hour + 12, False
        return hour, False
    if period == "morning":
        if hour == 12:
            return 0, False
        return hour, False
    # No AM/PM and no period cue for 1..12 -> ambiguous!
    return hour, True


def normalize_datetime(
    text: str,
    *,
    now_ist: datetime,
) -> NormalizedDateTime:
    """Normalize relative/absolute dates and times against an injected IST clock.

    Never calls datetime.now() internally. Relative dates and ambiguous AM/PM
    always set needs_confirmation=True.
    """
    if not text or not text.strip():
        return NormalizedDateTime()

    if now_ist.tzinfo is None:
        ref = now_ist.replace(tzinfo=IST)
    else:
        ref = now_ist.astimezone(IST)

    ascii_text = text.translate(DEVANAGARI_DIGITS)
    low = ascii_text.lower()

    date_iso: str | None = None
    time_24h: str | None = None
    needs_confirmation = False
    ambiguity_reason: str | None = None
    spans: list[str] = []
    confidence = 0.0

    # --- 1. Date extraction ---
    # 1a. Explicit ISO YYYY-MM-DD
    m_iso = _EXPLICIT_ISO_RE.search(ascii_text)
    if m_iso:
        y, mo, d = int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3))
        try:
            dt = datetime(y, mo, d, tzinfo=IST)
            date_iso = dt.strftime("%Y-%m-%d")
            spans.append(m_iso.group(0))
            confidence = 0.98
        except ValueError:
            pass

    # 1b. Explicit DD/MM/YYYY
    if date_iso is None:
        m_dmy = _EXPLICIT_DMY_RE.search(ascii_text)
        if m_dmy:
            d, mo, y = int(m_dmy.group(1)), int(m_dmy.group(2)), int(m_dmy.group(3))
            if y < 100:
                y += 2000
            try:
                dt = datetime(y, mo, d, tzinfo=IST)
                date_iso = dt.strftime("%Y-%m-%d")
                spans.append(m_dmy.group(0))
                confidence = 0.96
            except ValueError:
                pass

    # 1c. Day + Month name ("15 Jan", "5 जनवरी")
    if date_iso is None:
        m_dm = _DAY_MONTH_RE.search(ascii_text)
        if m_dm:
            d = int(m_dm.group(1))
            mo = _MONTHS.get(m_dm.group(2).lower())
            y = int(m_dm.group(3)) if m_dm.group(3) else ref.year
            if mo:
                try:
                    dt = datetime(y, mo, d, tzinfo=IST)
                    date_iso = dt.strftime("%Y-%m-%d")
                    spans.append(m_dm.group(0))
                    confidence = 0.95
                    if not m_dm.group(3):
                        needs_confirmation = True
                        ambiguity_reason = "year_assumed_current"
                except ValueError:
                    pass

    # 1d0. "N days ago" / "N din pehle" / "N दिवसांपूर्वी"
    if date_iso is None:
        m_ago = re.search(
            r"(?i)\b(\d{1,2})\s*(?:days?\s+ago|din\s+pehle|din\s+pahle|दिवसांपूर्वी)\b", ascii_text
        )
        if m_ago:
            n_days = int(m_ago.group(1))
            date_iso = (ref - timedelta(days=n_days)).strftime("%Y-%m-%d")
            spans.append(m_ago.group(0))
            confidence = 0.85
            needs_confirmation = True
            ambiguity_reason = "relative_date"

    # 1d. Relative day words (aaj/kal/parso/yesterday/today/परसों/काल/परवा)
    if date_iso is None:
        tokens = Transcript(ascii_text)
        future = tokens.has_any(("hoga","hogi","aayega","bharna","dena","due","next","tomorrow","उद्या"))
        relative = {
            -2: ("day before yesterday","parso","parson","parva","parwa","परसों","परवा"),
            -1: ("yesterday","kal","kaal","कल","काल"),
            0: ("today","aaj","आज"),
            1: ("tomorrow","उद्या"),
        }
        for delta, phrases in relative.items():
            if not tokens.has_any(phrases):
                continue
            if delta == -2 and tokens.has_any(("day before yesterday",)):
                start = next(i for i in range(len(tokens.keys)) if tokens.keys[i:i+3] == ("day","before","yesterday"))
                span = ascii_text[tokens.tokens[start].start:tokens.tokens[start+2].end]
            else:
                span = next(t.raw for t in tokens.tokens if t.key in phrases)
            if span.casefold() in ("kal", "कल") and future:
                delta = 1
            date_iso = (ref + timedelta(days=delta)).strftime("%Y-%m-%d")
            spans.append(span)
            needs_confirmation = True
            ambiguity_reason = "relative_date"
            confidence = 0.88
            break

    # 1e. "last Monday" / "pichle somvar" / "गेल्या सोमवारी"
    if date_iso is None:
        m_wk = re.search(
            r"(?i)\b(?:last|pichle|pichhle|gelya|पिछले|गेल्या)\s+"
            r"(monday|mon|tuesday|tue|wednesday|wed|thursday|thu|friday|fri|saturday|sat|sunday|sun|"
            r"somvar|somvaar|mangalvar|mangalvaar|budhvar|budhvaar|guruvar|guruvaar|"
            r"shukravar|shukravaar|shanivar|shanivaar|ravivar|ravivaar|"
            r"सोमवार|मंगलवार|मंगळवार|बुधवार|गुरुवार|शुक्रवार|शनिवार|रविवार)",
            ascii_text,
        )
        if m_wk:
            wk_idx = _WEEKDAYS.get(m_wk.group(1).lower())
            if wk_idx is not None:
                days_ago = (ref.weekday() - wk_idx) % 7
                if days_ago == 0:
                    days_ago = 7
                target = ref - timedelta(days=days_ago)
                date_iso = target.strftime("%Y-%m-%d")
                spans.append(m_wk.group(0))
                needs_confirmation = True
                ambiguity_reason = "relative_weekday"
                confidence = 0.86

    # --- 2. Time extraction ---
    # 2a. Explicit AM/PM ("7 pm", "7:30 AM")
    m_ampm = _TIME_AMPM_RE.search(ascii_text)
    if m_ampm:
        h = int(m_ampm.group(1))
        mi = int(m_ampm.group(2) or 0)
        ampm = m_ampm.group(3).lower().replace(".", "")
        if 1 <= h <= 12:
            if ampm == "pm" and h != 12:
                h += 12
            elif ampm == "am" and h == 12:
                h = 0
            time_24h = f"{h:02d}:{mi:02d}"
            spans.append(m_ampm.group(0))
            confidence = max(confidence, 0.96)

    # 2b. Indian "baje" / "वाजता" with optional period cue ("shaam 7 baje", "संध्याकाळी 7 वाजता")
    if time_24h is None:
        m_baje = _TIME_BAJE_RE.search(ascii_text)
        if m_baje:
            h = int(m_baje.group("hour"))
            mi = int(m_baje.group("minute") or 0)
            local_period = (
                _detect_period(m_baje.group("period").lower())
                if m_baje.group("period")
                else _detect_period(low)
            )
            h24, is_ambig = _apply_period(h, local_period)
            time_24h = f"{h24:02d}:{mi:02d}"
            spans.append(m_baje.group(0))
            if is_ambig:
                needs_confirmation = True
                ambiguity_reason = ambiguity_reason or "ambiguous_am_pm"
                confidence = max(confidence, 0.72)
            else:
                confidence = max(confidence, 0.92)

    # 2c. 24-hour HH:MM ("19:00", "08:30")
    if time_24h is None:
        m_24 = _TIME_24H_RE.search(ascii_text)
        if m_24:
            h = int(m_24.group(1))
            mi = int(m_24.group(2))
            if h >= 13 or h == 0:
                time_24h = f"{h:02d}:{mi:02d}"
                spans.append(m_24.group(0))
                confidence = max(confidence, 0.95)
            else:
                local_period = _detect_period(low)
                h24, is_ambig = _apply_period(h, local_period)
                time_24h = f"{h24:02d}:{mi:02d}"
                spans.append(m_24.group(0))
                if is_ambig:
                    needs_confirmation = True
                    ambiguity_reason = ambiguity_reason or "ambiguous_am_pm"
                    confidence = max(confidence, 0.75)
                else:
                    confidence = max(confidence, 0.92)

    iso_value: str | None = None
    if date_iso and time_24h:
        iso_value = f"{date_iso}T{time_24h}:00+05:30"
    elif date_iso:
        iso_value = date_iso

    return NormalizedDateTime(
        date_iso=date_iso,
        time_24h=time_24h,
        iso_value=iso_value,
        confidence=round(confidence, 2),
        needs_confirmation=needs_confirmation,
        ambiguity_reason=ambiguity_reason,
        source_span=" ".join(spans) if spans else None,
    )
