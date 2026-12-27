"""Owner-scoped, redacted workflow decisions."""
import json
from fastapi import APIRouter
from .auth import Owner

router=APIRouter(tags=["Workflow decisions"])


def record(conn,owner,kind,doc):
    detail=dict(state=doc.get("state") or doc.get("action") or doc.get("status"),
                language=doc.get("language","und"),simulation=True,training_eligible=False)
    if kind=="session":
        from . import groq
        detail.update(groq=groq.usage(),target=doc.get("next_field"),previous_result=doc.get("question_result"),
                      missing=len(doc.get("missing_fields",[])),conflicts=len(doc.get("conflicts",[])),
                      deferred=len(doc.get("deferred",[])),provider_calls_total=doc.get("provider_calls",0),
                      corrected=sum(s=="corrected" for s in doc.get("field_states",{}).values()))
    elif kind=="claim" and doc.get("timeline"):
        detail.update(action=doc["timeline"][-1]["type"],conflicts=len(doc.get("conflicts",[])),
                      acknowledged=bool(doc.get("receipt")),submitted=bool(doc.get("submission")))
    elif kind=="loan" and doc.get("events"):
        event=doc["events"][-1]
        detail.update(action=event["action"],outcome=doc.get("outcome","unassessed"),
                      terms_version=doc["offer"]["version"])
        if event["action"] in ("answer","recall"):
            a=doc["assessments"][-1]
            detail.update(attempt=a["kind"],scores={r["field"]:r["status"] for r in a["results"]})
        if event["action"]=="scenario":
            detail["context_used"]=doc["scenario"].get("context") is not None
    elif kind=="ticket":
        detail.update(action=doc["events"][-1].get("event",doc["state"]),
                      missing=len(doc.get("missing_fields",[])),target=doc.get("next_field"),
                      emergency=bool(doc.get("emergency")),guidance=doc.get("guidance_state"),
                      outcome=doc.get("outcome","open"),category=doc.get("category"),
                      skipped=len(doc.get("skipped",[])))
    conn.exec_driver_sql("INSERT OR IGNORE INTO decisions(owner,kind,document_id,revision,detail) "
                         "VALUES(?,?,?,?,?)",(owner,kind,doc["id"],doc["revision"],json.dumps(detail)))


@router.get("/cases/{kind}/{case_id}/decisions")
def timeline(kind:str,case_id:str,owner:Owner):
    from . import store
    with store._transaction() as conn:
        rows=conn.exec_driver_sql("SELECT revision,recorded_at,detail FROM decisions "
            "WHERE owner=? AND kind=? AND document_id=? ORDER BY seq",(owner,kind,case_id))
        return {"items":[dict(json.loads(row.detail),revision=row.revision,at=row.recorded_at+"Z")
                         for row in rows]}
