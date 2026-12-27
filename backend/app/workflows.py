"""Owner-scoped case index. Domain engines remain authoritative for writes."""
import json
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter

from . import insurance, store, tickets, loans
from .auth import Owner

router = APIRouter(tags=["Case history"])
Kind = Literal["session", "claim", "loan", "ticket"]


def _project(kind, doc, updated, verified):
    reference = None
    if kind == "claim":
        state = doc["status"]
        reference = (doc.get("receipt") or {}).get("reference")
        route = "/insurance/claims/"
    elif kind == "ticket":
        state, reference = doc["state"], doc.get("reference")
        updated = doc["events"][-1]["at"]
        route = "/tickets/"
    elif kind == "loan":
        state = "recall" if loans.recall_due(doc) else doc["state"]
        route = "/loan/"
    else:
        state = doc.get("action", "ask_user")
        route = "/insurance/sessions/"
    return dict(kind=kind, id=doc["id"], state=state, revision=doc["revision"],
                reference=reference, updated_at=doc.get("updated_at") or updated,
                verified_at=verified, simulation=True, route=route + doc["id"])


@router.get("/cases")
def history(owner: Owner):
    # One snapshot across all modules, including any overdue incident state.
    with store._transaction(write=True) as conn:
        now = tickets.now()
        at = now.isoformat()
        docs = [(row.kind, json.loads(row.body), row.updated_at.replace(" ", "T")+"Z")
                for row in conn.exec_driver_sql(
                    "SELECT kind,body,updated_at FROM documents WHERE owner=? UNION ALL "
                    "SELECT kind,body,updated_at FROM loan_documents WHERE owner=?", (owner, owner))]
        linked = {}
        for kind, d, _ in docs:
            if kind == "claim":
                sid = d.get("session_id")
                linked[sid] = max(linked.get(sid, 0), d.get("source_revision") or 0)
        items = [_project(k, d, ts, at) for k, d, ts in docs
                 if k != "session" or (d["revision"] > linked.get(d["id"], 0) and d.get("messages"))]
        for row in conn.exec_driver_sql("SELECT body FROM tickets WHERE owner=?", (owner,)).all():
            doc = tickets.read_doc(row.body)
            revision = doc["revision"]
            tickets.refresh(doc, now)
            if revision != doc["revision"]:
                tickets.save(conn, owner, doc)
            items.append(_project("ticket", doc, None, at))
    items.sort(key=lambda item: (datetime.fromisoformat(item["updated_at"]).timestamp(),item["id"]),reverse=True)
    return dict(simulation=True, verified_at=at, items=items)


@router.get("/cases/{kind}/{case_id}")
def summary(kind: Kind, case_id: str, owner: Owner):
    # Return domain-specific summaries without raw speech, internal keys or model traces.
    if kind == "ticket":
        with store._transaction(write=True) as conn:
            raw = conn.exec_driver_sql("SELECT body FROM tickets WHERE owner=? AND id=?",
                                       (owner, case_id)).scalar()
            if not raw:
                raise KeyError(case_id)
            doc = tickets.read_doc(raw)
            revision = doc["revision"]
            tickets.refresh(doc, tickets.now())
            if revision != doc["revision"]:
                tickets.save(conn, owner, doc)
            updated = doc["events"][-1]["at"]
    else:
        with store._transaction() as conn:
            row = conn.exec_driver_sql(
                f"SELECT body,updated_at FROM {store._table(kind)} WHERE owner=? AND kind=? AND id=?",
                (owner, kind, case_id)).first()
            if not row:
                raise KeyError(case_id)
            doc, updated = json.loads(row.body), row.updated_at.replace(" ", "T")+"Z"
    result = _project(kind, doc, updated, datetime.now(timezone.utc).isoformat())
    if kind == "claim":
        result.update(uploads=doc.get("uploads", {}),applicant=doc.get("applicant"),review=insurance.review(doc), checklist=insurance.checklist(doc),
                      policy=doc["policy"], receipt=doc["receipt"], timeline=doc["timeline"])
    elif kind == "session":
        result.update(fields=doc["fields"],field_states=doc.get("field_states",{}),deferred=doc.get("deferred",[]), missing_fields=doc["missing_fields"],
                      conflicts=doc["conflicts"], next_step=doc.get("reply"))
    elif kind == "loan":
        if loans.recall_due(doc) or doc["state"] in ("teach_back","assessed"):
            return {**result,**loans.view(doc)}
        result.update(offer=doc["offer"], summary=loans.view(doc).get("summary"), timeline=doc.get("events",[]))
    else:
        result.update({k: doc.get(k) for k in ("category","risk","resolution","next_step","receipt","intake","emergency","guidance_state","proposal",
                                               "amount_paise","date","time","masked_transaction_ref","deadline")})
        result["timeline"] = doc["events"]
    return result
