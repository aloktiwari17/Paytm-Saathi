from __future__ import annotations

from app.core.config import Settings
from app.services.ai.base import AIProvider, SpeechProvider
from app.services.ai.gemini_provider import GeminiProvider
from app.services.ai.mock_provider import MockAIProvider, MockSpeechProvider
from app.services.ai.openai_provider import OpenAIProvider
from app.services.ai.sarvam_provider import SarvamSpeechProvider


def create_ai_provider(settings: Settings) -> AIProvider:
    """Create the configured AIProvider. Never silently falls back to Mock in live modes."""
    mode = settings.ai_provider_mode.strip().lower()
    if mode == "mock":
        return MockAIProvider()
    if mode == "gemini":
        return GeminiProvider(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model,
            timeout_s=settings.ai_request_timeout_s,
            max_retries=settings.ai_max_retries,
            max_concurrency=settings.ai_max_concurrency,
            circuit_breaker_threshold=settings.ai_circuit_breaker_threshold,
            circuit_breaker_reset_s=settings.ai_circuit_breaker_reset_s,
            eval_cache_dir=settings.ai_eval_cache_dir,
        )
    if mode == "openai":
        return OpenAIProvider(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            timeout_s=settings.ai_request_timeout_s,
            max_retries=settings.ai_max_retries,
            max_concurrency=settings.ai_max_concurrency,
            circuit_breaker_threshold=settings.ai_circuit_breaker_threshold,
            circuit_breaker_reset_s=settings.ai_circuit_breaker_reset_s,
            eval_cache_dir=settings.ai_eval_cache_dir,
        )
    raise ValueError(f"Unsupported AI_PROVIDER_MODE: {settings.ai_provider_mode}")


def create_speech_provider(settings: Settings) -> SpeechProvider:
    """Create the configured SpeechProvider. Never silently falls back to Mock in live modes."""
    mode = settings.speech_provider_mode.strip().lower()
    if mode == "mock":
        return MockSpeechProvider()
    if mode == "sarvam":
        return SarvamSpeechProvider(
            api_key=settings.sarvam_api_key,
            asr_model=settings.sarvam_asr_model,
            tts_model=settings.sarvam_tts_model,
            tts_speaker=settings.sarvam_tts_speaker,
            timeout_s=settings.ai_request_timeout_s,
            max_retries=0,  # A second billable attempt requires a new user action.
            max_concurrency=settings.ai_max_concurrency,
            circuit_breaker_threshold=settings.ai_circuit_breaker_threshold,
            circuit_breaker_reset_s=settings.ai_circuit_breaker_reset_s,
        )
    raise ValueError(f"Unsupported SPEECH_PROVIDER_MODE: {settings.speech_provider_mode}")
