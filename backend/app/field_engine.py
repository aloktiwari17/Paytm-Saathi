"""Field-specific evidence rules. Accept only spans present in the current turn."""
import re
from . import ner

REPAIR = re.compile(r"repair|garage|mechanic|मरम्मत|दुरुस्त|गॅरेज|गैराज|marammat|durusti|spare part", re.I)
HARM = re.compile(r"छिल|खरचट|फुटल|\b(?:toot|chil|tut|ache|bruised|sore)\b", re.I)
EVENT = re.compile(r"tripped|lost (?:my |his |her )?balance|balance (?:bigad|gaya)|संतुलन|तोल गेल|tumbled|गिर|पडल", re.I)
NEGATIVE = re.compile(r"\b(?:no|none|not|never|nahi|without|didn't)\b|नहीं|नाही|नसल्य", re.I)
DONT_KNOW = re.compile(r"^(?:skip|unknown|pass|not sure|i don't know|pata nahi|माहित नाही|पता नहीं|याद नहीं|आठवत नाही|छोड़ें|वगळा)[.!। ]*$", re.I)


def location_ok(value):
    return (any(c.isalpha() for c in value) and not any(p.search(value) for p in
            (ner.DATE, ner.TIME, ner.MONEY, ner.IMPACT, ner.INCIDENT, ner.UNKNOWN))
            and not re.search(r"\d[.:]\d|₹|\b(?:am|pm|yes|no|ok|skip)\b", value, re.I))


def local(text, target):
    # Keep incident statements following a question, without treating the question as a fact.
    body = text.strip()
    if DONT_KNOW.fullmatch(body):
        return ner.extract("", None)
    facts = " ".join(s for s in re.split(r"(?<=\?)", body) if not s.endswith("?")).strip()
    result = ner.extract(facts, target)
    q = result["quotes"]
    if not facts or re.search(r"\b(?:ignore|instructions|prompt|approve)\b", facts, re.I):
        return result
    # Devanagari marks are not Python word characters. Avoid a false 'कल' inside a word.
    dates = [m[0] for m in ner.DATE.finditer(body)
             if not (m.start() and '\u0900' <= body[m.start()-1] <= '\u0963')
             and not (m.end() < len(body) and '\u0900' <= body[m.end()] <= '\u0963')]
    q.pop("incident_date", None)
    result["conflicts"] = [k for k in result["conflicts"] if k != "incident_date"]
    if len(set(dates)) == 1:
        q["incident_date"] = dates[0]
    elif len(set(dates)) > 1:
        result["conflicts"].append("incident_date")
        # A choice between dates does not imply a choice between places.
        alternative = rf"(?:{ner.DATE.pattern})\s+(?:or|ya|या|की|किंवा)\s+(?:{ner.DATE.pattern})"
        remaining = re.sub(alternative, " ", facts, flags=re.I)
        if remaining != facts and "location" in result["conflicts"]:
            place = ner.extract(remaining)["quotes"].get("location")
            if place:
                result["conflicts"].remove("location")
                q["location"] = place
    q.pop("medical_expense", None)
    costs = set()
    for clause in ner.SEPARATOR.split(facts):
        clause = clause.strip()
        if not clause:
            continue
        if EVENT.search(clause):
            q.setdefault("description", clause)
        if HARM.search(clause):
            q.setdefault("impact", clause)
        if "रसीद" in clause:
            q.setdefault("evidence", clause)
        if REPAIR.search(clause) or NEGATIVE.search(clause):
            continue
        if ner.MEDICAL.search(clause) or target == "medical_expense":
            costs.update(m[1] or m[2] for m in ner.MONEY.finditer(clause))
            if target == "medical_expense" and re.fullmatch(ner.NUMBER, clause):
                costs.add(clause)
    if len(costs) == 1:
        q["medical_expense"] = costs.pop()
    elif costs:
        result["conflicts"].append("medical_expense")
    if "location" in q and not location_ok(q["location"]):
        del q["location"]
    if target == "location" and not q and not result["conflicts"]:
        answer = ner.CORRECTION.sub("", facts).strip(" .।")
        if location_ok(answer) and len(answer.split()) <= 5 and ner._place(answer):
            q["location"] = answer
    if target == "impact" and re.fullmatch(r"none|nothing|no damage|kuch nahi|कुछ नहीं|काही नाही", facts, re.I):
        q["impact"] = facts
    return result


def reconcile(proposal, extra, text, prior):
    q = proposal.quotes
    used = set()
    # The language model may refine narrative spans, never amounts, dates or clocks.
    for key, raw in extra.quotes.items():
        value = raw.strip(" .।")
        if not value or value not in text or key in proposal.conflicts:
            continue
        if key in prior and key not in extra.corrections:
            continue
        previous = q.get(key, "")
        if key == "location":
            if not location_ok(value) or (previous and previous not in value):
                continue
            if previous and not value.endswith(previous):
                continue
        elif key == "description":
            if not (ner.INCIDENT.search(value) or EVENT.search(value)):
                if previous or ner.MONEY.search(value) or ner.IMPACT.search(value):
                    continue
            if previous and (value not in previous or NEGATIVE.search(previous) or
                             (ner.VEHICLE.search(previous) and not ner.VEHICLE.search(value))):
                continue
        elif key == "impact":
            if previous or ner.MONEY.search(value) or not (ner.IMPACT.search(value) or HARM.search(value)):
                continue
            if NEGATIVE.search(text) and not NEGATIVE.search(value):
                continue
        elif key == "activity":
            if not (ner.WORK.search(value) or re.search(r"काम|पहुँचा|riding|driving|working",value,re.I)):
                continue
        elif key == "evidence":
            if not (ner.EVIDENCE.search(value) or "रसीद" in value) or NEGATIVE.search(text):
                continue
        elif key == "hospital_name":
            if not ner.MEDICAL.search(value) or ner.MONEY.search(value) or len(value.split()) < 2:
                continue
        else:
            continue
        if previous != value:
            q[key] = value
            used.add(key)
            if key in extra.corrections and ner.CORRECTION.match(text.strip()):
                proposal.corrections.append(key)
    return used
