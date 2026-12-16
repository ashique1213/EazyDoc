import re
import uuid
from datetime import date
from typing import Optional
from django.utils.dateparse import parse_date
from django.utils.translation import gettext_lazy as _
from rest_framework.exceptions import ValidationError

PHONE_REGEX = re.compile(r"^\+?[0-9\s\-()]{7,20}$")
POSTAL_CODE_REGEX = re.compile(r"^[A-Za-z0-9\s\-]{3,16}$")


def parse_int_param(
    raw_value: Optional[str],
    field_name: str,
    *,
    default: Optional[int] = None,
    min_value: Optional[int] = None,
    max_value: Optional[int] = None,
) -> Optional[int]:
    """Safely parses an integer query parameter, raising DRF 400 ValidationError on invalid input."""
    if raw_value is None or str(raw_value).strip() == "":
        return default
    try:
        parsed = int(str(raw_value).strip())
    except (TypeError, ValueError):
        raise ValidationError({field_name: _(f"'{field_name}' must be a valid integer.")})

    if min_value is not None and parsed < min_value:
        if max_value is not None:
            raise ValidationError({field_name: _(f"'{field_name}' must be between {min_value} and {max_value}.")})
        raise ValidationError({field_name: _(f"'{field_name}' must be at least {min_value}.")})
    if max_value is not None and parsed > max_value:
        if min_value is not None:
            raise ValidationError({field_name: _(f"'{field_name}' must be between {min_value} and {max_value}.")})
        raise ValidationError({field_name: _(f"'{field_name}' must not exceed {max_value}.")})

    return parsed


def parse_uuid_param(raw_value: Optional[str], field_name: str) -> Optional[uuid.UUID]:
    """Safely parses an optional UUID query parameter, raising DRF 400 ValidationError if malformed."""
    if raw_value is None or str(raw_value).strip() == "":
        return None
    try:
        return uuid.UUID(str(raw_value).strip())
    except (ValueError, TypeError, AttributeError):
        raise ValidationError({field_name: _(f"Invalid UUID format for '{field_name}'.")})


def parse_date_param(raw_value: Optional[str], field_name: str) -> Optional[date]:
    """Safely parses an optional YYYY-MM-DD date string, raising DRF 400 ValidationError if invalid."""
    if raw_value is None or str(raw_value).strip() == "":
        return None
    parsed = parse_date(str(raw_value).strip())
    if not parsed:
        raise ValidationError({field_name: _(f"Invalid date format for '{field_name}'. Expected YYYY-MM-DD.")})
    return parsed


def validate_date_range(
    date_from: Optional[date],
    date_to: Optional[date],
    *,
    from_field: str = "date_from",
    to_field: str = "date_to",
    max_days: Optional[int] = None,
) -> None:
    """Validates chronological ordering and optional span of a date range."""
    if date_from and date_to:
        if date_to < date_from:
            raise ValidationError({to_field: _(f"'{to_field}' cannot be earlier than '{from_field}'.")})
        if max_days is not None and (date_to - date_from).days > max_days:
            raise ValidationError({to_field: _(f"Date range must not exceed {max_days} days.")})


def validate_optional_phone(value: Optional[str]) -> Optional[str]:
    """Validates optional phone strings against international digit/separator rules."""
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return ""
    if not PHONE_REGEX.match(cleaned):
        raise ValidationError(_("Enter a valid phone number (7-20 digits, optional leading +)."))
    digits = re.sub(r"\D", "", cleaned)
    if len(digits) < 7 or len(digits) > 15:
        raise ValidationError(_("Phone number must contain between 7 and 15 digits."))
    return cleaned


def validate_optional_postal_code(value: Optional[str]) -> Optional[str]:
    """Validates optional postal/PIN codes against alphanumeric bounds."""
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return ""
    if not POSTAL_CODE_REGEX.match(cleaned):
        raise ValidationError(_("Enter a valid postal code (3-16 alphanumeric characters)."))
    return cleaned
