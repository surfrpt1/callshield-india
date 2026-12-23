"""Spam report submission with duplicate detection, PII protection, rate limiting, and moderation."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import PhoneNumberRecord, SpamReport, User
from app.schemas import ModerationUpdateRequest, SpamReportOut
from app.security import (
    compute_reporter_fingerprint,
    detect_sensitive_pii,
    get_optional_user,
    rate_limiter,
    validate_and_save_evidence,
)
from app.services.intelligence import evaluate_phone_record
from app.services.normalization import normalize_indian_number

router = APIRouter(prefix="/api/reports", tags=["Spam Reporting & Moderation"])

VALID_CATEGORIES = {
    "telemarketing",
    "automated_silent",
    "suspected_scam",
    "financial_fraud",
    "harassment",
    "unknown",
}


@router.post("", response_model=SpamReportOut, status_code=status.HTTP_201_CREATED)
async def submit_spam_report(
    request: Request,
    phone_number: str = Form(...),
    call_timestamp: str = Form(...),
    category: str = Form(...),
    description: str = Form(...),
    caller_id_label: Optional[str] = Form(default=None),
    evidence: Optional[UploadFile] = File(default=None),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    # Rate limit report submissions per reporter fingerprint
    fp = compute_reporter_fingerprint(request, current_user)
    allowed, _rem, retry_after = rate_limiter.check(
        f"report:{fp}",
        limit=settings.REPORT_RATE_LIMIT_PER_HOUR,
        window_seconds=3600,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Report submission rate limit reached. Please retry after {retry_after} seconds.",
        )

    if category not in VALID_CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category. Allowed: {sorted(VALID_CATEGORIES)}")

    desc_clean = description.strip()
    if len(desc_clean) < 10 or len(desc_clean) > 1500:
        raise HTTPException(status_code=400, detail="Description must be between 10 and 1500 characters.")

    # Anti-doxxing / PII check
    pii_desc = detect_sensitive_pii(desc_clean)
    if pii_desc:
        raise HTTPException(
            status_code=400,
            detail=(
                f"To protect privacy and prevent doxxing, public reports cannot include personal "
                f"identifying information ({pii_desc}). Remove personal details and describe only the call behavior."
            ),
        )

    label_clean = caller_id_label.strip()[:80] if caller_id_label and caller_id_label.strip() else None
    if label_clean and detect_sensitive_pii(label_clean):
        raise HTTPException(status_code=400, detail="Caller-ID label cannot contain personal identifying details.")

    # Normalize phone number
    try:
        norm = normalize_indian_number(phone_number)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # Parse call timestamp
    try:
        parsed_ts = datetime.fromisoformat(call_timestamp.replace("Z", "+00:00"))
        if parsed_ts.tzinfo is None:
            parsed_ts = parsed_ts.replace(tzinfo=timezone.utc)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid ISO-8601 call_timestamp format.")

    now = datetime.now(timezone.utc)
    if parsed_ts > now + timedelta(minutes=15):
        raise HTTPException(status_code=400, detail="Call timestamp cannot be in the future.")

    # Find or create phone number record
    record = db.scalar(
        select(PhoneNumberRecord).where(PhoneNumberRecord.normalized_number == norm.normalized_number)
    )
    if not record:
        record = PhoneNumberRecord(
            normalized_number=norm.normalized_number,
            display_number=norm.display_number,
            number_type=norm.number_type,
            prefix_block=norm.prefix_block,
            is_demo=False,
        )
        db.add(record)
        db.flush()
    else:
        # Once a real user reports a number, it is no longer demo-only
        record.is_demo = False

    # Duplicate detection: prevent same reporter fingerprint from submitting duplicate reports
    # for the same number within a 24-hour window
    window_start = now - timedelta(hours=24)
    duplicate = db.scalar(
        select(SpamReport).where(
            SpamReport.phone_record_id == record.id,
            SpamReport.reporter_fingerprint == fp,
            SpamReport.created_at >= window_start,
        )
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Duplicate report detected: you have already reported this number within the last 24 hours. "
                "To log multiple personal occurrences, use your private Call History."
            ),
        )

    evidence_filename = None
    evidence_mime = None
    if evidence and evidence.filename:
        evidence_filename, evidence_mime = await validate_and_save_evidence(evidence)

    report = SpamReport(
        phone_record_id=record.id,
        reporter_user_id=current_user.id if current_user else None,
        reporter_fingerprint=fp,
        call_timestamp=parsed_ts,
        category=category,
        description=desc_clean,
        caller_id_label=label_clean,
        evidence_filename=evidence_filename,
        evidence_mime_type=evidence_mime,
        moderation_status="active",
        is_demo=False,
    )
    db.add(report)
    db.flush()

    # Re-evaluate this record and any sibling prefix-block records for cluster scoring
    evaluate_phone_record(db, record)
    siblings = list(
        db.scalars(
            select(PhoneNumberRecord).where(
                PhoneNumberRecord.prefix_block == record.prefix_block,
                PhoneNumberRecord.id != record.id,
            )
        )
    )
    for sib in siblings:
        evaluate_phone_record(db, sib)

    db.commit()
    db.refresh(report)

    return SpamReportOut(
        id=report.id,
        normalized_number=record.normalized_number,
        display_number=record.display_number,
        call_timestamp=report.call_timestamp,
        category=report.category,
        description=report.description,
        caller_id_label=report.caller_id_label,
        has_evidence=bool(report.evidence_filename),
        moderation_status=report.moderation_status,
        is_demo=report.is_demo,
        created_at=report.created_at,
    )


@router.patch("/{report_id}/moderate", response_model=SpamReportOut)
def moderate_report(
    report_id: str,
    payload: ModerationUpdateRequest,
    db: Session = Depends(get_db),
):
    """Flag or moderate a community report and immediately recalculate confidence scores."""
    report = db.get(SpamReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    report.moderation_status = payload.moderation_status
    record = db.get(PhoneNumberRecord, report.phone_record_id)
    if record:
        evaluate_phone_record(db, record)
    db.commit()
    db.refresh(report)

    return SpamReportOut(
        id=report.id,
        normalized_number=record.normalized_number if record else "",
        display_number=record.display_number if record else "",
        call_timestamp=report.call_timestamp,
        category=report.category,
        description=report.description,
        caller_id_label=report.caller_id_label,
        has_evidence=bool(report.evidence_filename),
        moderation_status=report.moderation_status,
        is_demo=report.is_demo,
        created_at=report.created_at,
    )
