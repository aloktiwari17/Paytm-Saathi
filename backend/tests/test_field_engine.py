import asyncio
import pytest
from app import groq, harness, sarvam
from app.main import app
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    async def forbidden(*args, **kwargs):
        pytest.fail("Provider call during offline checks")
    monkeypatch.setattr(sarvam, "_post", forbidden)
    monkeypatch.setattr(groq, "interpret", forbidden)


def step(s, text, paid=False):
    return asyncio.run(harness.turn(s, harness.Message(text=text), paid=paid))


@pytest.mark.parametrize("story", [
    "At 21:10 the mirror broke. Repairs cost ₹800.",
    "शीशा टूट गया। मरम्मत के ८०० रुपये लगे।",
    "आरसा फुटला. दुरुस्तीसाठी ८०० रुपये लागले.",
    "Mirror toot gaya. Repair ₹800 ka tha.",
])
def test_repairs(monkeypatch, story):
    async def bad(*args):
        return {"name":"record_incident_facts", "arguments":{
            "quotes":{"medical_expense":"800","location":"at 21:10","activity":"mirror"},
            "conflicts":[], "corrections":[]}}
    monkeypatch.setattr(groq,"interpret",bad)
    s = step(harness.blank("en-IN"), story, True)
    assert not {"medical_expense","location","activity"}.intersection(s["fields"])
    assert s["provider_calls"] == 1


def test_questions_and_skip():
    s = step(harness.blank("hi-IN"), "कलाई में दर्द है।")
    assert s["next_field"] == "description"
    step(s,"मैं गिर गई")
    assert s["next_field"] == "incident_date"
    assert "incident_date" not in s["fields"]
    step(s,"पता नहीं")
    assert s["next_field"] == "location"
    step(s,"पुणे")
    assert s["action"] == "manual_edit" and not s["ready_for_review"]
    step(s,"2025-06-01")
    assert s["action"] == "review"


def test_conflict_and_retry_limit():
    s = step(harness.blank("hinglish"), "2025-01-01 ya 2025-01-02. Pune mein bike slip hui. Chot lagi.")
    assert s["conflicts"] == ["incident_date"]
    assert s["fields"]["location"] == "Pune"
    step(s,"maybe")
    step(s,"not certain")
    assert s["action"] == "manual_edit"
    step(s,"2025-01-01")
    assert s["ready_for_review"]


def test_persisted_interview(tmp_path,monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'loop.db'}")
    monkeypatch.setenv("JWT_SECRET","s"*48)
    with TestClient(app,base_url="http://testserver/api/v1/") as client:
        token = client.post("auth/demo").json()["access_token"]
        client.headers["Authorization"] = "Bearer "+token
        s = client.post("sessions",json={}).json()
        url = "sessions/"+s["id"]
        for text,target in [("My bike slipped.","incident_date"),("2025-01-02","location"),
                            ("Nashik","impact"),("No injury",None)]:
            r = client.post(url+"/messages",json={"text":text})
            assert r.status_code == 200
            assert client.get(url).json()["next_field"] == target
        assert r.json()["action"] == "review"
        assert client.get("claims").json() == []
        draft = client.post("claims", json={"session_id":s["id"],"policy_id":"rider-accident"}).json()
        assert draft["status"] == "draft" and draft["receipt"] is None
        assert draft["fields"]["location"] == "Nashik"
