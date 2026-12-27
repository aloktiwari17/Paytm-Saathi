from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

import httpx
from ai_eval.projection_fixture import api_budget
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.services.ai.gemini_provider import GeminiProvider
from app.services.ai.mock_provider import MockAIProvider, MockSpeechProvider
from app.services.ai.sarvam_provider import SarvamSpeechProvider

KFS_SAMPLE_PDF = (
    Path(__file__).resolve().parents[1]
    / "ai_eval"
    / "real_world"
    / "data"
    / "kfs_samples"
    / "navjivan_bank_rbi_table_kfs.pdf"
)


def _build_replayed_live_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Build a TestClient backed by real GeminiProvider + SarvamSpeechProvider over httpx.MockTransport."""
    fake_wav = base64.b64encode(b"RIFF\x24\x00\x00\x00WAVEfmt ").decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "speech-to-text" in url:
            return httpx.Response(
                200,
                json={
                    "transcript": "Kal shaam 7:30 baje Andheri West mein meri bike phisal gayi",
                    "language_code": "hi-IN",
                },
            )
        if "text-to-speech" in url:
            return httpx.Response(200, json={"audios": [fake_wav]})

        # Gemini replay: inspect prompt to return valid schema-conforming JSON
        body_text = request.content.decode("utf-8", errors="replace")
        if "Classify the user's utterance" in body_text:
            payload = json.dumps({"intent": "FRAUD_CHECK", "reason": "Scam verification request"})
        elif "Key Facts Statement" in body_text:
            payload = json.dumps(
                {
                    "lender_name": "Shakti FinServe NBFC Ltd",
                    "lender_name_evidence": "Shakti FinServe NBFC Ltd",
                    "principal_rupees": 25000,
                    "principal_evidence": "Rs. 25,000",
                    "annual_interest_rate_pct": 18.0,
                    "interest_rate_evidence": "18%",
                    "apr_pct": 21.4,
                    "apr_evidence": "21.4%",
                    "tenure_months": 12,
                    "tenure_evidence": "12 months",
                    "emi_rupees": 2292,
                    "emi_evidence": "Rs. 2,292",
                }
            )
        elif "Analyze the untrusted message" in body_text:
            if "2500" in body_text and ("transfer" in body_text or "bhej" in body_text):
                payload = json.dumps(
                    {
                        "risk_tier": "HIGH_RISK",
                        "incident_category": "DECEPTION_PAYMENT",
                        "scam_type": "fake_customer_support_impersonation",
                        "money_already_lost": True,
                        "payment_authorized_by_user": True,
                        "impersonated_entity": "Zomato",
                        "channel": "phone_call",
                        "needs_more_info": False,
                    }
                )
            elif "petrol pump" in body_text.lower() or "fail" in body_text.lower():
                payload = json.dumps(
                    {
                        "risk_tier": "NO_OBVIOUS_INDICATORS",
                        "incident_category": "ORDINARY_PAYMENT_DISPUTE",
                        "scam_type": "payment_failed_deducted",
                        "money_already_lost": False,
                        "payment_authorized_by_user": True,
                        "impersonated_entity": None,
                        "channel": "upi",
                        "needs_more_info": False,
                    }
                )
            else:
                payload = json.dumps(
                    {
                        "risk_tier": "HIGH_RISK",
                        "incident_category": "ATTEMPTED_SCAM",
                        "scam_type": "advance_fee_incentive",
                        "money_already_lost": False,
                        "payment_authorized_by_user": None,
                        "impersonated_entity": "Swiggy",
                        "channel": "phone_call",
                        "needs_more_info": False,
                    }
                )
        elif "Grade whether the user's answer" in body_text:
            payload = json.dumps({"grades": [{"item_id": "tb1", "status": "correct"}]})
        elif "accident" in body_text.lower() or "insurance" in body_text.lower():
            payload = json.dumps(
                {
                    "incident_date_text": None,
                    "incident_time_text": None,
                    "location": None,
                    "injury_occurred": None,
                    "vehicle_damage": None,
                }
            )
        else:
            # Generic text/explanation response
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [{"text": "Aapka loan ₹25,000 ka hai aur EMI ₹2,292 hai."}]
                            }
                        }
                    ]
                },
            )
        return httpx.Response(
            200, json={"candidates": [{"content": {"parts": [{"text": payload}]}}]}
        )

    real_cls = httpx.AsyncClient
    transport = httpx.MockTransport(handler)

    def _factory(*args: Any, **kwargs: Any) -> httpx.AsyncClient:
        kwargs["transport"] = transport
        return real_cls(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", _factory)
    app = create_app(
        settings=Settings(ai_provider_mode="gemini", speech_provider_mode="sarvam", speech_daily_request_limit=10),
        ai_provider=GeminiProvider(api_key="replay-key", model="gemini-replay", timeout_s=5.0),
        speech_provider=SarvamSpeechProvider(api_key="replay-sarvam-key", timeout_s=5.0),
    )
    return TestClient(app)


@pytest.fixture(params=["offline", "replayed_live"])
def golden_client(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    if request.param == "offline":
        app = create_app(
            settings=Settings(ai_provider_mode="mock", speech_provider_mode="mock"),
            ai_provider=MockAIProvider(),
            speech_provider=MockSpeechProvider(),
        )
        return TestClient(app)
    return _build_replayed_live_client(monkeypatch)


# ---------------------------------------------------------------------------
# 13 Golden Demo Scenarios (run BOTH offline AND in replayed-live mode)
# ---------------------------------------------------------------------------
def test_golden_01_root_and_api_health(golden_client: TestClient) -> None:
    assert golden_client.get("/health").status_code == 200
    assert golden_client.get("/api/v1/health").status_code == 200


def test_golden_02_capabilities_and_selected_config(golden_client: TestClient) -> None:
    r = golden_client.get("/api/v1/ai/capabilities")
    assert r.status_code == 200
    body = r.json()
    assert body["is_simulated"] is True
    assert len(body["selected_approaches"]) >= 10


def test_golden_03_intent_routing_emergency_override(golden_client: TestClient) -> None:
    r = golden_client.post(
        "/api/v1/ai/intent/route",
        json={
            "utterance": "Maine 2500 transfer kar diye aur ab phone nahi utha raha",
            "language": "hinglish",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["intent"] == "FRAUD_LOST_MONEY"
    assert body["emergency_triggered"] is True


def test_golden_04_fraud_scam_call_hinglish(golden_client: TestClient) -> None:
    r = golden_client.post(
        "/api/v1/ai/fraud/analyze",
        json={
            "text": "Zomato support se bol raha hu, aapka account block ho jayega, abhi 500 rupaye bhejo incentive release karne ke liye",
            "language": "auto",
        },
    )
    assert r.status_code == 200
    assert r.json()["risk_tier"] == "HIGH_RISK"


def test_golden_05_fraud_deception_payment_emergency(golden_client: TestClient) -> None:
    r = golden_client.post(
        "/api/v1/ai/fraud/analyze",
        json={
            "text": "Aaj subah 10 baje ek bande ka call aaya jo Zomato support se bol raha tha, usne account block hone ki baat kahi. Maine 2500 transfer kar diye aur ab phone nahi utha raha",
            "language": "auto",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["risk_tier"] == "HIGH_RISK"
    assert body["emergency"] is True
    assert body["incident_category"] == "DECEPTION_PAYMENT"
    assert body["payment_authorized_by_user"] is True


def test_golden_06_fraud_ordinary_payment_dispute_not_high_risk(golden_client: TestClient) -> None:
    r = golden_client.post(
        "/api/v1/ai/fraud/analyze",
        json={
            "text": "Petrol pump par UPI payment fail ho gaya par ₹500 account se kat gaye, refund kab aayega?",
            "language": "hinglish",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["risk_tier"] == "NO_OBVIOUS_INDICATORS"
    assert body["emergency"] is False


def test_golden_07_insurance_no_hallucination_on_vague_utterance(golden_client: TestClient) -> None:
    r = golden_client.post(
        "/api/v1/ai/insurance/intake",
        json={
            "utterance": "kal raat accident hua",
            "language": "hinglish",
            "reference_now_ist": "2026-12-18T12:00:00+05:30",
        },
    )
    assert r.status_code == 200
    form = r.json()["updated_form"]
    assert form["location"]["value"] is None
    assert form["incident_time"]["value"] is None
    assert "location" in r.json()["missing_required"]


def test_golden_08_insurance_full_multilingual_extraction_and_checklist(
    golden_client: TestClient,
) -> None:
    r = golden_client.post(
        "/api/v1/ai/insurance/intake",
        json={
            "utterance": "Kal shaam 7:30 baje Andheri West mein meri bike phisal gayi, headlight toot gayi, koi chot nahi aayi",
            "language": "hinglish",
            "reference_now_ist": "2026-12-18T12:00:00+05:30",
        },
    )
    assert r.status_code == 200
    form = r.json()["updated_form"]
    assert form["location"]["value"] is not None
    assert "andheri" in str(form["location"]["value"]).lower()
    r_chk = golden_client.post(
        "/api/v1/ai/insurance/checklist",
        json={"form": form, "language": "hinglish"},
    )
    assert r_chk.status_code == 200
    assert len(r_chk.json()["items"]) >= 3


def test_golden_09_loan_kfs_extract_and_arithmetic_validation(golden_client: TestClient) -> None:
    kfs_text = (
        "KEY FACTS STATEMENT\n"
        "Lender Name: Shakti FinServe NBFC Ltd\n"
        "Loan Amount: Rs. 25,000\n"
        "Annual Interest Rate: 18%\n"
        "APR: 21.4%\n"
        "Tenure: 12 months\n"
        "Monthly EMI: Rs. 2,292\n"
        "Total Interest: Rs. 2,504\n"
        "Total Repayment Amount: Rs. 27,504\n"
        "Processing Fee: Rs. 750\n"
    )
    r = golden_client.post("/api/v1/ai/loan/kfs/extract", json={"text": kfs_text, "language": "en"})
    assert r.status_code == 200
    body = r.json()
    assert body["fields"]["principal_paise"]["value"] == 2500000
    assert body["fields"]["emi_paise"]["value"] == 229200


def test_golden_10_loan_whatif_combined_scenario(golden_client: TestClient) -> None:
    r = golden_client.post(
        "/api/v1/ai/loan/whatif",
        json={**api_budget(), "utterance": "agar 20% kam kamaya aur 2 din kaam nahi kiya", "language": "hinglish"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["combined_result"] is not None
    assert body["combined_result"]["current_balance_paise"] == 340000
    assert body["combined_result"]["foregone_income_paise"] == 170000
    assert body["combined_result"]["scenario_difference_paise"] == -255000
    assert body["combined_result"]["shortfall_paise"] == 185000
    assert body["numbers_verified"] is True


def test_golden_11_loan_teachback_strict_grading(golden_client: TestClient) -> None:
    r = golden_client.post(
        "/api/v1/ai/loan/teachback/grade",
        json={
            "user_answer": "₹2,700 har mahine",
            "expected_items": [
                {
                    "item_id": "tb1",
                    "field": "emi_paise",
                    "prompt": "Monthly EMI?",
                    "expected_value": 270000,
                }
            ],
            "language": "hinglish",
        },
    )
    assert r.status_code == 200
    assert r.json()["results"][0]["status"] == "correct"


def test_golden_12_speech_transcribe_and_synthesize(golden_client: TestClient) -> None:
    from app import store
    store.init_db()
    token = golden_client.post("/api/v1/auth/demo").json()["access_token"]
    golden_client.headers.update({"Authorization": f"Bearer {token}", "X-Allow-Paid": "true"})
    r_asr = golden_client.post(
        "/api/v1/ai/speech/transcribe",
        files={"audio": ("sample.wav", b"RIFF\x24\x00\x00\x00WAVEfmt ", "audio/wav")},
        data={"language_hint": "hinglish"},
    )
    assert r_asr.status_code == 200
    assert r_asr.json()["transcript"]

    r_tts = golden_client.post(
        "/api/v1/ai/speech/synthesize",
        json={"text": "Aapki EMI ₹2,700 hai.", "language": "hinglish"},
    )
    assert r_tts.status_code == 200
    assert r_tts.json()["audio_base64"]


def test_golden_13_twin_impact_and_complaint_draft(golden_client: TestClient) -> None:
    r_twin = golden_client.post(
        "/api/v1/ai/twin/impact",
        json={**api_budget(), "user_consented": True, "fraud_loss_paise": 150000,
              "loss_already_in_balance": False, "missed_planned_workdays": 0, "language": "hinglish"},
    )
    assert r_twin.status_code == 200
    assert r_twin.json()["projected_balance_paise"] == 190000

    r_comp = golden_client.post(
        "/api/v1/ai/fraud/complaint/extract",
        json={
            "utterance": "Aaj subah 10 baje Zomato support bolkar call aaya, maine ₹2,500 UPI se bhej diye ab phone band hai",
            "language": "hinglish",
        },
    )
    assert r_comp.status_code == 200
    form = r_comp.json()["updated_form"]
    r_draft = golden_client.post(
        "/api/v1/ai/fraud/complaint/draft",
        json={"form": form, "language": "hinglish"},
    )
    assert r_draft.status_code == 200
    assert "2,500" in r_draft.json()["english_draft"] or "2500" in r_draft.json()["english_draft"]
