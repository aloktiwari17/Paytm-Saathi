"""Owner-scoped educational sessions pinned to fictional KFS disclosures."""
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from . import store, context_tools
from .ai.loan.whatif import relation
from .auth import Owner, guard
from .insurance import IST
from .ai.lang.tokens import Transcript
from .ai.loan.teachback import generate_teachback_questions, grade_teachback_t1_deterministic
from .ai.loan.whatif import (
    format_whatif_explanation,
    parse_whatif_w1_rules,
    simulate_combined_whatif_deterministic,
)
from .ai.schemas.loan import WhatIfParams

router = APIRouter(tags=["Loan comprehension"])
Language = Literal["en", "hi", "mr", "hinglish"]


def now():
    return datetime.now(IST)


def say(lang, en, hi, mr, mixed):
    return {"en": en, "hi": hi, "mr": mr, "hinglish": mixed}[lang]


def catalog():
    # Version changes when the annual demo fixtures roll over. Existing sessions
    # retain an immutable disclosure and remain available as historical records.
    today = now()
    year = today.year if (today.month, today.day) < (1, 10) else today.year + 1
    offers = {}
    for key, complete in (("rider", True), ("partial", False)):
        schedule = [
            {"date": f"{year}-{month:02d}-10", "amount_paise": 270000}
            for month in range(1, 5)
        ] if complete else []
        version = f"{year}.1"
        terms = dict(
            lender_name="Saathi Demo A" if complete else "Saathi Demo B",
            principal_paise=1080000 if complete else 800000,
            apr_pct=0 if complete else None,
            processing_fee_paise=0 if complete else None,
            total_interest_paise=0 if complete else None,
            total_repayment_paise=1080000 if complete else None,
            first_due_date=schedule[0]["date"] if complete else None,
            emi_paise=270000 if complete else None,
            schedule=schedule or None, late_fee_paise=None, cooling_off_days=None,
        )
        source = f"KFS-{key}-{version}"
        offers[key] = dict(
            id=key, tenant="demo", version=version, currency="INR", simulation=True,
            issued_at=datetime(year-1, 1, 10, tzinfo=IST).isoformat(),
            expires_at=datetime(year, 1, 10, tzinfo=IST).isoformat(),
            source_id=source, source_url=f"/api/v1/offers/{key}?version={version}",
            sources={k: f"{source}#{k}" if v is not None else None for k,v in terms.items()},
            can_simulate=complete, **terms,
        )
    return offers


def active(key, version=None):
    offer = catalog().get(key)
    if offer is None:
        raise HTTPException(404, "Unknown offer")
    if version is not None and offer["version"] != version:
        raise HTTPException(409, "Offer version changed")
    if not datetime.fromisoformat(offer["issued_at"]) <= now() < datetime.fromisoformat(offer["expires_at"]):
        raise HTTPException(410, "Offer expired")
    if offer["can_simulate"]:
        schedule = offer["schedule"]
        if (not schedule or offer["first_due_date"] != schedule[0]["date"]
                or any(i["amount_paise"] != offer["emi_paise"] for i in schedule)
                or sum(i["amount_paise"] for i in schedule) != offer["total_repayment_paise"]
                or offer["principal_paise"] + offer["total_interest_paise"] != offer["total_repayment_paise"]):
            raise HTTPException(409, "Unreconciled terms")
    return offer


@router.get("/offers")
def offers(owner: Owner):
    return {"items": [active(k) for k in catalog()]}


@router.get("/offers/{offer_id}")
def disclosure(offer_id: str, owner: Owner, version: str | None = None):
    return active(offer_id, version)


class Start(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID
    offer_id: str
    version: str
    language: Language


from .ai.schemas.loan import BalanceInputs
from .ai.loan.cashflow import plan_for, MissingPlan


class Action(BalanceInputs):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    action: Literal["explain","scenario","confirm","teach_back","answer","finish","recall"]
    revision: int = Field(ge=1)
    text: str = Field(default="", max_length=1500)
    confirmed: bool = False
    use_history: bool = False
    profile_revision: int | None = None
    uncertain: bool = False
    source: Literal["typed","reviewed_voice"] = "typed"


def summary(doc):
    o = doc["offer"]
    lang = doc["language"]
    title = say(lang,"Demo loan","डेमो ऋण","डेमो कर्ज","Demo loan")
    if not o["can_simulate"]:
        return f"{title} • {o['source_id']}\n" + say(
            lang,"Total and dates not verified. Request the complete KFS.",
            "कुल और तारीख की पुष्टि नहीं हुई। पूरी KFS माँगें।",
            "एकूण रक्कम आणि तारखा पडताळलेल्या नाहीत. पूर्ण KFS मागा.",
            "Total aur dates verify nahi hue. Puri KFS maangein.")
    total = o["total_repayment_paise"] // 100
    emi = o["emi_paise"] // 100
    due = o["first_due_date"]
    count = len(o["schedule"])
    detail = say(lang,
        f"Repay ₹{total:,} in {count} monthly payments of ₹{emi:,}. First payment due {due}.",
        f"कुल ₹{total:,}, ₹{emi:,} की {count} मासिक किस्तें। पहली तारीख {due}।",
        f"एकूण ₹{total:,}, ₹{emi:,} चे {count} मासिक हप्ते. पहिली तारीख {due}.",
        f"Total ₹{total:,}, ₹{emi:,} ki {count} monthly EMI. Pehli due date {due}.")
    lines = [f"{title} • {o['source_id']}", detail]
    if doc.get("scenario") and (doc["scenario"].get("plan") or {}).get("version")!=2:
        lines.append(say(lang,"Confirm a new balance and schedule before recalculating.",
            "फिर गणना के लिए वर्तमान राशि और कार्य दिवस जाँचें।","शिल्लक व कामाचे दिवस पुन्हा तपासा.",
            "Current balance aur workdays phir confirm karein."))
    elif doc.get("result") or doc.get("alternatives"):
        lines.append(doc["explanation"])
    return "\n".join(lines)


def move(doc, state, action):
    stamp = now().isoformat()
    doc.update(state=state, updated_at=stamp, revision=doc["revision"]+1)
    doc["events"].append(dict(state=state,action=action,at=stamp,revision=doc["revision"]))
    doc["summary"] = summary(doc)
    return doc


@router.post("/loans")
def start(body: Start, owner: Owner):
    offer = active(body.offer_id,body.version)
    stamp = now().isoformat()
    doc = dict(id=str(body.request_id),language=body.language,offer=offer,simulation=True,
               created_at=stamp,events=[],revision=0,assessments=[],result=None,scenario=None)
    try:
        return store.put(owner,"loan",move(doc,"offer","start"))
    except ValueError:
        existing = store.get(owner,"loan",doc["id"])
        if existing["offer"] != offer or existing["language"] != body.language:
            raise HTTPException(409,"Session already used") from None
        return view(existing)


@router.get("/loans")
def history(owner: Owner):
    return {"items": [view(d) for d in store.list_docs(owner,"loan")], "verified_at": now().isoformat()}


@router.get("/loans/{session_id}")
@router.get("/loans/{session_id}/summary")
def read(session_id: UUID, owner: Owner):
    return view(store.get(owner,"loan",str(session_id)))


def proposal(body, lang, owner, conn, offer):
    guard(body.text)
    text = Transcript(body.text).text
    mode = relation(text)
    if mode=="ambiguous":
        raise HTTPException(422,"Separate alternative scenarios from combined changes")
    scenarios = parse_whatif_w1_rules(text,lang)
    if not text or not scenarios or any(s.needs_clarification for s in scenarios) or (mode=="alternatives" and len(scenarios)<2):
        raise HTTPException(422,"Clarify change in income")
    observed=now()
    snapshot=None
    if body.uncertain:
        raise HTTPException(422,"transcript")
    if body.use_history:
        snapshot=context_tools.loan_context(conn,owner,offer,observed.date())
        if body.profile_revision!=snapshot["profile_revision"]:
            raise HTTPException(409,"Refresh the income snapshot")
    try:
        plan=plan_for(body,observed,offer["first_due_date"])
        if snapshot:
            plan["estimate_source"]=("synthetic_example" if snapshot["source"]=="synthetic_sample"
                                     else "history_assisted")
        # Validate all branches before saving a review. Never expose a result until confirmed.
        simulate_combined_whatif_deterministic(scenarios,upcoming_emi_paise=offer["emi_paise"],
                                              plan=plan,alternatives=mode=="alternatives")
    except MissingPlan as exc:
        raise HTTPException(422,str(exc)) from None
    return dict(source=body.source,relation=mode,plan=plan,
                changes=[s.model_dump() for s in scenarios],confirmed=False,context=snapshot)


def calculate(s,offer,lang):
    changes=[WhatIfParams(**raw) for raw in s["changes"]]
    try:
        results,combined=simulate_combined_whatif_deterministic(changes,
            upcoming_emi_paise=offer["emi_paise"],plan=s["plan"],alternatives=s["relation"]=="alternatives")
    except MissingPlan as exc:
        raise HTTPException(422,str(exc)) from None
    if s.get("relation")=="alternatives":
        return None,[r.model_dump() for r in results],"\n".join(
            f"{i}. "+format_whatif_explanation([r],lang,None) for i,r in enumerate(results,1))
    return (combined or results[0]).model_dump(),[],format_whatif_explanation(results,lang,combined)


def recall_due(doc):
    return (doc["state"]=="summary" and doc["offer"]["can_simulate"] and doc.get("recall_after")
            and now()>=datetime.fromisoformat(doc["recall_after"])
            and not any(a["kind"]=="recall" for a in doc["assessments"]))


def view(doc):
    if doc["state"] in ("teach_back","assessed"):
        # Hide the disclosure while the rider answers. Feedback is visible only
        # after the first response has been saved, even on reload.
        return dict(id=doc["id"],language=doc["language"],state=doc["state"],
                    revision=doc["revision"],question=doc["question"],simulation=True,
                    assessments=doc["assessments"],outcome=doc.get("outcome","unassessed"),
                    offer={"can_simulate":True},scenario=None)
    if not recall_due(doc):
        if doc.get("scenario") and (doc["scenario"].get("plan") or {}).get("version")!=2:
            # Retain the historical record, but do not return obsolete numbers as current.
            return dict(doc,scenario={"changes":[],"plan":None},result=None,alternatives=[],explanation=None,
                        summary=summary(doc),requires_balance_review=True)
        return doc
    return dict(id=doc["id"],language=doc["language"],state="recall",revision=doc["revision"],
                question=doc["question"],simulation=True)


def transition(doc, body, owner, conn):
    offer, lang, state = doc["offer"], doc["language"], doc["state"]
    action = body.action
    if body.revision != doc["revision"]:
        raise HTTPException(409,"Stale revision")
    if action != "recall" and active(offer["id"],offer["version"]) != offer:
        raise HTTPException(409, "Disclosure changed")
    if action == "explain" and state == "offer":
        return move(doc,"explain",action)
    if action == "finish" and (state == "assessed" or (state == "explain" and not offer["can_simulate"])):
        if offer["can_simulate"]:
            doc["recall_after"] = (now()+timedelta(days=7)).isoformat()
        return move(doc,"summary",action)
    if not offer["can_simulate"]:
        raise HTTPException(409, "Missing verified terms")
    if action == "scenario" and state in ("explain","review","scenario"):
        doc.update(scenario=proposal(body,lang,owner,conn,offer),result=None,alternatives=[])
        plan=doc["scenario"]["plan"]
        plan["snapshot_revision"]=doc["revision"]+1
        conn.exec_driver_sql("INSERT INTO loan_balance_snapshots "
            "(owner,session_id,revision,balance_as_of,current_balance_paise) VALUES (?,?,?,?,?)",
            (owner,doc["id"],plan["snapshot_revision"],plan["balance_as_of"],plan["current_balance_paise"]))
        doc.pop("explanation",None)
        return move(doc,"review",action)
    if action == "confirm" and state == "review" and body.confirmed:
        if set(BalanceInputs.model_fields).intersection(body.model_fields_set) or body.text:
            raise HTTPException(409,"Edit and review assumptions before confirmation")
        s = doc["scenario"]
        plan=s.get("plan")
        if (not plan or plan.get("version")!=2 or plan["due_date"]!=offer["first_due_date"]
                or datetime.fromisoformat(plan["balance_as_of"]).date()!=now().date()):
            raise HTTPException(409,"Review the balance and remaining days again")
        stored=conn.exec_driver_sql("SELECT current_balance_paise,balance_as_of FROM loan_balance_snapshots "
            "WHERE owner=? AND session_id=? AND revision=?",
            (owner,doc["id"],plan["snapshot_revision"])).first()
        if not stored or tuple(stored)!=(plan["current_balance_paise"],plan["balance_as_of"]):
            raise HTTPException(409,"Confirm the current balance again")
        snapshot=s.get("context")
        if snapshot and (snapshot["as_of"]!=now().date().isoformat() or
                         snapshot["profile_revision"]!=context_tools.profile(conn,owner)["revision"]):
            raise HTTPException(409,"Recalculate with current income history")
        s.update(confirmed=True,confirmed_at=now().isoformat(),confirmed_revision=body.revision)
        doc["result"],doc["alternatives"],doc["explanation"]=calculate(s,offer,lang)
        return move(doc,"scenario",action)
    question, items = generate_teachback_questions(offer,lang)
    if action == "teach_back" and state in ("explain","scenario"):
        if doc.get("scenario") and (doc["scenario"].get("plan") or {}).get("version")!=2:
            raise HTTPException(409,"Review legacy balance assumptions first")
        doc["question"] = question
        doc["outcome"]="awaiting_first_answer"
        return move(doc,"teach_back",action)
    recall = action == "recall" and state=="summary" and now() >= datetime.fromisoformat(doc["recall_after"])
    if (action=="answer" and state in ("teach_back","assessed")) or recall:
        if body.uncertain:
            raise HTTPException(422,"Review the transcript before grading")
        if not body.confirmed or not body.text:
            raise HTTPException(422,"Confirm your answer")
        guard(body.text)
        if recall and any(a["kind"]=="recall" for a in doc["assessments"]):
            raise HTTPException(409,"Recall recorded")
        results = grade_teachback_t1_deterministic(Transcript(body.text).text,items,lang,now_ist=now())
        outcome = ("understood" if results and all(r.status=="correct" for r in results)
                   else "uncertain" if any(r.status=="unclear" for r in results)
                   else "partial" if any(r.status=="correct" for r in results) else "misunderstood")
        doc["outcome"]=outcome
        doc["assessments"].append(dict(outcome=outcome,authoritative=True,kind="recall" if recall else ("retry" if doc["assessments"] else "first"),
            at=now().isoformat(),source=body.source,version=offer["version"],
            correct=outcome=="understood",results=[r.model_dump() for r in results]))
        return move(doc,"summary" if recall else "assessed",action)
    raise HTTPException(409,"Invalid loan transition")


@router.post("/loans/{session_id}")
def act(session_id: UUID, body: Action, owner: Owner):
    return view(store.update(owner,"loan",str(session_id),
                      lambda d,conn: transition(d,body,owner,conn),with_connection=True))
