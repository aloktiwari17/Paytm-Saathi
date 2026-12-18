from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.ai.schemas.common import ExtractedField, ResponseMeta
from app.services.ai.base import FraudIncidentCategory, FraudRiskTier


class ScamType(StrEnum):
    ADVANCE_FEE_INCENTIVE = "advance_fee_incentive"
    FAKE_CUSTOMER_SUPPORT_IMPERSONATION = "fake_customer_support_impersonation"
    QR_COLLECT_REQUEST = "qr_collect_request"
    FAKE_KYC = "fake_kyc"
    FAKE_LOAN_OFFER = "fake_loan_offer"
    ACCOUNT_SUSPENSION_THREAT = "account_suspension_threat"
    REMOTE_ACCESS_APP = "remote_access_app"
    UNAUTHORIZED_DEBIT = "unauthorized_debit"
    PAYMENT_FAILED_DEDUCTED = "payment_failed_deducted"
    WRONG_TRANSFER = "wrong_transfer"
    DUPLICATE_EMI_DEBIT = "duplicate_emi_debit"
    PAYOUT_NOT_RECEIVED = "payout_not_received"
    LEGITIMATE_MESSAGE = "legitimate_message"
    UNKNOWN = "unknown"


class RedFlagSpan(BaseModel):
    code: str
    explanation: str
    start_char: int
    end_char: int
    matched_text: str


class EmergencyGuidanceContent(BaseModel):
    helpline: str = "1930"
    portal: str = "https://cybercrime.gov.in"
    title: str
    urgent_steps: list[str]
    safety_reminders: list[str]
    language: str


class EmergencyContentResponse(BaseModel):
    content: EmergencyGuidanceContent
    triggers_version: str = "1.0"
    meta: ResponseMeta


class FraudAnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., min_length=1, max_length=4000)
    language: str = "auto"
    source: str = "typed"


class FraudAnalyzeResponse(BaseModel):
    risk_tier: FraudRiskTier
    incident_category: FraudIncidentCategory
    scam_type: ScamType
    emergency: bool = False
    emergency_reasons: list[str] = Field(default_factory=list)
    emergency_guidance: EmergencyGuidanceContent | None = None
    red_flags: list[RedFlagSpan] = Field(default_factory=list)
    money_already_lost: bool = False
    payment_authorized_by_user: bool | None = None
    amount_requested_paise: int | None = None
    promised_amount_paise: int | None = None
    impersonated_entity: str | None = None
    channel: str | None = None
    recommended_actions: list[str] = Field(default_factory=list)
    needs_more_info: bool = False
    clarifying_question: str | None = None
    injection_detected: bool = False
    is_simulated: bool = True
    meta: ResponseMeta


class FraudScreenshotResponse(FraudAnalyzeResponse):
    extracted_text: str = ""
    ocr_engine: str = "tesseract"


class FraudComplaintForm(BaseModel):
    schema_version: str = "1.0"
    incident_type: ExtractedField = Field(default_factory=ExtractedField)
    amount_paise: ExtractedField = Field(default_factory=ExtractedField)
    incident_date: ExtractedField = Field(default_factory=ExtractedField)
    incident_time: ExtractedField = Field(default_factory=ExtractedField)
    channel: ExtractedField = Field(default_factory=ExtractedField)
    impersonated_entity: ExtractedField = Field(default_factory=ExtractedField)
    payment_mode: ExtractedField = Field(default_factory=ExtractedField)
    user_initiated_payment: ExtractedField = Field(default_factory=ExtractedField)
    masked_transaction_ref: ExtractedField = Field(default_factory=ExtractedField)
    counterparty_identifier: ExtractedField = Field(default_factory=ExtractedField)
    evidence_available: ExtractedField = Field(default_factory=ExtractedField)
    bank_already_contacted: ExtractedField = Field(default_factory=ExtractedField)
    helpline_1930_called: ExtractedField = Field(default_factory=ExtractedField)
    desired_resolution: ExtractedField = Field(default_factory=ExtractedField)


class TimelineStep(BaseModel):
    order: int
    timestamp_or_when: str
    event: str


class ComplaintExtractRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    utterance: str = Field(..., min_length=1, max_length=3000)
    language: str = "auto"
    current_form: FraudComplaintForm | None = None
    turn_index: int = Field(default=0, ge=0, le=10)
    reference_now_ist: str | None = None


class ComplaintExtractResponse(BaseModel):
    updated_form: FraudComplaintForm
    timeline: list[TimelineStep] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    next_question: str | None = None
    ready_for_review: bool = False
    turns_used: int = 1
    max_turns: int = 3
    emergency: bool = False
    emergency_guidance: EmergencyGuidanceContent | None = None
    is_simulated: bool = True
    meta: ResponseMeta


class EvidenceChecklistItem(BaseModel):
    code: str
    label: str
    status: str  # "done" | "missing"
    hint: str


class ComplaintDraftRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    form: FraudComplaintForm
    language: str = "hinglish"
    complainant_name: str = "Ramesh Kumar"


class ComplaintDraftResponse(BaseModel):
    localized_draft: str
    english_draft: str
    evidence_checklist: list[EvidenceChecklistItem]
    numbers_verified: bool = True
    used_template_fallback: bool = False
    is_simulated: bool = True
    meta: ResponseMeta


class QuizOption(BaseModel):
    id: str
    text: str


class QuizQuestion(BaseModel):
    id: str
    scam_type: str
    question: str
    options: list[QuizOption]
    correct_option_id: str
    explanation: str


class FraudQuizRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: str = "hinglish"
    count: int = Field(default=3, ge=1, le=5)
    scam_type: str | None = None
    use_llm_paraphrase: bool = False


class FraudQuizResponse(BaseModel):
    questions: list[QuizQuestion]
    is_simulated: bool = True
    meta: ResponseMeta


class TwinImpactRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_consented: bool = False
    fraud_loss_paise: int = Field(default=0, ge=0)
    accident_downtime_days: int = Field(default=0, ge=0, le=90)
    savings_buffer_paise: int = Field(default=0, ge=0)
    language: str = "hinglish"

    @model_validator(mode="after")
    def _require_nonzero_impact(self) -> TwinImpactRequest:
        if (
            self.fraud_loss_paise == 0
            and self.accident_downtime_days == 0
            and self.savings_buffer_paise == 0
        ):
            raise ValueError(
                "At least one non-zero impact input (fraud_loss_paise, accident_downtime_days, or savings_buffer_paise) is required."
            )
        return self


class TwinImpactResponse(BaseModel):
    avg_daily_earnings_paise: int
    cash_before_emi_paise: int
    upcoming_emi_paise: int
    fraud_loss_paise: int
    downtime_earnings_lost_paise: int
    total_impact_paise: int
    projected_cash_after_impact_paise: int
    emi_shortfall_paise: int
    days_of_earnings_lost: float
    explanation: str
    numbers_verified: bool = True
    is_simulated: bool = True
    meta: ResponseMeta
