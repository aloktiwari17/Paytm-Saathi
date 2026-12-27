"""Owner-scoped simulated support queue. Every transition runs under BEGIN IMMEDIATE."""
import json
import asyncio
import logging
import re
from hashlib import sha256
from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import UUID, uuid4
from sqlalchemy.exc import OperationalError

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from . import store, context_tools, decisions
from .ai.fraud.emergency import detect_emergency, get_emergency_guidance
from .auth import Owner
from .ai.routes.fraud import assess_incident
from .ai.schemas.fraud import FraudAnalyzeRequest
from .ai.lang.numbers import parse_amount_to_paise
from .ai.fraud.complaint_extract import (
    extract_complaint_c1_rules, generate_complaint_next_question,
    REQUIRED_COMPLAINT_FIELDS,
)
from .ai.safety.redact import redact_sensitive_text
from .insurance import IST

router = APIRouter(prefix="/tickets", tags=["Simulated support"])


class Report(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    request_id: UUID
    text: str = Field(min_length=4, max_length=3000)
    language: Literal["hi","mr","en","hinglish"]
    resolution: Literal["investigate","refund","correct"] = "investigate"


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: int = Field(ge=1)
    action: Literal["confirm","advance","resolve","accept","reopen","guidance_seen"]
    confirmed: bool = False
    timeout: bool = False


class Edit(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    revision: int = Field(ge=1)
    text: str | None = Field(None, min_length=4, max_length=3000)
    resolution: Literal["investigate", "refund", "correct"] | None = None
    answer: str | None = Field(None, min_length=1, max_length=500)
    skip: bool = False


def now():
    return datetime.now(timezone.utc)


def move(doc, state, at):
    doc["revision"] += 1
    doc["state"] = state
    doc["events"].append(dict(state=state, at=at.isoformat(),revision=doc["revision"]))
    doc["outcome"]="simulated_closure" if state=="resolved" else "open"
    doc["verified_resolution"]=False
    doc["verified_at"] = now().isoformat()
    doc["next_step"] = NEXT[state][LANGS.index(doc["language"])]
    if state=="review" and doc.get("next_question"):
        doc["next_step"]=doc["next_question"]
    if state != "review":
        doc.update(next_field=None, next_question=None)
    if doc.get("reference"):
        doc["receipt"] = receipt(doc)


def refresh(doc, at):
    if "next_step" not in doc:
        doc.update(read_doc(json.dumps(doc)))
    if doc["state"] == "acknowledged" and at >= datetime.fromisoformat(doc["deadline"]):
        move(doc, "escalated", at)


def save(conn, owner, doc):
    decisions.record(conn,owner,"ticket",doc)
    conn.exec_driver_sql("UPDATE tickets SET body=? WHERE owner=? AND id=?",
                         (json.dumps(doc,ensure_ascii=False),owner,doc["id"]))


def escalate_due():
    at = now()
    with store._transaction(write=True) as conn:
        rows = conn.exec_driver_sql(
            "SELECT owner,body FROM tickets WHERE json_extract(body,'$.state')='acknowledged' "
            "AND json_extract(body,'$.deadline') <= ?", (at.isoformat(),)
        ).all()
        for row in rows:
            doc = read_doc(row.body)
            refresh(doc, at)
            save(conn, row.owner, doc)


async def monitor():
    while True:
        await asyncio.sleep(60)
        try:
            await asyncio.to_thread(escalate_due)
        except OperationalError:
            logging.getLogger(__name__).warning("Ticket database busy, retrying next minute")


LANGS = ("en", "hi", "mr", "hinglish")
NEXT = {
    "review": ("Review details and confirm the simulation.", "जानकारी जाँचकर डेमो की पुष्टि करें।", "तपशील तपासून डेमोची पुष्टी करा.", "Details check karke demo confirm karein."),
    "pending_ack": ("Receipt pending. Retry this submission.", "रसीद बाकी है। इसी शिकायत को फिर भेजें।", "पावती प्रलंबित आहे. हीच तक्रार पुन्हा पाठवा.", "Receipt pending hai. Isi request ko retry karein."),
    "acknowledged": ("Track this reference for a support update.", "अपडेट के लिए यह संदर्भ देखें।", "अद्यतनासाठी हा संदर्भ तपासा.", "Update ke liye ye reference check karein."),
    "escalated": ("Track the senior team's response here.", "वरिष्ठ टीम का जवाब यहाँ देखें।", "वरिष्ठ टीमचा प्रतिसाद येथे तपासा.", "Senior team ka reply yahan dekhein."),
    "resolution_proposed": ("Review the simulated response.", "डेमो जवाब जाँचें।", "डेमो उत्तर तपासा.", "Demo reply check karein."),
    "resolved": ("Demo closed. Keep your receipt.", "डेमो समाप्त। रसीद रखें।", "डेमो पूर्ण. पावती जतन करा.", "Demo complete. Receipt rakhein."),
}


def requirements(doc):
    category = doc.get("category")
    if category=="ATTEMPTED_SCAM" and not doc.get("money_lost"):
        return ["incident_type","channel","incident_date","user_initiated_payment"]
    if category=="ORDINARY_PAYMENT_DISPUTE":
        return ["incident_type","payment_mode","incident_date","amount_paise"]
    if category=="UNAUTHORIZED_TRANSACTION":
        return ["incident_type","amount_paise","incident_date","payment_mode","user_initiated_payment"]
    return REQUIRED_COMPLAINT_FIELDS


def safety(doc, text):
    signal=detect_emergency(text)
    if signal.emergency:
        doc.update(emergency=True,guidance_state="display_required",
                   emergency_guidance=get_emergency_guidance(doc["language"]).model_dump(mode="json"))
    return signal.emergency


def question(doc):
    fields = doc["fields"]
    missing = [k for k in requirements(doc) if fields.get(k) in (None, "")]
    pending = [k for k in missing if k not in doc["skipped"]]
    doc.update(intake="awaiting_details" if pending else "review_with_skips" if missing else "complete",
               can_confirm=not pending,required_fields=requirements(doc))
    doc.update(missing_fields=missing, next_field=pending[0] if pending else None,
               next_question=generate_complaint_next_question(pending[:1], doc["language"]),
               amount_paise=fields.get("amount_paise"), date=fields.get("incident_date"),
               time=fields.get("incident_time"), masked_transaction_ref=fields.get("masked_transaction_ref"))


def read_doc(raw):
    """Hydrate legacy tickets without changing their original events or revision."""
    doc = json.loads(raw)
    events = {event["state"]: event["at"] for event in doc["events"]}
    doc.setdefault("verified_at", doc["events"][-1]["at"])
    doc.setdefault("next_step", NEXT[doc["state"]][LANGS.index(doc["language"])])
    if doc.get("reference"):
        doc.setdefault("submitted_at", events.get("pending_ack"))
        doc.setdefault("acknowledged_at", events.get("acknowledged"))
        doc.setdefault("confirmed_revision", 1)
        doc.setdefault("receipt", receipt(doc))
    if doc["state"] == "review" and "fields" not in doc:
        doc.update(fields=dict(amount_paise=doc.get("amount_paise"), incident_date=doc.get("date"),
                               incident_time=doc.get("time"), masked_transaction_ref=doc.get("masked_transaction_ref")),
                   skipped=[])
    if doc["state"]=="review":
        question(doc)
        doc["next_step"]=doc["next_question"] or NEXT["review"][LANGS.index(doc["language"])]
    return doc


def receipt(doc):
    result = {k:doc[k] for k in ("reference","submitted_at","acknowledged_at","deadline",
                                    "queue","next_step","confirmed_revision")}
    return dict(result, status=doc["state"], simulation=True)


def safe_text(raw):
    text = redact_sensitive_text(raw).text
    text = re.sub(r"(?i)(\b(?:utr|rrn|txn|ref(?:erence)?)\s*(?:no\.?|id)?\s*[:#-]?\s*)[a-z0-9-]{5,}", lambda m:m[1]+"****"+m[0][-4:], text)
    text = re.sub(r"[\w.+-]+@[\w.-]+", "[masked]", text)
    text = re.sub(r"\d{9,}", lambda m:"****"+m[0][-4:], text)
    if re.search(r"(?i)(?:password|passcode|पासवर्ड)\s*(?:is|:|=)\s*\S|(?:otp|pin|cvv|ओटीपी|पिन)\s*(?:is|:|=|है)?\s*(?:\d[ -]?){3,}", text):
        raise HTTPException(422, "Remove credentials")
    return text


def initial_key(text, resolution, language):
    return sha256(json.dumps([text, resolution, language], ensure_ascii=False).encode()).hexdigest()


def existing(conn, owner, key, digest=None):
    raw = conn.exec_driver_sql("SELECT body FROM tickets WHERE owner=? AND id=?", (owner, str(key))).scalar()
    if raw is None:
        if digest is None:
            raise HTTPException(404,"Unknown ticket")
        return None
    doc = read_doc(raw)
    if digest and doc.get("initial_key", initial_key(doc["narrative"], doc["resolution"], doc["language"])) != digest:
        raise HTTPException(409, "Request already used")
    return doc


async def analyze(request, doc, text):
    # The same typed assessment used by the checker. Never hold a write lock across inference.
    result = await assess_incident(FraudAnalyzeRequest(text=text, language=doc["language"]),
                                   request.app.state.fraud_context)
    urgent=bool(doc.get("emergency") or result.emergency)
    if urgent:
        doc.setdefault("guidance_state","display_required")
        doc["emergency_guidance"]=get_emergency_guidance(doc["language"]).model_dump(mode="json")
    doc.update(category=result.incident_category.value, emergency=urgent,money_lost=result.money_already_lost,
               risk="HIGH_RISK" if urgent else result.risk_tier.value, approach=result.meta.approach,
               recommended_actions=result.recommended_actions, degraded=result.meta.degraded)


def extract(text):
    form = extract_complaint_c1_rules(text, now_ist=now().astimezone(IST))
    keys = REQUIRED_COMPLAINT_FIELDS + ["incident_time", "masked_transaction_ref"]
    return {k:getattr(form,k).value for k in keys if getattr(form,k).value is not None}


async def set_narrative(request, doc, raw):
    safety(doc,raw)
    doc.update(narrative=safe_text(raw), skipped=[], fields=extract(redact_sensitive_text(raw).text))
    await analyze(request, doc, raw)
    if doc["category"] != "AMBIGUOUS":
        doc["fields"].setdefault("incident_type", doc["category"])
    question(doc)


@router.post("")
async def prepare(report: Report, owner: Owner, request: Request):
    key = str(report.request_id)
    digest = initial_key(safe_text(report.text), report.resolution, report.language)
    with store._transaction(write=False) as conn:
        previous = existing(conn, owner, key, digest)
        if previous:
            return previous
    doc = dict(id=key, language=report.language, resolution=report.resolution, initial_key=digest,
               events=[], revision=0, simulation=True)
    with store._transaction() as conn:
        doc["applicant"]=context_tools.applicant(conn,owner)
    await set_narrative(request, doc, report.text)
    move(doc, "review", now())
    with store._transaction(write=True) as conn:
        previous = existing(conn, owner, key, digest)
        if previous:
            return previous
        decisions.record(conn,owner,"ticket",doc)
        conn.exec_driver_sql("INSERT INTO tickets VALUES (?,?,?)",(owner,key,json.dumps(doc)))
    return doc


@router.get("/{ticket_id}")
def detail(ticket_id: UUID, owner: Owner):
    with store._transaction(write=True) as conn:
        doc = existing(conn, owner, ticket_id)
        at = now()
        refresh(doc, at)
        doc["verified_at"] = at.isoformat()
        save(conn,owner,doc)
        return doc


def check_edit(doc, revision):
    if doc["state"] != "review" or doc["revision"] != revision:
        raise HTTPException(409, "Refresh ticket before editing")


@router.patch("/{ticket_id}")
async def edit(ticket_id: UUID, body: Edit, owner: Owner, request: Request):
    with store._transaction(write=False) as conn:
        doc = existing(conn, owner, ticket_id)
        check_edit(doc, body.revision)
        doc.setdefault("initial_key", initial_key(doc["narrative"],doc["resolution"],doc["language"]))
    count = sum([body.text is not None, body.answer is not None, body.skip])
    if count > 1 or (not count and not body.resolution):
        raise HTTPException(422,"Choose one edit")
    if body.resolution:
        doc["resolution"] = body.resolution
    if body.text:
        await set_narrative(request, doc, body.text)
    elif body.skip or body.answer:
        target = doc.get("next_field")
        if not target:
            raise HTTPException(409, "No remaining question")
        if body.skip:
            doc["skipped"].append(target)
        else:
            emergency_now = safety(doc,body.answer)
            doc["question_interrupted"]=emergency_now
            answer = safe_text(body.answer)
            text = doc["narrative"] + "\n" + answer
            if len(text) > 3000:
                raise HTTPException(422, "Shorten narrative")
            updates = extract(answer)
            if target == "amount_paise" and target not in updates:
                amount = parse_amount_to_paise(answer)
                if amount and amount.amount_paise > 0:
                    updates[target] = amount.amount_paise
            if target == "user_initiated_payment":
                yesno = answer.strip(" .।").casefold()
                if yesno in ("yes","haan","ha","हाँ","हां","हो","no","nahi","नहीं","नाही"):
                    updates[target] = yesno in ("yes","haan","ha","हाँ","हां","हो")
            # Explicit edits replace the narrative. Follow-ups fill only missing slots.
            new = {k:v for k,v in updates.items() if doc["fields"].get(k) in (None, "")}
            if not emergency_now and not new and target != "incident_type":
                raise HTTPException(422, "Answer unclear. Retry or skip this field.")
            await analyze(request, doc, text)
            if target == "incident_type" and doc["category"] != "AMBIGUOUS":
                new.setdefault(target,doc["category"])
            if not new and not emergency_now:
                raise HTTPException(422, "Answer unclear. Retry or skip this field.")
            doc["narrative"] = text
            doc["fields"].update(new)
            if emergency_now:
                doc["question_interrupted"]=True
            if doc["category"]!="AMBIGUOUS":
                doc["fields"]["incident_type"]=doc["category"]
        question(doc)
    if body.resolution and not body.answer and not body.skip:
        question(doc)
    with store._transaction(write=True) as conn:
        check_edit(existing(conn,owner,ticket_id), body.revision)
        move(doc, "review", now())
        doc["events"][-1]["event"] = "skipped" if body.skip else "answered" if body.answer else "edited"
        save(conn,owner,doc)
        return doc


@router.get("")
def tickets(owner: Owner):
    with store._transaction(write=True) as conn:
        docs = [read_doc(row.body) for row in conn.exec_driver_sql(
            "SELECT body FROM tickets WHERE owner=? ORDER BY rowid DESC",(owner,))]
        at = now()
        for doc in docs:
            rev = doc["revision"]
            refresh(doc,at)
            if rev != doc["revision"]:
                save(conn,owner,doc)
        return dict(items=docs, verified_at=at.isoformat())


@router.post("/{ticket_id}")
def transition(ticket_id: UUID, action: Action, owner: Owner, response: Response):
    with store._transaction(write=True) as conn:
        doc = existing(conn, owner, ticket_id)
        submit = action.action == "confirm" and action.confirmed
        if action.timeout and not submit:
            raise HTTPException(422, "Only a confirmed submission can time out")
        if submit and doc.get("reference"):
            if action.revision not in (doc["confirmed_revision"],doc["revision"]):
                raise HTTPException(409,"Refresh ticket")
            return doc
        retry = (submit and doc["state"] == "pending_ack"
                 and action.revision == doc["confirmed_revision"])
        if action.revision != doc["revision"] and not retry:
            raise HTTPException(409,"Refresh ticket")
        at = max(now(),datetime.fromisoformat(doc["events"][-1]["at"]))
        refresh(doc,at)
        if action.action=="guidance_seen" and doc.get("emergency") and doc["state"]=="review":
            doc["guidance_state"]="acknowledged"
            move(doc,"review",at)
            doc["events"][-1]["event"]="guidance_seen"
        elif submit and doc["state"] in ("review", "pending_ack"):
            if doc["state"] == "review":
                question(doc)
                if not doc["can_confirm"]:
                    raise HTTPException(409,"Answer or explicitly skip outstanding questions")
                doc.update(confirmed_revision=action.revision, submitted_at=at.isoformat())
                move(doc,"pending_ack",at)
                decisions.record(conn,owner,"ticket",doc)
            if action.timeout:
                response.status_code = 202
            else:
                doc.update(reference="SIM-"+uuid4().hex[:12].upper(), queue="demo_support",
                           acknowledged_at=at.isoformat(), deadline=(at+timedelta(hours=1)).isoformat())
                move(doc,"acknowledged",at)
        elif action.action=="advance" and doc["state"] in ("acknowledged","escalated"):
            refresh(doc,datetime.fromisoformat(doc["deadline"]))
        elif action.action=="resolve" and doc["state"] in ("acknowledged","escalated"):
            doc["proposal"]={"source":"demo_support","at":at.isoformat(),"simulation":True,
                             "message":("Demo review finished. No recovery or refund verified.",
                                        "डेमो जाँच पूरी। वापसी की पुष्टि नहीं हुई।",
                                        "डेमो तपासणी पूर्ण. परताव्याची पुष्टी नाही.",
                                        "Demo review hua. Refund verify nahi hua.")[LANGS.index(doc["language"])]}
            move(doc,"resolution_proposed",at)
        elif action.action=="accept" and action.confirmed and doc["state"]=="resolution_proposed" and doc.get("proposal"):
            move(doc,"resolved",at)
        elif action.action=="reopen" and doc["state"] in ("resolved","resolution_proposed"):
            doc.pop("proposal",None)
            doc["deadline"]=(at+timedelta(hours=1)).isoformat()
            move(doc,"acknowledged",at)
            doc["events"][-1]["event"]="reopened"
        else:
            raise HTTPException(409,"Invalid ticket transition")
        save(conn,owner,doc)
        return doc
