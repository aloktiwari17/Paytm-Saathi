from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from test_api import client, login
from app import tickets
from datetime import timedelta
import pytest


def finish_review(client, path, headers, doc):
    """Explicitly defer outstanding answers before submitting the reviewed revision."""
    while doc["next_field"]:
        target = doc["next_field"]
        response = client.patch(path, headers=headers, json=dict(skip=True, revision=doc["revision"]))
        assert response.status_code == 200, response.text
        doc = response.json()
        assert target in doc["skipped"] and target != doc["next_field"]
    assert doc["can_confirm"]
    return doc["revision"]


@pytest.mark.parametrize("language,story", [
    ("en", "Unauthorized transaction yesterday"),
    ("hi", "कल मेरे खाते से पैसे कट गए बिना अनुमति के"),
    ("mr", "काल माझ्या खात्यातून पैसे गेले माझ्या परवानगीशिवाय"),
    ("hinglish", "Kal mere account se paise kat gaye without my permission"),
])
def test_followup_revision_timeout_and_retry(client, language, story):
    headers = login(client)
    base = "/api/v1/tickets"
    params = dict(text=story,language=language)
    initial = dict(request_id=str(uuid4()), **params)
    checker = client.post("/api/v1/ai/fraud/analyze",json=params).json()
    doc = client.post(base, headers=headers, json=initial).json()
    assert doc["risk"] == checker["risk_tier"]
    assert doc["category"] == checker["incident_category"]
    assert doc["approach"] == checker["meta"]["approach"]
    assert doc["next_field"] == "amount_paise" and doc["next_question"]
    path = base + "/" + doc["id"]
    assert client.get(path,headers=login(client)).status_code == 404
    patch = dict(revision=1,answer="₹२,५००")
    edited = client.patch(path, headers=headers, json=patch).json()
    assert edited["amount_paise"] == 250000 and edited["revision"] == 2
    assert client.patch(path, headers=headers, json=patch).status_code == 409
    assert client.post(base, headers=headers, json=initial).json() == edited
    skipped = client.patch(path,headers=headers,json=dict(skip=True,revision=2)).json()
    assert edited["next_field"] in skipped["skipped"]
    assert skipped["next_field"] != edited["next_field"]
    revision = finish_review(client, path, headers, skipped)
    confirm = dict(action="confirm",confirmed=True,revision=revision)
    pending = client.post(path,headers=headers,json=dict(timeout=True, **confirm))
    assert pending.status_code == 202 and pending.json()["state"] == "pending_ack"
    assert "reference" not in client.get(path,headers=headers).json()
    assert client.patch(path,headers=headers,json=dict(text=story,revision=revision + 1)).status_code == 409
    ack = client.post(path,headers=headers,json=confirm).json()
    assert ack["receipt"]["reference"] == ack["reference"]
    assert ack["receipt"]["confirmed_revision"] == revision
    assert ack == client.post(path,headers=headers,json=confirm).json()
    assert [e["state"] for e in ack["events"]].count("pending_ack") == 1


def test_checker_and_ticket_share_assessment_after_edit(client):
    headers = login(client)
    doc = client.post("/api/v1/tickets",headers=headers,json=dict(
        request_id=str(uuid4()),language="en",text="Weekly payout not received")).json()
    for message in ("Check this QR code to receive your delivery payout bonus today",
                    "UPI payment failed at the shop. I shared my OTP with a caller."):
        checker = client.post("/api/v1/ai/fraud/analyze",json=dict(text=message, language="en")).json()
        doc = client.patch("/api/v1/tickets/"+doc["id"],headers=headers,
                           json=dict(text=message,revision=doc["revision"],resolution="refund")).json()
        assert (doc["risk"],doc["category"],doc["approach"]) == (
            checker["risk_tier"],checker["incident_category"],checker["meta"]["approach"])
    assert doc["emergency"] and doc["resolution"] == "refund"


def test_marathi_permission_is_not_a_relative_date():
    from app.ai.lang.datetime_norm import normalize_datetime
    anchor = tickets.now().astimezone(tickets.IST)
    for prefix, days in [("", None), ("काल ", 1), ("परवा ", 2)]:
        result = normalize_datetime(prefix + "माझ्या परवानगीशिवाय पैसे गेले", now_ist=anchor)
        expected = None if days is None else (anchor.date() - timedelta(days=days)).isoformat()
        assert result.date_iso == expected


def test_automatic_deadline(client, monkeypatch):
    headers=login(client)
    base="/api/v1/tickets"
    revisions = {}
    for language,text in [("mr","माझ्या खात्यातून पैसे गेले"),("hi","मेरे खाते से पैसे कट गए"),("en","My payment was charged twice")]:
        doc=client.post(base,json=dict(request_id=str(uuid4()),text=text,language=language),headers=headers).json()
        path = base + "/" + doc["id"]
        rev = finish_review(client, path, headers, doc)
        revisions[doc["id"]] = rev
        assert client.post(path,headers=headers,json=dict(action="confirm",confirmed=True,revision=rev)).status_code==200
    later=tickets.now()+timedelta(minutes=61)
    monkeypatch.setattr(tickets,"now",lambda:later)
    tickets.escalate_due()
    tickets.escalate_due()
    for doc in client.get(base,headers=headers).json()["items"]:
        assert doc["state"]=="escalated" and doc["revision"]==revisions[doc["id"]] + 3


def test_ticket_lifecycle(client):
    a,b = login(client), login(client)
    base="/api/v1/tickets"
    report=dict(request_id=str(uuid4()), text="Yesterday someone took Rs 5000 without permission UTR 123456789012",language="en")
    def create():
        return client.post(base,json=report,headers=a)
    first=create()
    assert first.status_code==200,first.text
    assert "123456789012" not in first.text
    assert first.json()["masked_transaction_ref"]
    assert create().json()==first.json()
    path=base+"/"+report["request_id"]
    if first.json()["next_field"]:
        assert client.post(path, headers=a, json=dict(action="confirm", confirmed=True, revision=1)).status_code == 409
    rev = finish_review(client, path, a, first.json())
    def act(name="confirm", revision=rev, confirmed=True, headers=a):
        return client.post(path,json=dict(action=name,revision=revision,confirmed=confirmed),headers=headers)
    assert act(headers=b).status_code==404
    assert act(confirmed=False).status_code==409
    assert act("resolve").status_code==409
    with ThreadPoolExecutor(2) as pool:
        results=list(pool.map(lambda _:act().json(),range(2)))
    assert results[0]["reference"]==results[1]["reference"]
    assert act("advance",1).status_code==409
    assert act("advance",rev+2).json()["state"]=="escalated"
    assert act("advance",rev+3).json()["revision"]==rev+3
    assert act("resolve",rev+3).json()["state"]=="resolution_proposed"
    assert act("accept",rev+4,confirmed=False).status_code==409
    assert act("accept",rev+4).json()["state"]=="resolved"
    assert act("advance",rev+5).status_code==409
    assert client.get(base,headers=b).json()["items"]==[]
    doc=client.get(base,headers=a).json()["items"][0]
    assert [e["state"] for e in doc["events"]][-6:]==["review","pending_ack","acknowledged","escalated","resolution_proposed","resolved"]
    client.post("/api/v1/demo/reset",headers=a)
    assert client.get(base,headers=a).json()["items"]==[]
