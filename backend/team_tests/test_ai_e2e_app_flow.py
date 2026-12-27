from __future__ import annotations

import io
import struct
import wave
from pathlib import Path

from fastapi import FastAPI
from ai_eval.projection_fixture import api_budget
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.ai.router import build_ai_router
from app.core.config import Settings
from app.services.ai.base import (
    AIProvider,
    AIProviderUnavailableError,
    ProviderMetadata,
    SpeechProvider,
)


class _FailingLiveAIProvider(AIProvider):
    """Simulates a live LLM provider outage to verify ZERO silent fallback to mock."""

    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            provider_name="gemini",
            model_name="gemini-3.1-flash-lite",
            is_mock=False,
            supports_vision=True,
            supports_audio=True,
        )

    async def health_check(self) -> bool:
        return False

    async def generate_structured(self, *args, **kwargs):
        raise AIProviderUnavailableError("Simulated live Gemini outage")

    async def generate_text(self, *args, **kwargs):
        raise AIProviderUnavailableError("Simulated live Gemini outage")


class _FailingLiveSpeechProvider(SpeechProvider):
    """Simulates a live speech provider outage."""

    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            provider_name="sarvam",
            model_name="saaras:v4",
            is_mock=False,
        )

    async def health_check(self) -> bool:
        return False

    async def transcribe(self, *args, **kwargs):
        raise AIProviderUnavailableError("Simulated live Sarvam ASR outage")

    async def synthesize(self, *args, **kwargs):
        raise AIProviderUnavailableError("Simulated live Sarvam TTS outage")


def _make_dummy_wav() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(struct.pack("<1600h", *([0] * 1600)))
    return buf.getvalue()


def test_e2e_all_nine_application_flows_via_http_api(client: TestClient) -> None:
    # 1. Upload native KFS PDF via HTTP multipart and retrieve extracted fields + verification_status
    kfs_pdf = (
        Path(__file__).resolve().parents[1]
        / "ai_eval"
        / "real_world"
        / "data"
        / "kfs_samples"
        / "navjivan_bank_rbi_table_kfs.pdf"
    )
    if kfs_pdf.exists():
        r_pdf = client.post(
            "/api/v1/ai/loan/kfs/extract",
            files={"file": ("kfs.pdf", kfs_pdf.read_bytes(), "application/pdf")},
        )
        assert r_pdf.status_code == 200
        body = r_pdf.json()
        assert "fields" in body and "missing_fields" in body and "verification_status" in body

    # 2. Upload scanned KFS PNG image via HTTP multipart
    img = Image.new("RGB", (900, 700), color=(248, 248, 248))
    d = ImageDraw.Draw(img)
    for idx, ln in enumerate(
        [
            "Lender: Test Finserv Ltd",
            "Principal Amount: Rs 20,000",
            "Interest Rate: 24% p.a.",
            "Tenure: 10 months",
            "Monthly EMI: Rs 2,227",
            "Processing Fee: Rs 400",
        ]
    ):
        d.text((40, 40 + idx * 80), ln, fill=(10, 10, 10))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    r_img = client.post(
        "/api/v1/ai/loan/kfs/extract",
        files={"file": ("kfs_scan.png", buf.getvalue(), "image/png")},
    )
    assert r_img.status_code == 200
    assert r_img.json()["verification_status"] in (
        "verified",
        "uncertain",
        "incomplete",
        "inconsistent",
    )

    # 3. Submit suspicious message and receive fraud assessment (no numeric probability)
    r_frd = client.post(
        "/api/v1/ai/fraud/analyze",
        json={
            "text": "Urgent KYC expired! Click bit.ly/kyc-now and share OTP to avoid account block.",
            "language": "en",
        },
    )
    assert r_frd.status_code == 200
    frd_body = r_frd.json()
    assert frd_body["risk_tier"] == "HIGH_RISK"
    assert "probability" not in str(frd_body).lower()

    # 4. Upload suspicious screenshot via HTTP multipart and receive OCR + fraud analysis
    ss = Image.new("RGB", (900, 250), color=(245, 245, 245))
    ImageDraw.Draw(ss).text(
        (20, 100), "Scan QR code and enter UPI PIN to receive Rs 2000 cashback!", fill=(15, 15, 15)
    )
    ss_buf = io.BytesIO()
    ss.save(ss_buf, format="PNG")
    r_ss = client.post(
        "/api/v1/ai/fraud/screenshot",
        files={"image": ("scam.png", ss_buf.getvalue(), "image/png")},
    )
    assert r_ss.status_code == 200
    assert r_ss.json()["risk_tier"] == "HIGH_RISK"
    assert len(r_ss.json()["extracted_text"]) > 10

    # 5. Natural-language accident description -> structured insurance fields
    r_ins = client.post(
        "/api/v1/ai/insurance/intake",
        json={
            "utterance": "Kal shaam 7 baje Andheri station ke paas bike slip ho gayi, haath mein chot lagi",
            "language": "hinglish",
        },
    )
    assert r_ins.status_code == 200
    ins_body = r_ins.json()
    assert ins_body["updated_form"]["injury_occurred"]["value"] is True
    assert isinstance(ins_body["missing_required"], list)

    # 6. Submit audio -> transcription endpoint
    r_asr = client.post(
        "/api/v1/ai/speech/transcribe",
        files={"audio": ("clip.wav", _make_dummy_wav(), "audio/wav")},
        data={"language_hint": "hinglish"},
    )
    assert r_asr.status_code == 200
    assert "transcript" in r_asr.json()

    # 7. Loan explanation with deterministic numeric verification
    r_kfs_txt = client.post(
        "/api/v1/ai/loan/kfs/extract",
        json={
            "text": (
                "Lender: Demo NBFC\nPrincipal Amount: Rs 20,000\nInterest Rate: 24% p.a.\n"
                "APR: 27%\nTenure: 8 months\nEMI: Rs 2,700\nTotal Repayment: Rs 21,600\n"
                "Total Interest: Rs 1,600\nProcessing Fee: Rs 400\n"
            )
        },
    )
    assert r_kfs_txt.status_code == 200
    r_exp = client.post(
        "/api/v1/ai/loan/explain",
        json={
            "verified_facts": {
                k: v["value"] for k, v in r_kfs_txt.json()["fields"].items() if isinstance(v, dict)
            },
            "language": "hinglish",
        },
    )
    assert r_exp.status_code == 200
    assert r_exp.json()["numbers_verified"] is True

    # 8. Deterministic EMI shortfall what-if calculation
    r_wi = client.post(
        "/api/v1/ai/loan/whatif",
        json={**api_budget(),
            "utterance": "Agar iss hafte 1200 kam kamaya toh kya EMI bhar paunga?",
            "language": "hinglish",
        },
    )
    assert r_wi.status_code == 200
    wi_body = r_wi.json()
    assert wi_body["results"][0]["shortfall_paise"] >= 0

    # 9. Offline emergency guidance works with ALL external LLM/speech providers failing (no silent mock fallback!)
    token = client.post("/api/v1/auth/demo").json()["access_token"]
    outage_app = FastAPI()
    outage_app.include_router(
        build_ai_router(
            settings=Settings(
                ai_provider_mode="gemini", speech_provider_mode="sarvam", environment="production",
                speech_daily_request_limit=5
            ),
            ai_provider=_FailingLiveAIProvider(),
            speech_provider=_FailingLiveSpeechProvider(),
            app=outage_app,
        ),
        prefix="/api/v1",
    )
    with TestClient(outage_app) as outage_client:
        r_em = outage_client.get("/api/v1/ai/fraud/emergency-content?language=hinglish")
        assert r_em.status_code == 200
        assert r_em.json()["content"]["helpline"] == "1930"
        assert r_em.json()["meta"]["is_mock"] is False

        # Live fraud endpoint degrades deterministically (degraded=True, is_mock=False) — never silent mock!
        r_deg = outage_client.post(
            "/api/v1/ai/fraud/analyze",
            json={"text": "Mere account se bina bataye 5000 kat gaye", "language": "hinglish"},
        )
        assert r_deg.status_code == 200
        assert r_deg.json()["emergency"] is True
        assert r_deg.json()["meta"]["is_mock"] is False

        # Live speech outage returns retryable error envelope (never silent mock!)
        outage_client.headers.update({"Authorization": f"Bearer {token}", "X-Allow-Paid": "true"})
        r_sp_err = outage_client.post(
            "/api/v1/ai/speech/transcribe",
            files={"audio": ("clip.wav", _make_dummy_wav(), "audio/wav")},
            data={"language_hint": "hinglish"},
        )
        assert r_sp_err.status_code in (502, 503)
        assert "error" in r_sp_err.json()
        assert r_sp_err.json()["error"]["retryable"] is True
