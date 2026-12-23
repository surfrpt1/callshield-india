"""Number intelligence lookup, community database browse, and dispute submission endpoints."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DisputeRecord, PhoneNumberRecord, SpamReport, User
from app.schemas import (
    CommunityNumberSummary,
    DisputeCreateRequest,
    DisputeOut,
    NormalizedPhoneResponse,
    NumberIntelligenceResponse,
    ScoreFactor,
    SpamReportOut,
)
from app.security import compute_reporter_fingerprint, detect_sensitive_pii, get_optional_user
from app.services.intelligence import (
    CALLER_ID_DISCLAIMER,
    STATUS_LABELS,
    evaluate_phone_record,
)
from app.services.normalization import normalize_indian_number

router = APIRouter(prefix="/api/numbers", tags=["Number Intelligence & Community DB"])


@router.get("/lookup", response_model=NumberIntelligenceResponse)
def lookup_number(
    q: str = Query(..., min_length=7, max_length=30, description="Indian phone number to search"),
    db: Session = Depends(get_db),
):
    try:
        norm = normalize_indian_number(q)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    norm_resp = NormalizedPhoneResponse(
        raw_input=norm.raw_input,
        normalized_number=norm.normalized_number,
        display_number=norm.display_number,
        number_type=norm.number_type,
        prefix_block=norm.prefix_block,
        regulatory_note=norm.regulatory_note,
    )

    record = db.scalar(
        select(PhoneNumberRecord).where(PhoneNumberRecord.normalized_number == norm.normalized_number)
    )

    if not record:
        return NumberIntelligenceResponse(
            found=False,
            normalized=norm_resp,
            total_reports=0,
            unique_reporters=0,
            primary_category="unknown",
            category_breakdown={},
            confidence_score=0.0,
            verification_status="unverified_allegation",
            status_label="No Community Reports Found",
            is_demo=False,
            caller_id_labels_observed=[],
            caller_id_disclaimer=CALLER_ID_DISCLAIMER,
            first_reported_at=None,
            last_reported_at=None,
            score_factors=[],
            recurring_patterns=["No community reports have been filed for this number yet."],
            recent_reports=[],
            open_disputes=[],
        )

    evaluation = evaluate_phone_record(db, record)
    db.commit()

    active_reports = list(
        db.scalars(
            select(SpamReport)
            .where(
                SpamReport.phone_record_id == record.id,
                SpamReport.moderation_status.in_(["active", "verified"]),
            )
            .order_by(SpamReport.call_timestamp.desc())
            .limit(25)
        )
    )

    open_disputes = list(
        db.scalars(
            select(DisputeRecord)
            .where(
                DisputeRecord.phone_record_id == record.id,
                DisputeRecord.status.in_(["open", "under_review"]),
            )
            .order_by(DisputeRecord.created_at.desc())
        )
    )

    labels = sorted({r.caller_id_label.strip() for r in active_reports if r.caller_id_label and r.caller_id_label.strip()})

    return NumberIntelligenceResponse(
        found=True,
        normalized=norm_resp,
        total_reports=evaluation.total_reports,
        unique_reporters=evaluation.unique_reporters,
        primary_category=evaluation.primary_category,
        category_breakdown=evaluation.category_breakdown,
        confidence_score=evaluation.confidence_score,
        verification_status=evaluation.verification_status,
        status_label=STATUS_LABELS.get(evaluation.verification_status, evaluation.verification_status),
        is_demo=record.is_demo,
        caller_id_labels_observed=labels,
        caller_id_disclaimer=CALLER_ID_DISCLAIMER,
        first_reported_at=evaluation.first_reported_at,
        last_reported_at=evaluation.last_reported_at,
        score_factors=[ScoreFactor(**f) for f in evaluation.score_factors],
        recurring_patterns=evaluation.recurring_patterns,
        recent_reports=[
            SpamReportOut(
                id=r.id,
                normalized_number=record.normalized_number,
                display_number=record.display_number,
                call_timestamp=r.call_timestamp,
                category=r.category,
                description=r.description,
                caller_id_label=r.caller_id_label,
                has_evidence=bool(r.evidence_filename),
                moderation_status=r.moderation_status,
                is_demo=r.is_demo,
                created_at=r.created_at,
            )
            for r in active_reports
        ],
        open_disputes=[
            DisputeOut(
                id=d.id,
                reason=d.reason,
                explanation=d.explanation,
                status=d.status,
                created_at=d.created_at,
            )
            for d in open_disputes
        ],
    )


@router.get("/community", response_model=List[CommunityNumberSummary])
def list_community_numbers(
    search: Optional[str] = Query(default=None, max_length=40),
    category: Optional[str] = Query(default=None),
    verification_status: Optional[str] = Query(default=None),
    include_demo: bool = Query(default=True),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(PhoneNumberRecord).where(PhoneNumberRecord.total_reports > 0)
    if not include_demo:
        stmt = stmt.where(PhoneNumberRecord.is_demo.is_(False))
    if category and category != "all":
        stmt = stmt.where(PhoneNumberRecord.primary_category == category)
    if verification_status and verification_status != "all":
        stmt = stmt.where(PhoneNumberRecord.verification_status == verification_status)
    if search and search.strip():
        digits = "".join(ch for ch in search if ch.isdigit())
        if digits:
            stmt = stmt.where(PhoneNumberRecord.normalized_number.contains(digits))
        else:
            stmt = stmt.where(PhoneNumberRecord.display_number.ilike(f"%{search.strip()}%"))

    stmt = stmt.order_by(
        PhoneNumberRecord.confidence_score.desc(),
        PhoneNumberRecord.total_reports.desc(),
    ).offset(offset).limit(limit)

    records = list(db.scalars(stmt))
    return [
        CommunityNumberSummary(
            normalized_number=r.normalized_number,
            display_number=r.display_number,
            number_type=r.number_type,
            total_reports=r.total_reports,
            unique_reporters=r.unique_reporters,
            primary_category=r.primary_category,
            confidence_score=r.confidence_score,
            verification_status=r.verification_status,
            is_demo=r.is_demo,
            last_reported_at=r.last_reported_at,
        )
        for r in records
    ]


@router.post("/{phone_number}/disputes", response_model=DisputeOut, status_code=status.HTTP_201_CREATED)
def submit_dispute(
    phone_number: str,
    payload: DisputeCreateRequest,
    request: Request,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    try:
        norm = normalize_indian_number(phone_number)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    pii_found = detect_sensitive_pii(payload.explanation)
    if pii_found:
        raise HTTPException(
            status_code=400,
            detail=f"Dispute explanation cannot include personal identifying information ({pii_found}).",
        )

    record = db.scalar(
        select(PhoneNumberRecord).where(PhoneNumberRecord.normalized_number == norm.normalized_number)
    )
    if not record:
        raise HTTPException(status_code=404, detail="No community record exists for this phone number.")

    fp = compute_reporter_fingerprint(request, current_user)
    dispute = DisputeRecord(
        phone_record_id=record.id,
        submitted_by_fingerprint=fp,
        reason=payload.reason,
        explanation=payload.explanation.strip(),
        status="open",
    )
    db.add(dispute)
    db.flush()

    evaluate_phone_record(db, record)
    db.commit()
    db.refresh(dispute)

    return DisputeOut(
        id=dispute.id,
        reason=dispute.reason,
        explanation=dispute.explanation,
        status=dispute.status,
        created_at=dispute.created_at,
    )
