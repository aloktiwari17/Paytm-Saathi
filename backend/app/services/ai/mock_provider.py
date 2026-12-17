from __future__ import annotations

import io
import math
import struct
import time
import types
import wave
from enum import Enum
from typing import Any, Union, get_args, get_origin

from pydantic import BaseModel

from app.ai.safety.redact import redact_sensitive_text
from app.services.ai.base import (
    AIProvider,
    LLMUsage,
    MediaInput,
    ParsedResult,
    ProviderMetadata,
    SpeechProvider,
    SynthesizedAudio,
    TextResult,
    Transcript,
)


def _default_for_annotation(annotation: Any) -> Any:
    origin = get_origin(annotation)
    args = get_args(annotation)

    if origin is Union or isinstance(annotation, types.UnionType):
        non_none = [a for a in args if a is not type(None)]
        if type(None) in args:
            return None
        if non_none:
            return _default_for_annotation(non_none[0])

    if origin is list:
        return []
    if origin is dict:
        return {}
    if isinstance(annotation, type) and issubclass(annotation, Enum):
        members = list(annotation)
        return members[0] if members else None
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return _build_schema_instance(annotation)
    if annotation is str:
        return ""
    if annotation is int:
        return 0
    if annotation is float:
        return 0.0
    if annotation is bool:
        return False
    return None


def _build_schema_instance(schema: type[BaseModel]) -> BaseModel:
    """Deterministically construct a valid instance of any Pydantic v2 schema."""
    values: dict[str, Any] = {}
    for name, field_info in schema.model_fields.items():
        if not field_info.is_required():
            continue
        values[name] = _default_for_annotation(field_info.annotation)
    return schema.model_validate(values)


def _generate_silent_wav(duration_s: float = 0.25, sample_rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    n_samples = int(duration_s * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            val = int(1200 * math.sin(2.0 * math.pi * 440.0 * i / sample_rate))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))
    return buf.getvalue()


class MockAIProvider(AIProvider):
    """Deterministic, schema-aware mock AI provider for offline tests and demos."""

    supports_vision: bool = True
    supports_audio: bool = True

    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            provider_name="mock-ai-v1",
            is_mock=True,
            model_name="mock-deterministic-v1",
            supports_vision=True,
            supports_audio=True,
        )

    async def health_check(self) -> bool:
        return True

    async def generate_structured(
        self,
        system: str,
        user: str,
        schema: type[BaseModel],
        *,
        images: list[MediaInput] | None = None,
        audio: MediaInput | None = None,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        timeout: float | None = None,
    ) -> ParsedResult[Any]:
        t0 = time.perf_counter()
        redacted = redact_sensitive_text(user)
        instance = _build_schema_instance(schema)
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        return ParsedResult(
            data=instance,
            raw_text=instance.model_dump_json(),
            usage=LLMUsage(
                input_tokens=max(1, len(redacted.text.split())),
                output_tokens=max(1, len(instance.model_dump_json()) // 4),
                latency_ms=latency_ms,
                redactions=redacted.categories,
            ),
            provider="mock-ai-v1",
            model="mock-deterministic-v1",
            is_mock=True,
        )

    async def generate_text(
        self,
        system: str,
        user: str,
        *,
        images: list[MediaInput] | None = None,
        audio: MediaInput | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        timeout: float | None = None,
    ) -> TextResult:
        t0 = time.perf_counter()
        redacted = redact_sensitive_text(user)
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        return TextResult(
            text="Mock response generated offline.",
            usage=LLMUsage(
                input_tokens=max(1, len(redacted.text.split())),
                output_tokens=5,
                latency_ms=latency_ms,
                redactions=redacted.categories,
            ),
            provider="mock-ai-v1",
            model="mock-deterministic-v1",
            is_mock=True,
        )


class MockSpeechProvider(SpeechProvider):
    """Deterministic mock speech provider for offline tests and demos."""

    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            provider_name="mock-speech-v1",
            is_mock=True,
            model_name="mock-speech-deterministic-v1",
        )

    async def transcribe(
        self,
        audio_bytes: bytes,
        mime: str,
        language_hint: str = "auto",
    ) -> Transcript:
        t0 = time.perf_counter()
        lang = "hinglish" if language_hint in ("auto", "") else language_hint
        sample_by_lang = {
            "en": "Yesterday evening at 7 PM near Andheri station my bike slipped during delivery.",
            "hi": "कल शाम 7 बजे अंधेरी स्टेशन के पास डिलीवरी करते समय मेरी बाइक फिसल गई।",
            "mr": "काल संध्याकाळी 7 वाजता अंधेरी स्टेशनजवळ डिलिव्हरी करताना माझी बाईक घसरली.",
            "hinglish": "Kal shaam 7 baje Andheri station ke paas delivery karte waqt meri bike slip ho gayi.",
        }
        return Transcript(
            text=sample_by_lang.get(lang, sample_by_lang["hinglish"]),
            language=lang,
            confidence=0.95,
            provider="mock-speech-v1",
            model="mock-speech-deterministic-v1",
            is_mock=True,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
        )

    async def synthesize(
        self,
        text: str,
        language: str = "hinglish",
    ) -> SynthesizedAudio:
        t0 = time.perf_counter()
        wav_bytes = _generate_silent_wav()
        return SynthesizedAudio(
            audio_bytes=wav_bytes,
            mime_type="audio/wav",
            language=language,
            provider="mock-speech-v1",
            model="mock-speech-deterministic-v1",
            is_mock=True,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
        )
