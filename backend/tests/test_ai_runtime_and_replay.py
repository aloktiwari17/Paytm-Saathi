from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from ai_eval.metrics import bootstrap_stat_ci, macro_f1, paired_bootstrap_diff_ci
from app.ai.models import loader as model_loader
from app.core.config import Settings
from app.main import create_app
from app.services.ai.base import AIProviderUnavailableError, MediaInput
from app.services.ai.gemini_provider import GeminiProvider
from app.services.ai.mock_provider import MockSpeechProvider
from app.services.ai.openai_provider import OpenAIProvider
from app.services.ai.sarvam_provider import SarvamSpeechProvider


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


class _DummyStruct(BaseModel):
    label: str
    score: int


_REAL_ASYNC_CLIENT = httpx.AsyncClient


def _patch_httpx_transport(monkeypatch: pytest.MonkeyPatch, handler) -> None:
    transport = httpx.MockTransport(handler)

    def _factory(*args: Any, **kwargs: Any) -> httpx.AsyncClient:
        kwargs["transport"] = transport
        return _REAL_ASYNC_CLIENT(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", _factory)


# ---------------------------------------------------------------------------
# 2.1 Bootstrap CI Mathematical Invariant
# ---------------------------------------------------------------------------
def test_bootstrap_stat_ci_contains_point_estimate_for_macro_f1() -> None:
    pairs = [
        ("HIGH_RISK", "HIGH_RISK"),
        ("HIGH_RISK", "HIGH_RISK"),
        ("HIGH_RISK", "SUSPICIOUS"),
        ("SUSPICIOUS", "SUSPICIOUS"),
        ("NO_OBVIOUS_INDICATORS", "NO_OBVIOUS_INDICATORS"),
        ("NO_OBVIOUS_INDICATORS", "NO_OBVIOUS_INDICATORS"),
        ("NO_OBVIOUS_INDICATORS", "SUSPICIOUS"),
        ("INSUFFICIENT_INFORMATION", "INSUFFICIENT_INFORMATION"),
    ] * 10
    pt, lo, hi = bootstrap_stat_ci(
        pairs,
        lambda s: macro_f1([a for a, _ in s], [b for _, b in s]),
        n_resamples=300,
    )
    assert lo <= pt <= hi
    assert 0.0 <= lo <= hi <= 1.0

    # Paired bootstrap diff on identical predictions has diff == 0 and CI spanning 0
    diff, dlo, dhi = paired_bootstrap_diff_ci(
        pairs,
        pairs,
        lambda s: macro_f1([a for a, _ in s], [b for _, b in s]),
        n_resamples=200,
    )
    assert diff == 0.0
    assert dlo <= 0.0 <= dhi


# ---------------------------------------------------------------------------
# 3.1 Artifact Self-Heal on Missing / Version-Mismatched Artifacts
# ---------------------------------------------------------------------------
def test_artifact_loader_self_heals_when_missing_or_version_mismatch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_artifacts = tmp_path / "artifacts"
    fake_artifacts.mkdir()
    # Write a stale model_card with wrong sklearn_version and no joblib files
    (fake_artifacts / "model_card.json").write_text(
        json.dumps({"schema_version": "2.0", "sklearn_version": "0.0.1", "trained_models": {}}),
        encoding="utf-8",
    )

    monkeypatch.setattr(model_loader, "ARTIFACTS_DIR", fake_artifacts)
    monkeypatch.setattr(model_loader, "MODEL_CARD_PATH", fake_artifacts / "model_card.json")

    import app.ai.models.train_models as tm

    monkeypatch.setattr(tm, "ARTIFACTS_DIR", fake_artifacts)

    loaded = model_loader.load_verified_artifact("intent_tfidf_lr.joblib", allow_self_heal=True)
    assert loaded is not None
    assert (fake_artifacts / "intent_tfidf_lr.joblib").exists()
    assert (fake_artifacts / "fraud_tfidf_lr.joblib").exists()
    card = json.loads((fake_artifacts / "model_card.json").read_text(encoding="utf-8"))
    assert card["sklearn_version"] != "0.0.1"


# ---------------------------------------------------------------------------
# 3.2 Replayed HTTP Fixtures (Gemini, OpenAI, Sarvam) without API keys
# ---------------------------------------------------------------------------
@pytest.mark.anyio
async def test_gemini_structured_success_repair_retry_429_vision_and_circuit_breaker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        calls.append(body)
        idx = len(calls)
        # Call 1: return 429 rate-limit -> should retry
        if idx == 1:
            return httpx.Response(429, json={"error": {"message": "Rate limited"}})
        # Call 2: return invalid JSON -> should trigger repair retry
        if idx == 2:
            return httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": "NOT VALID JSON {["}]}}]},
            )
        # Call 3: valid structured JSON after repair
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"text": '{"label": "HIGH_RISK", "score": 9}'}]}}
                ],
                "usageMetadata": {"promptTokenCount": 20, "candidatesTokenCount": 12},
            },
        )

    _patch_httpx_transport(monkeypatch, handler)
    provider = GeminiProvider(api_key="test-replay-key", model="gemini-test", timeout_s=5.0)
    res = await provider.generate_structured("sys", "user text", _DummyStruct)
    assert res.data.label == "HIGH_RISK"
    assert res.data.score == 9
    assert len(calls) >= 3

    # Vision multimodal call includes inlineData
    calls.clear()
    res_vis = await provider.generate_structured(
        "sys",
        "inspect screenshot",
        _DummyStruct,
        images=[MediaInput(data=b"\x89PNG\r\n\x1a\nfake", mime_type="image/png")],
    )
    assert res_vis.data.label == "HIGH_RISK"
    parts = calls[0]["contents"][0]["parts"]
    assert any("inlineData" in p or "inline_data" in p for p in parts)

    # Repeated 503 opens circuit breaker
    def fail_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": {"message": "Unavailable"}})

    _patch_httpx_transport(monkeypatch, fail_handler)
    cb_provider = GeminiProvider(api_key="test-replay-key", model="gemini-test", timeout_s=2.0)
    for _ in range(4):
        with pytest.raises(AIProviderUnavailableError):
            await cb_provider.generate_structured("sys", "hi", _DummyStruct)


@pytest.mark.anyio
async def test_openai_structured_and_retry_replay(monkeypatch: pytest.MonkeyPatch) -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(500, json={"error": {"message": "transient"}})
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": '{"label": "OK", "score": 7}'}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            },
        )

    _patch_httpx_transport(monkeypatch, handler)
    provider = OpenAIProvider(api_key="test-openai-key", model="gpt-4o-mini", timeout_s=5.0)
    res = await provider.generate_structured("sys", "hello", _DummyStruct)
    assert res.data.label == "OK"
    assert res.data.score == 7
    assert attempts == 2


@pytest.mark.anyio
async def test_sarvam_asr_and_tts_replay(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_wav = base64.b64encode(b"RIFF\x24\x00\x00\x00WAVEfmt ").decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        if "speech-to-text" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "transcript": "Kal shaam Andheri mein meri bike phisal gayi",
                    "language_code": "hi-IN",
                },
            )
        if "text-to-speech" in str(request.url):
            return httpx.Response(200, json={"audios": [fake_wav]})
        return httpx.Response(404)

    _patch_httpx_transport(monkeypatch, handler)
    sp = SarvamSpeechProvider(api_key="test-sarvam-key", timeout_s=5.0)
    tr = await sp.transcribe(b"RIFF....WAVE", "audio/wav", "hinglish")
    assert "Andheri" in tr.text
    assert tr.is_mock is False

    tts = await sp.synthesize("Aapki EMI 2700 rupaye hai", "hinglish")
    assert tts.audio_bytes.startswith(b"RIFF")
    assert tts.is_mock is False


# ---------------------------------------------------------------------------
# 3.3 Runtime Selection Tests + /api/v1/ai/capabilities
# ---------------------------------------------------------------------------
def test_capabilities_exposes_selection_hash_and_hard_set_summary(client: TestClient) -> None:
    r = client.get("/api/v1/ai/capabilities")
    assert r.status_code == 200
    body = r.json()
    assert body["benchmark_summary_hash"]
    assert "fraud_text" in body["selected_approaches"]
    assert body["selected_approaches"]["fraud_text"]["fallback"] == "F_ENSEMBLE"
    assert "independent_hard_set_summary" in body
    assert "fraud_text" in body["independent_hard_set_summary"]
    assert body["independent_hard_set_summary"]["fraud_text"]["n_samples"] >= 200


def test_runtime_live_selection_and_degraded_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    # 1. Live provider succeeds -> meta.approach == preferred_when_live ("F6"), degraded == False
    def ok_handler(request: httpx.Request) -> httpx.Response:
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
        return httpx.Response(
            200, json={"candidates": [{"content": {"parts": [{"text": payload}]}}]}
        )

    _patch_httpx_transport(monkeypatch, ok_handler)
    live_ai = GeminiProvider(api_key="test-live-key", model="gemini-replay", timeout_s=5.0)
    app = create_app(
        settings=Settings(ai_provider_mode="gemini", speech_provider_mode="mock"),
        ai_provider=live_ai,
        speech_provider=MockSpeechProvider(),
    )
    live_client = TestClient(app)

    r_ok = live_client.post(
        "/api/v1/ai/fraud/analyze",
        json={"text": "Caller asking for Rs 500 to unlock Swiggy bonus", "language": "en"},
    )
    assert r_ok.status_code == 200
    b_ok = r_ok.json()
    assert b_ok["risk_tier"] == "HIGH_RISK"
    assert b_ok["meta"]["approach"] == "F6"
    assert b_ok["meta"]["degraded"] is False

    # 2. Live provider fails with 503 -> graceful fallback to F_ENSEMBLE with degraded == True
    def fail_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": {"message": "Service Unavailable"}})

    _patch_httpx_transport(monkeypatch, fail_handler)
    # Use a fresh provider so circuit breaker starts closed
    failing_ai = GeminiProvider(api_key="test-live-key", model="gemini-replay", timeout_s=2.0)
    app2 = create_app(
        settings=Settings(ai_provider_mode="gemini", speech_provider_mode="mock"),
        ai_provider=failing_ai,
        speech_provider=MockSpeechProvider(),
    )
    fail_client = TestClient(app2)

    r_fb = fail_client.post(
        "/api/v1/ai/fraud/analyze",
        json={"text": "Unknown caller asking about my wallet details", "language": "en"},
    )
    assert r_fb.status_code == 200
    b_fb = r_fb.json()
    assert b_fb["meta"]["degraded"] is True
    assert b_fb["meta"]["approach"] == "F_ENSEMBLE"


def test_docs_in_sync_with_selected_config():
    """Ensure README.md, docs/ai-integration.md, and docs/api-contracts.md match selected_config.json."""
    import subprocess
    import sys

    backend_dir = Path(__file__).resolve().parents[1]
    proc = subprocess.run(
        [sys.executable, str(backend_dir / "scripts" / "sync_docs_from_config.py"), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"Docs drifted from selected_config.json: {proc.stderr}"


def test_capabilities_exposes_benchmarked_flag(client):
    resp = client.get("/api/v1/ai/capabilities")
    assert resp.status_code == 200
    body = resp.json()
    approaches = body["selected_approaches"]
    assert approaches["emergency"]["benchmarked"] is True
    assert "benchmarked" in approaches["fraud_text"]
    assert isinstance(approaches["fraud_text"]["benchmarked"], bool)


def test_multilingual_embed_fallback_when_unavailable(monkeypatch):
    """When fastembed/ONNX is unavailable, multilingual embedding approaches cleanly fall back."""
    from app.ai.fraud.analyze import analyze_fraud_f3_multilingual_embed
    from app.ai.intent.router_service import route_intent_multilingual_embed
    from app.ai.models import loader as model_loader

    model_loader.reset_multilingual_embedder_cache()
    monkeypatch.setattr(model_loader, "get_multilingual_embedder", lambda: None)
    assert model_loader.is_multilingual_embed_available() is False

    fraud_out = analyze_fraud_f3_multilingual_embed(
        "Bhai Rapido ka bonus aaya hai, QR scan karo paisa milega", "hinglish"
    )
    assert fraud_out["risk_tier"].value == "HIGH_RISK"

    intent_out = route_intent_multilingual_embed("Mere account se paise kat gaye", "hinglish")
    assert intent_out[0] is not None
    model_loader.reset_multilingual_embedder_cache()


def test_multilingual_embed_capability_when_available(monkeypatch):
    """When fastembed/ONNX is available, is_multilingual_embed_available() reports True."""
    from app.ai.models import loader as model_loader

    class _DummyEmbedder:
        def embed(self, texts):
            import numpy as np

            return [np.zeros(384, dtype=float) for _ in texts]

    model_loader.reset_multilingual_embedder_cache()
    monkeypatch.setattr(model_loader, "get_multilingual_embedder", lambda: _DummyEmbedder())
    assert model_loader.is_multilingual_embed_available() is True
    vecs = model_loader.embed_texts_multilingual(["hello"])
    assert vecs is not None and len(vecs) == 1 and len(vecs[0]) == 384
    model_loader.reset_multilingual_embedder_cache()
