from __future__ import annotations

import re

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_LATIN_RE = re.compile(r"[A-Za-z]")

# Distinctive Marathi Devanagari words / suffixes (including ळ)
_MARATHI_DEVA_MARKERS = {
    "आहे",
    "आणि",
    "किंवा",
    "नका",
    "सांगू",
    "लागेल",
    "करा",
    "वर",
    "माझ्या",
    "तुमच्या",
    "कापले",
    "आहेत",
    "नाही",
    "माझी",
    "माझा",
    "माझे",
    "मला",
    "तुम्ही",
    "तुमचे",
    "झाली",
    "झाले",
    "झाला",
    "केले",
    "केली",
    "केला",
    "होते",
    "होती",
    "होता",
    "वाजता",
    "संध्याकाळी",
    "दुपारी",
    "सकाळी",
    "रात्री",
    "परवा",
    "काल",
    "जवळ",
    "रुपये",
    "पैसे",
    "खात्यातून",
    "कर्ज",
    "हप्ता",
    "अपघात",
    "घसरली",
    "फसवणूक",
    "पंधराशे",
    "साडेतीन",
    "दीड",
    "अडीच",
    "सव्वा",
    "पावणे",
    "किती",
    "कसे",
}

_HINDI_DEVA_MARKERS = {
    "है",
    "हैं",
    "नहीं",
    "मेरी",
    "मेरा",
    "मेरे",
    "मुझे",
    "आप",
    "आपका",
    "हुई",
    "हुआ",
    "हुए",
    "किया",
    "किये",
    "गई",
    "गया",
    "गये",
    "बजे",
    "शाम",
    "दोपहर",
    "सुबह",
    "रात",
    "परसों",
    "पास",
    "खाते",
    "क़र्ज़",
    "किस्त",
    "दुर्घटना",
    "धोखाधड़ी",
    "फिसल",
    "कितने",
    "कैसे",
}

_ROMANIZED_MARATHI_MARKERS = {
    "aahe",
    "ahe",
    "majhe",
    "parvangishivay",
    "kaple",
    "gele",
    "aahet",
    "nahi",
    "majha",
    "majhi",
    "mazha",
    "mazhi",
    "mala",
    "tumhi",
    "tumche",
    "zhala",
    "zhali",
    "zale",
    "zali",
    "kela",
    "keli",
    "hota",
    "hoti",
    "hote",
    "vajta",
    "wajta",
    "sandhyakali",
    "sakali",
    "dupari",
    "parva",
    "javal",
    "khatyatun",
    "hapta",
    "apghat",
    "ghasarli",
    "fasavnuk",
    "kiti",
    "kasa",
    "kashi",
    "bharu",
    "shaken",
    "madhe",
    "madhun",
    "karaycha",
}

_HINGLISH_MARKERS = {
    "hai",
    "hain",
    "nahi",
    "nhi",
    "mera",
    "meri",
    "mere",
    "mujhe",
    "aap",
    "apna",
    "kya",
    "kitni",
    "lagegi",
    "batao",
    "aur",
    "kaise",
    "kitna",
    "kitne",
    "kab",
    "kal",
    "aaj",
    "parso",
    "shaam",
    "subah",
    "dopahar",
    "raat",
    "baje",
    "paas",
    "mein",
    "se",
    "ko",
    "ka",
    "ki",
    "ke",
    "ho",
    "gayi",
    "gaya",
    "gaye",
    "hua",
    "hui",
    "kar",
    "karna",
    "kiya",
    "paise",
    "rupaye",
    "rupees",
    "hafte",
    "din",
    "kam",
    "jyada",
    "bhar",
    "paunga",
    "agar",
    "toh",
    "to",
    "par",
    "lekin",
    "kyunki",
    "dhoka",
    "nikla",
    "kat",
    "toot",
    "chot",
    "haath",
    "pair",
    "wapas",
    "pehli",
    "samjhao",
    "pata",
    "chala",
    "bheja",
    "diya",
    "liya",
    "maine",
    "humne",
    "unhone",
}


def normalize_lang_code(lang: str | None) -> str:
    """Normalize language hint into one of en, hi, mr, hinglish, romanized_mr."""
    if not lang:
        return "hinglish"
    low = lang.strip().lower().replace("_", "-")
    if low in ("en", "en-in", "english"):
        return "en"
    if low in ("hi", "hi-in", "hindi"):
        return "hi"
    if low in ("mr", "mr-in", "marathi"):
        return "mr"
    if low in ("hinglish", "hi-en", "en-hi", "hi-latn"):
        return "hinglish"
    if low in ("romanized-mr", "romanized_mr", "mr-latn", "minglish"):
        return "romanized_mr"
    return "hinglish"


def detect_language(text: str) -> str:
    """Detect script & language: en, hi, mr, hinglish, or romanized_mr."""
    if not text or not text.strip():
        return "hinglish"

    deva_chars = len(_DEVANAGARI_RE.findall(text))
    latin_chars = len(_LATIN_RE.findall(text))
    tokens = re.findall(r"[\u0900-\u097F]+|[A-Za-z]+", text.lower())

    if deva_chars > 0 and deva_chars >= latin_chars * 0.4:
        # Primarily Devanagari -> distinguish Marathi vs Hindi
        if "ळ" in text:
            return "mr"
        mr_hits = sum(1 for t in tokens if t in _MARATHI_DEVA_MARKERS)
        hi_hits = sum(1 for t in tokens if t in _HINDI_DEVA_MARKERS)
        if mr_hits > hi_hits:
            return "mr"
        return "hi"

    # Latin script -> distinguish romanized_mr vs hinglish vs en
    roman_mr_hits = sum(1 for t in tokens if t in _ROMANIZED_MARATHI_MARKERS)
    hinglish_hits = sum(1 for t in tokens if t in _HINGLISH_MARKERS)

    # Strong Marathi-exclusive markers beat shared words like "nahi"
    mr_exclusive = sum(1 for t in tokens if t in (_ROMANIZED_MARATHI_MARKERS - {"nahi", "kal"}))
    if mr_exclusive >= 2 or (mr_exclusive >= 1 and roman_mr_hits > hinglish_hits):
        return "romanized_mr"
    if hinglish_hits >= 2 or (hinglish_hits == 1 and len(tokens) <= 5):
        return "hinglish"
    if deva_chars > 0:
        # Code-mixed Latin + few Devanagari tokens
        return "hinglish"
    return "en"
