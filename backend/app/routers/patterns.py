"""Pattern Analysis Engine insights router."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import PhoneNumberRecord, SpamReport
from app.services.intelligence import detect_suspicious_clusters

router = APIRouter(prefix="/api/patterns", tags=["Pattern Analysis Engine"])

SCORING_MODEL_SPEC = [
    {
        "rule_id": "REPORT_VOLUME",
        "label": "Repeated Report Volume",
        "max_points": 25,
        "description": "Awards 3.5 pts per active report (capped at 25 pts) to capture repeated unwanted contact.",
    },
    {
        "rule_id": "CROSS_USER_CORROBORATION",
        "label": "Independent Reporter Corroboration",
        "max_points": 30,
        "description": "Awards 6.0 pts per distinct hashed reporter fingerprint (capped at 30 pts) to prevent single-user brigading.",
    },
    {
        "rule_id": "REPORTING_VELOCITY",
        "label": "Unusual Reporting Frequency",
        "max_points": 20,
        "description": "Detects 24-hour bursts (20 pts) and 7-day sustained spikes (14 pts) indicative of active campaigns.",
    },
    {
        "rule_id": "SILENT_CALL_PATTERN",
        "label": "Automated / Silent Call Signal",
        "max_points": 15,
        "description": "Highlights recurring silent/abandoned call classifications typical of predictive auto-dialers.",
    },
    {
        "rule_id": "PREFIX_CLUSTER",
        "label": "Number Block Cluster Proximity",
        "max_points": 10,
        "description": "Flags numbers sharing a 5-digit prefix block with other reported numbers.",
    },
]


@router.get("")
def get_pattern_analysis(
    include_demo: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    clusters = detect_suspicious_clusters(db, include_demo=include_demo)

    phone_stmt = select(PhoneNumberRecord).where(PhoneNumberRecord.total_reports > 0)
    if not include_demo:
        phone_stmt = phone_stmt.where(PhoneNumberRecord.is_demo.is_(False))
    phones = list(db.scalars(phone_stmt))

    # Silent-call candidates
    silent_candidates = [
        {
            "normalized_number": p.normalized_number,
            "display_number": p.display_number,
            "total_reports": p.total_reports,
            "unique_reporters": p.unique_reporters,
            "confidence_score": p.confidence_score,
            "verification_status": p.verification_status,
            "is_demo": p.is_demo,
        }
        for p in sorted(phones, key=lambda x: x.confidence_score, reverse=True)
        if p.primary_category == "automated_silent"
    ]

    # High-velocity numbers (reported >= 2 times in last 48h)
    now = datetime.now(timezone.utc)
    cutoff_48h = now - timedelta(hours=48)
    rep_stmt = select(SpamReport).where(
        SpamReport.moderation_status.in_(["active", "verified"]),
        SpamReport.created_at >= cutoff_48h,
    )
    if not include_demo:
        rep_stmt = rep_stmt.where(SpamReport.is_demo.is_(False))
    recent_reports = list(db.scalars(rep_stmt))

    counts_48h = {}
    for r in recent_reports:
        counts_48h[r.phone_record_id] = counts_48h.get(r.phone_record_id, 0) + 1

    phone_map = {p.id: p for p in phones}
    velocity_alerts = []
    for pid, cnt in sorted(counts_48h.items(), key=lambda kv: kv[1], reverse=True):
        if cnt >= 2 and pid in phone_map:
            p = phone_map[pid]
            velocity_alerts.append({
                "normalized_number": p.normalized_number,
                "display_number": p.display_number,
                "reports_last_48h": cnt,
                "primary_category": p.primary_category,
                "confidence_score": p.confidence_score,
                "is_demo": p.is_demo,
            })

    return {
        "include_demo": include_demo,
        "scoring_model": SCORING_MODEL_SPEC,
        "suspicious_clusters": clusters,
        "silent_call_patterns": silent_candidates,
        "velocity_alerts": velocity_alerts,
        "methodology_note": (
            "All scores are computed deterministically from community reports using explainable rules. "
            "Matching caller-ID labels never verify organizational ownership, and single unverified reports "
            "are never automatically declared verified spam."
        ),
    }
