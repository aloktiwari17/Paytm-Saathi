from __future__ import annotations

import re
from dataclasses import dataclass

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


@dataclass
class NormalizedAmount:
    amount_paise: int
    source_span: str
    confidence: float = 0.95


# Base number words in English, Hinglish, Hindi Devanagari, and Marathi Devanagari
_UNITS: dict[str, float] = {
    # English
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
    "half": 0.5,
    # Hinglish / Romanized Marathi
    "ek": 1,
    "do": 2,
    "don": 2,
    "teen": 3,
    "tin": 3,
    "char": 4,
    "chaar": 4,
    "panch": 5,
    "paanch": 5,
    "chhe": 6,
    "che": 6,
    "saha": 6,
    "saat": 7,
    "sat": 7,
    "aath": 8,
    "ath": 8,
    "nau": 9,
    "nav": 9,
    "das": 10,
    "daha": 10,
    "gyarah": 11,
    "akra": 11,
    "barah": 12,
    "bara": 12,
    "terah": 13,
    "tera": 13,
    "chaudah": 14,
    "chauda": 14,
    "pandrah": 15,
    "pandra": 15,
    "solah": 16,
    "sola": 16,
    "satrah": 17,
    "satra": 17,
    "atharah": 18,
    "athra": 18,
    "unnis": 19,
    "ekonis": 19,
    "bees": 20,
    "vis": 20,
    "pachis": 25,
    "pachchis": 25,
    "panchvis": 25,
    "tees": 30,
    "tis": 30,
    "paintis": 35,
    "chalis": 40,
    "chaalis": 40,
    "paintalis": 45,
    "pachas": 50,
    "pachaas": 50,
    "pannas": 50,
    "saath": 60,
    "sath": 60,
    "sattar": 70,
    "pachhattar": 75,
    "assi": 80,
    "nabbe": 90,
    "navvad": 90,
    "dedh": 1.5,
    "deedh": 1.5,
    "did": 1.5,
    "dhai": 2.5,
    "adhaai": 2.5,
    "adich": 2.5,
    # Hindi & Marathi Devanagari
    "एक": 1,
    "दो": 2,
    "दोन": 2,
    "तीन": 3,
    "चार": 4,
    "पांच": 5,
    "पाँच": 5,
    "पाच": 5,
    "छह": 6,
    "छे": 6,
    "सहा": 6,
    "सात": 7,
    "आठ": 8,
    "नौ": 9,
    "नऊ": 9,
    "दस": 10,
    "दहा": 10,
    "ग्यारह": 11,
    "अकरा": 11,
    "बारह": 12,
    "बारा": 12,
    "तेरह": 13,
    "तेरा": 13,
    "चौदह": 14,
    "चौदा": 14,
    "पंद्रह": 15,
    "पंधरा": 15,
    "सोलह": 16,
    "सोळा": 16,
    "सत्रह": 17,
    "सतरा": 17,
    "अठारह": 18,
    "अठरा": 18,
    "उन्नीस": 19,
    "बीस": 20,
    "वीस": 20,
    "पच्चीस": 25,
    "पंचवीस": 25,
    "तीस": 30,
    "चालीस": 40,
    "चाळीस": 40,
    "पचास": 50,
    "पन्नास": 50,
    "साठ": 60,
    "सत्तर": 70,
    "पचहत्तर": 75,
    "अस्सी": 80,
    "नब्बे": 90,
    "डेढ़": 1.5,
    "डेढ": 1.5,
    "दीड": 1.5,
    "ढाई": 2.5,
    "अडीच": 2.5,
}

# Compound Marathi/Hindi hundred words ("पंधराशे" = 1500, "बाराशे" = 1200, "साडेतीन" = 3.5)
_COMPOUND_WORDS: dict[str, float] = {
    "अकराशे": 1100,
    "बाराशे": 1200,
    "तेराशे": 1300,
    "चौदाशे": 1400,
    "पंधराशे": 1500,
    "सोळाशे": 1600,
    "सतराशे": 1700,
    "अठराशे": 1800,
    "एकोणीसशे": 1900,
    "अडीचशे": 250,
    "दीडशे": 150,
    "पाचशे": 500,
    "दोनशे": 200,
    "तीनशे": 300,
    "चारशे": 400,
    "सहाशे": 600,
    "सातशे": 700,
    "आठशे": 800,
    "नऊशे": 900,
    "pandhrashe": 1500,
    "barashe": 1200,
    "pachshe": 500,
    "donshe": 200,
    "teenshe": 300,
    "charshe": 400,
    "saatshe": 700,
    "athshe": 800,
    "साडेतीन": 3.5,
    "साडेचार": 4.5,
    "साडेपाच": 5.5,
    "साडेसहा": 6.5,
    "साडेसात": 7.5,
    "साडेआठ": 8.5,
    "साडेनऊ": 9.5,
    "साडेदहा": 10.5,
    "साढ़ेतीन": 3.5,
    "साढ़ेचार": 4.5,
    "साढ़ेपांच": 5.5,
    "sadheteen": 3.5,
    "sadeteen": 3.5,
    "sadechar": 4.5,
    "sadepanch": 5.5,
    "सव्वा": 1.25,
    "सवा": 1.25,
    "sava": 1.25,
    "savva": 1.25,
    "पावणे": 0.75,
    "पौने": 0.75,
    "paune": 0.75,
    "pavne": 0.75,
}

_FRACTION_PREFIXES: dict[str, float] = {
    "sadhe": 0.5,
    "saadhe": 0.5,
    "sade": 0.5,
    "साढ़े": 0.5,
    "साडे": 0.5,
    "sava": 0.25,
    "savva": 0.25,
    "सवा": 0.25,
    "सव्वा": 0.25,
    "paune": -0.25,
    "pavne": -0.25,
    "पौने": -0.25,
    "पावणे": -0.25,
}

_SCALES: dict[str, float] = {
    "hundred": 100,
    "sau": 100,
    "sow": 100,
    "she": 100,
    "सौ": 100,
    "शे": 100,
    "thousand": 1000,
    "hazaar": 1000,
    "hazar": 1000,
    "hajar": 1000,
    "हज़ार": 1000,
    "हजार": 1000,
    "k": 1000,
    "lakh": 100000,
    "lac": 100000,
    "lakhs": 100000,
    "लाख": 100000,
    "crore": 10000000,
    "crores": 10000000,
    "करोड़": 10000000,
    "कोटी": 10000000,
}

# Numeric currency / shorthand regex (supports ₹2,700/-, Rs 2700, 2.5k, 1.5 lakh, २५०० रुपये)
_NUMERIC_AMOUNT_RE = re.compile(
    r"(?i)"
    r"(?P<prefix>(?:₹|rs\.?|inr)\s*)?"
    r"(?P<num>[0-9०-९]{1,3}(?:,[0-9०-९]{2,3})+(?:\.[0-9०-९]+)?|[0-9०-९]+(?:\.[0-9०-९]+)?)"
    r"\s*(?P<scale>k\b|thousand|hazaar|hazar|hajar|हज़ार|हजार|lakh|lac|lakhs|लाख|crore|crores|करोड़|कोटी)?"
    r"\s*(?P<suffix>/-|rupees?|rupaye|rupaiye|rs\.?|inr|रुपये|रुपए|₹)?"
)


def parse_number_words(text: str) -> float | None:
    """Parse spoken/written Hindi, Marathi, Hinglish, or English number words to a float."""
    if not text or not text.strip():
        return None
    norm = text.translate(DEVANAGARI_DIGITS).lower().strip()
    tokens = re.findall(r"[\u0900-\u097F]+|[a-z]+|[0-9]+(?:\.[0-9]+)?", norm)
    if not tokens:
        return None

    total = 0.0
    current = 0.0
    found_any = False
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        # Pure numeric token
        if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", tok):
            current += float(tok)
            found_any = True
            i += 1
            continue

        # Fractional prefix followed by number ("sadhe teen" -> 3.5, "sava do" -> 2.25, "paune char" -> 3.75)
        if tok in _FRACTION_PREFIXES and i + 1 < len(tokens):
            nxt = tokens[i + 1]
            nxt_val: float | None = None
            if nxt in _UNITS:
                nxt_val = _UNITS[nxt]
            elif re.fullmatch(r"[0-9]+", nxt):
                nxt_val = float(nxt)
            if nxt_val is not None:
                delta = _FRACTION_PREFIXES[tok]
                current += nxt_val + delta
                found_any = True
                i += 2
                continue
            elif nxt in _SCALES:
                # e.g., "sava lakh" -> 1.25 * 100000, "paune hazaar" -> 0.75 * 1000
                base = 1.0 + _FRACTION_PREFIXES[tok]
                total += base * _SCALES[nxt]
                found_any = True
                i += 2
                continue

        if tok in _COMPOUND_WORDS:
            val = _COMPOUND_WORDS[tok]
            if val >= 100:
                total += val
            else:
                current += val
            found_any = True
            i += 1
            continue

        if tok in _UNITS:
            current += _UNITS[tok]
            found_any = True
            i += 1
            continue

        if tok in _SCALES:
            scale = _SCALES[tok]
            if current == 0.0:
                current = 1.0
            if scale == 100:
                current *= scale
            else:
                total += current * scale
                current = 0.0
            found_any = True
            i += 1
            continue

        i += 1

    if not found_any:
        return None
    return total + current


def extract_all_amounts_paise(text: str) -> list[NormalizedAmount]:
    """Extract all monetary amounts from text in integer paise with source spans."""
    if not text:
        return []

    results: list[NormalizedAmount] = []
    seen_spans: list[tuple[int, int]] = []

    def _overlaps(start: int, end: int) -> bool:
        return any(not (end <= s or start >= e) for s, e in seen_spans)

    # 1. Numeric amounts with currency markers, k/lakh/crore scales, or explicit currency suffixes
    for m in _NUMERIC_AMOUNT_RE.finditer(text):
        prefix = m.group("prefix") or ""
        scale_raw = (m.group("scale") or "").lower()
        suffix = m.group("suffix") or ""
        num_str = m.group("num").translate(DEVANAGARI_DIGITS).replace(",", "")

        # Skip phone numbers, years, times ("7 baje"), percentages ("20%")
        after = text[m.end() : m.end() + 12].lower()
        before = text[max(0, m.start() - 8) : m.start()].lower()
        if re.match(
            r"^\s*(?:%|percent|baje|बजे|वाजता|am\b|pm\b|din|days|months|mahine|hafte|weeks|saal|years)",
            after,
        ):
            if not prefix and not suffix:
                continue
        if (
            re.search(r"(?:otp|pin|aadhaar|card|phone|mobile|call|dial)\s*$", before)
            and not prefix
            and not suffix
        ):
            continue

        # Require either currency prefix/suffix, scale (k/lakh/hazaar), or comma-formatted/3+ digit number in money context
        has_money_signal = bool(prefix or suffix or scale_raw)
        if not has_money_signal:
            continue

        try:
            val = float(num_str)
        except ValueError:
            continue
        if scale_raw in _SCALES:
            val *= _SCALES[scale_raw]
        if val <= 0:
            continue

        span_text = m.group(0).strip()
        if not _overlaps(m.start(), m.end()):
            seen_spans.append((m.start(), m.end()))
            results.append(
                NormalizedAmount(
                    amount_paise=int(round(val * 100)),
                    source_span=span_text,
                    confidence=0.98 if (prefix or suffix) else 0.92,
                )
            )

    # 2. Spoken/written number-word sequences (e.g., "paanch sau", "dhai hazaar", "साडेतीन हजार", "पंधराशे")
    word_vocab = (
        set(_UNITS.keys())
        | set(_COMPOUND_WORDS.keys())
        | set(_FRACTION_PREFIXES.keys())
        | set(_SCALES.keys())
    )
    token_matches = list(re.finditer(r"[\u0900-\u097F]+|[A-Za-z]+", text))
    idx = 0
    while idx < len(token_matches):
        tok_low = token_matches[idx].group(0).lower()
        if tok_low not in word_vocab or tok_low == "k":
            idx += 1
            continue
        start_idx = idx
        end_idx = idx
        has_scale_or_compound = tok_low in _SCALES or tok_low in _COMPOUND_WORDS
        while end_idx + 1 < len(token_matches):
            gap = text[token_matches[end_idx].end() : token_matches[end_idx + 1].start()]
            nxt_low = token_matches[end_idx + 1].group(0).lower()
            if (
                gap.strip() in ("", "-", "aur", "and", "आणि", "और")
                and nxt_low in word_vocab
                and nxt_low != "k"
            ):
                if nxt_low in _SCALES or nxt_low in _COMPOUND_WORDS:
                    has_scale_or_compound = True
                end_idx += 1
            else:
                break

        span_start = token_matches[start_idx].start()
        span_end = token_matches[end_idx].end()
        span_text = text[span_start:span_end]
        after = text[span_end : span_end + 15].lower()

        # Check if followed by currency word or has scale/compound (>= 10)
        is_currency_followed = bool(
            re.match(r"^\s*(?:rupees?|rupaye|rupaiye|rs\.?|रुपये|रुपए|पैसे|paise)", after)
        )
        is_time_or_days = bool(
            re.match(r"^\s*(?:baje|बजे|वाजता|din|days|mahine|months|hafte|weeks|saal|years)", after)
        )
        if not is_time_or_days and not _overlaps(span_start, span_end):
            parsed = parse_number_words(span_text)
            if (
                parsed is not None
                and parsed > 0
                and (has_scale_or_compound or is_currency_followed or parsed >= 50)
            ):
                seen_spans.append((span_start, span_end))
                results.append(
                    NormalizedAmount(
                        amount_paise=int(round(parsed * 100)),
                        source_span=span_text,
                        confidence=0.92
                        if (has_scale_or_compound or is_currency_followed)
                        else 0.85,
                    )
                )
        idx = end_idx + 1

    return results


def parse_amount_to_paise(text: str) -> NormalizedAmount | None:
    """Parse a single amount string (or first amount in text) to integer paise."""
    if not text or not text.strip():
        return None
    amounts = extract_all_amounts_paise(text)
    if amounts:
        return amounts[0]
    # Fallback for bare numeric string like "2700" or "2,700.50" or "२७००"
    cleaned = text.strip().translate(DEVANAGARI_DIGITS).replace(",", "")
    if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", cleaned):
        return NormalizedAmount(
            amount_paise=int(round(float(cleaned) * 100)),
            source_span=text.strip(),
            confidence=0.90,
        )
    # Fallback for pure word number like "pachas"
    val = parse_number_words(text)
    if val is not None and val > 0:
        return NormalizedAmount(
            amount_paise=int(round(val * 100)),
            source_span=text.strip(),
            confidence=0.88,
        )
    return None
