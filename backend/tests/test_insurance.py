import json

import pytest

from app import insurance as engine


STORY = {
    "incident_date": "2025-01-01",
    "incident_time": "20:00",
    "location": "Andheri East",
    "description": "My bike slipped while I was delivering a parcel",
    "impact": "हाथ पे चोट लगी",
    "medical_expense": "3500",
}


@pytest.fixture
def draft():
    return engine.new_claim("rider-accident", STORY)


def test_edit_partial_and_recover_from_json():
    original = engine.new_claim("rider-accident", {})
    assert set(engine.review(original)["missing_fields"]) == set(engine.REQUIRED_FIELDS)
    with pytest.raises(engine.InvalidClaim):
        engine.submit(original, 1, "retry", True)
    saved = engine.edit(original, STORY, 1)
    assert original["fields"] == {}
    assert saved["fields"]["medical_expense"] == "3500.00"
    assert saved["provenance"]["description"]["source"] == "rider_edited"
    assert engine.review(json.loads(json.dumps(saved)))["ready"]
    assert not engine.review(engine.edit(saved, {"location": ""}, 2))["ready"]
    with pytest.raises(engine.Conflict):
        engine.submit(saved, 1, "retry", True)


@pytest.mark.parametrize("changes", [
    {"incident_date": "2025-02-29"}, {"incident_date": "9999-01-01"},
    {"incident_date": "01/02/2025"}, {"incident_time": "24:00"},
    {"medical_expense": "-1"}, {"medical_expense": "1.004"},
    {"status": "approved"}, {"description": ["fake"]},
])
def test_invalid_edit(draft, changes):
    with pytest.raises(engine.InvalidClaim):
        engine.edit(draft, changes, 1)


@pytest.mark.parametrize("key,confirmed", [(" ", True), ("abc", False), ("abc", 1)])
def test_submission_requires_confirmation_and_key(draft, key, confirmed):
    with pytest.raises(engine.InvalidClaim):
        engine.submit(draft, 1, key, confirmed)


def test_timeout_retry_and_replay(draft):
    pending = engine.submit(draft, 1, "request", True, timeout=True)
    assert pending["status"] == "pending_ack"
    assert pending["receipt"] is pending["last_verified_at"] is None
    assert engine.submit(pending, 1, "request", True, timeout=True) == pending
    with pytest.raises(engine.Conflict):
        engine.advance(pending)
    with pytest.raises(engine.Conflict):
        engine.edit(pending, {"impact": "updated"}, pending["revision"])
    with pytest.raises(engine.Conflict):
        engine.submit(pending, 1, "another", True)
    ack = engine.submit(json.loads(json.dumps(pending)), 1, "request", True)
    assert ack["status"] == "acknowledged"
    assert ack["receipt"]["label"] == "Simulation"
    assert ack["receipt"]["submitted_at"] == pending["submission"]["submitted_at"]
    assert ack["receipt"]["reference"].startswith("SIM-")
    assert engine.submit(ack, 1, "request", True) == ack
    assert engine.submit(ack, ack["revision"], "request", True) == ack
    assert sum(e["type"] == "insurer_acknowledged" for e in ack["timeline"]) == 1


def test_missing_items_resolved_and_original_receipt_unchanged(draft):
    ack = engine.submit(draft, 1, "request", True)
    request = engine.advance(ack)
    assert request["status"] == "needs_info"
    first = engine.attach(request, "incident_photo", request["revision"])
    assert engine.attach(first, "incident_photo", first["revision"]) == first
    assert engine.review(first)["missing_documents"] == ["medical_bill"]
    with pytest.raises(engine.Conflict):
        engine.advance(first)
    final = engine.attach(first, "medical_bill", first["revision"])
    assert final["status"] == "under_review"
    assert final["receipt"] == ack["receipt"]
    assert not engine.review(final)["missing_documents"]
    assert engine.submit(final, 1, "request", True) == final
    with pytest.raises(engine.Conflict):
        engine.advance(final)


def test_policy_specific_checklist():
    with pytest.raises(engine.InvalidClaim):
        engine.new_claim("real-policy", STORY)
    claim = engine.new_claim("rider-incident", STORY)
    with pytest.raises(engine.InvalidClaim):
        engine.attach(claim, "medical_bill", 1)
    photo = engine.attach(claim, "incident_photo", 1)
    ack = engine.submit(photo, 2, "request", True)
    assert engine.advance(ack)["status"] == "under_review"
