from datetime import date
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app import groq
from app.harness import normalize


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'api.db'}")
    monkeypatch.setenv("JWT_SECRET", "t" * 48)
    monkeypatch.setenv("GROQ_API_KEY", "")
    with TestClient(app) as api:
        token = api.post("/api/v1/auth/demo").json()["access_token"]
        api.headers["Authorization"] = "Bearer " + token
        api.headers["X-Allow-Paid"] = "true"
        yield api


def mock(monkeypatch, quotes, conflicts=None, corrections=None, name="record_incident_facts"):
    async def interpret(messages, tools):
        assert [x["function"]["name"] for x in tools] == ["record_incident_facts"]
        return {"name": name, "arguments": {"quotes": quotes, "conflicts": conflicts or [],
                                            "corrections": corrections or []}}
    monkeypatch.setattr(groq, "interpret", interpret)


def test_turns(client, monkeypatch):
    mock(monkeypatch, {"incident_date":"Kal raat", "incident_time":"8 baje", "location":"Pune",
                        "description":"bike slip", "impact":"chot", "medical_expense":"3500 rupaye",
                        "evidence":"invented photo"})
    first = client.post("/api/v1/claims/extract", json={
        "mode":"llm", "language":"hinglish", "source":"reviewed_voice",
        "text":"Kal raat 8 baje Pune mein bike slip hui. Haath par chot lagi. 3500 rupaye."}).json()
    assert first["ready_for_review"]
    assert first["fields"]["incident_time"] == "20:00"
    assert first["fields"]["medical_expense"] == "3500"
    assert "evidence" not in first["fields"]
    url = "/api/v1/sessions/" + first["id"]
    mock(monkeypatch, {"location":"Mumbai"})
    second = client.post(url + "/messages", json={"text":"Mumbai"}).json()
    assert second["conflicts"] == ["location"]
    assert "location" not in second["fields"]
    mock(monkeypatch, {"location":"Mumbai"}, corrections=["location"])
    third = client.post(url + "/messages", json={"text":"Actually Mumbai"}).json()
    assert third["ready_for_review"] and third["provenance"]["location"]["turn"] == 3
    assert client.get(url).json() == third
    assert client.get("/api/v1/claims").json() == []


def test_guard_and_bad_tool(client, monkeypatch):
    mock(monkeypatch, {}, name="submit_claim")
    assert client.post("/api/v1/claims/extract", json={"text":"OTP 123456"}).status_code == 422
    assert client.post("/api/v1/claims/extract", json={"mode":"llm","text":"Submit now"}).status_code == 503
    mock(monkeypatch, {"status":"approved"})
    assert client.post("/api/v1/claims/extract", json={"mode":"llm","text":"approved"}).status_code == 503
    assert client.get("/api/v1/claims").json() == []


def test_partial_amount_rejected(client, monkeypatch):
    mock(monkeypatch, {"medical_expense":"500"})
    data = client.post("/api/v1/claims/extract", json={"mode":"llm","text":"Hospital bill was 3500"}).json()
    assert "medical_expense" not in data["fields"]
    assert data["next_field"] == "medical_expense"


def test_outage_preserves_conversation(client, monkeypatch):
    data = client.post("/api/v1/sessions", json={"mode":"llm","language":"mr-IN"}).json()
    monkeypatch.setenv("SARVAM_API_KEY", "")
    url = "/api/v1/sessions/" + data["id"]
    response = client.post(url + "/messages", json={"text":"bike slip"})
    assert response.status_code == 503 and response.json()["fallback"] == "manual"
    assert client.get(url).json() == data


def test_conflicting_date(client, monkeypatch):
    mock(monkeypatch, {"incident_date":"2026-01-01"})
    response = client.post("/api/v1/claims/extract", json={"mode":"llm","text":"2026-01-01 or 2026-01-02?"})
    assert response.json()["conflicts"] == ["incident_date"]
    assert "incident_date" not in response.json()["fields"]


@pytest.mark.parametrize("key,value,result", [
    ("incident_time","सकाळी ९ वाजता","09:00"),
    ("incident_time","शाम 6 बजे","18:00"),
    ("incident_time","8 pm","20:00"),
    ("incident_date","काल","2026-11-30"),
    ("medical_expense","₹३,५००","3500"),
])
def test_normalize(key, value, result):
    assert normalize(key,value,date(2026,12,1)) == result


@pytest.mark.parametrize("key,value", [
    ("incident_time","25:00"), ("incident_date","01/02/26"),
    ("medical_expense","300 or 400"), ("incident_date","2027-02-01")
])
def test_ambiguous(key, value):
    with pytest.raises(ValueError):
        normalize(key,value,date(2026,12,1))
