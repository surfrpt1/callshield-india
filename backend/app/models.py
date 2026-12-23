"""SQLAlchemy ORM models separating public community intelligence from private personal records."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    """Minimal user account for personal call logs, reporting attribution, export, and deletion."""
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    username: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="member", nullable=False)  # member | moderator
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    personal_calls: Mapped[list["PersonalCallRecord"]] = relationship(
        back_populates="owner",
        cascade="all, delete-orphan",
    )
    reports: Mapped[list["SpamReport"]] = relationship(back_populates="reporter")


class PhoneNumberRecord(Base):
    """Aggregated community intelligence record for a normalized Indian phone number."""
    __tablename__ = "phone_numbers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    normalized_number: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    display_number: Mapped[str] = mapped_column(String(32), nullable=False)
    number_type: Mapped[str] = mapped_column(String(32), default="mobile", nullable=False)  # mobile | landline | telemarketer_140 | service_1600 | service_1601 | toll_free | unknown
    prefix_block: Mapped[str] = mapped_column(String(16), index=True, nullable=False)  # For cluster analysis (e.g. +91-98290)

    # Community intelligence metrics (computed by explainable Pattern Analysis Engine)
    total_reports: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unique_reporters: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    primary_category: Mapped[str] = mapped_column(String(40), default="unknown", nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)  # 0-100
    verification_status: Mapped[str] = mapped_column(String(32), default="unverified_allegation", nullable=False)
    # unverified_allegation | community_corroborated | verified_spam | under_dispute | cleared

    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    first_reported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_reported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    reports: Mapped[list["SpamReport"]] = relationship(
        back_populates="phone_record",
        cascade="all, delete-orphan",
    )
    disputes: Mapped[list["DisputeRecord"]] = relationship(
        back_populates="phone_record",
        cascade="all, delete-orphan",
    )


class SpamReport(Base):
    """Individual community spam report (allegation until corroborated/verified)."""
    __tablename__ = "spam_reports"
    __table_args__ = (
        Index("ix_spam_reports_dedupe", "phone_record_id", "reporter_fingerprint", "call_timestamp"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    phone_record_id: Mapped[str] = mapped_column(String(36), ForeignKey("phone_numbers.id", ondelete="CASCADE"), index=True, nullable=False)
    reporter_user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    reporter_fingerprint: Mapped[str] = mapped_column(String(64), index=True, nullable=False)  # SHA-256 salted hash for dedupe without storing raw IP

    call_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    # telemarketing | automated_silent | suspected_scam | financial_fraud | harassment | unknown
    description: Mapped[str] = mapped_column(Text, nullable=False)
    caller_id_label: Mapped[str | None] = mapped_column(String(80), nullable=True)
    evidence_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    evidence_mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)

    moderation_status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)  # active | flagged | hidden | verified
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    phone_record: Mapped["PhoneNumberRecord"] = relationship(back_populates="reports")
    reporter: Mapped["User | None"] = relationship(back_populates="reports")


class DisputeRecord(Base):
    """Dispute and correction mechanism for challenging or correcting community classifications."""
    __tablename__ = "disputes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    phone_record_id: Mapped[str] = mapped_column(String(36), ForeignKey("phone_numbers.id", ondelete="CASCADE"), index=True, nullable=False)
    submitted_by_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str] = mapped_column(String(60), nullable=False)  # misclassified | reassigned_number | legitimate_service | inaccurate_details
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="open", nullable=False)  # open | under_review | resolved_upheld | resolved_corrected
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    phone_record: Mapped["PhoneNumberRecord"] = relationship(back_populates="disputes")


class PersonalCallRecord(Base):
    """Strictly private personal call log. Never exposed to other users or public community endpoints."""
    __tablename__ = "personal_call_records"
    __table_args__ = (
        Index("ix_personal_calls_owner_date", "owner_user_id", "call_timestamp"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    owner_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    normalized_number: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    display_number: Mapped[str] = mapped_column(String(32), nullable=False)
    call_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    category: Mapped[str] = mapped_column(String(40), default="unknown", nullable=False)
    caller_id_label: Mapped[str | None] = mapped_column(String(80), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    shared_to_community: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    owner: Mapped["User"] = relationship(back_populates="personal_calls")
