from __future__ import annotations

import re
from .tokens import Transcript

from rapidfuzz import fuzz, process

MUMBAI_LOCALITIES: list[str] = [
    "Andheri",
    "Andheri Station",
    "Andheri East",
    "Andheri West",
    "Bandra",
    "Bandra Station",
    "Bandra Kurla Complex",
    "BKC",
    "Dadar",
    "Dadar Station",
    "Dadar TT",
    "Borivali",
    "Borivali Station",
    "Kandivali",
    "Malad",
    "Goregaon",
    "Jogeshwari",
    "Vile Parle",
    "Santacruz",
    "Khar",
    "Mahim",
    "Matunga",
    "Sion",
    "Kurla",
    "Kurla Station",
    "Ghatkopar",
    "Vikhroli",
    "Kanjurmarg",
    "Bhandup",
    "Mulund",
    "Thane",
    "Thane Station",
    "Mira Road",
    "Bhayandar",
    "Vasai",
    "Virar",
    "Powai",
    "Chembur",
    "Wadala",
    "Parel",
    "Lower Parel",
    "Worli",
    "Byculla",
    "CSMT",
    "Churchgate",
    "Colaba",
    "Marine Drive",
    "Navi Mumbai",
    "Vashi",
    "Nerul",
    "Belapur",
    "Kharghar",
    "Panvel",
    "Airoli",
    "Kalyan",
    "Kalyan Station",
    "Dombivli",
    "Dombivli Station",
    "Ulhasnagar",
    "Ambernath",
    "Badlapur",
    "Kalwa",
    "Mumbra",
    "Ghodbunder Road",
    "Majiwada",
    "Viviana Mall",
    "Chembur Station",
    "Sion Circle",
    "Bandra-Worli Sea Link",
    "JVLR",
    "Saki Naka",
    "Marol",
    "Chakala",
    "Oshiwara",
    "Lokhandwala",
    "Versova",
    "Juhu",
    "Juhu Beach",
    "Fort",
    "Nariman Point",
    "Grant Road",
    "Mumbai Central",
    "Elphinstone",
    "Prabhadevi",
    "Chinchpokli",
    "Currey Road",
    "Sewri",
    "Mankhurd",
    "Govandi",
    "Koparkhairane",
    "Turbhe",
    "Sanpada",
    "Seawoods",
    "CBD Belapur",
    "Kamothe",
    "Kalamboli",
    "Taloja",
    "Pune",
    "Pune Station",
    "Hinjewadi",
    "Hinjewadi Phase 1",
    "Hinjewadi Phase 2",
    "Wakad",
    "Wakad Bridge",
    "Baner",
    "Aundh",
    "Kothrud",
    "Shivajinagar",
    "Deccan",
    "Swargate",
    "Hadapsar",
    "Kharadi",
    "Viman Nagar",
    "Kalyani Nagar",
    "Koregaon Park",
    "Pimpri",
    "Chinchwad",
    "Katraj",
    "Magarpatta",
    "Nashik Road",
    "Koramangala",
    "Western Express Highway",
    "Eastern Express Highway",
    "SV Road",
    "Link Road",
]

# Common ASR mis-transcriptions in Indian English / Hinglish / Marathi speech
_ASR_REPLACEMENTS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"(?i)\b(\d{1,2})\s*(?:baja|bajay|budge|budget)\b"), r"\1 baje"),
    (re.compile(r"(?i)\b(?:you\s*pi\s*eye|u\s*p\s*i|yu\s*pi\s*ai)\b"), "UPI"),
    (re.compile(r"(?i)\b(?:o\s*t\s*p|oh\s*tee\s*pee)\b"), "OTP"),
    (re.compile(r"(?i)\b(?:e\s*m\s*i|ee\s*em\s*eye)\b"), "EMI"),
    (re.compile(r"(?i)\b(?:k\s*y\s*c|kay\s*why\s*see)\b"), "KYC"),
    (re.compile(r"(?i)\b(?:f\s*i\s*r|eff\s*eye\s*are)\b"), "FIR"),
    (re.compile(r"(?i)\b(?:k\s*f\s*s)\b"), "KFS"),
    (re.compile(r"(?i)\b(?:u\s*t\s*r)\b"), "UTR"),
    (re.compile(r"(?i)\b(?:i\s*f\s*s\s*c)\b"), "IFSC"),
    (re.compile(r"(?i)\b(?:any\s+desk)\b"), "AnyDesk"),
    (re.compile(r"(?i)\b(?:team\s+viewer)\b"), "TeamViewer"),
    (re.compile(r"(?i)\b(?:pay\s+tm)\b"), "Paytm"),
    (re.compile(r"(?i)\b(?:zo\s+mato)\b"), "Zomato"),
    (re.compile(r"(?i)\b(?:swi\s+ggy)\b"), "Swiggy"),
    (re.compile(r"(?i)\b(?:blin\s+kit)\b"), "Blinkit"),
    (re.compile(r"(?i)\b(?:nineteen\s+thirty)\b"), "1930"),
    (re.compile(r"(?i)\b(?:queue\s*are|cue\s*are|q\s*r)\s*(?:code)?\b"), "QR code"),
    (re.compile(r"(?i)\b(?:panch\s*so|paanch\s*so|panch\s*saw)\b"), "paanch sau"),
    (re.compile(r"(?i)\b(?:do\s*hajar|do\s*hazar|doh\s*hazaar)\b"), "do hazaar"),
    (re.compile(r"(?i)\b(?:dai\s*hajar|dhai\s*hajar|die\s*hazaar)\b"), "dhai hazaar"),
    (re.compile(r"(?i)\b(?:ek\s*hajar|ek\s*hazar)\b"), "ek hazaar"),
    (re.compile(r"(?i)\b(?:andery|andhery|anderi|andharee)\b"), "Andheri"),
    (re.compile(r"(?i)\b(?:bandhra|bandara)\b"), "Bandra"),
    (re.compile(r"(?i)\b(?:daddar|dadhar)\b"), "Dadar"),
    (re.compile(r"(?i)\b(?:borivli|boriwali|borevali)\b"), "Borivali"),
    (re.compile(r"(?i)\b(?:koorla|kurlah)\b"), "Kurla"),
    (re.compile(r"(?i)\b(?:ghatkopur|ghatkopper)\b"), "Ghatkopar"),
    (re.compile(r"(?i)\b(?:thanay|thana)\b"), "Thane"),
    (re.compile(r"(?i)\b(?:maladh|mallaad)\b"), "Malad"),
    (re.compile(r"(?i)\b(?:goragaon|goregav)\b"), "Goregaon"),
    (re.compile(r"(?i)\b(?:meera\s*road)\b"), "Mira Road"),
]

# Devanagari Mumbai locality map
_DEVA_LOCALITIES: dict[str, str] = {
    "अंधेरी": "Andheri",
    "बांद्रा": "Bandra",
    "वांद्रे": "Bandra",
    "दादर": "Dadar",
    "बोरीवली": "Borivali",
    "कुर्ला": "Kurla",
    "घाटकोपर": "Ghatkopar",
    "ठाणे": "Thane",
    "थाने": "Thane",
    "पवई": "Powai",
    "मलाड": "Malad",
    "गोरेगांव": "Goregaon",
    "गोरेगाव": "Goregaon",
    "कांदिवली": "Kandivali",
    "वाशी": "Vashi",
    "पनवेल": "Panvel",
    "चेंबूर": "Chembur",
    "मीरा रोड": "Mira Road",
    "कल्याण": "Kalyan",
    "डोंबिवली": "Dombivli",
    "पुणे": "Pune",
    "हिंजवडी": "Hinjewadi",
    "वाकड": "Wakad",
    "शिवाजीनगर": "Shivajinagar",
    "कोथरूड": "Kothrud",
    "नासिक": "Nashik Road",
    "नाशिक": "Nashik Road",
    "भायंदर": "Bhayandar",
    "वसई": "Vasai",
    "विरार": "Virar",
    "नेरुळ": "Nerul",
    "खारघर": "Kharghar",
    "ऐरोली": "Airoli",
    "माटुंगा": "Matunga",
    "सायन": "Sion",
    "परळ": "Parel",
    "वरळी": "Worli",
    "कोलाबा": "Colaba",
    "चर्चगेट": "Churchgate",
}


def postprocess_asr_text(text: str) -> str:
    """Fix common Hinglish/Marathi ASR errors for times, finance acronyms, amounts, and Mumbai localities."""
    if not text:
        return text
    out = Transcript(text).text
    for pattern, repl in _ASR_REPLACEMENTS:
        out = pattern.sub(repl, out)
    # Collapse duplicate spaces
    out = re.sub(r"\s+", " ", out).strip()
    return out


def match_mumbai_locality(text: str, *, threshold: float = 84.0) -> tuple[str, str] | None:
    """Find a Mumbai locality in text (Devanagari or fuzzy Latin). Returns (canonical, source_span)."""
    if not text:
        return None

    # 1. Exact Devanagari match
    for deva, canonical in _DEVA_LOCALITIES.items():
        if deva in text:
            if "स्टेशन" in text or "station" in text.lower():
                station_name = f"{canonical} Station"
                if station_name in MUMBAI_LOCALITIES:
                    return station_name, deva
            return canonical, deva

    # 2. Exact case-insensitive substring match (prefer longest, e.g. "Andheri Station" over "Andheri")
    low = text.lower()
    for loc in sorted(MUMBAI_LOCALITIES, key=len, reverse=True):
        idx = low.find(loc.lower())
        if idx != -1:
            return loc, text[idx : idx + len(loc)]

    # 3. Fuzzy match over 1-2 word windows (only words >= 5 chars to avoid false hits)
    words = re.findall(r"[A-Za-z]+", text)
    candidates: list[str] = []
    for i, w in enumerate(words):
        if len(w) >= 5:
            candidates.append(w)
        if i + 1 < len(words) and len(w) >= 4:
            candidates.append(f"{w} {words[i + 1]}")

    best_loc: str | None = None
    best_span: str | None = None
    best_score = 0.0
    for cand in candidates:
        res = process.extractOne(cand, MUMBAI_LOCALITIES, scorer=fuzz.ratio)
        if res and res[1] >= threshold and res[1] > best_score:
            best_score = float(res[1])
            best_loc = str(res[0])
            best_span = cand

    if best_loc and best_span:
        return best_loc, best_span
    return None
