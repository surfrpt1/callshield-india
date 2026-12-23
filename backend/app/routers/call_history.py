"""Strictly private personal call records router (manual entry, CSV import/export, search, date filter)."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import io
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import PersonalCallRecord, User
from app.schemas import PersonalCallCreateRequest, PersonalCallOut
from app.security import get_current_user
from app.services.normalization import normalize_indian_number

router = APIRouter(prefix="/api/call-history", tags=["Personal Call Records (Private)"])

VALID_CATEGORIES = {
    "telemarketing",
    "automated_silent",
    "suspected_scam",
    "financial_fraud",
    "harassment",
    "unknown",
}


def _to_out(rec: PersonalCallRecord) -> PersonalCallOut:
    return PersonalCallOut(
        id=rec.id,
        normalized_number=rec.normalized_number,
        display_number=rec.display_number,
        call_timestamp=rec.call_timestamp,
        duration_seconds=rec.duration_seconds,
        category=rec.category,
        caller_id_label=rec.caller_id_label,
        notes=rec.notes,
        shared_to_community=rec.shared_to_community,
        created_at=rec.created_at,
    )


@router.get("", response_model=List[PersonalCallOut])
def list_personal_calls(
    search: Optional[str] = Query(default=None, max_length=60),
    category: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None, description="ISO date YYYY-MM-DD"),
    date_to: Optional[str] = Query(default=None, description="ISO date YYYY-MM-DD"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return ONLY the authenticated user's private call records."""
    stmt = select(PersonalCallRecord).where(PersonalCallRecord.owner_user_id == current_user.id)

    if category and category != "all":
        stmt = stmt.where(PersonalCallRecord.category == category)

    if date_from:
        try:
            dt_from = datetime.fromisoformat(date_from).replace(tzinfo=timezone.utc)
            stmt = stmt.where(PersonalCallRecord.call_timestamp >= dt_from)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date_from format. Use YYYY-MM-DD.")

    if date_to:
        try:
            dt_to = datetime.fromisoformat(date_to).replace(
                hour=23, minute=59, second=59, tzinfo=timezone.utc
            )
            stmt = stmt.where(PersonalCallRecord.call_timestamp <= dt_to)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date_to format. Use YYYY-MM-DD.")

    records = list(db.scalars(stmt.order_by(PersonalCallRecord.call_timestamp.desc()).limit(500)))

    if search and search.strip():
        q = search.strip().lower()
        records = [
            r for r in records
            if q in r.normalized_number.lower()
            or q in r.display_number.lower()
            or q in (r.notes or "").lower()
            or q in (r.caller_id_label or "").lower()
        ]

    return [_to_out(r) for r in records]


@router.post("", response_model=PersonalCallOut, status_code=status.HTTP_201_CREATED)
def add_personal_call(
    payload: PersonalCallCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        norm = normalize_indian_number(payload.phone_number)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    ts = payload.call_timestamp
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)

    rec = PersonalCallRecord(
        owner_user_id=current_user.id,
        normalized_number=norm.normalized_number,
        display_number=norm.display_number,
        call_timestamp=ts,
        duration_seconds=payload.duration_seconds,
        category=payload.category,
        caller_id_label=payload.caller_id_label.strip() if payload.caller_id_label else None,
        notes=payload.notes.strip(),
        shared_to_community=False,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return _to_out(rec)


@router.delete("/{record_id}")
def delete_personal_call(
    record_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.get(PersonalCallRecord, record_id)
    if not rec or rec.owner_user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Call record not found.")
    db.delete(rec)
    db.commit()
    return {"status": "deleted", "id": record_id}


@router.post("/import-csv")
async def import_personal_calls_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Import personal call records from a UTF-8 CSV file.
    Expected columns: phone_number, call_timestamp, duration_seconds, category, caller_id_label, notes
    """
    raw_bytes = await file.read(2 * 1024 * 1024 + 1)
    if len(raw_bytes) > 2 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CSV file exceeds 2 MB limit.")
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="CSV file must be UTF-8 encoded.")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or "phone_number" not in reader.fieldnames:
        raise HTTPException(
            status_code=400,
            detail="CSV must include at least a 'phone_number' column header.",
        )

    imported = 0
    skipped = 0
    errors: List[str] = []

    for row_num, row in enumerate(reader, start=2):
        if row_num > 1002:
            errors.append("Row limit (1000 rows per import) reached; remaining rows skipped.")
            break
        raw_num = (row.get("phone_number") or "").strip()
        if not raw_num:
            skipped += 1
            continue
        try:
            norm = normalize_indian_number(raw_num)
        except ValueError:
            skipped += 1
            errors.append(f"Row {row_num}: invalid Indian phone number.")
            continue

        raw_ts = (row.get("call_timestamp") or "").strip()
        if raw_ts:
            try:
                ts = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
            except ValueError:
                ts = datetime.now(timezone.utc)
        else:
            ts = datetime.now(timezone.utc)

        try:
            duration = max(0, int(row.get("duration_seconds") or 0))
        except ValueError:
            duration = 0

        cat = (row.get("category") or "unknown").strip().lower()
        if cat not in VALID_CATEGORIES:
            cat = "unknown"

        rec = PersonalCallRecord(
            owner_user_id=current_user.id,
            normalized_number=norm.normalized_number,
            display_number=norm.display_number,
            call_timestamp=ts,
            duration_seconds=duration,
            category=cat,
            caller_id_label=((row.get("caller_id_label") or "").strip()[:80] or None),
            notes=(row.get("notes") or "").strip()[:1000],
            shared_to_community=False,
        )
        db.add(rec)
        imported += 1

    db.commit()
    return {
        "imported": imported,
        "skipped": skipped,
        "errors": errors[:15],
    }


@router.get("/export-csv")
def export_personal_calls_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    records = list(
        db.scalars(
            select(PersonalCallRecord)
            .where(PersonalCallRecord.owner_user_id == current_user.id)
            .order_by(PersonalCallRecord.call_timestamp.desc())
        )
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "phone_number",
        "display_number",
        "call_timestamp",
        "duration_seconds",
        "category",
        "caller_id_label",
        "notes",
    ])
    for r in records:
        writer.writerow([
            r.normalized_number,
            r.display_number,
            r.call_timestamp.isoformat(),
            r.duration_seconds,
            r.category,
            r.caller_id_label or "",
            r.notes,
        ])

    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="callshield_personal_call_history.csv"'},
    )
