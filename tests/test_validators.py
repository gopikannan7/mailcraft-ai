"""Unit tests for Phase 1 input validation and sanitization."""

import unittest

from src.validators import (
    ValidationError,
    sanitize_text,
    validate_campaign_input,
    validate_choice,
    validate_email_address,
    validate_int_range,
    validate_non_empty,
    validate_url,
)


class TestValidators(unittest.TestCase):
    """Verify input validation rules and error messages."""

    def test_sanitize_text_collapses_whitespace(self) -> None:
        self.assertEqual(sanitize_text("  Hello   world \n "), "Hello world")
        self.assertEqual(sanitize_text(None), "")

    def test_validate_non_empty_success_and_failure(self) -> None:
        self.assertEqual(validate_non_empty("  PulseCRM ", "Product"), "PulseCRM")
        with self.assertRaises(ValidationError):
            validate_non_empty("   ", "Product")
        with self.assertRaises(ValidationError):
            validate_non_empty("abcdef", "Product", max_length=5)

    def test_validate_email_address(self) -> None:
        self.assertEqual(validate_email_address(""), "")
        self.assertEqual(validate_email_address("alex@company.com"), "alex@company.com")
        with self.assertRaises(ValidationError):
            validate_email_address("not-an-email")
        with self.assertRaises(ValidationError):
            validate_email_address("", required=True)

    def test_validate_url(self) -> None:
        self.assertEqual(validate_url(""), "")
        self.assertEqual(validate_url("https://example.com/demo"), "https://example.com/demo")
        with self.assertRaises(ValidationError):
            validate_url("ftp://example.com")
        with self.assertRaises(ValidationError):
            validate_url("example.com")

    def test_validate_choice_and_int_range(self) -> None:
        self.assertEqual(validate_choice("Friendly", ("Friendly", "Casual"), "Tone"), "Friendly")
        with self.assertRaises(ValidationError):
            validate_choice("Unknown", ("Friendly", "Casual"), "Tone")

        self.assertEqual(validate_int_range(3, 2, 5, "Sequence Length"), 3)
        with self.assertRaises(ValidationError):
            validate_int_range(1, 2, 5, "Sequence Length")

    def test_validate_campaign_input_valid_and_invalid(self) -> None:
        valid_payload = {
            "product_name": "PulseCRM",
            "description": "Automate follow-ups and track customer health in one place.",
            "campaign_type": "Product Launch",
            "tone": "Professional",
            "audience_type": "B2B",
            "recipient_name": "Sarah",
            "sender_email": "team@pulsecrm.io",
            "cta_url": "https://pulsecrm.io/start",
            "ab_variants": 2,
            "sequence_length": 3,
        }
        cleaned = validate_campaign_input(valid_payload)
        self.assertEqual(cleaned["product_name"], "PulseCRM")
        self.assertEqual(cleaned["ab_variants"], 2)

        invalid_payload = {
            "product_name": "",
            "description": "",
            "campaign_type": "InvalidType",
            "tone": "InvalidTone",
            "sender_email": "bad-email",
        }
        with self.assertRaises(ValidationError) as ctx:
            validate_campaign_input(invalid_payload)
        self.assertGreaterEqual(len(ctx.exception.errors), 4)


if __name__ == "__main__":
    unittest.main()
