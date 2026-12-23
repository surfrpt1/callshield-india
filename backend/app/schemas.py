"""Pydantic v2 request and response schemas for CallShield India."""
from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


CallCategory = Literal[
    "telemarketing",
    "automated_silent",
    "suspected_scam",
    "financial_fraud",
    "harassment",
    "unknown",
]

OperatorType = Literal["jio", "trai", "airtel", "vi", "bsnl", "other"]

DisputeReason = Literal[
    "misclassified",
    "reassigned_number",
    "legitimate_service",
    "inaccurate_details",
]


# --- Auth Schemas ---

class UserRegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(..., min_length=8, max_length=128)
    email: Optional[str] = Field(default=None, max_length=255)


class UserLoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=40)
    password: str = Field(..., min_length=1, max_length=128)


class UserProfileResponse(BaseModel):
    id: str
    username: str
    email: Optional[str]
    role: str
    created_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfileResponse


# --- Normalization & Intelligence Schemas ---

class NormalizedPhoneResponse(BaseModel):
    raw_input: str
    normalized_number: str
    display_number: str
    number_type: str
    prefix_block: str
    regulatory_note: str


class ScoreFactor(BaseModel):
    rule_id: str
    label: str
    points: float
    max_points: float
    explanation: str


class SpamReportOut(BaseModel):
    id: str
    normalized_number: str
    display_number: str
    call_timestamp: datetime
    category: str
    description: str
    caller_id_label: Optional[str]
    has_evidence: bool
    moderation_status: str
    is_demo: bool
    created_at: datetime


class DisputeOut(BaseModel):
    id: str
    reason: str
    explanation: str
    status: str
    created_at: datetime


class NumberIntelligenceResponse(BaseModel):
    found: bool
    normalized: NormalizedPhoneResponse
    total_reports: int
    unique_reporters: int
    primary_category: str
    category_breakdown: dict[str, int]
    confidence_score: float
    verification_status: str
    status_label: str
    is_demo: bool
    caller_id_labels_observed: List[str]
    caller_id_disclaimer: str
    first_reported_at: Optional[datetime]
    last_reported_at: Optional[datetime]
    score_factors: List[ScoreFactor]
    recurring_patterns: List[str]
    recent_reports: List[SpamReportOut]
    open_disputes: List[DisputeOut]


class CommunityNumberSummary(BaseModel):
    normalized_number: str
    display_number: str
    number_type: str
    total_reports: int
    unique_reporters: int
    primary_category: str
    confidence_score: float
    verification_status: str
    is_demo: bool
    last_reported_at: Optional[datetime]


# --- Report Submission & Disputes ---

class SpamReportCreateRequest(BaseModel):
    phone_number: str = Field(..., min_length=7, max_length=30)
    call_timestamp: datetime
    category: CallCategory
    description: str = Field(..., min_length=10, max_length=1500)
    caller_id_label: Optional[str] = Field(default=None, max_length=80)

    @field_validator("description")
    @classmethod
    def strip_description(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 10:
            raise ValueError("Description must be at least 10 characters.")
        return cleaned


class DisputeCreateRequest(BaseModel):
    reason: DisputeReason
    explanation: str = Field(..., min_length=15, max_length=1000)


class ModerationUpdateRequest(BaseModel):
    moderation_status: Literal["active", "flagged", "hidden", "verified"]


# --- Personal Call Records ---

class PersonalCallCreateRequest(BaseModel):
    phone_number: str = Field(..., min_length=7, max_length=30)
    call_timestamp: datetime
    duration_seconds: int = Field(default=0, ge=0, le=86400)
    category: CallCategory = "unknown"
    caller_id_label: Optional[str] = Field(default=None, max_length=80)
    notes: str = Field(default="", max_length=1000)


class PersonalCallOut(BaseModel):
    id: str
    normalized_number: str
    display_number: str
    call_timestamp: datetime
    duration_seconds: int
    category: str
    caller_id_label: Optional[str]
    notes: str
    shared_to_community: bool
    created_at: datetime


# --- Complaint Generator ---

class ComplaintIncident(BaseModel):
    phone_number: str = Field(..., min_length=7, max_length=30)
    call_timestamp: datetime
    category: CallCategory
    description: str = Field(..., min_length=5, max_length=1000)
    caller_id_label: Optional[str] = Field(default=None, max_length=80)
    evidence_note: Optional[str] = Field(default=None, max_length=250)


class ComplaintGenerateRequest(BaseModel):
    operator: OperatorType
    complainant_name: str = Field(..., min_length=2, max_length=100)
    complainant_number: str = Field(..., min_length=7, max_length=30)
    complainant_circle: str = Field(default="India", max_length=80)
    dnd_registered: bool = False
    incidents: List[ComplaintIncident] = Field(..., min_length=1, max_length=50)


class IncidentWindowAssessment(BaseModel):
    normalized_number: str
    call_timestamp: datetime
    days_elapsed: int
    eligibility: Literal["actionable_complaint", "informational_report"]
    note: str


class ComplaintGenerateResponse(BaseModel):
    operator: str
    operator_display_name: str
    filing_channels: List[str]
    regulatory_guidance: List[str]
    authorization_notice: str
    window_assessments: List[IncidentWindowAssessment]
    email_subject: str
    email_body: str
    complaint_summary: str
    evidence_list: List[str]
    csv_preview: str
