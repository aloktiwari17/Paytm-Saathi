from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.ai.schemas.common import ExtractedField, ResponseMeta


class KFSFields(BaseModel):
    lender_name: ExtractedField = Field(default_factory=ExtractedField)
    loan_type: ExtractedField = Field(default_factory=ExtractedField)
    principal_paise: ExtractedField = Field(default_factory=ExtractedField)
    annual_interest_rate_pct: ExtractedField = Field(default_factory=ExtractedField)
    apr_pct: ExtractedField = Field(default_factory=ExtractedField)
    tenure_months: ExtractedField = Field(default_factory=ExtractedField)
    num_instalments: ExtractedField = Field(default_factory=ExtractedField)
    emi_paise: ExtractedField = Field(default_factory=ExtractedField)
    first_due_date: ExtractedField = Field(default_factory=ExtractedField)
    due_date_pattern: ExtractedField = Field(default_factory=ExtractedField)
    total_interest_paise: ExtractedField = Field(default_factory=ExtractedField)
    total_repayment_paise: ExtractedField = Field(default_factory=ExtractedField)
    processing_fee_paise: ExtractedField = Field(default_factory=ExtractedField)
    insurance_other_charges_paise: ExtractedField = Field(default_factory=ExtractedField)
    penal_late_fee: ExtractedField = Field(default_factory=ExtractedField)
    bounce_charge_paise: ExtractedField = Field(default_factory=ExtractedField)
    foreclosure_prepayment_terms: ExtractedField = Field(default_factory=ExtractedField)
    cooling_off_period: ExtractedField = Field(default_factory=ExtractedField)
    grievance_nodal_contact: ExtractedField = Field(default_factory=ExtractedField)
    recovery_agent_clause: ExtractedField = Field(default_factory=ExtractedField)


class KFSValidationIssue(BaseModel):
    code: str
    field: str
    message: str
    severity: Literal["inconsistent", "uncertain"] = "inconsistent"
    expected_value: int | float | str | None = None
    extracted_value: int | float | str | None = None


class KFSExtractRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str | None = None
    language: str = "auto"


class KFSExtractResponse(BaseModel):
    fields: KFSFields
    missing_fields: list[str] = Field(default_factory=list)
    validation_issues: list[KFSValidationIssue] = Field(default_factory=list)
    verification_status: Literal["verified", "inconsistent", "uncertain", "incomplete"] = "verified"
    arithmetic_verified: bool = True
    is_simulated: bool = True
    meta: ResponseMeta


class GlossaryItem(BaseModel):
    term: str
    explanation: str


class LoanExplainRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verified_facts: dict[str, int | float | str | None]
    language: str = "hinglish"


class LoanExplainResponse(BaseModel):
    explanation: str
    glossary: list[GlossaryItem] = Field(default_factory=list)
    numbers_verified: bool = True
    used_template_fallback: bool = False
    is_simulated: bool = True
    meta: ResponseMeta


class WhatIfParams(BaseModel):
    delta_amount_paise: int = 0
    direction: Literal["decrease", "increase"] = "decrease"
    period: Literal["day", "week", "month"] = "week"
    scope: Literal["earnings", "expense", "days_off"] = "earnings"
    percentage_change: float | None = None
    days_off: int | None = None
    needs_clarification: bool = False
    clarification_question: str | None = None


class WhatIfScenarioResult(BaseModel):
    available_cash_before_paise: int
    delta_applied_paise: int
    projected_cash_paise: int
    upcoming_emi_paise: int
    shortfall_paise: int
    surplus_paise: int
    can_pay_emi: bool
    days_of_earnings_equivalent: float


class LoanWhatIfRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    utterance: str = Field(..., min_length=1, max_length=1500)
    language: str = "auto"
    avg_daily_earnings_paise: int | None = None
    weekly_earnings_paise: int | None = None
    upcoming_emi_paise: int | None = None
    cash_before_emi_paise: int | None = None


class LoanWhatIfResponse(BaseModel):
    scenarios: list[WhatIfParams] = Field(default_factory=list)
    results: list[WhatIfScenarioResult] = Field(default_factory=list)
    combined_result: WhatIfScenarioResult | None = None
    explanation: str
    numbers_verified: bool = True
    needs_clarification: bool = False
    clarification_question: str | None = None
    is_simulated: bool = True
    meta: ResponseMeta


class TeachBackQuestionItem(BaseModel):
    item_id: str
    field: str
    prompt: str
    expected_value: int | str


class TeachBackQuestionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verified_facts: dict[str, int | float | str | None]
    language: str = "hinglish"


class TeachBackQuestionResponse(BaseModel):
    question_text: str
    items: list[TeachBackQuestionItem]
    is_simulated: bool = True
    meta: ResponseMeta


class TeachBackGradeItem(BaseModel):
    item_id: str
    field: str
    status: Literal["correct", "incorrect", "unclear"]
    feedback: str
    reexplain_hint: str | None = None


class TeachBackGradeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_answer: str = Field(..., max_length=1500)
    expected_items: list[TeachBackQuestionItem]
    language: str = "hinglish"


class TeachBackGradeResponse(BaseModel):
    results: list[TeachBackGradeItem]
    overall_passed: bool
    summary_feedback: str
    is_simulated: bool = True
    meta: ResponseMeta


class GenericVerifyQuestionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    module: Literal["loan", "insurance", "fraud"]
    context: dict[str, object] = Field(default_factory=dict)
    language: str = "hinglish"


class GenericVerifyQuestionResponse(BaseModel):
    module: str
    question_text: str
    optional: bool = True
    blocks_emergency: bool = False
    items: list[str] = Field(default_factory=list)
    meta: ResponseMeta
