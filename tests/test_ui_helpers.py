"""Unit tests for Phase 4 UI helper functions."""

import json
import unittest

from src.email_generator import generate_email, generate_sequence
from ui.styles import (
    format_email_download_text,
    format_json_download,
    format_sequence_download_text,
    get_risk_badge_class,
)


class TestUIHelpers(unittest.TestCase):
    """Verify formatting and badge helpers used by the Streamlit UI."""

    def test_get_risk_badge_class(self) -> None:
        self.assertEqual(get_risk_badge_class("Low"), "badge-low")
        self.assertEqual(get_risk_badge_class("Medium"), "badge-medium")
        self.assertEqual(get_risk_badge_class("High"), "badge-high")
        self.assertEqual(get_risk_badge_class("unknown"), "badge-low")

    def test_format_email_and_json_download(self) -> None:
        email_data = generate_email({
            "product_name": "PulseCRM",
            "description": "Organize customer follow-ups and pipeline notes in one workspace.",
            "campaign_type": "Welcome email",
            "tone": "Friendly",
            "audience_type": "B2B",
            "recipient_name": "Sarah",
        })
        txt = format_email_download_text(email_data)
        self.assertIn("Subject:", txt)
        self.assertIn("PulseCRM", txt)

        raw_json = format_json_download(email_data)
        parsed = json.loads(raw_json)
        self.assertEqual(parsed["product_name"], "PulseCRM")

    def test_format_sequence_download_text(self) -> None:
        seq = generate_sequence({
            "product_name": "PulseCRM",
            "description": "Organize customer follow-ups and pipeline notes in one workspace.",
            "campaign_type": "Welcome email",
            "tone": "Professional",
            "audience_type": "B2B",
            "sequence_length": 3,
        })
        txt = format_sequence_download_text(seq)
        self.assertIn("Email 1:", txt)
        self.assertIn("Email 3:", txt)


if __name__ == "__main__":
    unittest.main()
