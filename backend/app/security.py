"""Security utilities: bcrypt hashing, JWT auth, rate limiting, PII filtering, and safe upload validation."""
from __future__ import annotations

import hashlib
import re
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Deque, Dict, Optional, Tuple
import uuid

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User

bearer_scheme = HTTPBearer(auto_error=False)

# --- Password Hashing ---

def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


# --- JWT Authentication ---

def create_access_token(user_id: str, username: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "username": username,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)).timestamp()),
    }
    return jwt.encode(payload, settings.effective_secret_key, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, settings.effective_secret_key, algorithms=[settings.JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if not credentials or not credentials.credentials:
        return None
    payload = decode_access_token(credentials.credentials)
    if not payload or "sub" not in payload:
        return None
    return db.get(User, payload["sub"])


def get_current_user(
    user: Optional[User] = Depends(get_optional_user),
) -> User:
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to access private personal records.",
        )
    return user


# --- Privacy-Conscious Fingerprinting & PII Protection ---

def compute_reporter_fingerprint(request: Request, user: Optional[User] = None) -> str:
    """Create a salted non-reversible hash for duplicate detection without storing raw IP addresses."""
    if user:
        raw = f"user:{user.id}:{settings.effective_secret_key}"
    else:
        client_ip = request.client.host if request.client else "unknown"
        ua = request.headers.get("user-agent", "")[:80]
        raw = f"anon:{client_ip}:{ua}:{settings.effective_secret_key}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def mask_number_for_log(number: str) -> str:
    """Mask phone numbers in logs to maintain privacy-conscious logging."""
    if len(number) <= 4:
        return "****"
    return f"{number[:4]}****{number[-2:]}"


# Patterns that look like personal identifying info of alleged callers (doxxing prevention)
_PII_PATTERNS = [
    (re.compile(r"\b[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}\b"), "Aadhaar-like 12-digit ID"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "PAN-like identifier"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "email address"),
]


def detect_sensitive_pii(text: str) -> Optional[str]:
    """Return a human-readable warning if text appears to contain personal identifiers."""
    for pattern, label in _PII_PATTERNS:
        if pattern.search(text):
            return label
    return None


# --- Secure File Upload Validation ---

ALLOWED_UPLOAD_TYPES: Dict[str, Tuple[str, Tuple[bytes, ...]]] = {
    "image/png": (".png", (b"\x89PNG\r\n\x1a\n",)),
    "image/jpeg": (".jpg", (b"\xff\xd8\xff",)),
    "image/webp": (".webp", (b"RIFF",)),
    "application/pdf": (".pdf", (b"%PDF-",)),
    "text/plain": (".txt", ()),
}


async def validate_and_save_evidence(file: UploadFile) -> Tuple[str, str]:
    """Validate MIME type, magic bytes, and size; save with random UUID filename."""
    content_type = (file.content_type or "").lower().strip()
    if content_type not in ALLOWED_UPLOAD_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported evidence file type. Allowed: PNG, JPEG, WEBP, PDF, TXT.",
        )

    data = await file.read(settings.MAX_UPLOAD_BYTES + 1)
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(data) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Evidence file exceeds maximum size limit of 5 MB.",
        )

    ext, magic_prefixes = ALLOWED_UPLOAD_TYPES[content_type]
    if magic_prefixes and not any(data.startswith(sig) for sig in magic_prefixes):
        raise HTTPException(
            status_code=400,
            detail="File signature does not match declared file type.",
        )

    if content_type == "text/plain":
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="Plain text evidence must be valid UTF-8.")

    settings.ensure_directories()
    safe_name = f"{uuid.uuid4().hex}{ext}"
    target = Path(settings.UPLOAD_DIR) / safe_name
    target.write_bytes(data)
    return safe_name, content_type


# --- Sliding Window Rate Limiter ---

class SlidingWindowRateLimiter:
    """Thread-safe-enough in-process sliding window rate limiter for FastAPI."""

    def __init__(self) -> None:
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int, window_seconds: int) -> Tuple[bool, int, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        bucket = self._buckets[key]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            retry_after = max(1, int(bucket[0] + window_seconds - now))
            return False, 0, retry_after
        bucket.append(now)
        remaining = max(0, limit - len(bucket))
        return True, remaining, 0

    def reset(self) -> None:
        self._buckets.clear()


rate_limiter = SlidingWindowRateLimiter()
