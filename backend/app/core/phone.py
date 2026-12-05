"""Indian mobile numbers, stored as 10 digits without +91."""

import re

from app.core.errors import ApiException, ErrorCode


def normalize_phone(raw: str) -> str:
    """'+91 98765 43210', '098765-43210' and '9876543210' all become '9876543210'."""
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if not re.fullmatch(r"[6-9]\d{9}", digits):
        raise ApiException(ErrorCode.VALIDATION_FAILED, "phone: enter a 10-digit mobile number")
    return digits


def mask_phone(phone: str) -> str:
    return "******" + phone[-4:]
