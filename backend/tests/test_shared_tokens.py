from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from app.ai.lang.tokens import Transcript
from app.ai.loan.whatif import parse_whatif_w1_rules
from app.insurance import IST
from test_api import client, login


@pytest.mark.parametrize("lang,locale,day,loan,story", [
    ("en", "en-IN", "yesterday", "weekly earnings up 20%", "Money stolen without my permission yesterday Rs 5000"),
    ("hi", "hi-IN", "कल", "कमाई २० प्रतिशत ज्यादा", "कल मेरे खाते से पैसे कट गए बिना अनुमति के ५००० रुपये"),
    ("mr", "mr-IN", "काल", "उत्पन्न २० टक्के वाढले", "काल माझ्या खात्यातून पैसे गेले माझ्या परवानगीशिवाय ५००० रुपये"),
    ("hinglish", "hinglish", "Kal", "kamai 20% badhi", "Kal mere account se paise kat gaye without my permission Rs 5000"),
])
def test_multilingual_modules(client,lang,locale,day,loan,story):
    client.headers.update(login(client))
    yesterday = (datetime.now(IST).date()-timedelta(days=1)).isoformat()
    params, = parse_whatif_w1_rules(loan,lang)
    assert params.direction == "increase" and params.percentage_change == 20
    claim = client.post("/api/v1/claims/extract", json=dict(language=locale,text=day,mode="ner",source="reviewed_voice")).json()
    assert claim["fields"]["incident_date"] == yesterday
    assert claim["provenance"]["incident_date"]["quote"] == day
    draft = client.post("/api/v1/tickets",json=dict(language=lang,text=story,request_id=str(uuid4()))).json()
    assert draft["narrative"] == story
    assert draft["amount_paise"] == 500000 and draft["date"] == yesterday
    assert draft["category"] == "UNAUTHORIZED_TRANSACTION"


def test_boundaries_and_offsets():
    doc = Transcript("  Cafe\u0301 — परवानगीशिवाय, कमाई ₹१२,५००. UPI")
    assert not doc.has_any(("परवा", "कम", "up"))
    assert doc.has_any(("café",)) and doc.has_any(("कमाई",))
    assert "₹12,500" in doc.text
    assert doc.original(2,6) == "Cafe\u0301"
    assert all(doc.source[t.start:t.end] == t.raw for t in doc.tokens)
    assert Transcript("Day  before yesterday").has_any(("day before yesterday",))
    assert parse_whatif_w1_rules("UPI transfer 10%")[0].direction == "decrease"
