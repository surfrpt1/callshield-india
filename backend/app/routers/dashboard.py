"""Dashboard analytics endpoint clearly distinguishing demonstration data from live community reports."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import PersonalCallRecord, PhoneNumberRecord, SpamReport, User
from app.security import get_optional_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("")
def get_dashboard_overview(
    include_demo: bool = Query(default=True, description="Include clearly labeled demonstration samples"),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    phone_query = select(PhoneNumberRecord).where(PhoneNumberRecord.total_reports > 0)
    report_query = select(SpamReport).where(SpamReport.moderation_status.in_(["active", "verified"]))

    if not include_demo:
        phone_query = phone_query.where(PhoneNumberRecord.is_demo.is_(False))
        report_query = report_query.where(SpamReport.is_demo.is_(False))

    phones = list(db.scalars(phone_query))
    reports = list(db.scalars(report_query.order_by(SpamReport.created_at.desc())))

    live_numbers_count = sum(1 for p in phones if not p.is_demo)
    demo_numbers_count = sum(1 for p in phones if p.is_demo)
    verified_spam_count = sum(1 for p in phones if p.verification_status == "verified_spam")
    corroborated_count = sum(1 for p in phones if p.verification_status == "community_corroborated")
    disputed_count = sum(1 for p in phones if p.verification_status == "under_dispute")

    # 7-day trend buckets
    now = datetime.now(timezone.utc)
    daily_buckets = []
    for offset in range(6, -1, -1):
        day = (now - timedelta(days=offset)).date()
        day_live = 0
        day_demo = 0
        for r in reports:
            ts = r.created_at if r.created_at.tzinfo else r.created_at.replace(tzinfo=timezone.utc)
            if ts.date() == day:
                if r.is_demo:
                    day_demo += 1
                else:
                    day_live += 1
        daily_buckets.append({
            "date": day.isoformat(),
            "label": day.strftime("%d %b"),
            "community_reports": day_live,
            "demo_reports": day_demo,
            "total": day_live + day_demo,
        })

    # Category distribution
    cat_counts = Counter(r.category for r in reports)
    category_distribution = [
        {"category": cat, "count": count}
        for cat, count in cat_counts.most_common()
    ]

    # Top reported numbers
    top_numbers = sorted(phones, key=lambda p: (p.total_reports, p.confidence_score), reverse=True)[:8]
    top_numbers_out = [
        {
            "normalized_number": p.normalized_number,
            "display_number": p.display_number,
            "number_type": p.number_type,
            "total_reports": p.total_reports,
            "unique_reporters": p.unique_reporters,
            "primary_category": p.primary_category,
            "confidence_score": p.confidence_score,
            "verification_status": p.verification_status,
            "is_demo": p.is_demo,
        }
        for p in top_numbers
    ]

    # Recent reports (joined with phone record)
    phone_map = {p.id: p for p in phones}
    recent_reports_out = []
    for r in reports[:10]:
        ph = phone_map.get(r.phone_record_id)
        if not ph:
            continue
        recent_reports_out.append({
            "id": r.id,
            "normalized_number": ph.normalized_number,
            "display_number": ph.display_number,
            "category": r.category,
            "description": r.description,
            "caller_id_label": r.caller_id_label,
            "call_timestamp": r.call_timestamp.isoformat(),
            "is_demo": r.is_demo,
            "created_at": r.created_at.isoformat(),
        })

    # Personal reporting statistics (only if logged in)
    personal_stats = None
    if current_user:
        my_reports = db.scalar(
            select(func.count(SpamReport.id)).where(SpamReport.reporter_user_id == current_user.id)
        ) or 0
        my_private_calls = db.scalar(
            select(func.count(PersonalCallRecord.id)).where(
                PersonalCallRecord.owner_user_id == current_user.id
            )
        ) or 0
        personal_stats = {
            "username": current_user.username,
            "reports_submitted": my_reports,
            "private_call_records": my_private_calls,
        }

    return {
        "include_demo": include_demo,
        "summary": {
            "total_numbers_reported": len(phones),
            "live_community_numbers": live_numbers_count,
            "demo_sample_numbers": demo_numbers_count,
            "total_verified_spam": verified_spam_count,
            "community_corroborated": corroborated_count,
            "under_dispute": disputed_count,
            "total_reports": len(reports),
            "live_community_reports": sum(1 for r in reports if not r.is_demo),
            "demo_sample_reports": sum(1 for r in reports if r.is_demo),
        },
        "daily_trends": daily_buckets,
        "category_distribution": category_distribution,
        "top_reported_numbers": top_numbers_out,
        "recent_reports": recent_reports_out,
        "personal_stats": personal_stats,
    }
