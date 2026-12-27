"""Synthetic accident claims. Each transition returns a JSON-safe snapshot.

The caller owns authorization and persists the snapshot atomically. No partner
network access, coverage decision, or external insurer submission occurs here.
"""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from hashlib import sha256
import re
from uuid import uuid4


IST = timezone(timedelta(hours=5, minutes=30))
POLICIES = [
    {
        "id": "rider-accident",
        "name": "Rider accident",
        "insurer": "Saathi Demo Insurer",
        "version": 1,
        "simulation": True,
        "documents": [
            {"id": "incident_photo", "label": "Incident photo placeholder"},
            {"id": "medical_bill", "label": "Medical bill placeholder"},
        ],
    },
    {
        "id": "rider-incident",
        "name": "Rider incident report",
        "insurer": "Saathi Demo Insurer",
        "version": 1,
        "simulation": True,
        "documents": [
            {"id": "incident_photo", "label": "Incident photo placeholder"},
        ],
    },
]
REQUIRED_FIELDS = ("incident_date", "location", "description", "impact")
FIELDS = frozenset(REQUIRED_FIELDS) | {
    "incident_time", "evidence", "hospital_name", "vehicle_type",
    "medical_expense", "activity",
}


class InvalidClaim(ValueError):
    status_code = 422


class Conflict(ValueError):
    status_code = 409


def _now():
    return datetime.now(IST).isoformat(timespec="milliseconds")


def _normalize(fields):
    if not isinstance(fields, dict) or not fields.keys() <= FIELDS:
        raise InvalidClaim("Only supported incident fields can be edited")
    values = {}
    for name, value in fields.items():
        if not isinstance(value, str) or len(value) > 4000:
            raise InvalidClaim(f"Invalid text for {name}")
        value = value.strip()
        if not value:
            values[name] = ""
            continue
        if name == "incident_date":
            try:
                day = datetime.strptime(value, "%Y-%m-%d").date()
            except ValueError:
                raise InvalidClaim("Enter a valid incident date as YYYY-MM-DD") from None
            if day.isoformat() != value or day > datetime.now(IST).date():
                raise InvalidClaim("Use YYYY-MM-DD and check the incident date is not in the future")
        if name == "incident_time" and not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
            raise InvalidClaim("Enter incident time as HH:MM in IST")
        if name == "medical_expense":
            if not re.fullmatch(r"[0-9]{1,10}(?:\.[0-9]{1,2})?", value):
                raise InvalidClaim("Enter rupees with at most two decimal places")
            value = format(Decimal(value), ".2f")
        values[name] = value
    return values


def _record(claim, event, **details):
    claim["revision"] += 1
    claim["updated_at"] = _now()
    claim["timeline"].append({
        "type": event,
        "status": claim["status"],
        "at": claim["updated_at"],
        "revision": claim["revision"],
        "simulation": True,
        **details,
    })
    return claim


def _check(claim, revision, *allowed):
    if type(revision) is not int or revision != claim["revision"]:
        raise Conflict("Claim changed. Reload and review the latest revision")
    if claim["status"] not in allowed:
        raise Conflict("Action unavailable at this stage")


def new_claim(policy_id, fields):
    policy = next((p for p in POLICIES if p["id"] == policy_id), None)
    if not policy:
        raise InvalidClaim("Unknown demo policy")
    values = _normalize(fields)
    return _record({
        "id": uuid4().hex,
        "policy_id": policy_id,
        "policy": deepcopy(policy),
        "simulation": True,
        "status": "draft",
        "revision": 0,
        "fields": values,
        "provenance": {name: {"source": "rider_reported"} for name in values},
        "documents": [],
        "created_at": _now(),
        "last_verified_at": None,
        "timeline": [],
        "receipt": None,
        "submission": None,
    }, "draft_created")


def edit(claim, fields, revision):
    _check(claim, revision, "draft")
    values = _normalize(fields)
    if not values:
        raise InvalidClaim("No fields to edit")
    updated = deepcopy(claim)
    updated["fields"].update(values)
    for name in ("conflicts","deferred"):
        updated[name]=[k for k in updated.get(name,[]) if k not in values or not values[k]]
    updated.setdefault("field_states",{}).update({k:"corrected" if v else "unknown" for k,v in values.items()})
    updated["provenance"].update({key: {"source": "rider_edited"} for key in values})
    return _record(updated, "draft_edited", fields=sorted(values))


def checklist(claim):
    return [
        {**doc, "required": True, "attached": doc["id"] in claim["documents"]}
        for doc in claim["policy"]["documents"]
    ]


def review(claim):
    missing = [
        name for name in REQUIRED_FIELDS
        if claim["fields"].get(name, "").strip().casefold() in
        {"", "unknown", "n/a", "?", "अज्ञात", "पता नहीं", "माहित नाही"}
    ]
    return {
        "revision": claim["revision"],
        "ready": not missing and not claim.get("conflicts") and claim["status"] == "draft",
        "conflicts":claim.get("conflicts",[]),"deferred":claim.get("deferred",[]),
        "field_states":claim.get("field_states",{}),
        "missing_fields": missing,
        "missing_documents": [d["id"] for d in checklist(claim) if not d["attached"]],
        "fields": dict(claim["fields"]),
        "simulation": True,
    }


def attach(claim, document, revision, *, upload=None):
    _check(claim, revision, "draft", "needs_info")
    if document not in [d["id"] for d in checklist(claim)]:
        raise InvalidClaim("Choose a simulated checklist item")
    if document in claim["documents"] and upload is None:
        return deepcopy(claim)
    updated = deepcopy(claim)
    if document not in updated["documents"]:
        updated["documents"].append(document)
    if upload is not None:
        updated.setdefault("uploads", {})[document] = upload
    _record(updated, "document_uploaded" if upload else "placeholder_attached", document=document)
    if updated["status"] == "needs_info" and not review(updated)["missing_documents"]:
        return advance(updated)
    return updated


def submit(claim, revision, key, confirmed, timeout=False):
    if confirmed is not True:
        raise InvalidClaim("Explicit confirmation required")
    if not isinstance(key, str) or not key.strip() or len(key) > 128:
        raise InvalidClaim("Provide an idempotency key of 1–128 characters")
    digest = sha256(key.encode()).hexdigest()
    attempt = claim["submission"]
    updated = deepcopy(claim)
    if attempt:
        if attempt["key_hash"] != digest:
            raise Conflict("Already submitted. Retry with the original key")
        if type(revision) is not int or revision not in (attempt["revision"], claim["revision"]):
            raise Conflict("Revision does not match this submission")
        if claim["receipt"] or timeout:
            return updated
        _check(claim, claim["revision"], "pending_ack")
    else:
        _check(claim, revision, "draft")
        if not review(claim)["ready"]:
            raise InvalidClaim("Complete the required incident fields before submitting")
        updated.setdefault("field_states",{}).update({k:"user_confirmed" for k,v in updated["fields"].items() if v})
        updated["submission"] = {"key_hash": digest, "revision": revision, "submitted_at": _now()}
        updated["status"] = "pending_ack"
        _record(updated, "submission_requested")
        if timeout:
            return updated

    acknowledged_at = _now()
    updated["receipt"] = {
        "label": "Simulation",
        "simulation": True,
        "insurer": claim["policy"]["insurer"],
        "reference": "SIM-" + claim["id"].upper(),
        "submitted_at": updated["submission"]["submitted_at"],
        "acknowledged_at": acknowledged_at,
        "missing_documents": review(updated)["missing_documents"],
    }
    updated["last_verified_at"] = acknowledged_at
    updated["status"] = "acknowledged"
    return _record(updated, "insurer_acknowledged")


def advance(claim):
    _check(claim, claim["revision"], "acknowledged", "needs_info")
    missing = review(claim)["missing_documents"]
    if missing and claim["status"] == "needs_info":
        raise Conflict("Add the outstanding simulated documents first")
    updated = deepcopy(claim)
    updated["status"] = "needs_info" if missing else "under_review"
    updated["last_verified_at"] = _now()
    return _record(updated, "information_requested" if missing else "review_started",
                   missing_documents=missing)
