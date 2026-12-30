"""Exercise the installed HTTP routes with signed tokens and a fresh SQLite file."""

import jwt
import pytest
from fastapi.testclient import TestClient

from app import store


API = "/api/v1"
CLAIMS = f"{API}/claims"
SECRET = "test-api-secret-only-used-for-the-local-fixture"
FIELDS = {
    "incident_date": "2025-02-01",
    "description": "Delivery bike slipped",
    "location": "Andheri",
    "impact": "हाथ में चोट लगी",
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'api.db'}")
    monkeypatch.setenv("JWT_SECRET", SECRET)
    monkeypatch.setenv("SARVAM_API_KEY", "")
    monkeypatch.setattr(store, "_engine", None)
    from app.main import app

    try:
        with TestClient(app) as session:
            yield session
    finally:
        if store._engine is not None:
            store._engine.dispose()


def login(client):
    response = client.post(f"{API}/auth/demo")
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def create(client, headers, **params):
    body = {"policy_id": "rider-accident", "fields": FIELDS, **params}
    response = client.post(CLAIMS, headers=headers, json=body)
    assert response.status_code == 201
    return f"{CLAIMS}/{response.json()['id']}"


def test_authentication(client):
    assert client.get(CLAIMS).status_code == 401
    headers = login(client)
    user = client.get(f"{API}/users/me", headers=headers).json()
    assert user["simulation"] is True
    claims = {"exp": 4102444800, "aud": "saathi-demo", "sub": user["id"]}
    for overrides in ({"exp": 0}, {"aud": "other"}, {"sub": "unknown"}):
        token = jwt.encode({**claims, **overrides}, SECRET, algorithm="HS256")
        assert client.get(CLAIMS, headers={"Authorization": "Bearer " + token}).status_code == 401
    assert client.get(CLAIMS, headers={"Authorization": "Bearer invalid"}).status_code == 401


def test_policy_and_incomplete_draft(client):
    client.headers.update(login(client))
    url = f"{API}/policies"
    for policy in client.get(url).json():
        assert client.get(f"{url}/{policy['id']}").json() == policy
        assert policy["simulation"]
    assert client.get(f"{url}/missing").status_code == 404
    path = create(client, {}, fields={})
    review = client.get(path + "/review").json()
    assert not review["ready"]
    assert set(review["missing_fields"]) == set(FIELDS)
    submission = {"revision": 1, "confirmed": True, "key": "one"}
    assert client.post(path + "/submit", json=submission).status_code == 422
    patch = {"revision": 1, "fields": FIELDS}
    assert client.patch(path, json=patch).status_code == 200
    assert client.patch(path, json=patch).status_code == 409
    assert client.post(path + "/submit", json=submission).status_code == 409
    assert client.get(path).json()["fields"] == FIELDS
    assert client.get(path + "/review").json()["ready"]


@pytest.mark.parametrize("changes", [
    {"location": "OTP 123456"}, {"description": "password 123456"},
    {"status": "approved"}, {"incident_date": "2025-02-30"},
])
def test_reject_bad_fields_without_saving(client, changes):
    client.headers.update(login(client))
    body = {"policy_id": "rider-accident", "fields": changes}
    response = client.post(CLAIMS, json=body)
    assert response.status_code == 422
    assert "123456" not in response.text
    assert client.get(CLAIMS).json() == []


def test_retry_and_missing_information(client):
    client.headers.update(login(client))
    path = create(client, {})
    url = path + "/submit"
    payload = {"revision": 1, "confirmed": True}
    header = {"Idempotency-Key": "demo-retry"}
    assert client.post(url, json=payload).status_code == 422
    for changes in ({"confirmed": False}, {"confirmed": "yes"}, {"key": "other"}):
        assert client.post(url, headers=header, json={**payload, **changes}).status_code == 422
    pending = client.post(url, headers=header, json={**payload, "timeout": True})
    assert pending.status_code == 202
    assert pending.json()["receipt"] is None
    assert client.get(path + "/receipt").status_code == 409
    assert client.get(path + "/status").json()["reference"] is None
    ack = client.post(url, headers=header, json=payload).json()
    assert ack["status"] == "acknowledged"
    assert client.post(url, headers=header, json=payload).json() == ack
    assert client.post(url, json={**payload, "key": "other"}).status_code == 409
    doc = client.post(f"{API}/demo/advance", json={"claim_id": ack["id"]}).json()
    assert doc["status"] == "needs_info"
    for item in client.get(path + "/checklist").json():
        body = {"revision": doc["revision"], "document": item["id"]}
        doc = client.post(path + "/documents", json=body).json()
    status = client.get(path + "/status").json()
    assert status["status"] == "under_review"
    assert status["last_verified_at"] and not status["missing_documents"]
    assert status["reference"] == ack["receipt"]["reference"]
    assert client.get(path + "/receipt").json() == ack["receipt"]
    events = client.get(path + "/timeline").json()
    assert sum(e["type"] == "insurer_acknowledged" for e in events) == 1


def test_owner_isolation_and_reset(client):
    a, b = login(client), login(client)
    path = create(client, a)
    other = create(client, b)
    first = client.get(path, headers=a).json()
    for suffix in ("", "/receipt", "/status", "/timeline", "/checklist", "/review"):
        assert client.get(path + suffix, headers=b).status_code == 404
    assert client.patch(path, headers=b, json={"revision": 1, "fields": FIELDS}).status_code == 404
    for url, body in (
        (path + "/submit", {"revision": 1, "confirmed": True, "key": "other"}),
        (path + "/documents", {"revision": 1, "document": "incident_photo"}),
        (f"{API}/demo/advance", {"claim_id": first["id"]}),
    ):
        assert client.post(url, headers=b, json=body).status_code == 404
    assert client.get(CLAIMS, headers=a).json() == [first]
    assert client.post(f"{API}/demo/reset", headers=a).status_code == 200
    assert client.get(CLAIMS, headers=a).json() == []
    assert client.get(path, headers=a).status_code == 404
    assert client.get(other, headers=b).status_code == 200


def test_session_handoff_preserves_source_and_explicit_edits(client):
    a, b = login(client), login(client)
    owner = client.get(f"{API}/users/me", headers=a).json()["id"]
    source = {"source": "rider_reported", "quote": FIELDS["description"], "turn": 1}
    session = {"id": "demo", "language": "en-IN", "revision": 1, "fields": FIELDS, "provenance": {"description": source}}
    store.put(owner, "session", session)
    body = {"policy_id": "rider-incident", "session_id": "demo", "fields": {"location": "Pune"}}
    assert client.post(CLAIMS, headers=b, json=body).status_code == 404
    path = create(client, a, **body)
    draft = client.get(path, headers=a).json()
    assert draft["fields"] == {**FIELDS, "location": "Pune"}
    assert draft["provenance"]["description"] == source
    assert draft["provenance"]["location"]["source"] == "rider_edited"
    assert store.get(owner, "session", "demo") == session
