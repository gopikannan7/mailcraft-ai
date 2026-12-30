"""Unit tests for Phase 2 heuristic engagement estimator."""

import unittest

from src.engagement_estimator import estimate_engagement


class TestEngagementEstimator(unittest.TestCase):
    """Verify engagement scoring, factor breakdown, and edge cases."""

    def test_well_crafted_email_scores_high(self) -> None:
        body = (
            "Hi Sarah, we built PulseCRM to help B2B teams cut manual follow-ups in half. "
            "You can track customer conversations, automate reminders, and keep every account "
            "moving forward without extra spreadsheets. Take a quick look at our interactive "
            "walkthrough to see how your team can get started in under five minutes."
        )
        result = estimate_engagement(
            subject="PulseCRM: A faster way to manage follow-ups",
            body=body,
            cta="Book a 15-Minute Demo",
            recipient_name="Sarah",
            spam_score=0,
        )
        self.assertGreaterEqual(result["score"], 75)
        self.assertEqual(result["rating"], "High")
        self.assertIn("heuristic estimate", result["note"].lower())
        self.assertEqual(len(result["factors"]), 6)

    def test_empty_inputs_return_zero_and_tips(self) -> None:
        result = estimate_engagement("", "", "", "")
        self.assertEqual(result["score"], 0)
        self.assertEqual(result["rating"], "Needs Improvement")
        self.assertGreater(len(result["tips"]), 0)

    def test_high_spam_score_applies_penalty(self) -> None:
        clean = estimate_engagement(
            subject="Quick update on your PulseCRM workspace",
            body="Hi Alex, here is a short summary of your weekly team activity and next steps.",
            cta="View Weekly Report",
            recipient_name="Alex",
            spam_score=0,
        )
        spammy = estimate_engagement(
            subject="Quick update on your PulseCRM workspace",
            body="Hi Alex, here is a short summary of your weekly team activity and next steps.",
            cta="View Weekly Report",
            recipient_name="Alex",
            spam_score=80,
        )
        self.assertLess(spammy["score"], clean["score"])

    def test_ab_subject_scoring_is_explainable_and_not_cliff_inflated(self) -> None:
        body = (
            "Hi Sarah, we built PulseCRM to help B2B teams organize customer follow-ups "
            "and pipeline notes in one workspace so your team saves time every week."
        )
        var_a = estimate_engagement(
            subject="Welcome to PulseCRM, Sarah!",
            body=body,
            cta="Get Started Now",
            recipient_name="Sarah",
            spam_score=0,
        )
        var_b = estimate_engagement(
            subject="Getting started with PulseCRM in 3 easy steps",
            body=body,
            cta="Complete Your Setup",
            recipient_name="Sarah",
            spam_score=0,
        )
        # Scores should be close and explainable, without an artificial 10-pt cliff
        self.assertLessEqual(abs(var_a["score"] - var_b["score"]), 5)
        self.assertIn("Personalized subject", var_a["factors"][0]["detail"])


if __name__ == "__main__":
    unittest.main()
