from datetime import timedelta
from uuid import uuid4

import pytest

from app import loans
from test_api import client, login


def begin(c, language="en", index=0):
    offer = c.get("/api/v1/offers").json()["items"][index]
    body = dict(offer_id=offer["id"],version=offer["version"],language=language,request_id=str(uuid4()))
    doc = c.post("/api/v1/loans",json=body).json()
    assert c.post("/api/v1/loans",json=body).json() == doc
    return "/api/v1/loans/"+doc["id"]


@pytest.mark.parametrize("language,text,cash", [
    ("en","earn ₹1,200 less","3400"),
    ("hi","₹१२०० कम कमाई","३४००"),
    ("mr","₹१२०० कमी उत्पन्न","₹३४००"),
    ("hinglish","Agar iss hafte ₹1,200 kam kamaun","₹3400"),
])
def test_loan_flow(client,language,text,cash,monkeypatch):
    owner,other = login(client),login(client)
    client.headers.update(owner)
    path = begin(client,language)
    assert client.get(path,headers=other).status_code==404
    def act(action,rev,expected=200,**data):
        r = client.post(path,json=dict(action=action,revision=rev,**data))
        assert r.status_code==expected,r.text
        return r.json()
    act("confirm",1,409,confirmed=True)
    act("explain",1)
    act("scenario",2,422,text=text)
    draft=act("scenario",2,text=text,cash=cash,source="reviewed_voice")
    assert draft["result"] is None and draft["scenario"]["cash_before_emi_paise"]==340000
    act("confirm",3,409)
    doc=act("confirm",3,confirmed=True)
    assert doc["result"]["projected_cash_paise"]==220000
    assert doc["result"]["shortfall_paise"]==50000
    act("confirm",3,409,confirmed=True)
    act("teach_back",4)
    act("answer",5,422,text="₹10800")
    act("answer",5,422,text="₹10800",confirmed=True,expected_items=[])
    act("answer",5,text="₹9000",confirmed=True)
    answer=f"₹10,800 on {doc['offer']['first_due_date']}"
    act("answer",6,text=answer,confirmed=True)
    final=act("finish",7)
    assert [a["correct"] for a in final["assessments"]]==[False,True]
    assert client.get(path+"/summary").json()==final
    act("recall",8,409,text=answer,confirmed=True)
    later=loans.now()+timedelta(days=8)
    monkeypatch.setattr(loans,"now",lambda:later)
    recalled=act("recall",8,text=answer,confirmed=True)
    assert [a["kind"] for a in recalled["assessments"]]==["first","retry","recall"]
    act("recall",9,409,text=answer,confirmed=True)


def test_incomplete_offer_and_zero(client,monkeypatch):
    client.headers.update(login(client))
    full=begin(client)
    partial=begin(client,index=1)
    assert client.get(partial).json()["offer"]["first_due_date"] is None
    assert client.post(partial,json=dict(action="explain",revision=1)).status_code==200
    assert client.post(partial,json=dict(action="scenario",revision=2,text="₹1200 less",cash="0")).status_code==409
    assert client.post(full,json=dict(action="explain",revision=1)).status_code==200
    client.post(full,json=dict(action="scenario",revision=2,text="₹1200 less",cash="0"))
    result=client.post(full,json=dict(action="confirm",revision=3,confirmed=True)).json()["result"]
    assert result["projected_cash_paise"]==-120000 and result["shortfall_paise"]==390000
    legacy=client.post("/api/v1/ai/loan/whatif",json=dict(utterance="₹1200 less",cash_before_emi_paise=0))
    assert legacy.json()["results"][0]["available_cash_before_paise"]==0
    later=loans.now()+timedelta(days=370)
    monkeypatch.setattr(loans,"now",lambda:later)
    assert client.post(full,json=dict(action="teach_back",revision=4)).status_code==409
    assert client.get(full).json()["result"]==result
