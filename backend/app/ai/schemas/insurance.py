from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.ai.schemas.common import ExtractedField, ResponseMeta


class InsuranceClaimForm(BaseModel):
    schema_version: str = "1.0"
    incident_date: ExtractedField = Field(default_factory=ExtractedField)
    incident_time: ExtractedField = Field(default_factory=ExtractedField)
    location: ExtractedField = Field(default_factory=ExtractedField)
    incident_description: ExtractedField = Field(default_factory=ExtractedField)
    injury_occurred: ExtractedField = Field(default_factory=ExtractedField)
    injury_body_part: ExtractedField = Field(default_factory=ExtractedField)
    injury_severity_user_reported: ExtractedField = Field(default_factory=ExtractedField)
    vehicle_damage: ExtractedField = Field(default_factory=ExtractedField)
    vehicle_type: ExtractedField = Field(default_factory=ExtractedField)
    third_party_involved: ExtractedField = Field(default_factory=ExtractedField)
    police_fir_mentioned: ExtractedField = Field(default_factory=ExtractedField)
    hospital_treatment_mentioned: ExtractedField = Field(default_factory=ExtractedField)
    witnesses: ExtractedField = Field(default_factory=ExtractedField)


class InsuranceIntakeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_revision: int | None = Field(default=None, ge=0)
    persist: bool = False
    session_id: str | None = None
    utterance: str = Field(..., min_length=1, max_length=3000)
    language: str = "auto"
    current_form: InsuranceClaimForm | None = None
    turn_index: int = Field(default=0, ge=0, le=10)
    source: str = "speech"
    reference_now_ist: str | None = None


class InsuranceIntakeResponse(BaseModel):
    action: str | None = None
    field_states: dict[str,str] = {}
    session_id: str | None = None
    revision: int | None = None
    claim_fields: dict[str, str] | None = None
    updated_form: InsuranceClaimForm
    missing_required: list[str] = Field(default_factory=list)
    missing_optional: list[str] = Field(default_factory=list)
    next_question: str | None = None
    ready_for_review: bool = False
    turns_used: int = 1
    max_turns: int = 3
    manual_entry_fields: list[str] = Field(default_factory=list)
    is_simulated: bool = True
    meta: ResponseMeta


class ChecklistItem(BaseModel):
    doc_code: str
    title: str
    required: bool
    reason: str
    status: str = "pending"


class InsuranceChecklistRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    form: InsuranceClaimForm
    language: str = "hinglish"


class InsuranceChecklistResponse(BaseModel):
    policy_name: str
    items: list[ChecklistItem]
    is_simulated: bool = True
    meta: ResponseMeta


class InsuranceSummaryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    form: InsuranceClaimForm
    language: str = "hinglish"


class InsuranceSummaryResponse(BaseModel):
    summary_text: str
    numbers_dates_verified: bool = True
    used_template_fallback: bool = False
    is_simulated: bool = True
    meta: ResponseMeta
