"""Resolve where an incident occurred, distinct from other places in a report."""
import re
from . import ner

EVENT = re.compile(r"sideswip|went down|lost control|tipp?ed|toppled|bumped|rammed|knocked|"
                   r"tumble|happened|took place|takkar|balance|टकर|संतुलन|तोल|ठेस|धडक|चोट लगी", re.I)
PREFIX = re.compile(r"\b(?:near|outside|opposite|behind|beside|beyond|past|at|on|in|by|next to|under|around|across from)\s+(?:the\s+)?",re.I)
POST = re.compile(r"\s+(?:ke (?:paas|pas|samne|saamne|bahar|nazdeek)|par|pe|mein|me|se paas)\b|"
                  r"\s+(?:के पास|के सामने|के बाहर|के नज़दीक|पर|में|येथे|इथे|येथील)|"
                  r"\s*(?:च्या जवळ|च्या समोर|च्या बाहेर|जवळ|पाशी|समोर|मध्ये|वरती|वर|येथे)(?=\s|$|,)", re.I)
STOP = re.compile(r"\s+(?:when|while|during|and|then|around|at|near|on|in|after|before|where|as|"
                  r"outside|by|yesterday|today|last|this|my|i|we|a|an|the|was|got|with|from|to|"
                  r"bike|scooter|delivery|riding|meri|mera|mujhe|se|ka)\b|[;:]",re.I)
LEAD = re.compile(r"^.*(?:\b(?:at|near|in|from|kal|aaj|main|mai|mein|ko|baje|phir|pe|par|yesterday|today|am|pm|"
                  r"raat|subah|shaam|dopahar|bike|scooter|accident)\b|"
                  r"कल|आज|मैं|मुझे|फिर|को|बजे|सुबह|दोपहर|रात|शाम|मी|मला|काल|रोजी|वाजता|सकाळी|रात्री|दुपारी|नंतर|अपघात|बाइक|गाडी|हादसा)\s+",re.I)
OTHER = re.compile(r"\b(?:hospital|clinic|garage|treatment|treat(?:ed)?|repair|live|living|reside|"
                   r"home|route|heading|between|towards?|travelling|going|bound|from|to|se|tak)\b|"
                   r"अस्पताल|हॉस्पिटल|इलाज|उपचार|गैरेज|गॅरेज|रहता|राहतो|घर|\bghar\b|से |जा रहा|जात हो|वरून|हून",re.I)
BAD = re.compile(r"\b(?:me|my|we|they|i|it|there|here|was|is|am|delivery|speed|way|work|"
                 r"riding|driver|car|taxi|truck|bus|auto|foot|wrist|elbow|back|pain|mainly|"
                 r"treatment|garage|repair|clinic|hospital|se|aur|or|and|between|to|from)\b|"
                 r"बाइक|स्कूटर|मुझे|माझ|मेरी|गाडी|हाथ|पैर|हात|पाय|दर्द|दुख|या |किंवा|से ",re.I)
ALTERNATIVES = re.compile(r"\b(?:or|ya)\b| या | किंवा ",re.I)


def resolve(text, spans, old, target, place, uncertain):
    candidates = {}
    def add(value, weight):
        value = value.strip(" ,:-")
        if (len(value) < 2 or value not in text or BAD.search(value) or
                not place(value) or ner.MEDICAL.search(value)):
            return
        support = any(len(s) >= 2 and s in value for s in spans)
        score = weight + int(support) + int(value == old)
        candidates[value] = max(score, candidates.get(value, 0))

    for part in re.split(r"[।!?;\n]|\.(?!\d)", text):
        part = part.strip()
        if not part or uncertain(part) or part+"?" in text:
            continue
        event = ner.INCIDENT.search(part) or EVENT.search(part)
        if not event and OTHER.search(part):
            continue
        if not event and target != "location" and not old:
            continue
        if ALTERNATIVES.search(part) and (POST.search(part) or PREFIX.search(part) or target == "location"):
            return None, True
        for anchor in PREFIX.finditer(part):
            tail = part[anchor.end():]
            value = STOP.split(tail,1)[0].rstrip(",")
            if "," in value and not re.fullmatch(r"[^,]+,\s*[A-Z][a-z]+(?: [A-Z][a-z]+)?",value):
                value = value.split(",")[0]
            value = POST.split(value,1)[0]
            if re.search(r"(?:live|reside|treated|hospital|clinic|garage|repair)\s*$",part[:anchor.start()],re.I):
                continue
            add(value, 5)
        for anchor in POST.finditer(part):
            head = part[:anchor.start()].rsplit(",",1)[-1].strip()
            value = LEAD.sub("",head)
            add(value,5)
        if not OTHER.search(part):
            if old and old in part:
                add(old, 3)
            for span in spans:
                if span in part:
                    add(POST.split(span,1)[0], 3)
    if not candidates:
        return None, False
    best = max(candidates, key=candidates.get)
    ambiguous = any(v != best and v not in best and best not in v and
                    (score == candidates[best] or score >= 5 and candidates[best] >= 5)
                    for v,score in candidates.items())
    return (None, True) if ambiguous else (best, False)
