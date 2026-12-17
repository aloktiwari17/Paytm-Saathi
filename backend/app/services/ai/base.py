from abc import ABC, abstractmethod
from enum import StrEnum
from pydantic import BaseModel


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


class AIProvider(ABC):
    """Provider-independent interface for Gemini, OpenAI, or Mock implementations."""

    @abstractmethod
    def metadata(self) -> ProviderMetadata:
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        ...


class SpeechProvider(ABC):
    """Provider-independent interface for Sarvam AI or Mock speech services."""

    @abstractmethod
    def metadata(self) -> ProviderMetadata:
        ...
