import asyncio
from unittest.mock import patch
import pytest
from app import harness, pretrained


def turn(text, spans, language="en-IN", session=None):
    with patch.object(pretrained, "detect", return_value=("test-model", spans)):
        data = asyncio.run(harness.turn(session or harness.blank(language,"pretrained"),
                                         harness.Message(text=text)))
    harness.Conversation.model_validate(data)
    assert data["provider_calls"] == 0
    return data


@pytest.mark.parametrize("language,text,spans,expected", [
    ("en-IN","I fell near Sector 42. I was treated in Delhi.", ["Delhi"],"Sector 42"),
    ("hi-IN","मैं जयपुर में गिरा।", ["जयपुर"],"जयपुर"),
    ("mr-IN","मी ठाणेजवळ पडलो.", ["ठाणेजवळ"],"ठाणे"),
    ("hinglish","kal Indore ke paas gir gaya",["Indore"],"Indore"),
    ("en-IN","I fell. I live in Hyderabad.",["Hyderabad"],None),
    ("en-IN","I was travelling from Goa to Pune when I fell.",["Goa","Pune"],None),
    ("en-IN","I fell near Pune or Nashik.",["Pune","Nashik"],None),
])
def test_resolution(language,text,spans,expected):
    result = turn(text, spans, language)
    assert result["fields"].get("location") == expected
    if expected:
        assert result["provenance"]["location"]["quote"] == expected


def test_grounding_and_answer():
    session = turn("I fell.", ["Invented"])
    assert "location" not in session["fields"]
    session["next_field"] = "location"
    assert turn("Nagpur", ["Nagpur"],session=session)["fields"]["location"] == "Nagpur"


def test_offsets():
    assert pretrained.decode("नवी मुंबई",[(0,0),(0,3),(4,9)],["O","B-NEL","I-NEL"]) == ["नवी मुंबई"]


def test_marathi_city_is_not_a_relative_date():
    result = turn("ठाण्यात राहतो. कल्याण येथे रिक्षा धडकली.", ["ठाण्यात", "कल्याण"], "mr-IN")
    assert result["fields"]["location"] == "कल्याण"
    assert "incident_date" not in result["fields"]
    assert harness.ner.DATE.search("कल दिल्ली में गिरा")[0] == "कल"


def test_api_default_resolves_without_loading_models():
    request = harness.Extraction(text="I fell near Sector 42. I was treated in Delhi.")
    assert request.mode == harness.Session().mode == "resolver"
    with patch.object(pretrained, "detect", side_effect=AssertionError("unexpected model load")):
        result = asyncio.run(harness.turn(harness.blank(request.language, request.mode),
                                          harness.Message(text=request.text)))
    assert result["fields"]["location"] == "Sector 42"
