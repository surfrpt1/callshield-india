"""Tests for explainable confidence scoring, cluster detection, and dispute safeguards."""
from datetime import datetime, timedelta, timezone

from app.models import DisputeRecord, PhoneNumberRecord, SpamReport
from app.services.intelligence import detect_suspicious_clusters, evaluate_phone_record
from app.services.normalization import normalize_indian_number


def test_single_report_stays_unverified_allegation(test_db_session):
    norm = normalize_indian_number("9811112222")
    rec = PhoneNumberRecord(
        normalized_number=norm.normalized_number,
        display_number=norm.display_number,
        number_type=norm.number_type,
        prefix_block=norm.prefix_block,
        is_demo=False,
    )
    test_db_session.add(rec)
    test_db_session.flush()

    test_db_session.add(
        SpamReport(
            phone_record_id=rec.id,
            reporter_fingerprint="fp_1",
            call_timestamp=datetime.now(timezone.utc) - timedelta(hours=2),
            category="telemarketing",
            description="Single unsolicited loan offer call from unknown caller.",
            moderation_status="active",
            is_demo=False,
        )
    )
    test_db_session.flush()

    ev = evaluate_phone_record(test_db_session, rec)
    assert ev.total_reports == 1
    assert ev.unique_reporters == 1
    assert ev.verification_status == "unverified_allegation"
    assert ev.confidence_score < 45.0
    assert len(ev.score_factors) >= 5


def test_multi_user_corroboration_and_silent_call_reaches_verified_spam(test_db_session):
    norm = normalize_indian_number("9822223333")
    rec = PhoneNumberRecord(
        normalized_number=norm.normalized_number,
        display_number=norm.display_number,
        number_type=norm.number_type,
        prefix_block=norm.prefix_block,
        is_demo=False,
    )
    test_db_session.add(rec)
    test_db_session.flush()

    now = datetime.now(timezone.utc)
    for i in range(6):
        test_db_session.add(
            SpamReport(
                phone_record_id=rec.id,
                reporter_fingerprint=f"unique_fp_{i}",
                call_timestamp=now - timedelta(hours=i + 1),
                category="automated_silent",
                description="Silent robocall disconnected automatically after 3 seconds.",
                moderation_status="active",
                is_demo=False,
            )
        )
    test_db_session.flush()

    ev = evaluate_phone_record(test_db_session, rec)
    assert ev.unique_reporters == 6
    assert ev.confidence_score >= 75.0
    assert ev.verification_status == "verified_spam"
    assert any("silent" in p.lower() for p in ev.recurring_patterns)

    # Opening a dispute must reduce confidence and move status to under_dispute
    test_db_session.add(
        DisputeRecord(
            phone_record_id=rec.id,
            submitted_by_fingerprint="disputer_1",
            reason="reassigned_number",
            explanation="This number was recently reassigned by the carrier to a new subscriber.",
            status="open",
        )
    )
    test_db_session.flush()

    ev_after = evaluate_phone_record(test_db_session, rec)
    assert ev_after.verification_status == "under_dispute"
    assert ev_after.confidence_score < ev.confidence_score


def test_prefix_cluster_detection(test_db_session):
    now = datetime.now(timezone.utc)
    for num in ("9833300001", "9833300002"):
        norm = normalize_indian_number(num)
        rec = PhoneNumberRecord(
            normalized_number=norm.normalized_number,
            display_number=norm.display_number,
            number_type=norm.number_type,
            prefix_block=norm.prefix_block,
            is_demo=False,
        )
        test_db_session.add(rec)
        test_db_session.flush()
        test_db_session.add(
            SpamReport(
                phone_record_id=rec.id,
                reporter_fingerprint=f"fp_{num}",
                call_timestamp=now - timedelta(hours=1),
                category="suspected_scam",
                description="Repeated scam call from consecutive numbers in same block.",
                moderation_status="active",
                is_demo=False,
            )
        )
        test_db_session.flush()
        evaluate_phone_record(test_db_session, rec)

    clusters = detect_suspicious_clusters(test_db_session, include_demo=False)
    assert len(clusters) == 1
    assert clusters[0]["prefix_block"] == "+91-98333"
    assert clusters[0]["number_count"] == 2
