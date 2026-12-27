"""Owner-scoped HTTP access to synthetic policies, drafts and simulator actions."""

from fastapi import APIRouter, Header, Response
from pydantic import BaseModel, ConfigDict, Field

from . import insurance, store, context_tools
from .auth import Owner, guard
from .claim_responses import (
    ChecklistItem, Claim, ClaimEvent, ClaimFields, ClaimReceipt, ClaimReview, ClaimStatus, Policy,
)

router = APIRouter(tags=["Accident claims"])


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class IncidentFields(ClaimFields):
    """Supply changed values only. An empty string clears a draft field."""

    def checked(self):
        fields = self.model_dump(exclude_unset=True)
        for value in fields.values():
            guard(value)
        return fields


class CreateClaim(Input):
    policy_id: str
    session_id: str | None = None
    session_revision: int | None = Field(default=None, ge=0)
    reuse_session: bool = False
    fields: IncidentFields = Field(default_factory=IncidentFields)


class Revision(Input):
    revision: int = Field(ge=1)


class EditClaim(Revision):
    fields: IncidentFields


class AttachPlaceholder(Revision):
    document: str = Field(description="Placeholder ID from the policy checklist")


class SubmitClaim(Revision):
    confirmed: bool
    key: str | None = Field(None, description="Required unless Idempotency-Key header is set")
    timeout: bool = Field(False, description="Simulate a timeout before acknowledgement")


class AdvanceClaim(Input):
    revision: int | None = Field(None,ge=1)
    claim_id: str


@router.get("/policies", response_model=list[Policy], response_model_exclude_unset=True)
def policies(owner: Owner):
    return insurance.POLICIES


@router.get("/policies/{policy_id}", response_model=Policy, response_model_exclude_unset=True)
def policy(policy_id: str, owner: Owner):
    for item in insurance.POLICIES:
        if item["id"] == policy_id:
            return item
    raise KeyError("Policy not found")


@router.post("/claims", status_code=201, response_model=Claim, response_model_exclude_unset=True)
def create_claim(body: CreateClaim, owner: Owner):
    """Copy extracted fields from an optional session. Explicit edits win."""
    fields = body.fields.checked()
    session = store.get(owner, "session", body.session_id) if body.session_id is not None else {}
    extracted = session.get("fields", {})
    doc = insurance.new_claim(body.policy_id, {**extracted, **fields})
    with store._transaction() as conn:
        doc["applicant"]=context_tools.applicant(conn,owner)
    if session:
        doc["language"]=session["language"]
        doc["field_states"]=dict(session.get("field_states",{}))
        doc["conflicts"]=[k for k in session.get("conflicts",[]) if k not in fields]
        doc["deferred"]=[k for k in session.get("deferred",[]) if k not in fields]
        doc["session_id"] = body.session_id
        for name in extracted:
            if name in fields:
                doc["provenance"][name] = {"source": "rider_edited"}
            elif name in session.get("provenance", {}):
                doc["provenance"][name] = session["provenance"][name]
    doc.setdefault("field_states",{}).update({k:"corrected" if v else "unknown" for k,v in fields.items()})
    if body.reuse_session or body.session_revision is not None:
        if not session or body.session_revision is None or fields:
            raise insurance.InvalidClaim("Use a saved session revision and edit the draft separately")
        return store.claim_from_session(owner, doc, body.session_revision, body.reuse_session)
    if session:
        doc["source_revision"] = session["revision"]
    return store.put(owner, "claim", doc)


@router.get("/claims", response_model=list[Claim], response_model_exclude_unset=True)
def claims(owner: Owner):
    return store.list_docs(owner, "claim")


@router.get("/claims/{claim_id}", response_model=Claim, response_model_exclude_unset=True)
def claim(claim_id: str, owner: Owner):
    return store.get(owner, "claim", claim_id)


@router.patch("/claims/{claim_id}", response_model=Claim, response_model_exclude_unset=True)
def edit_claim(claim_id: str, body: EditClaim, owner: Owner):
    fields = body.fields.checked()
    return store.update(owner, "claim", claim_id, lambda c: insurance.edit(c, fields, body.revision))


@router.get("/claims/{claim_id}/checklist", response_model=list[ChecklistItem], response_model_exclude_unset=True)
def checklist(claim_id: str, owner: Owner):
    return insurance.checklist(claim(claim_id, owner))


@router.post("/claims/{claim_id}/documents", response_model=Claim, response_model_exclude_unset=True)
def attach_placeholder(claim_id: str, body: AttachPlaceholder, owner: Owner):
    return store.update(owner, "claim", claim_id,
                        lambda c: insurance.attach(c, body.document, body.revision))


@router.get("/claims/{claim_id}/review", response_model=ClaimReview, response_model_exclude_unset=True)
def review(claim_id: str, owner: Owner):
    return insurance.review(claim(claim_id, owner))


@router.post(
    "/claims/{claim_id}/submit", response_model=Claim, response_model_exclude_unset=True,
    responses={202: {"model": Claim, "description": "Pending acknowledgement"}},
)
def submit(claim_id: str, body: SubmitClaim, owner: Owner, response: Response,
           idempotency_key: str | None = Header(None)):
    """Retry a pending submission with the same key and timeout disabled."""
    if idempotency_key is not None and body.key is not None and idempotency_key != body.key:
        raise insurance.InvalidClaim("Conflicting idempotency keys")
    key = idempotency_key if idempotency_key is not None else body.key
    result = store.update(owner, "claim", claim_id, lambda c: insurance.submit(
        c, body.revision, key, body.confirmed, body.timeout,
    ))
    if result["status"] == "pending_ack":
        response.status_code = 202
    return result


@router.get("/claims/{claim_id}/status", response_model=ClaimStatus, response_model_exclude_unset=True)
def status(claim_id: str, owner: Owner):
    doc = claim(claim_id, owner)
    return {
        **{k: doc[k] for k in ("id", "status", "revision", "last_verified_at", "simulation")},
        "reference": (doc["receipt"] or {}).get("reference"),
        "missing_documents": insurance.review(doc)["missing_documents"],
    }


@router.get("/claims/{claim_id}/timeline", response_model=list[ClaimEvent], response_model_exclude_unset=True)
def timeline(claim_id: str, owner: Owner):
    return claim(claim_id, owner)["timeline"]


@router.get("/claims/{claim_id}/receipt", response_model=ClaimReceipt, response_model_exclude_unset=True)
def receipt(claim_id: str, owner: Owner):
    result = claim(claim_id, owner)["receipt"]
    if result is None:
        raise insurance.Conflict("No insurer acknowledgement yet")
    return result


@router.post("/demo/advance", response_model=Claim, response_model_exclude_unset=True)
def advance(body: AdvanceClaim, owner: Owner):
    """Ask the simulated insurer to check the acknowledged claim."""
    def run(doc):
        if body.revision is not None and body.revision!=doc["revision"]:
            raise insurance.Conflict("Refresh the claim")
        return insurance.advance(doc)
    return store.update(owner,"claim",body.claim_id,run)
