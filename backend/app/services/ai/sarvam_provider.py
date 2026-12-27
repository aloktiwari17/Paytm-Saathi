from __future__ import annotations

import asyncio
import base64
import time

import httpx

from app.ai.safety.redact import redact_sensitive_text
from app.services.ai.base import (
    AIProviderUnavailableError,
    ProviderMetadata,
    SpeechProvider,
    SynthesizedAudio,
    Transcript,
)
from app.services.ai.resilience import CircuitBreaker, run_with_resilience

_USER_AGENT = "Saathi/1.0"

_LANG_TO_BCP47 = {
    "en": "en-IN",
    "hi": "hi-IN",
    "mr": "mr-IN",
    "hinglish": "hi-IN",
    "romanized_mr": "mr-IN",
}

_BCP47_TO_LANG = {
    "en-IN": "en",
    "hi-IN": "hi",
    "mr-IN": "mr",
}


class SarvamSpeechProvider(SpeechProvider):
    """Async httpx client for Sarvam AI Saaras ASR and Bulbul TTS REST APIs."""

    def __init__(
        self,
        api_key: str,
        *,
        asr_model: str = "saaras:v4",
        tts_model: str = "bulbul:v3",
        tts_speaker: str = "shubh",
        timeout_s: float = 30.0,
        max_retries: int = 2,
        max_concurrency: int = 6,
        circuit_breaker_threshold: int = 5,
        circuit_breaker_reset_s: float = 60.0,
    ) -> None:
        self._api_key = api_key
        self._asr_model = asr_model
        self._tts_model = tts_model
        self._tts_speaker = tts_speaker
        self._timeout_s = timeout_s
        self._max_retries = max_retries
        self._semaphore = asyncio.Semaphore(max(1, max_concurrency))
        self._breaker = CircuitBreaker(circuit_breaker_threshold, circuit_breaker_reset_s)
        self._base_url = "https://api.sarvam.ai"

    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            provider_name="sarvam",
            is_mock=False,
            model_name=f"{self._asr_model}/{self._tts_model}",
        )

    async def health_check(self) -> bool:
        return bool(self._api_key) and not self._breaker.is_open

    async def transcribe(
        self,
        audio_bytes: bytes,
        mime: str,
        language_hint: str = "auto",
    ) -> Transcript:
        if not self._api_key:
            raise AIProviderUnavailableError(
                "SARVAM_API_KEY is not configured.",
                provider="sarvam",
                retryable=False,
            )

        ext = "wav" if "wav" in mime else ("mp3" if "mpeg" in mime or "mp3" in mime else "webm")
        if language_hint in ("hinglish", "romanized_mr"):
            mode = "translit"
        elif language_hint in ("auto", ""):
            mode = "codemix"
        else:
            mode = "transcribe"
        form_data: dict[str, str] = {
            "model": self._asr_model,
            "mode": mode,
        }
        if language_hint in _LANG_TO_BCP47 and language_hint != "hinglish":
            form_data["language_code"] = _LANG_TO_BCP47[language_hint]

        async def _do_post() -> Transcript:
            t0 = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=self._timeout_s) as client:
                    resp = await client.post(
                        f"{self._base_url}/speech-to-text",
                        headers={
                            "api-subscription-key": self._api_key,
                            "User-Agent": _USER_AGENT,
                        },
                        files={"file": (f"audio.{ext}", audio_bytes, mime or "audio/wav")},
                        data=form_data,
                    )
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                raise AIProviderUnavailableError(
                    f"Sarvam ASR network/timeout error: {type(exc).__name__}",
                    provider="sarvam",
                    retryable=True,
                ) from exc

            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            if resp.status_code in (429, 500, 502, 503, 504):
                raise AIProviderUnavailableError(
                    f"Sarvam ASR transient HTTP {resp.status_code}",
                    provider="sarvam",
                    retryable=True,
                )
            if resp.status_code >= 400:
                raise AIProviderUnavailableError(
                    f"Sarvam ASR HTTP {resp.status_code}",
                    provider="sarvam",
                    retryable=False,
                )

            body = resp.json()
            raw_text = str(body.get("transcript") or "").strip()
            if not raw_text:
                raise AIProviderUnavailableError("Speech unclear", provider="sarvam", retryable=False)
            safe_text = redact_sensitive_text(raw_text).text
            lang_code = body.get("language_code", "hi-IN")
            detected = _BCP47_TO_LANG.get(lang_code, "hinglish")
            if language_hint == "hinglish":
                detected = "hinglish"
            # Language detection probability is not transcription confidence.
            score=body.get("transcript_confidence")
            prob=float(score) if isinstance(score,(float,int)) and 0<=score<=1 else 0.0
            return Transcript(
                text=safe_text,
                language=detected,
                confidence=prob,
                provider="sarvam",
                model=self._asr_model,
                is_mock=False,
                latency_ms=latency_ms,
            )

        return await run_with_resilience(
            _do_post,
            provider_name="sarvam",
            breaker=self._breaker,
            semaphore=self._semaphore,
            max_retries=self._max_retries,
        )

    async def synthesize(
        self,
        text: str,
        language: str = "hinglish",
    ) -> SynthesizedAudio:
        if not self._api_key:
            raise AIProviderUnavailableError(
                "SARVAM_API_KEY is not configured.",
                provider="sarvam",
                retryable=False,
            )

        safe_text = redact_sensitive_text(text).text
        target_bcp47 = _LANG_TO_BCP47.get(language, "hi-IN")
        payload = {
            "text": safe_text,
            "target_language_code": target_bcp47,
            "model": self._tts_model,
            "speaker": self._tts_speaker,
        }

        if self._tts_model.startswith("bulbul:v4"):
            payload["language_code"] = payload.pop("target_language_code")
            payload["output_audio_codec"] = "wav"

        async def _do_post() -> SynthesizedAudio:
            t0 = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=self._timeout_s) as client:
                    resp = await client.post(
                        f"{self._base_url}/text-to-speech",
                        headers={
                            "api-subscription-key": self._api_key,
                            "Content-Type": "application/json",
                            "User-Agent": _USER_AGENT,
                        },
                        json=payload,
                    )
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                raise AIProviderUnavailableError(
                    f"Sarvam TTS network/timeout error: {type(exc).__name__}",
                    provider="sarvam",
                    retryable=True,
                ) from exc

            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            if resp.status_code in (429, 500, 502, 503, 504):
                raise AIProviderUnavailableError(
                    f"Sarvam TTS transient HTTP {resp.status_code}",
                    provider="sarvam",
                    retryable=True,
                )
            if resp.status_code >= 400:
                raise AIProviderUnavailableError(
                    f"Sarvam TTS HTTP {resp.status_code}: {resp.text[:200]}",
                    provider="sarvam",
                    retryable=False,
                )

            body = resp.json()
            audios = body.get("audios") or []
            if not audios:
                raise AIProviderUnavailableError(
                    "Sarvam TTS returned empty audio list.",
                    provider="sarvam",
                    retryable=True,
                )
            audio_bytes = base64.b64decode(audios[0])
            return SynthesizedAudio(
                audio_bytes=audio_bytes,
                mime_type="audio/wav",
                language=language,
                provider="sarvam",
                model=self._tts_model,
                is_mock=False,
                latency_ms=latency_ms,
            )

        return await run_with_resilience(
            _do_post,
            provider_name="sarvam",
            breaker=self._breaker,
            semaphore=self._semaphore,
            max_retries=self._max_retries,
        )
