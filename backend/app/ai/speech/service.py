from __future__ import annotations

import base64
from dataclasses import dataclass

from app.ai.lang.asr_post import postprocess_asr_text
from app.ai.lang.detect import detect_language, normalize_lang_code
from app.ai.lang.numbers import extract_all_amounts_paise
from app.ai.safety.redact import redact_sensitive_text
from app.services.ai.base import (
    AIProvider,
    MediaInput,
    SpeechProvider,
    SynthesizedAudio,
    Transcript,
)


@dataclass
class TranscribePipelineResult:
    transcript: str
    raw_transcript: str
    detected_language: str
    confidence: float
    normalized_amounts_paise: list[int]
    provider: str
    model: str
    is_mock: bool
    latency_ms: float
    redactions: list[str]


async def transcribe_audio(
    audio_bytes: bytes,
    mime: str,
    language_hint: str,
    speech_provider: SpeechProvider,
    *,
    apply_postprocessing: bool = True,
) -> TranscribePipelineResult:
    """S1 (with postproc) or S2 (without postproc) speech-to-text pipeline."""
    tr: Transcript = await speech_provider.transcribe(audio_bytes, mime, language_hint)
    red = redact_sensitive_text(tr.text)
    raw_safe = red.text
    final_text = postprocess_asr_text(raw_safe) if apply_postprocessing else raw_safe
    detected = (
        detect_language(final_text)
        if language_hint in ("auto", "")
        else normalize_lang_code(language_hint)
    )
    amounts = [a.amount_paise for a in extract_all_amounts_paise(final_text)]
    return TranscribePipelineResult(
        transcript=final_text,
        raw_transcript=raw_safe,
        detected_language=detected,
        confidence=tr.confidence,
        normalized_amounts_paise=amounts,
        provider=tr.provider,
        model=tr.model,
        is_mock=tr.is_mock,
        latency_ms=tr.latency_ms,
        redactions=red.categories,
    )


async def transcribe_direct_audio_llm(
    audio_bytes: bytes,
    mime: str,
    language_hint: str,
    ai_provider: AIProvider,
) -> TranscribePipelineResult:
    """S3: Direct audio-to-LLM transcription using an audio-capable Gemini model."""
    res = await ai_provider.generate_text(
        "Transcribe the spoken audio accurately in its original language (English, Hindi, Marathi, or Hinglish). "
        "Return ONLY the transcript text with no commentary.",
        f"Language hint: {language_hint}. Transcribe this audio.",
        audio=MediaInput(data=audio_bytes, mime_type=mime or "audio/wav"),
        temperature=0.0,
        max_tokens=512,
    )
    red = redact_sensitive_text(res.text)
    final_text = postprocess_asr_text(red.text)
    detected = (
        detect_language(final_text)
        if language_hint in ("auto", "")
        else normalize_lang_code(language_hint)
    )
    amounts = [a.amount_paise for a in extract_all_amounts_paise(final_text)]
    return TranscribePipelineResult(
        transcript=final_text,
        raw_transcript=red.text,
        detected_language=detected,
        confidence=0.90,
        normalized_amounts_paise=amounts,
        provider=res.provider,
        model=res.model,
        is_mock=res.is_mock,
        latency_ms=res.usage.latency_ms,
        redactions=red.categories,
    )


async def synthesize_speech(
    text: str,
    language: str,
    speech_provider: SpeechProvider,
) -> tuple[str, SynthesizedAudio, list[str]]:
    red = redact_sensitive_text(text)
    audio = await speech_provider.synthesize(red.text, normalize_lang_code(language))
    b64 = base64.b64encode(audio.audio_bytes).decode("ascii")
    return b64, audio, red.categories
