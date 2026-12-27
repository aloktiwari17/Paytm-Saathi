import asyncio
import pytest
from app import agent, entities, groq, harness, sarvam


@pytest.fixture(autouse=True)
def block(monkeypatch):
    async def forbidden(*args, **kwargs):
        pytest.fail("network access")
    monkeypatch.setattr(groq,"interpret",forbidden)
    monkeypatch.setattr(sarvam,"_post",forbidden)


def answer(s,text,paid=False):
    return asyncio.run(harness.turn(s,harness.Message(text=text),paid=paid))


@pytest.mark.parametrize("lang,phrase",[
    ("en-IN","Cannot remember"),("en-IN","Maybe later"),("en-IN","Somewhere nearby"),
    ("mr-IN","मला आठवत नाही"),("hi-IN","मुझे याद नहीं"),("hinglish","Mujhe yaad nahi")])
def test_nonanswer(lang,phrase):
    s=answer(harness.blank(lang),"2025-05-01 my car crashed. No injuries.")
    assert s["next_field"]=="location"
    answer(s,phrase,True)
    assert "location" not in s["fields"] and not s["ready_for_review"]
    assert s["action"]=="manual_edit"
    answer(s,"Bhopal")
    assert s["action"]=="review"


def test_tools(monkeypatch):
    async def fake(messages,tools):
        name=tools[0]["function"]["name"]
        if name=="record_incident_facts":
            return {"name":name,"arguments":{"quotes":{"location":"at 14:30","medical_expense":"650"},
                    "conflicts":[],"corrections":[]}}
        assert name=="ask_user"
        return {"name":name,"arguments":{"field":"impact","style":"context"}}
    monkeypatch.setattr(groq,"interpret",fake)
    s=answer(harness.blank("en-IN"),"My bike slipped in Kanpur at 14:30. Repairs cost ₹650.",True)
    assert s["next_field"]=="incident_date" and "Kanpur" in s["reply"]
    assert s["provider_calls"]==1 and "medical_expense" not in s["fields"]
    assert s["tools_used"][-1]=="ask_user"
    answer(s,"2025-01-01",True)
    assert s["provider_calls"]==0 and s["next_field"]=="impact"
    answer(s,"No injury",True)
    assert s["action"]=="review" and s["requires_confirmation"]


def test_conflict():
    s=answer(harness.blank("en-IN"),"My bike slipped. No injury. My arm hurts.")
    assert "impact" in s["conflicts"] and "impact" not in s["fields"]


def test_ner():
    assert any(span=="Mumbai" for span,_ in entities.places("I crashed near Mumbai"))


def test_outage(monkeypatch):
    async def broken(*args):
        raise groq.ProviderError("provider_unavailable")
    monkeypatch.setattr(groq,"interpret",broken)
    s=answer(harness.blank("en-IN"),"My car skidded.",True)
    assert s["routing_reason"]=="provider_unavailable_local_only"
    assert s["provider_calls"]==1 and s["next_field"]=="incident_date"
