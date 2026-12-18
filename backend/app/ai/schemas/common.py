from __future__ import annotations

import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field

LanguageCode = Literal["en", "hi", "mr", "hinglish", "romanized_mr", "auto"]


class ResponseMeta(BaseModel):
    provider: str = "deterministic"
    model: str = "rules-v1"
    is_mock: bool = False
    approach: str = ""
    degraded: bool = False
    latency_ms: float = 0.0
    language: str = "hinglish"
    redactions: list[str] = Field(default_factory=list)
    request_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])


class ExtractedField(BaseModel):
    value: Any = None
    evidence: str | None = None
    confidence_flag: Literal["ok", "low"] = "ok"
    needs_confirmation: bool = False
    source: Literal["speech", "typed", "user_edit", "document", "ocr"] = "typed"


class TaskSelection(BaseModel):
    preferred_when_live: str
    fallback: str
    benchmarked: bool = False
    selected_reason: str = ""


class SelectedConfig(BaseModel):
    schema_version: str = "1.0"
    benchmark_summary_hash: str = ""
    tasks: dict[str, TaskSelection] = Field(default_factory=dict)


class CapabilitiesResponse(BaseModel):
    ai_provider_mode: str
    speech_provider_mode: str
    ai_model: str
    speech_model: str
    supported_languages: list[str]
    selected_approaches: dict[str, TaskSelection]
    benchmark_summary_hash: str
    independent_hard_set_summary: dict[str, Any] = Field(default_factory=dict)
    is_simulated: bool = True
    meta: ResponseMeta
