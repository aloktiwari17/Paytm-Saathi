from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.ai.schemas.common import ResponseMeta


class IntentLabel(StrEnum):
    LOAN = "LOAN"
    INSURANCE = "INSURANCE"
    FRAUD_CHECK = "FRAUD_CHECK"
    FRAUD_LOST_MONEY = "FRAUD_LOST_MONEY"
    PAYMENT_COMPLAINT = "PAYMENT_COMPLAINT"
    TRACK_CASE = "TRACK_CASE"
    SMALLTALK_OR_UNKNOWN = "SMALLTALK_OR_UNKNOWN"


class IntentRouteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    utterance: str = Field(..., min_length=1, max_length=2000)
    language: str = "auto"


class IntentRouteResponse(BaseModel):
    intent: IntentLabel
    emergency_triggered: bool = False
    matched_signals: list[str] = Field(default_factory=list)
    target_route: str = ""
    meta: ResponseMeta


class SpeechTranscribeResponse(BaseModel):
    transcript: str
    raw_transcript: str
    detected_language: str
    confidence: float
    normalized_amounts_paise: list[int] = Field(default_factory=list)
    provider: str
    meta: ResponseMeta


class SpeechSynthesizeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., min_length=1, max_length=2400)
    language: str = "hinglish"


class SpeechSynthesizeResponse(BaseModel):
    audio_base64: str
    mime_type: str
    language: str
    meta: ResponseMeta
