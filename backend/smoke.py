"""Local end-to-end demo. Uses offline NER only."""
import sys
from datetime import datetime, timedelta, timezone
import httpx

stories = {
    "hinglish": "Kal raat 8 baje Andheri East mein delivery karte waqt meri bike slip ho gayi. Mere haath mein chot lagi aur hospital mein 3500 rupaye kharch hue.",
    "hi-IN": "कल शाम 6 बजे पुणे स्टेशन के पास मेरी बाइक फिसल गई। मेरे दाहिने हाथ में चोट लगी।",
    "mr-IN": "काल सकाळी ९ वाजता पुणे स्टेशनजवळ माझी दुचाकी घसरली. माझ्या डाव्या हाताला दुखापत झाली.",
    "en-IN": "Yesterday at 14:30 my bike skidded near Pune station and I injured my left knee.",
}


def check(client, language):
    def post(path, **body):
        response = client.post(path, json=body)
        response.raise_for_status()
        return response.json()

    session = post("claims/extract", text=stories[language], language=language)
    print(language, session["fields"], session["conflicts"])
    yesterday = datetime.now(timezone(timedelta(hours=5, minutes=30))).date() - timedelta(days=1)
    assert session["fields"].get("incident_date") == yesterday.isoformat()
    assert session["fields"].get("incident_time") == dict(zip(stories, ["20:00", "18:00", "09:00", "14:30"]))[language]
    assert session["ready_for_review"]
    claim = post("claims", policy_id="rider-accident", session_id=session["id"])
    path = "claims/" + claim["id"]
    review = client.get(path + "/review").raise_for_status().json()
    assert review["ready"]
    body = dict(confirmed=True, revision=review["revision"], key=claim["id"])
    assert post(path + "/submit", timeout=True, **body)["receipt"] is None
    receipt = post(path + "/submit", **body)["receipt"]
    assert receipt == post(path + "/submit", **body)["receipt"]
    current = post("demo/advance", claim_id=claim["id"])
    assert current["status"] == "needs_info"
    for doc in review["missing_documents"]:
        current = post(path + "/documents", document=doc, revision=current["revision"])
    assert client.get(path + "/status").raise_for_status().json()["status"] == "under_review"
    print(language, "passed through under_review")


if __name__ == "__main__":
    with httpx.Client(base_url="http://127.0.0.1:8000/api/v1/", timeout=45, trust_env=False) as client:
        token = client.post("auth/demo", json={}).raise_for_status().json()["access_token"]
        client.headers["Authorization"] = "Bearer " + token
        failures = []
        try:
            for lang in sys.argv[1:] or stories:
                try:
                    check(client, lang)
                except (AssertionError, httpx.HTTPError) as error:
                    failures.append(lang)
                    print(lang, "failed", str(error))
        finally:
            client.post("demo/reset", json={}).raise_for_status()
        if failures:
            sys.exit("Check: " + ", ".join(failures))
