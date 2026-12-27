"""Offline accident span proposals. All extracted values are original substrings.

The harness validates spans, normalizes dates and money, and resolves conflicts
against prior turns. These rules never infer a place, a diagnosis or a payment.
"""
import re


MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
DATE = re.compile(
    # Python's \w excludes Devanagari combining marks, including the virama in कल्याण.
    rf"(?<![\w\u0900-\u0903\u093a-\u094f\u0951-\u0957\u0962\u0963])(?:\d{{4}}-\d{{1,2}}-\d{{1,2}}|\d{{1,2}}[/-]\d{{1,2}}[/-]\d{{2,4}}|"
    rf"\d{{1,2}}\s+{MONTH}\s+\d{{4}}|{MONTH}\s+\d{{1,2}},?\s+\d{{4}}|"
    r"yesterday|today|kal|aaj|कल|काल|आज)(?![\w\u0900-\u0903\u093a-\u094f\u0951-\u0957\u0962\u0963])", re.I)
PART = r"(?:morning|evening|night|subah|shaam|sham|raat|सुबह|शाम|रात्री|रात|सकाळी|संध्याकाळी)"
TIME = re.compile(
    rf"(?<!\w)(?:{PART}\s+(?:at\s+)?\d{{1,2}}(?::\d{{2}})?(?:\s*(?:baje|बजे|वाजता))?|"
    r"\d{1,2}(?::\d{2})?\s*(?:am|pm|baje|बजे|वाजता)|\d{1,2}:\d{2})(?!\w)", re.I)
VEHICLE = re.compile(
    r"\b(?:motorbike|motorcycle|bike|bicycle|scooter|scooty|cycle|car|auto[- ]?rickshaw|truck|van|bus)\b|"
    r"मोटरसाइकिल|मोटरसायकल|बाईक|बाइक|स्कूटर|स्कूटी|सायकल|साइकिल|दुचाकी|गाड़ी|गाडी|ट्रक|रिक्षा|कार(?=\s|ने|ला|ची|$)", re.I)
INCIDENT = re.compile(
    r"\b(?:fell|fallen|fall|slip(?:ped)?|slid|skid(?:ded)?|crash(?:ed)?|collid(?:e|ed)|collision|"
    r"hit|struck|knocked|accident|tumbled|overturned|rear[- ]ended|gira|giri|gir|takra\w*|phisal\w*|fis[al]\w*|takkar)\b|"
    r"फिसल|गिर[ाीे]?|टकरा|टक्कर|दुर्घटना|एक्सीडेंट|अपघात|घसर|धडक|पडल|आदळ|ठोकर", re.I)
IMPACT = re.compile(
    r"\b(?:injur(?:y|ies|ed)|hurt|hurts|bruis\w*|pain\w*|fractur\w*|sprain\w*|bleeding|bled|"
    r"wound\w*|scrap\w*|scratch\w*|broken|broke|cut|damage\w*|unharmed|unhurt|swollen|"
    r"chot|dard|nuksan|nuksaan|kharoch|zakhm\w*)\b|"
    r"चोट|दर्द|जखम|ज़ख्म|जखमी|घायल|खरचट|दुखापत|दुखत|मार लाग|खून|रक्त|नुकसान|फ्रॅक्चर|टूट|तुटल|सूज|खरोंच", re.I)
EVIDENCE = re.compile(
    r"\b(?:photos?|photographs?|pictures?|videos?|receipts?|bills?|FIR|police report|prescription|discharge summary|x[- ]?ray)\b|"
    r"फोटो|पावती|पर्ची|वीडियो|व्हिडिओ|बिल|रिपोर्ट|अहवाल|एफआईआर", re.I)
WORK = re.compile(
    r"\b(?:delivering(?: (?:a |the |an )?(?:parcel|order|package|food))?|on duty|on (?:a )?delivery|"
    r"delivery(?: (?:karte|kar raha|kar rahi)(?: waqt| samay| tha| thi)?)?|picking up (?:a )?passenger)\b|"
    r"डिलीवरी(?: करते वक्त)?|डिलिव्हरी(?: करताना)?|डिलिवरी|पार्सल देताना", re.I)
MEDICAL = re.compile(r"\b(?:medical|hospital|clinic|doctor|treatment|medicine|ilaaj|ilaj)\b|अस्पताल|इलाज|उपचार|दवाखान|हॉस्पिटल|रुग्णालय|औषध", re.I)
NUMBER = r"\d+(?:,\d+)*(?:\.\d+)?"
MONEY = re.compile(
    rf"(?:₹|\bRs\.?|\bINR)\s*({NUMBER})|(?<![\d.,])({NUMBER})\s*(?:rupees|rupaye|rupe|रुपये|रुपए|rs\b|inr\b)", re.I)
SEPARATOR = re.compile(r"(?<!\d)[,.]|[,.](?!\d)|[।;!\n]|\s+(?:and|but|aur|lekin|और|लेकिन|आणि|पण|परंतु)\s+", re.I)
CORRECTION = re.compile(r"^(?:correction|actually|i meant|correct (?:date|time|location)|galti se|दरअसल|सुधार|दुरुस्ती|खरं तर|खरे तर)[\s:,-]+", re.I)
UNKNOWN = re.compile(r"(?:unknown|not sure|don't know|do not know|unsure|pata nahi|पता नहीं|माहित नाही|याद नहीं|आठवत नाही)", re.I)
PLACE_WORD = r"[a-zA-Z\u0900-\u0963][a-zA-Z\u0900-\u0963'-]*"
PLACE_START = re.compile(r"(?<!\w)(?:near|at|in|outside|opposite|location\s*[:=]|जवळ|पास)\s+(?:the\s+)?", re.I)
PLACE_END = re.compile(r"\s+(?:mein|me|pe|par|ke paas|ke pass|ke pas|में|पर|के पास|जवळ|येथे|इथे|मध्ये|वर)(?=\s|$)", re.I)
STOP = re.compile(
    r"^(?:a|the|my|our|i|we|was|were|while|on|around|near|at|in|during|from|to|of|with|when|"
    r"mera|meri|mere|main|mai|hum|mujhe|ko|hui|hua|huyi|mujhko|मेरा|मेरी|मुझे|मेरे|मैं|माझी|माझ्या|मला|मी|"
    r"को|हुआ|हुई|झाला|झाली|वाजता|बजे|baje|am|pm|rain|traffic|roadside|pothole|hospital|clinic|theft|"
    r"due|because|after|before|yesterday|today|is|again|where|it|that|there|please|need|help|claim|"
    r"wasn't|never|not|or|ya|या|किंवा|nahi|नहीं|नाही|correct|actually|while|ko|ka|ke|ki|time|waqt)$", re.I)


def _place(candidate):
    words = candidate.split()
    if not 1 <= len(words) <= 5 or not re.fullmatch(rf"{PLACE_WORD}(?:\s+{PLACE_WORD})*", candidate):
        return False
    if any(STOP.fullmatch(w) or re.fullmatch(PART, w, re.I) for w in words):
        return False
    return not any(p.search(candidate) for p in (DATE, TIME, VEHICLE, INCIDENT, IMPACT, WORK, UNKNOWN))


def _locations(clause):
    # Look right from an English preposition and left from an Indic postposition.
    for marker in PLACE_START.finditer(clause):
        tail = clause[marker.end():]
        match = re.match(rf"{PLACE_WORD}(?:\s+{PLACE_WORD}){{0,4}}", tail)
        if match:
            place = match[0]
            while place and not _place(place):
                parts = place.rsplit(None, 1)
                place = parts[0] if len(parts) > 1 else ""
            if place and not re.fullmatch(PART, place, re.I):
                yield place
    for marker in PLACE_END.finditer(clause):
        before = clause[:marker.start()]
        match = re.search(rf"{PLACE_WORD}(?:\s+{PLACE_WORD}){{0,4}}$", before)
        if match:
            place = match[0]
            while place and not _place(place):
                parts = place.split(None, 1)
                place = parts[1] if len(parts) > 1 else ""
            if place:
                yield place
    # Marathi locative inflections remain as spoken, e.g. पुण्यात.
    for match in re.finditer(r"(?<!\S)[\u0900-\u0963]{2,}(?:मध्ये|जवळ|ात|ावर)(?!\S)", clause):
        if match[0] not in ("अपघात", "हातात", "रस्त्यात", "रस्त्यावर", "कामात", "वेळात", "पावसात", "हातावर", "पायावर") and not MEDICAL.search(match[0]):
            yield match[0]


def extract(text: str, target: str | None = None) -> dict:
    """Propose exact spans. Multiple candidate dates, places or costs need review."""
    quotes, conflicts = {}, set()
    raw = text.strip()
    body = CORRECTION.sub("", raw).strip().rstrip(".।!")
    result = {"quotes": quotes, "conflicts": [], "corrections": []}
    if not body or "?" in body or re.search(r"\b(?:ignore|instructions|prompt|approve|password|otp|pin)\b", body, re.I):
        return result

    def choose(name, spans):
        choices = {s.casefold(): s for s in spans if s}
        if len(choices) > 1:
            conflicts.add(name)
        elif choices:
            quotes[name] = next(iter(choices.values()))

    choose("incident_date", (m[0] for m in DATE.finditer(body)))
    choose("incident_time", (m[0] for m in TIME.finditer(body)))
    clauses = [s.strip() for s in SEPARATOR.split(body) if s.strip()]
    places, expenses = [], []
    for clause in clauses:
        if INCIDENT.search(clause):
            quotes.setdefault("description", clause)
        if IMPACT.search(clause):
            quotes.setdefault("impact", clause)
        if EVIDENCE.search(clause):
            quotes.setdefault("evidence", clause)
        if task := WORK.search(clause):
            quotes.setdefault("activity", task[0])
        if not MEDICAL.search(clause) and (INCIDENT.search(clause) or not IMPACT.search(clause)):
            places.extend(_locations(clause))
        if MEDICAL.search(clause) or target == "medical_expense":
            expenses.extend(m[1] or m[2] for m in MONEY.finditer(clause))
    if (places or target == "location") and re.search(r"\s(?:or|ya|या|किंवा)\s", body, re.I):
        conflicts.add("location")
    else:
        choose("location", places)
    choose("vehicle_type", (m[0] for m in VEHICLE.finditer(body)))
    choose("medical_expense", expenses)
    if target == "medical_expense" and re.fullmatch(NUMBER, body):
        quotes["medical_expense"] = body
    if target == "location" and not quotes and not conflicts and _place(body):
        quotes["location"] = body
    if target == "impact" and re.fullmatch(r"no|nahi|नहीं|नाही", body, re.I):
        quotes["impact"] = body
    result["conflicts"] = sorted(conflicts)
    if CORRECTION.match(raw):
        result["corrections"] = sorted(quotes)
    return result
