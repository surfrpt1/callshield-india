"""Indian phone number normalization and regulatory series classification."""
from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class NormalizedPhone:
    raw_input: str
    normalized_number: str
    display_number: str
    number_type: str
    prefix_block: str
    regulatory_note: str


_STRIP_RE = re.compile(r"[\s\-().]+")


def normalize_indian_number(raw: str) -> NormalizedPhone:
    """
    Normalize Indian telephone numbers to canonical E.164-like form.

    Supports:
    - 10-digit Indian mobile numbers (6-9 leading digits), with optional +91 / 91 / 0091 / 0
    - TRAI registered telemarketing 140 series (10-digit 140xxxxxxx)
    - TRAI service/transactional 1600 / 1601 series (10-digit 1600xxxxxx / 1601xxxxxx)
    - Indian toll-free 1800 series (10-11 digits)
    - Indian STD landlines (10-digit with area code, e.g., 011-23456789, 022-23456789, 0291-2345678)
    """
    if not raw or not raw.strip():
        raise ValueError("Phone number cannot be empty.")

    cleaned = _STRIP_RE.sub("", raw.strip())
    has_plus = cleaned.startswith("+")
    digits = cleaned[1:] if has_plus else cleaned

    if not digits.isdigit():
        raise ValueError("Phone number must contain only digits and standard formatting characters.")

    # Handle international prefix 0091 or +91 or 91
    if digits.startswith("0091") and len(digits) >= 14:
        national = digits[4:]
    elif has_plus and digits.startswith("91") and len(digits) >= 12:
        national = digits[2:]
    elif not has_plus and digits.startswith("91") and len(digits) == 12:
        national = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        national = digits[1:]
    else:
        national = digits

    # Strip an extra leading 0 after country code (e.g., +91 09876543210)
    if national.startswith("0") and len(national) == 11:
        national = national[1:]

    # 1. TRAI 140 Telemarketing Series (10 digits starting with 140)
    if len(national) == 10 and national.startswith("140"):
        return NormalizedPhone(
            raw_input=raw,
            normalized_number=f"+91{national}",
            display_number=f"+91 {national[:3]} {national[3:6]} {national[6:]}",
            number_type="telemarketer_140",
            prefix_block=f"+91-{national[:5]}",
            regulatory_note=(
                "TRAI-designated 140 promotional telemarketing series. "
                "DND preference registration applies to registered promotional callers."
            ),
        )

    # 2. TRAI 1600 / 1601 Service & Transactional Series (10 digits)
    if len(national) == 10 and national.startswith("1600"):
        return NormalizedPhone(
            raw_input=raw,
            normalized_number=f"+91{national}",
            display_number=f"+91 {national[:4]} {national[4:7]} {national[7:]}",
            number_type="service_1600",
            prefix_block=f"+91-{national[:5]}",
            regulatory_note=(
                "TRAI-designated 1600 service/transactional series (used by regulated financial/BFSI entities). "
                "Should not be blanket-tagged as spam; report specific misuse with details."
            ),
        )

    if len(national) == 10 and national.startswith("1601"):
        return NormalizedPhone(
            raw_input=raw,
            normalized_number=f"+91{national}",
            display_number=f"+91 {national[:4]} {national[4:7]} {national[7:]}",
            number_type="service_1601",
            prefix_block=f"+91-{national[:5]}",
            regulatory_note=(
                "TRAI-designated 1601 service/transactional series (assigned to large TSPs, ISPs, and DPOs)."
            ),
        )

    # 3. Toll-Free 1800 Series (10 or 11 digits)
    if national.startswith("1800") and len(national) in (10, 11):
        return NormalizedPhone(
            raw_input=raw,
            normalized_number=f"+91{national}",
            display_number=f"{national[:4]}-{national[4:7]}-{national[7:]}",
            number_type="toll_free",
            prefix_block=f"+91-{national[:6]}",
            regulatory_note="Indian toll-free number (1800 series).",
        )

    # 4. Standard Indian 10-digit Mobile Number (starts with 6, 7, 8, or 9)
    if len(national) == 10 and national[0] in ("6", "7", "8", "9"):
        return NormalizedPhone(
            raw_input=raw,
            normalized_number=f"+91{national}",
            display_number=f"+91 {national[:5]} {national[5:]}",
            number_type="mobile",
            prefix_block=f"+91-{national[:5]}",
            regulatory_note=(
                "Standard 10-digit Indian mobile number. Under TRAI TCCCPR regulations, "
                "ordinary 10-digit mobile numbers are not permitted for unregistered telemarketing."
            ),
        )

    # 5. Indian STD Landline (10 digits starting with 1-5, excluding 140/1600/1601/1800)
    if len(national) == 10 and national[0] in ("1", "2", "3", "4", "5"):
        return NormalizedPhone(
            raw_input=raw,
            normalized_number=f"+91{national}",
            display_number=f"+91 {national[:3]} {national[3:6]} {national[6:]}",
            number_type="landline",
            prefix_block=f"+91-{national[:5]}",
            regulatory_note="Indian STD landline/fixed-line number.",
        )

    raise ValueError(
        "Enter a valid Indian phone number (10-digit mobile, STD landline, 140/1600/1601 series, or 1800 toll-free)."
    )
