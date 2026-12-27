import asyncio
import base64
import io
import json
import wave

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import sarvam


TOOLS = [{"type": "function", "function": {"name": "propose_fields"}}]
MESSAGES = [{"role": "user", "content": "fictional accident"}]
CALL = {"type": "function", "function": {"name": "propose_fields", "arguments": '{"location":"Pune"}'}}


@pytest.fixture(autouse=True)
def mock_provider(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "unit-test-key")
    for kind in ("STT", "TTS", "LLM"):
        monkeypatch.delenv(f"SARVAM_{kind}_MODEL", raising=False)
    state = {}

    def respond(request):
        state["request"] = request
        assert request.headers["api-subscription-key"] == "unit-test-key"
        if state.get("timeout"):
            raise httpx.ReadTimeout("private response")
        return httpx.Response(state.get("status", 200), json=state["response"])

    monkeypatch.setattr(httpx, "AsyncHTTPTransport", lambda **kw: httpx.MockTransport(respond))
    original_client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: original_client(
        **dict(kw, transport=httpx.MockTransport(respond))))
    return state


def test_transcript_preserves_code_mix(mock_provider):
    expected = {"transcript": "माझी bike पडली", "language_code": "mr-IN"}
    mock_provider["response"] = {**expected, "request_id": "ignored"}
    result = asyncio.run(sarvam.transcribe(b"voice", "personal.webm", "audio/webm;codecs=opus", "unknown"))
    assert result == expected
    request = mock_provider["request"]
    assert str(request.url) == "https://api.sarvam.ai/speech-to-text"
    assert b"personal" not in request.content
    for part in (b"voice", b"codemix", b"saaras:v4", b"unknown"):
        assert part in request.content


def test_empty_transcript(mock_provider):
    mock_provider["response"] = {"transcript": " "}
    with pytest.raises(sarvam.ProviderError, match="speech_unclear"):
        asyncio.run(sarvam.transcribe(b"silence", "sample.wav", "audio/wav", "hi-IN"))


def test_bulbul(mock_provider):
    wav = b"RIFF" + bytes(4) + b"WAVE" + bytes(34)
    mock_provider["response"] = {"audios": [base64.b64encode(wav).decode()]}
    assert asyncio.run(sarvam.synthesize("ठीक है", "hi-IN")) == wav
    request = mock_provider["request"]
    assert request.url.path == "/text-to-speech"
    assert json.loads(request.content) == {
        "model": "bulbul:v4-flash", "text": "ठीक है",
        "language_code": "hi-IN", "output_audio_codec": "wav",
    }


@pytest.mark.parametrize("audios", [[], ["bad"], ["YWJj"], [None], ["a", "b"]])
def test_invalid_audio(mock_provider, audios):
    mock_provider["response"] = {"audios": audios}
    with pytest.raises(sarvam.ProviderError, match="provider_invalid_response"):
        asyncio.run(sarvam.synthesize("hello", "en-IN"))


def test_tool_proposal(mock_provider):
    mock_provider["response"] = {"choices": [{"message": {"tool_calls": [CALL]}}]}
    result = asyncio.run(sarvam.interpret(MESSAGES, TOOLS))
    assert result == {"name": "propose_fields", "arguments": {"location": "Pune"}}
    request = mock_provider["request"]
    assert request.url.path == "/v1/chat/completions"
    body = json.loads(request.content)
    assert body["tools"] == TOOLS
    assert body["tool_choice"] == "required"


@pytest.mark.parametrize("calls", [
    [], [CALL, CALL], None, [{}],
    [{"function": {"name": "submit", "arguments": "{}"}}],
    [{"function": {"name": "propose_fields", "arguments": "[]"}}],
    [{"function": {"name": "propose_fields", "arguments": "bad"}}],
    [{"function": {"name": "propose_fields", "arguments": '{"amount":NaN}'}}],
])
def test_reject_bad_proposals(mock_provider, calls):
    mock_provider["response"] = {"choices": [{"message": {"tool_calls": calls}}]}
    with pytest.raises(sarvam.ProviderError, match="provider_invalid_response"):
        asyncio.run(sarvam.interpret(MESSAGES, TOOLS))


@pytest.mark.parametrize("status,code", [
    (401, "provider_auth_failed"), (402, "provider_quota_exhausted"),
    (429, "provider_rate_limited"), (503, "provider_unavailable"),
    (None, "provider_timeout"),
])
def test_safe_failure(mock_provider, status, code):
    mock_provider.update(status=status, timeout=status is None, response={"error": "private response"})
    with pytest.raises(sarvam.ProviderError) as exc:
        asyncio.run(sarvam.interpret(MESSAGES, TOOLS))
    assert str(exc.value) == exc.value.code == code


def test_missing_key(monkeypatch, mock_provider):
    monkeypatch.delenv("SARVAM_API_KEY")
    with pytest.raises(sarvam.ProviderError, match="provider_not_configured"):
        asyncio.run(sarvam.interpret(MESSAGES, TOOLS))
    assert "request" not in mock_provider


@pytest.fixture
def client(tmp_path, monkeypatch):
    from app import auth, speech_routes, store
    from app.services.ai.sarvam_provider import SarvamSpeechProvider

    monkeypatch.setenv("JWT_SECRET", "offline-speech-roundtrip-test-only" * 2)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'voice.db'}")
    monkeypatch.setattr(store, "_engine", None)
    store.init_db()
    api = FastAPI()
    api.state.speech_provider = SarvamSpeechProvider(api_key="unit-test-key")
    api.state.speech_limit = 5
    api.include_router(speech_routes.router)
    try:
        with TestClient(api) as session:
            assert session.post("/speech/synthesize", json={"text": "hello"}).status_code == 401
            token = auth.login()["access_token"]
            session.headers.update({"Authorization": f"Bearer {token}", "X-Allow-Paid": "true"})
            yield session
    finally:
        store._engine.dispose()


@pytest.mark.parametrize("locale,phrase", [
    ("en-IN", "Someone asked for my OTP"),
    ("hi-IN", "किसी ने ओटीपी मांगा"),
    ("mr-IN", "त्यांनी ओटीपी मागितला"),
])
def test_speech_roundtrip(client, mock_provider, locale, phrase):
    mock_provider["response"] = {"transcript": phrase, "language_code": locale}
    transcript = client.post(
        "/speech/transcribe", files={"file": ("clip.webm", b"voice", "audio/webm")},
        data={"language": locale},
    )
    assert transcript.json() == {
        "transcript": phrase, "language_code": locale, "requires_review": True,
        "confidence": None, "uncertain": True,
    }
    assert transcript.headers["cache-control"] == "no-store"
    wav = b"RIFF" + bytes(4) + b"WAVE" + bytes(34)
    mock_provider["response"] = {"audios": [base64.b64encode(wav).decode()]}
    result = client.post("/speech/synthesize", json={"text": phrase, "language": locale})
    assert json.loads(mock_provider["request"].content)["target_language_code"] == locale
    assert result.headers["content-type"] == "audio/wav"
    assert result.content == wav


def test_reject_sensitive_text(client, mock_provider):
    result = client.post("/speech/synthesize", json={"text": "OTP 1234"})
    assert result.status_code == 422
    assert "request" not in mock_provider


@pytest.mark.parametrize("mime,data,status", [
    ("audio/wav", b"", 422), ("audio/wav", b"broken", 422),
    ("text/plain", b"hello", 415), ("audio/webm", bytes(4 * 1024 * 1024 + 1), 413),
], ids=["empty", "malformed", "wrong-type", "oversize"])
def test_reject_bad_upload(client, mock_provider, mime, data, status):
    response = client.post("/speech/transcribe", files={"file": ("clip", data, mime)})
    assert response.status_code == status
    assert "request" not in mock_provider


def test_wav_duration(client, mock_provider):
    audio = io.BytesIO()
    with wave.open(audio, "wb") as output:
        output.setparams((1, 2, 16000, 0, "NONE", ""))
        output.writeframes(bytes(31 * 16000 * 2))
    response = client.post(
        "/speech/transcribe", files={"file": ("clip.wav", audio.getvalue(), "audio/wav")},
    )
    assert response.status_code == 422
    assert "request" not in mock_provider
