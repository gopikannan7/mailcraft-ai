"""Unit tests for Phase 2 send-time advisor."""

import unittest

from src.send_time_advisor import recommend_send_time


class TestSendTimeAdvisor(unittest.TestCase):
    """Verify send-time recommendations, fallbacks, and missing JSON handling."""

    def test_supported_audience_and_campaign(self) -> None:
        rec = recommend_send_time("B2B", "Product Launch", "America/New_York")
        self.assertFalse(rec["is_fallback"])
        self.assertEqual(rec["audience_type"], "B2B")
        self.assertEqual(rec["timezone"], "America/New_York")
        self.assertIn("Tuesday", rec["best_days"])
        self.assertTrue(len(rec["best_windows"]) > 0)
        self.assertIn("Tuesday", rec["campaign_tip"])

    def test_case_insensitive_audience_lookup(self) -> None:
        rec = recommend_send_time("saas", "newsletter")
        self.assertFalse(rec["is_fallback"])
        self.assertEqual(rec["audience_type"], "SaaS")
        self.assertEqual(rec["campaign_type"], "Newsletter")

    def test_unsupported_or_empty_audience_uses_safe_fallback(self) -> None:
        rec = recommend_send_time("CryptoBots", "Promotion")
        self.assertTrue(rec["is_fallback"])
        self.assertGreater(len(rec["best_days"]), 0)
        self.assertIn("baseline", rec["rationale"].lower())

        empty_rec = recommend_send_time("", "")
        self.assertTrue(empty_rec["is_fallback"])
        self.assertEqual(empty_rec["audience_type"], "General")

    def test_missing_send_times_json_handled_safely(self) -> None:
        rec = recommend_send_time("B2B", "Welcome", send_times_data={})
        self.assertTrue(rec["is_fallback"])
        self.assertGreater(len(rec["best_days"]), 0)


if __name__ == "__main__":
    unittest.main()
