"""Input validation and sanitization helpers for user-supplied campaign data."""

import re
from typing import Any, Sequence

from src.config import (
    AUDIENCE_TYPES,
    CAMPAIGN_TYPES,
    MAX_AB_VARIANTS,
    MAX_DESCRIPTION_LENGTH,
    MAX_NAME_LENGTH,
    MAX_PRODUCT_NAME_LENGTH,
    MAX_SEQUENCE_LENGTH,
    MIN_AB_VARIANTS,
    MIN_SEQUENCE_LENGTH,
    SUPPORTED_TONES,
)

# Standard email and HTTP(S) URL patterns for lightweight offline validation
EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
URL_REGEX = re.compile(r"^https?://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/.*)?$")


class ValidationError(ValueError):
    """Raised when user input fails validation rules."""

    def __init__(self, errors: list[str] | str) -> None:
        if isinstance(errors, str):
            self.errors = [errors]
        else:
            self.errors = list(errors)
        super().__init__("; ".join(self.errors))


def sanitize_text(value: Any) -> str:
    """Convert input to a stripped string and collapse repeated internal whitespace."""
    if value is None:
        return ""
    text = str(value).strip()
    return re.sub(r"\s+", " ", text)


def validate_non_empty(
    value: Any,
    field_name: str,
    max_length: int | None = None,
) -> str:
    """Ensure a text field is non-empty and within an optional character limit."""
    cleaned = sanitize_text(value)
    if not cleaned:
        raise ValidationError(f"{field_name} cannot be empty.")
    if max_length is not None and len(cleaned) > max_length:
        raise ValidationError(
            f"{field_name} must be at most {max_length} characters (got {len(cleaned)})."
        )
    return cleaned


def validate_optional_text(
    value: Any,
    field_name: str,
    max_length: int = MAX_NAME_LENGTH,
) -> str:
    """Sanitize an optional text field and enforce a maximum length if provided."""
    cleaned = sanitize_text(value)
    if cleaned and len(cleaned) > max_length:
        raise ValidationError(
            f"{field_name} must be at most {max_length} characters (got {len(cleaned)})."
        )
    return cleaned


def validate_email_address(email: Any, required: bool = False) -> str:
    """Validate an email address format; allows empty strings when not required."""
    cleaned = sanitize_text(email)
    if not cleaned:
        if required:
            raise ValidationError("Email address is required.")
        return ""
    if not EMAIL_REGEX.match(cleaned):
        raise ValidationError(f"Invalid email address format: '{cleaned}'.")
    return cleaned


def validate_url(url: Any, required: bool = False) -> str:
    """Validate an http:// or https:// URL; allows empty strings when not required."""
    cleaned = sanitize_text(url)
    if not cleaned:
        if required:
            raise ValidationError("CTA URL is required.")
        return ""
    if not URL_REGEX.match(cleaned):
        raise ValidationError(
            "CTA URL must start with http:// or https:// and include a valid domain."
        )
    return cleaned


def validate_choice(value: Any, allowed: Sequence[str], field_name: str) -> str:
    """Ensure a selected option matches one of the allowed values."""
    cleaned = sanitize_text(value)
    if cleaned not in allowed:
        options = ", ".join(allowed)
        raise ValidationError(
            f"Invalid {field_name}: '{cleaned}'. Choose from: {options}."
        )
    return cleaned


def validate_int_range(value: Any, min_val: int, max_val: int, field_name: str) -> int:
    """Ensure an integer value falls within [min_val, max_val]."""
    try:
        num = int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} must be a whole number.") from exc

    if num < min_val or num > max_val:
        raise ValidationError(
            f"{field_name} must be between {min_val} and {max_val}."
        )
    return num


def validate_campaign_input(payload: dict[str, Any]) -> dict[str, Any]:
    """
    Validate and normalize a full campaign generation request dictionary.

    Collects all field errors before raising ValidationError so the UI can
    display every issue to the user at once.
    """
    if not isinstance(payload, dict):
        raise ValidationError("Campaign input must be a dictionary.")

    errors: list[str] = []
    cleaned: dict[str, Any] = {}

    # Required core fields
    checks = [
        ("product_name", lambda: validate_non_empty(
            payload.get("product_name"), "Product / Topic Name", MAX_PRODUCT_NAME_LENGTH
        )),
        ("description", lambda: validate_non_empty(
            payload.get("description"), "Product / Campaign Description", MAX_DESCRIPTION_LENGTH
        )),
        ("campaign_type", lambda: validate_choice(
            payload.get("campaign_type", "Product Launch"), CAMPAIGN_TYPES, "Campaign Type"
        )),
        ("tone", lambda: validate_choice(
            payload.get("tone", "Professional"), SUPPORTED_TONES, "Tone"
        )),
        ("audience_type", lambda: validate_choice(
            payload.get("audience_type", "B2B"), AUDIENCE_TYPES, "Audience Type"
        )),
        # Optional personalization & signature fields
        ("recipient_name", lambda: validate_optional_text(
            payload.get("recipient_name"), "Recipient Name", MAX_NAME_LENGTH
        )),
        ("recipient_company", lambda: validate_optional_text(
            payload.get("recipient_company"), "Recipient Company", MAX_NAME_LENGTH
        )),
        ("offer_details", lambda: validate_optional_text(
            payload.get("offer_details"), "Offer Details", 200
        )),
        ("cta_url", lambda: validate_url(payload.get("cta_url"), required=False)),
        ("sender_name", lambda: validate_optional_text(
            payload.get("sender_name"), "Sender Name", MAX_NAME_LENGTH
        )),
        ("sender_title", lambda: validate_optional_text(
            payload.get("sender_title"), "Sender Title", MAX_NAME_LENGTH
        )),
        ("sender_company", lambda: validate_optional_text(
            payload.get("sender_company"), "Sender Company", MAX_NAME_LENGTH
        )),
        ("sender_email", lambda: validate_email_address(
            payload.get("sender_email"), required=False
        )),
    ]

    if "ab_variants" in payload and payload["ab_variants"] is not None:
        checks.append((
            "ab_variants",
            lambda: validate_int_range(
                payload["ab_variants"], MIN_AB_VARIANTS, MAX_AB_VARIANTS, "A/B Variants"
            ),
        ))

    if "sequence_length" in payload and payload["sequence_length"] is not None:
        checks.append((
            "sequence_length",
            lambda: validate_int_range(
                payload["sequence_length"], MIN_SEQUENCE_LENGTH, MAX_SEQUENCE_LENGTH, "Sequence Length"
            ),
        ))

    for key, validator_fn in checks:
        try:
            cleaned[key] = validator_fn()
        except ValidationError as exc:
            errors.extend(exc.errors)

    if errors:
        raise ValidationError(errors)

    return cleaned
