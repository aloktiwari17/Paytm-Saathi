"""Sarvam REST adapters. Model replies are proposals, never executable actions."""

import base64
import json
import os

import httpx


class ProviderError(Exception):
    """Expose a stable code only. Provider bodies may echo sensitive inputs."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


async def _post(path: str, **kwargs) -> dict:
    key = os.getenv("SARVAM_API_KEY", "").strip()
    if not key:
        raise ProviderError("provider_not_configured")
    try:
        async with httpx.AsyncClient(
            base_url="https://api.sarvam.ai",
            headers={"api-subscription-key": key},
            timeout=httpx.Timeout(25, connect=5),
            transport=httpx.AsyncHTTPTransport(retries=1),
        ) as client:
            response = await client.post(path, **kwargs)
    except httpx.TimeoutException:
        raise ProviderError("provider_timeout") from None
    except (httpx.HTTPError, ValueError):
        raise ProviderError("provider_unavailable") from None

    if not response.is_success:
        code = {
            400: "provider_invalid_input",
            401: "provider_auth_failed",
            402: "provider_quota_exhausted",
            403: "provider_auth_failed",
            413: "provider_input_too_large",
            422: "provider_invalid_input",
            429: "provider_rate_limited",
        }.get(response.status_code, "provider_unavailable")
        raise ProviderError(code)
    try:
        result = response.json()
    except (ValueError, RecursionError):
        raise ProviderError("provider_invalid_response") from None
    if not isinstance(result, dict):
        raise ProviderError("provider_invalid_response")
    return result


AUDIO_FORMATS = {
    "audio/webm": "webm", "audio/mp4": "m4a", "audio/x-m4a": "m4a",
    "audio/mpeg": "mp3", "audio/mp3": "mp3", "audio/aac": "aac",
    "audio/ogg": "ogg", "audio/opus": "opus", "audio/flac": "flac",
    "audio/wav": "wav", "audio/x-wav": "wav", "audio/wave": "wav",
}


async def transcribe(audio: bytes, filename: str, mime: str, language: str) -> dict:
    """Request code-mixed text for review. Do not send the user's filename."""
    mime = mime.partition(";")[0].strip().lower()
    suffix = AUDIO_FORMATS.get(mime)
    if not suffix or not audio:
        raise ProviderError("provider_invalid_input")
    result = await _post(
        "/speech-to-text",
        data={
            "model": os.getenv("SARVAM_STT_MODEL", "saaras:v4"),
            "mode": "codemix",
            "language_code": language,
        },
        files={"file": (f"incident.{suffix}", audio, mime)},
    )
    transcript = result.get("transcript")
    if not isinstance(transcript, str) or not transcript.strip():
        raise ProviderError("speech_unclear")
    detected = result.get("language_code")
    return {
        "transcript": transcript.strip(),
        "language_code": detected if isinstance(detected, str) else language,
    }


async def synthesize(text: str, language: str) -> bytes:
    """Read a server-approved text as WAV."""
    if not text.strip() or len(text) > 2500:
        raise ProviderError("provider_invalid_input")
    result = await _post(
        "/text-to-speech",
        json={
            "model": os.getenv("SARVAM_TTS_MODEL", "bulbul:v4-flash"),
            "text": text,
            "language_code": "hi-IN" if language == "unknown" else language,
            "output_audio_codec": "wav",
        },
    )
    audios = result.get("audios")
    if not isinstance(audios, list) or len(audios) != 1:
        raise ProviderError("provider_invalid_response")
    try:
        wav = base64.b64decode(audios[0], validate=True)
    except (ValueError, TypeError):
        raise ProviderError("provider_invalid_response") from None
    if not wav.startswith(b"RIFF") or wav[8:12] != b"WAVE" or len(wav) < 44:
        raise ProviderError("provider_invalid_response")
    return wav


async def interpret(messages: list[dict], tools: list[dict]) -> dict:
    """Parse exactly one allowlisted proposal. Caller validates its field schema."""
    allowed = {tool["function"]["name"] for tool in tools}
    if not allowed:
        raise ProviderError("provider_invalid_input")
    result = await _post(
        "/v1/chat/completions",
        json={
            "model": os.getenv("SARVAM_LLM_MODEL", "sarvam-105b"),
            "messages": messages,
            "tools": tools,
            "tool_choice": "required",
            # Direct extraction avoids spending the voice turn on reasoning.
            "reasoning_effort": None,
            "temperature": 0.1,
            "max_tokens": 1600,
        },
    )
    try:
        choice = result["choices"][0]
        if choice.get("finish_reason") == "length":
            raise ValueError
        (call,) = choice["message"]["tool_calls"]
        function = call["function"]
        name = function["name"]
        if call.get("type", "function") != "function" or name not in allowed:
            raise ValueError
        arguments = json.loads(function["arguments"])
        if not isinstance(arguments, dict):
            raise ValueError
        # Reject NaN and Infinity before passing values to the application.
        json.dumps(arguments, allow_nan=False)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError, RecursionError):
        raise ProviderError("provider_invalid_response") from None
    return {"name": name, "arguments": arguments}
