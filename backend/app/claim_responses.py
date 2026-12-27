"""Wire contracts for simulated claims. Preserve server timestamps verbatim."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


Timestamp = Annotated[str, Field(json_schema_extra={"format": "date-time"})]
Stage = Literal["draft", "pending_ack", "acknowledged", "needs_info", "under_review"]
Placeholder = Literal["incident_photo", "medical_bill"]


class ClaimFields(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    incident_date: str = Field("", description="YYYY-MM-DD, IST")
    incident_time: str = Field("", description="HH:MM, IST")
    location: str = ""
    description: str = ""
    impact: str = ""
    evidence: str = ""
    hospital_name: str = ""
    vehicle_type: str = ""
    medical_expense: str = Field("", description="Rupees, e.g. 3500.50")
    activity: str = ""


class PolicyDocument(BaseModel):
    id: Placeholder
    label: str


class ChecklistItem(PolicyDocument):
    attached: bool
    required: bool


class Policy(BaseModel):
    id: str
    name: str
    insurer: str
    version: int
    simulation: Literal[True]
    documents: list[PolicyDocument]


class ClaimSource(BaseModel):
    source: Literal["rider_reported", "rider_edited"]
    extractor: Literal["ner", "groq", "legacy", "crf", "pretrained"] | None = None
    quote: str | None = None
    turn: int | None = None
    input: Literal["typed", "reviewed_voice"] | None = None


class ClaimEvent(BaseModel):
    type: Literal[
        "draft_created", "draft_edited", "placeholder_attached", "document_uploaded", "document_removed", "submission_requested",
        "insurer_acknowledged", "information_requested", "review_started",
    ]
    at: Timestamp
    status: Stage
    revision: int
    simulation: Literal[True]
    fields: list[str] | None = None
    document: Placeholder | None = None
    missing_documents: list[Placeholder] | None = None


class ClaimSubmission(BaseModel):
    key_hash: str
    revision: int
    submitted_at: Timestamp


class ClaimReceipt(BaseModel):
    """Immutable acknowledgement with the missing items at submission time."""

    label: Literal["Simulation"]
    simulation: Literal[True]
    insurer: str
    reference: str
    submitted_at: Timestamp
    acknowledged_at: Timestamp
    missing_documents: list[Placeholder]


class ClaimReview(BaseModel):
    conflicts: list[str] = []
    deferred: list[str] = []
    field_states: dict[str,str] = {}
    applicant: dict | None = None
    revision: int
    ready: bool
    missing_fields: list[str]
    missing_documents: list[Placeholder]
    fields: ClaimFields
    simulation: Literal[True]


class ClaimState(BaseModel):
    source_revision: int | None = None
    id: str
    status: Stage
    revision: int
    last_verified_at: Timestamp | None
    simulation: Literal[True]


class ClaimStatus(ClaimState):
    reference: str | None
    missing_documents: list[Placeholder]


class Claim(ClaimState):
    language: str | None = None
    conflicts: list[str] = []
    deferred: list[str] = []
    field_states: dict[str,str] = {}
    applicant: dict | None = None
    policy_id: str
    policy: Policy
    session_id: str | None = None
    fields: ClaimFields
    provenance: dict[str, ClaimSource]
    documents: list[Placeholder]
    uploads: dict[Placeholder,dict] = {}
    created_at: Timestamp
    updated_at: Timestamp
    timeline: list[ClaimEvent]
    receipt: ClaimReceipt | None
    submission: ClaimSubmission | None
