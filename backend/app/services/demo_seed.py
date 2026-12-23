"""Clearly labeled demonstration dataset seeder (is_demo=True, fictional test numbers only)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import PhoneNumberRecord, SpamReport
from app.services.intelligence import evaluate_phone_record
from app.services.normalization import normalize_indian_number


def seed_demo_data_if_empty(db: Session) -> None:
    """
    Populate clearly labeled demonstration records ONLY when the database has zero phone records.
    All demo records have is_demo=True and use clearly synthetic test numbers (90000 00xxx / 1409000xxx)
    so real individuals' phone numbers are never used.
    """
    existing = db.scalar(select(func.count(PhoneNumberRecord.id))) or 0
    if existing > 0:
        return

    now = datetime.now(timezone.utc)

    demo_entries = [
        {
            "number": "+91 90000 00101",
            "reports": [
                ("automated_silent", "Call connected and dropped after 3 seconds of silence (Demo sample).", "Unknown Auto-Dialer", 1, "demo_fp_a1"),
                ("automated_silent", "Silent robocall; no human responded after pickup (Demo sample).", None, 4, "demo_fp_a2"),
                ("automated_silent", "Automated ring-and-disconnect pattern repeated twice (Demo sample).", "Spam Alert", 8, "demo_fp_a3"),
                ("telemarketing", "Pre-recorded personal loan offer after silent pause (Demo sample).", "Loan Desk", 16, "demo_fp_a4"),
                ("automated_silent", "Abandoned auto-dialer call during work hours (Demo sample).", None, 22, "demo_fp_a5"),
            ],
        },
        {
            "number": "+91 90000 00102",
            "reports": [
                ("financial_fraud", "Caller claimed KYC expiry and requested OTP verification (Demo sample).", "Bank KYC Desk", 2, "demo_fp_b1"),
                ("financial_fraud", "Impersonated card department asking for CVV/OTP (Demo sample).", "Credit Support", 6, "demo_fp_b2"),
                ("suspected_scam", "Urgent account suspension threat demanding app install (Demo sample).", "KYC Update", 12, "demo_fp_b3"),
                ("financial_fraud", "Fake reward redemption link sent after call (Demo sample).", None, 28, "demo_fp_b4"),
                ("financial_fraud", "Repeated KYC scam attempt from same prefix block (Demo sample).", "Card Services", 40, "demo_fp_b5"),
            ],
        },
        {
            "number": "+91 90000 00109",
            "reports": [
                ("suspected_scam", "Fake parcel customs fee call from same 90000 prefix block (Demo sample).", "Courier Ops", 5, "demo_fp_c1"),
                ("suspected_scam", "Claimed held courier package requiring UPI payment (Demo sample).", "Express Desk", 18, "demo_fp_c2"),
                ("automated_silent", "Automated IVR pressing 1 for parcel verification (Demo sample).", None, 36, "demo_fp_c3"),
            ],
        },
        {
            "number": "1409000123",
            "reports": [
                ("telemarketing", "Registered 140 series promotional real-estate call despite DND (Demo sample).", "Realty Promo", 10, "demo_fp_d1"),
                ("telemarketing", "Unsolicited insurance pitch from 140 series (Demo sample).", "Policy Offer", 30, "demo_fp_d2"),
                ("telemarketing", "Repeated promotional telemarketing call (Demo sample).", None, 50, "demo_fp_d3"),
            ],
        },
        {
            "number": "+91 90000 00250",
            "reports": [
                ("harassment", "Single unverified report of aggressive debt-collection tone (Demo sample).", None, 14, "demo_fp_e1"),
            ],
        },
    ]

    for entry in demo_entries:
        norm = normalize_indian_number(entry["number"])
        phone_rec = PhoneNumberRecord(
            normalized_number=norm.normalized_number,
            display_number=norm.display_number,
            number_type=norm.number_type,
            prefix_block=norm.prefix_block,
            is_demo=True,
        )
        db.add(phone_rec)
        db.flush()

        for cat, desc, label, hours_ago, fp in entry["reports"]:
            ts = now - timedelta(hours=hours_ago)
            rep = SpamReport(
                phone_record_id=phone_rec.id,
                reporter_user_id=None,
                reporter_fingerprint=fp,
                call_timestamp=ts,
                category=cat,
                description=desc,
                caller_id_label=label,
                moderation_status="active",
                is_demo=True,
                created_at=ts,
            )
            db.add(rep)

        db.flush()

    # Re-evaluate all demo records so prefix-block cluster scores are computed accurately
    all_demo = list(db.scalars(select(PhoneNumberRecord).where(PhoneNumberRecord.is_demo.is_(True))))
    for rec in all_demo:
        evaluate_phone_record(db, rec)
    db.commit()
