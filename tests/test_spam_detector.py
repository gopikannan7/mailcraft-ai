"""Unit tests for Phase 2 spam risk detector."""

import unittest

from src.spam_detector import analyze_spam_risk


class TestSpamDetector(unittest.TestCase):
    """Verify spam term matching, scoring, suggestions, and edge cases."""

    def test_clean_email_is_low_risk(self) -> None:
        result = analyze_spam_risk(
            subject="Introducing PulseCRM for growing teams",
            body="Hi Sarah, here is an ideal way to organize customer follow-ups.",
        )
        # Word-boundary check: "ideal" must not falsely match "deal"
        self.assertEqual(result["score"], 0)
        self.assertEqual(result["risk_level"], "Low")
        self.assertEqual(result["matched_terms"], [])
        self.assertIn("does not guarantee inbox delivery", result["disclaimer"])

    def test_spammy_email_triggers_medium_or_high_risk(self) -> None:
        result = analyze_spam_risk(
            subject="URGENT!!! ACT NOW for 100% FREE cash bonus!",
            body="Click here for a guaranteed risk-free miracle winner offer. Buy now!",
        )
        self.assertGreaterEqual(result["score"], 55)
        self.assertEqual(result["risk_level"], "High")
        self.assertGreater(len(result["matched_terms"]), 3)
        self.assertTrue(any("Replace" in s for s in result["suggestions"]))
        self.assertGreaterEqual(len(result["formatting_flags"]), 1)

    def test_empty_and_missing_spam_data_handled_safely(self) -> None:
        empty_res = analyze_spam_risk("", "")
        self.assertEqual(empty_res["score"], 0)
        self.assertEqual(empty_res["risk_level"], "Low")

        missing_data_res = analyze_spam_risk(
            subject="Act now!",
            body="Free money inside.",
            spam_data={},
        )
        self.assertEqual(missing_data_res["score"], 0)
        self.assertEqual(missing_data_res["matched_terms"], [])


if __name__ == "__main__":
    unittest.main()
