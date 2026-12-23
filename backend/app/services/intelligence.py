"""Explainable rule-based Pattern Analysis & Confidence Scoring Engine."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Dict, List

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import DisputeRecord, PhoneNumberRecord, SpamReport


CALLER_ID_DISCLAIMER = (
    "Caller-ID display names are self-reported by users and can be spoofed or inaccurate. "
    "A matching label does not establish that a number belongs to any named organization."
)

STATUS_LABELS: Dict[str, str] = {
    "unverified_allegation": "Unverified Community Allegation",
    "community_corroborated": "Community Corroborated Pattern",
    "verified_spam": "Verified High-Confidence Spam Pattern",
    "under_dispute": "Under Active Dispute / Review",
    "cleared": "Cleared After Dispute Review",
}


@dataclass
class EvaluationResult:
    total_reports: int
    unique_reporters: int
    primary_category: str
    category_breakdown: Dict[str, int]
    confidence_score: float
    verification_status: str
    score_factors: List[Dict]
    recurring_patterns: List[str]
    first_reported_at: datetime | None
    last_reported_at: datetime | None


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def evaluate_phone_record(db: Session, record: PhoneNumberRecord) -> EvaluationResult:
    """
    Recompute explainable confidence score, verification status, and recurring patterns
    from active community reports, sibling prefix clusters, and disputes.
    """
    active_reports = list(
        db.scalars(
            select(SpamReport)
            .where(
                SpamReport.phone_record_id == record.id,
                SpamReport.moderation_status.in_(["active", "verified"]),
            )
            .order_by(SpamReport.call_timestamp.desc())
        )
    )

    open_disputes = list(
        db.scalars(
            select(DisputeRecord).where(
                DisputeRecord.phone_record_id == record.id,
                DisputeRecord.status.in_(["open", "under_review"]),
            )
        )
    )

    cleared_disputes = db.scalar(
        select(func.count(DisputeRecord.id)).where(
            DisputeRecord.phone_record_id == record.id,
            DisputeRecord.status == "resolved_corrected",
        )
    ) or 0

    total_reports = len(active_reports)
    unique_reporters = len({r.reporter_fingerprint for r in active_reports})
    cat_counts = Counter(r.category for r in active_reports)
    primary_category = cat_counts.most_common(1)[0][0] if cat_counts else "unknown"

    first_reported = min((_ensure_utc(r.call_timestamp) for r in active_reports), default=None)
    last_reported = max((_ensure_utc(r.call_timestamp) for r in active_reports), default=None)

    now = datetime.now(timezone.utc)
    reports_24h = sum(1 for r in active_reports if (now - _ensure_utc(r.created_at)) <= timedelta(hours=24))
    reports_7d = sum(1 for r in active_reports if (now - _ensure_utc(r.created_at)) <= timedelta(days=7))
    silent_reports = cat_counts.get("automated_silent", 0)
    moderator_verified = any(r.moderation_status == "verified" for r in active_reports)

    # Sibling cluster check: distinct numbers in the same prefix block with >= 1 active report
    sibling_count = db.scalar(
        select(func.count(PhoneNumberRecord.id)).where(
            PhoneNumberRecord.prefix_block == record.prefix_block,
            PhoneNumberRecord.id != record.id,
            PhoneNumberRecord.total_reports > 0,
        )
    ) or 0

    # --- Explainable Scoring Factors (Max 100 pts) ---
    factors: List[Dict] = []

    # Factor 1: Report Volume (0-25)
    vol_pts = min(25.0, round(total_reports * 3.5, 1))
    factors.append({
        "rule_id": "REPORT_VOLUME",
        "label": "Repeated Report Volume",
        "points": vol_pts,
        "max_points": 25.0,
        "explanation": f"{total_reports} active report(s) logged against this number.",
    })

    # Factor 2: Cross-User Corroboration (0-30)
    corrob_pts = min(30.0, round(unique_reporters * 6.0, 1))
    factors.append({
        "rule_id": "CROSS_USER_CORROBORATION",
        "label": "Independent Reporter Corroboration",
        "points": corrob_pts,
        "max_points": 30.0,
        "explanation": f"Submitted by {unique_reporters} distinct reporter fingerprint(s).",
    })

    # Factor 3: Reporting Velocity / Spike (0-20)
    if reports_24h >= 3:
        vel_pts = 20.0
        vel_note = f"High burst: {reports_24h} reports in the last 24 hours."
    elif reports_7d >= 3:
        vel_pts = 14.0
        vel_note = f"Sustained activity: {reports_7d} reports in the last 7 days."
    elif reports_7d >= 1:
        vel_pts = 6.0
        vel_note = f"Recent activity: {reports_7d} report(s) within 7 days."
    else:
        vel_pts = 0.0
        vel_note = "No recent reporting spike detected in the last 7 days."
    factors.append({
        "rule_id": "REPORTING_VELOCITY",
        "label": "Unusual Reporting Frequency",
        "points": vel_pts,
        "max_points": 20.0,
        "explanation": vel_note,
    })

    # Factor 4: Automated / Silent Call Signal (0-15)
    if silent_reports >= 3:
        silent_pts = 15.0
        silent_note = f"{silent_reports} reports classify this number as automated or silent/abandoned calls."
    elif silent_reports >= 1:
        silent_pts = round(silent_reports * 4.5, 1)
        silent_note = f"{silent_reports} automated/silent call classification(s) observed."
    else:
        silent_pts = 0.0
        silent_note = "No automated/silent call pattern reported."
    factors.append({
        "rule_id": "SILENT_CALL_PATTERN",
        "label": "Automated / Silent Call Signal",
        "points": silent_pts,
        "max_points": 15.0,
        "explanation": silent_note,
    })

    # Factor 5: Prefix Block Cluster Proximity (0-10)
    cluster_pts = min(10.0, round(sibling_count * 4.0, 1))
    factors.append({
        "rule_id": "PREFIX_CLUSTER",
        "label": "Number Block Cluster Proximity",
        "points": cluster_pts,
        "max_points": 10.0,
        "explanation": (
            f"{sibling_count} other reported number(s) share prefix block {record.prefix_block}."
            if sibling_count > 0
            else f"No other reported numbers currently detected in prefix block {record.prefix_block}."
        ),
    })

    raw_score = sum(f["points"] for f in factors)

    # Regulatory series safeguard: do not blanket-flag 1600/1601 service series without strong corroboration
    if record.number_type in ("service_1600", "service_1601") and unique_reporters < 3:
        raw_score = min(raw_score, 35.0)
        factors.append({
            "rule_id": "DESIGNATED_SERVICE_GUARDRAIL",
            "label": "TRAI 1600/1601 Service Series Guardrail",
            "points": 0.0,
            "max_points": 0.0,
            "explanation": "TRAI designated service series requires >= 3 independent reporters before elevated scoring.",
        })

    # Dispute adjustment
    if open_disputes:
        penalty = min(25.0, len(open_disputes) * 15.0)
        raw_score = max(0.0, raw_score - penalty)
        factors.append({
            "rule_id": "ACTIVE_DISPUTE_ADJUSTMENT",
            "label": "Active Dispute Adjustment",
            "points": -penalty,
            "max_points": 0.0,
            "explanation": f"{len(open_disputes)} open dispute(s) under review; confidence reduced pending verification.",
        })

    confidence_score = round(min(100.0, max(0.0, raw_score)), 1)

    # Determine verification status (strictly distinguish allegations from verified findings)
    if cleared_disputes > 0 and total_reports == 0:
        verification_status = "cleared"
    elif open_disputes:
        verification_status = "under_dispute"
    elif moderator_verified or (unique_reporters >= 5 and confidence_score >= 75.0):
        verification_status = "verified_spam"
    elif unique_reporters >= 3 and confidence_score >= 45.0:
        verification_status = "community_corroborated"
    else:
        verification_status = "unverified_allegation"

    # Build human-readable recurring patterns
    patterns: List[str] = []
    if total_reports >= 3:
        patterns.append(f"Repeatedly reported ({total_reports} total reports).")
    if unique_reporters >= 3:
        patterns.append(f"Corroborated across {unique_reporters} independent reporters.")
    if reports_24h >= 3:
        patterns.append(f"Sudden 24-hour reporting spike ({reports_24h} reports).")
    if silent_reports >= 2:
        patterns.append(f"Recurring automated/silent-call signature ({silent_reports} reports).")
    if sibling_count >= 1:
        patterns.append(
            f"Part of a reported prefix cluster ({record.prefix_block} with {sibling_count + 1} numbers)."
        )
    if cat_counts and total_reports >= 2:
        top_cat, top_count = cat_counts.most_common(1)[0]
        if top_count / total_reports >= 0.7:
            patterns.append(
                f"Consistent category consensus: {int(round(100 * top_count / total_reports))}% classified as '{top_cat}'."
            )
    if not patterns:
        patterns.append("Insufficient volume for recurring pattern confirmation (single/unverified allegation).")

    # Persist updated metrics on the PhoneNumberRecord
    record.total_reports = total_reports
    record.unique_reporters = unique_reporters
    record.primary_category = primary_category
    record.confidence_score = confidence_score
    record.verification_status = verification_status
    record.first_reported_at = first_reported
    record.last_reported_at = last_reported
    db.flush()

    return EvaluationResult(
        total_reports=total_reports,
        unique_reporters=unique_reporters,
        primary_category=primary_category,
        category_breakdown=dict(cat_counts),
        confidence_score=confidence_score,
        verification_status=verification_status,
        score_factors=factors,
        recurring_patterns=patterns,
        first_reported_at=first_reported,
        last_reported_at=last_reported,
    )


def detect_suspicious_clusters(db: Session, include_demo: bool = True) -> List[Dict]:
    """Identify prefix blocks with >= 2 distinct reported numbers."""
    stmt = select(PhoneNumberRecord).where(PhoneNumberRecord.total_reports > 0)
    if not include_demo:
        stmt = stmt.where(PhoneNumberRecord.is_demo.is_(False))

    records = list(db.scalars(stmt))
    grouped: Dict[str, List[PhoneNumberRecord]] = {}
    for rec in records:
        grouped.setdefault(rec.prefix_block, []).append(rec)

    clusters: List[Dict] = []
    for prefix, recs in grouped.items():
        if len(recs) >= 2:
            total_reps = sum(r.total_reports for r in recs)
            avg_conf = round(sum(r.confidence_score for r in recs) / len(recs), 1)
            cat_counter = Counter(r.primary_category for r in recs)
            clusters.append({
                "prefix_block": prefix,
                "number_count": len(recs),
                "total_reports": total_reps,
                "average_confidence": avg_conf,
                "dominant_category": cat_counter.most_common(1)[0][0],
                "is_demo": all(r.is_demo for r in recs),
                "numbers": [
                    {
                        "normalized_number": r.normalized_number,
                        "display_number": r.display_number,
                        "total_reports": r.total_reports,
                        "confidence_score": r.confidence_score,
                        "primary_category": r.primary_category,
                        "verification_status": r.verification_status,
                    }
                    for r in sorted(recs, key=lambda x: x.confidence_score, reverse=True)
                ],
            })

    clusters.sort(key=lambda c: (c["number_count"], c["total_reports"]), reverse=True)
    return clusters
