"""Authentication, personal data export, and account deletion endpoints."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import PersonalCallRecord, SpamReport, User
from app.schemas import (
    AuthTokenResponse,
    UserLoginRequest,
    UserProfileResponse,
    UserRegisterRequest,
)
from app.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication & Privacy"])


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    username_clean = payload.username.strip().lower()
    existing = db.scalar(select(User).where(User.username == username_clean))
    if existing:
        raise HTTPException(status_code=409, detail="Username is already taken.")

    email_clean = payload.email.strip().lower() if payload.email and payload.email.strip() else None
    if email_clean:
        existing_email = db.scalar(select(User).where(User.email == email_clean))
        if existing_email:
            raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = User(
        username=username_clean,
        email=email_clean,
        password_hash=hash_password(payload.password),
        role="member",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.username, user.role)
    return AuthTokenResponse(
        access_token=token,
        user=UserProfileResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            role=user.role,
            created_at=user.created_at,
        ),
    )


@router.post("/login", response_model=AuthTokenResponse)
def login_user(payload: UserLoginRequest, db: Session = Depends(get_db)):
    username_clean = payload.username.strip().lower()
    user = db.scalar(select(User).where(User.username == username_clean))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    token = create_access_token(user.id, user.username, user.role)
    return AuthTokenResponse(
        access_token=token,
        user=UserProfileResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            role=user.role,
            created_at=user.created_at,
        ),
    )


@router.get("/me", response_model=UserProfileResponse)
def get_profile(current_user: User = Depends(get_current_user)):
    return UserProfileResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        role=current_user.role,
        created_at=current_user.created_at,
    )


@router.get("/export")
def export_my_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export all personal data owned by the authenticated user (GDPR/DPDP-aligned data portability)."""
    personal_calls = list(
        db.scalars(
            select(PersonalCallRecord)
            .where(PersonalCallRecord.owner_user_id == current_user.id)
            .order_by(PersonalCallRecord.call_timestamp.desc())
        )
    )
    submitted_reports = list(
        db.scalars(
            select(SpamReport)
            .where(SpamReport.reporter_user_id == current_user.id)
            .order_by(SpamReport.created_at.desc())
        )
    )
    return {
        "exported_at_utc": datetime.now(timezone.utc).isoformat(),
        "profile": {
            "username": current_user.username,
            "email": current_user.email,
            "role": current_user.role,
            "created_at": current_user.created_at.isoformat(),
        },
        "personal_call_records": [
            {
                "id": c.id,
                "normalized_number": c.normalized_number,
                "display_number": c.display_number,
                "call_timestamp": c.call_timestamp.isoformat(),
                "duration_seconds": c.duration_seconds,
                "category": c.category,
                "caller_id_label": c.caller_id_label,
                "notes": c.notes,
            }
            for c in personal_calls
        ],
        "community_reports_submitted": [
            {
                "id": r.id,
                "phone_record_id": r.phone_record_id,
                "call_timestamp": r.call_timestamp.isoformat(),
                "category": r.category,
                "description": r.description,
                "caller_id_label": r.caller_id_label,
                "moderation_status": r.moderation_status,
                "created_at": r.created_at.isoformat(),
            }
            for r in submitted_reports
        ],
    }


@router.delete("/account")
def delete_my_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permanently delete user account and all private personal call records."""
    user = db.get(User, current_user.id)
    if not user:
        raise HTTPException(status_code=404, detail="Account not found.")
    db.delete(user)
    db.commit()
    return {
        "status": "deleted",
        "message": "Your account and all private call history records have been permanently deleted.",
    }
