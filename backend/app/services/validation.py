"""Lead form validation mirroring the legacy DRF ContactRequestSerializer.

Legacy model constraints: name max 100, phone max 50, email max 254 (Django
EmailField), comment TextField (unbounded, optional), page_title max 255
(optional). DRF CharField trims whitespace, rejects blank required values and
returns errors as ``{field: [message, ...]}``; messages below are the exact
Russian DRF strings used by the legacy project (LANGUAGE_CODE = "ru").
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from email_validator import EmailNotValidError, validate_email

REQUIRED_FIELDS = ("name", "phone", "email")
CONTACT_FIELDS = ("name", "phone", "email", "comment", "page_title")
MAX_LENGTHS: dict[str, int] = {
    "name": 100,
    "phone": 50,
    "email": 254,
    "page_title": 255,
}

ERROR_REQUIRED = "Это поле обязательно."
ERROR_BLANK = "Это поле не может быть пустым."
ERROR_NULL = "Это поле не может быть null."
ERROR_INVALID = "Некорректное значение."
ERROR_EMAIL = "Введите корректный адрес электронной почты."


def max_length_error(max_length: int) -> str:
    return f"Убедитесь, что в этом поле не больше {max_length} символов."


def is_valid_email(value: str) -> bool:
    """Same role as Django's EmailValidator (email-validator, no DNS check)."""
    try:
        validate_email(value, check_deliverability=False)
    except EmailNotValidError:
        return False
    return True


def validate_contact_payload(payload: Mapping[str, Any]) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Return (cleaned_values, errors). ``errors`` is empty when valid.

    Numeric JSON values are coerced to strings like DRF's CharField does; booleans
    and containers are rejected. Optional fields default to "".
    """
    cleaned: dict[str, str] = {}
    errors: dict[str, list[str]] = {}

    for field in CONTACT_FIELDS:
        if field not in payload:
            if field in REQUIRED_FIELDS:
                errors[field] = [ERROR_REQUIRED]
            else:
                cleaned[field] = ""
            continue

        raw_value = payload[field]
        if raw_value is None:
            errors[field] = [ERROR_NULL]
            continue
        if isinstance(raw_value, bool) or not isinstance(raw_value, (str, int, float)):
            errors[field] = [ERROR_INVALID]
            continue

        value = str(raw_value).strip()
        is_required = field in REQUIRED_FIELDS
        if not value:
            if is_required:
                errors[field] = [ERROR_BLANK]
            else:
                cleaned[field] = ""
            continue

        max_length = MAX_LENGTHS.get(field)
        if max_length is not None and len(value) > max_length:
            errors[field] = [max_length_error(max_length)]
            continue

        if field == "email" and not is_valid_email(value):
            errors[field] = [ERROR_EMAIL]
            continue

        cleaned[field] = value

    return cleaned, errors
