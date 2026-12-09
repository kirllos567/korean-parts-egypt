import re

_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def digits(s):
    return (s or "").translate(_DIGITS)


def normalize_oem(s):
    """'26300-35505', '26300 35505' and '2630035505' all become '2630035505'."""
    return re.sub(r"[^A-Z0-9]", "", digits(s).upper())


def egypt_phone(s):
    """Return the national mobile format 01XXXXXXXXX, or None."""
    n = re.sub(r"[\s\-().]", "", digits(s))
    n = re.sub(r"^(\+20|0020|20)(?=1)", "0", n)
    return n if re.fullmatch(r"01[0125][0-9]{8}", n) else None


def vin(s):
    """Format check only (17 chars, no I/O/Q). It does not verify the vehicle."""
    n = re.sub(r"[\s\-]", "", digits(s).upper())
    return n if re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", n) else None


def email(s):
    s = (s or "").strip().lower()
    return s if len(s) <= 254 and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", s) else None


def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")
    return s[:80] or "item"


def to_int(s, default=None, lo=None, hi=None):
    try:
        n = int(digits(str(s)).strip())
    except (TypeError, ValueError):
        return default
    if (lo is not None and n < lo) or (hi is not None and n > hi):
        return default
    return n


def to_money(s, default=None):
    from decimal import Decimal, InvalidOperation
    try:
        d = Decimal(digits(str(s)).strip().replace(",", ""))
    except (InvalidOperation, AttributeError):
        return default
    if not d.is_finite() or d < 0 or d > Decimal("99999999"):
        return default
    return d.quantize(Decimal("0.01"))
