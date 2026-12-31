"""Unit tests for Phase 3 email, A/B variant, and sequence generation."""

import unittest

from src.email_generator import (
    generate_ab_variants,
    generate_email,
    generate_greeting,
    generate_sequence,
    generate_signature,
)
from src.validators import ValidationError


class TestEmailGenerator(unittest.TestCase):
    """Verify single email, A/B testing, sequence generation, and validation."""

    def setUp(self) -> None:
        self.base_payload = {
            "product_name": "PulseCRM",
            "description": (
                "Automate customer follow-ups, organize pipeline notes, and share "
                "weekly progress summaries across your sales team."
            ),
            "campaign_type": "Welcome email",
            "tone": "Professional",
            "audience_type": "B2B",
            "recipient_name": "Sarah",
            "recipient_company": "Acme Corp",
            "offer_details": "14-day guided onboarding",
            "cta_url": "https://pulsecrm.example.com/start",
            "sender_name": "Alex Rivera",
            "sender_title": "Product Specialist",
            "sender_company": "PulseCRM",
            "sender_email": "alex@pulsecrm.example.com",
        }

    def test_all_five_campaign_types(self) -> None:
        campaign_types = (
            "Welcome email",
            "Promotional email",
            "Newsletter",
            "Follow-up email",
            "Re-engagement email",
        )
        for ctype in campaign_types:
            payload = dict(self.base_payload, campaign_type=ctype)
            result = generate_email(payload)
            self.assertIn("subject", result)
            self.assertIn("greeting", result)
            self.assertIn("body", result)
            self.assertIn("cta", result)
            self.assertIn("signature", result)
            self.assertIn("complete_email", result)
            self.assertGreater(len(result["subject_options"]), 1)
            self.assertIn("PulseCRM", result["complete_email"])

    def test_all_five_tones(self) -> None:
        tones = (
            "Professional",
            "Friendly",
            "Persuasive",
            "Informative",
            "Enthusiastic",
        )
        for tone in tones:
            payload = dict(self.base_payload, tone=tone)
            result = generate_email(payload)
            self.assertEqual(result["tone"], tone)
            self.assertTrue(len(result["body"]) > 0)

    def test_personalization_and_missing_optional_inputs(self) -> None:
        named = generate_greeting("Friendly", recipient_name="Sarah", recipient_company="Acme")
        self.assertIn("Sarah", named)
        self.assertIn("Acme", named)

        fallback = generate_greeting("Professional", recipient_name="", audience_type="SaaS")
        self.assertIn("SaaS", fallback)

        minimal_payload = {
            "product_name": "PulseCRM",
            "description": "Organize customer follow-ups and track pipeline tasks easily.",
            "campaign_type": "Newsletter",
            "tone": "Informative",
            "audience_type": "SaaS",
        }
        result = generate_email(minimal_payload)
        self.assertEqual(result["cta"]["url"], "")
        self.assertIn("The Marketing Team", result["signature"])
        self.assertIn("Subject:", result["complete_email"])

    def test_signature_handles_partial_sender_info(self) -> None:
        sig = generate_signature("Friendly", sender_name="Maya", sender_company="BrightLabs")
        self.assertIn("Warmly,", sig)
        self.assertIn("Maya", sig)
        self.assertIn("BrightLabs", sig)

    def test_ab_variants_are_distinct_and_labeled_heuristic(self) -> None:
        ab = generate_ab_variants(self.base_payload)
        var_a = ab["variant_a"]
        var_b = ab["variant_b"]

        self.assertNotEqual(var_a["subject"], var_b["subject"])
        self.assertNotEqual(var_a["body"], var_b["body"])
        self.assertNotEqual(var_a["cta"]["label"], var_b["cta"]["label"])
        self.assertEqual(len(ab["differences"]), 3)
        self.assertIn("heuristic estimates", ab["comparison_note"].lower())

    def test_multi_email_sequence_progression(self) -> None:
        for ctype in ("Welcome email", "Promotional email", "Follow-up email", "Re-engagement email"):
            payload = dict(self.base_payload, campaign_type=ctype, sequence_length=4)
            seq = generate_sequence(payload)
            self.assertEqual(seq["sequence_length"], 4)
            emails = seq["emails"]
            self.assertEqual([e["position"] for e in emails], [1, 2, 3, 4])
            self.assertEqual(emails[0]["delay_days"], 0)
            self.assertGreater(emails[1]["delay_days"], 0)
            # Ensure subjects and bodies are not all identical
            self.assertEqual(len({e["subject"] for e in emails}), 4)
            self.assertEqual(len({e["body"] for e in emails}), 4)

    def test_invalid_inputs_raise_validation_error(self) -> None:
        with self.assertRaises(ValidationError):
            generate_email({"product_name": "", "description": ""})

        with self.assertRaises(ValidationError):
            generate_sequence(dict(self.base_payload, sequence_length=99))

    def test_no_awkward_isolated_verb_keyword_insertion(self) -> None:
        result = generate_email(self.base_payload)
        lowered_body = result["body"].lower()
        self.assertNotIn("focused on automate.", lowered_body)
        self.assertNotIn("improve automate", lowered_body)
        self.assertNotIn("focused on one workspace.", lowered_body)
        self.assertIn("focused on customer follow-ups.", lowered_body)


if __name__ == "__main__":
    unittest.main()
