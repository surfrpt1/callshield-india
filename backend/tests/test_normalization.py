"""Tests for Indian phone number normalization and TRAI series classification."""
import pytest

from app.services.normalization import normalize_indian_number


@pytest.mark.parametrize(
    "raw,expected_norm,expected_type",
    [
        ("9876543210", "+919876543210", "mobile"),
        ("+91 98765-43210", "+919876543210", "mobile"),
        ("09876543210", "+919876543210", "mobile"),
        ("0091 98765 43210", "+919876543210", "mobile"),
        ("919876543210", "+919876543210", "mobile"),
        ("6123456789", "+916123456789", "mobile"),
        ("1409876543", "+911409876543", "telemarketer_140"),
        ("+91-140-987-6543", "+911409876543", "telemarketer_140"),
        ("1600123456", "+911600123456", "service_1600"),
        ("1601123456", "+911601123456", "service_1601"),
        ("18001234567", "+9118001234567", "toll_free"),
        ("011-23456789", "+911123456789", "landline"),
        ("+91 22 2345 6789", "+912223456789", "landline"),
    ],
)
def test_normalize_valid_indian_numbers(raw, expected_norm, expected_type):
    res = normalize_indian_number(raw)
    assert res.normalized_number == expected_norm
    assert res.number_type == expected_type
    assert res.prefix_block.startswith("+91-")


@pytest.mark.parametrize("bad_input", ["", "   ", "12345", "abc-def-ghij", "+1 555 123 456789012"])
def test_normalize_rejects_invalid_numbers(bad_input):
    with pytest.raises(ValueError):
        normalize_indian_number(bad_input)
