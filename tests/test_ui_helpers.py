"""Unit tests for Phase 4 UI helper functions."""

import json
import unittest
from unittest.mock import patch

import app as main_app
from src.email_generator import generate_email, generate_sequence
from ui.dashboard_tab import navigate_to_email_generator
from ui.styles import (
    format_email_download_text,
    format_json_download,
    format_sequence_download_text,
    get_risk_badge_class,
)
from ui.theme import ACCENT_PALETTES, build_theme_css, get_brand_logo_svg, get_theme_tokens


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

    def test_theme_tokens_logo_and_css(self) -> None:
        light = get_theme_tokens("Light", "Indigo")
        dark = get_theme_tokens("Dark", "Cyan")
        self.assertEqual(light["mode"], "Light")
        self.assertEqual(dark["mode"], "Dark")
        self.assertEqual(dark["accent"], ACCENT_PALETTES["Cyan"]["accent"])

        svg = get_brand_logo_svg(size=40, accent_color=dark["accent"])
        self.assertIn("<svg", svg)
        self.assertIn(dark["accent"], svg)

        css = build_theme_css(dark, compact=True)
        self.assertIn("--mc-bg", css)
        self.assertIn(dark["bg"], css)

    def test_navigation_callback_and_session_state_init(self) -> None:
        fake_state: dict = {"nav_page": "NonExistentPage"}
        with patch.object(main_app.st, "session_state", fake_state):
            main_app._init_session_state()
            self.assertEqual(fake_state["nav_page"], "Dashboard")
            self.assertIn(fake_state["nav_page"], main_app.PAGES)

        with patch("ui.dashboard_tab.st.session_state", fake_state):
            navigate_to_email_generator()
            self.assertEqual(fake_state["nav_page"], "Email Generator")
            self.assertIn(fake_state["nav_page"], main_app.PAGES)


if __name__ == "__main__":
    unittest.main()
