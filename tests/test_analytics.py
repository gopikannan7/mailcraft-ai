"""Unit tests for Phase 3 Pandas-based campaign analytics."""

import unittest

from src.analytics import (
    analyze_campaigns,
    build_campaigns_dataframe,
    compare_ab_variants_analytics,
    compute_dashboard_kpis,
    create_sample_demo_dataset,
    generate_smart_insights,
    prepare_dashboard_chart_data,
)
from src.email_generator import generate_ab_variants, generate_email, generate_sequence


class TestAnalytics(unittest.TestCase):
    """Verify campaign metrics, spam counts, A/B comparisons, and edge cases."""

    def setUp(self) -> None:
        self.payload = {
            "product_name": "PulseCRM",
            "description": "Automate follow-ups and organize customer notes in one workspace.",
            "campaign_type": "Welcome email",
            "tone": "Friendly",
            "audience_type": "B2B",
            "recipient_name": "Sarah",
            "cta_url": "https://pulsecrm.example.com",
        }

    def test_empty_campaigns_handled_safely(self) -> None:
        df = build_campaigns_dataframe([])
        self.assertTrue(df.empty)

        summary = analyze_campaigns([])
        self.assertEqual(summary["total_emails"], 0)
        self.assertEqual(summary["avg_subject_length"], 0.0)
        self.assertEqual(summary["spam_risk_counts"], {"Low": 0, "Medium": 0, "High": 0})
        self.assertIn("heuristic", summary["note"].lower())

    def test_analyze_campaigns_computes_averages_and_counts(self) -> None:
        email_1 = generate_email(self.payload)
        seq = generate_sequence(dict(self.payload, campaign_type="Follow-up email", sequence_length=3))
        combined = [email_1] + seq["emails"]

        summary = analyze_campaigns(combined)
        self.assertEqual(summary["total_emails"], 4)
        self.assertGreater(summary["avg_subject_length"], 0)
        self.assertGreater(summary["avg_body_word_count"], 0)
        self.assertEqual(
            sum(summary["spam_risk_counts"].values()),
            4,
        )
        self.assertGreaterEqual(summary["engagement_summary"]["average_score"], 0)
        self.assertLessEqual(summary["engagement_summary"]["max_score"], 100)
        self.assertGreater(len(summary["improvement_suggestions"]), 0)

    def test_compare_ab_variants_analytics(self) -> None:
        ab = generate_ab_variants(self.payload)
        comparison = compare_ab_variants_analytics(ab)
        self.assertIn("Variant A", comparison["variants"])
        self.assertIn("Variant B", comparison["variants"])
        self.assertIn("engagement_score_delta_a_minus_b", comparison)
        self.assertIn("heuristic", comparison["note"].lower())

        with self.assertRaises(ValueError):
            compare_ab_variants_analytics({})

    def test_dashboard_kpis_insights_and_chart_data(self) -> None:
        empty_kpis = compute_dashboard_kpis([])
        self.assertEqual(empty_kpis["total_emails_drafted"], 0)

        samples = create_sample_demo_dataset()
        self.assertEqual(len(samples), 10)
        self.assertTrue(all(s["is_sample"] for s in samples))

        kpis = compute_dashboard_kpis(samples)
        self.assertEqual(kpis["total_emails_drafted"], 10)
        self.assertGreater(kpis["total_ab_tests"], 0)
        self.assertGreater(kpis["saved_sequences"], 0)

        insights = generate_smart_insights(samples)
        self.assertGreater(len(insights), 0)

        charts = prepare_dashboard_chart_data(samples)
        self.assertFalse(charts["empty"])
        self.assertFalse(charts["by_type"].empty)
        self.assertFalse(charts["top_kw"].empty)


if __name__ == "__main__":
    unittest.main()
