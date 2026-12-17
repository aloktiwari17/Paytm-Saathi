from __future__ import annotations

from abc import ABC, abstractmethod
from enum import StrEnum
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T", bound=BaseModel)


class FraudRiskTier(StrEnum):
    """Approved Phase 1 fraud classification tiers (never unconditional safety)."""

    HIGH_RISK = "HIGH_RISK"
    SUSPICIOUS = "SUSPICIOUS"
    NO_OBVIOUS_INDICATORS = "NO_OBVIOUS_INDICATORS"
    INSUFFICIENT_INFORMATION = "INSUFFICIENT_INFORMATION"


class FraudIncidentCategory(StrEnum):
    """Distinguishes scam/dispute types for Saathi Suraksha."""

    ATTEMPTED_SCAM = "ATTEMPTED_SCAM"
    UNAUTHORIZED_TRANSACTION = "UNAUTHORIZED_TRANSACTION"
    DECEPTION_PAYMENT = "DECEPTION_PAYMENT"
    ORDINARY_PAYMENT_DISPUTE = "ORDINARY_PAYMENT_DISPUTE"
    AMBIGUOUS = "AMBIGUOUS"


class ProviderMetadata(BaseModel):
    provider_name: str
    is_mock: bool
    model_name: str = ""
    supports_vision: bool = False
    supports_audio: bool = False


class LLMUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0
    cached: bool = False
    repaired: bool = False
    redactions: list[str] = Field(default_factory=list)


class MediaInput(BaseModel):
    data: bytes
    mime_type: str


class ParsedResult(BaseModel, Generic[T]):
    data: T
    raw_text: str = ""
    usage: LLMUsage = Field(default_factory=LLMUsage)
    provider: str = ""
    model: str = ""
    is_mock: bool = False


class TextResult(BaseModel):
    text: str
    usage: LLMUsage = Field(default_factory=LLMUsage)
    provider: str = ""
    model: str = ""
    is_mock: bool = False


class TranscriptWord(BaseModel):
    text: str
    start_s: float = 0.0
    end_s: float = 0.0


class Transcript(BaseModel):
    text: str
    language: str = "hinglish"
    confidence: float = 0.0
    words: list[TranscriptWord] = Field(default_factory=list)
    provider: str = ""
    model: str = ""
    is_mock: bool = False
    latency_ms: float = 0.0


class SynthesizedAudio(BaseModel):
    audio_bytes: bytes
    mime_type: str = "audio/wav"
    language: str = "hinglish"
    provider: str = ""
    model: str = ""
    is_mock: bool = False
    latency_ms: float = 0.0


class AIProviderUnavailableError(RuntimeError):
    """Raised when a live AI or Speech provider fails, times out, or circuit-breaks."""

    def __init__(
        self,
        message: str,
        *,
        provider: str = "unknown",
        retryable: bool = True,
        details: dict | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.provider = provider
        self.retryable = retryable
        self.details = details or {}


class AIProvider(ABC):
    """Provider-independent interface for Gemini, OpenAI, or Mock implementations."""

    supports_vision: bool = False
    supports_audio: bool = False

    @abstractmethod
    def metadata(self) -> ProviderMetadata:
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        ...

    @abstractmethod
    async def generate_structured(
        self,
        system: str,
        user: str,
        schema: type[T],
        *,
        images: list[MediaInput] | None = None,
        audio: MediaInput | None = None,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        timeout: float | None = None,
    ) -> ParsedResult[T]:
        ...

    @abstractmethod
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
        ...


class SpeechProvider(ABC):
    """Provider-independent interface for Sarvam AI or Mock speech services."""

    @abstractmethod
    def metadata(self) -> ProviderMetadata:
        ...

    async def health_check(self) -> bool:
        return True

    @abstractmethod
    async def transcribe(
        self,
        audio_bytes: bytes,
        mime: str,
        language_hint: str = "auto",
    ) -> Transcript:
        ...

    @abstractmethod
    async def synthesize(
        self,
        text: str,
        language: str = "hinglish",
    ) -> SynthesizedAudio:
        ...
