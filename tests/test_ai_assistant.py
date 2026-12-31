"""Unit tests for Stage 6 Advanced AI Assistant and NLP fallback."""

import os
import unittest
from unittest.mock import patch

from src.ai_assistant import (
    ASSISTANT_STYLES,
    REWRITE_ACTIONS,
    analyze_email_quality,
    generate_assistant_email,
    generate_reply,
    get_ai_provider_status,
    plan_campaign_strategy,
    rewrite_email,
    summarize_email,
)


class TestAIAssistant(unittest.TestCase):
    """Verify AI generation, rewriting, summarization, replies, strategy, and fallback."""

    def test_provider_status_falls_back_when_keys_missing(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            status = get_ai_provider_status("OpenAI")
            self.assertFalse(status["using_llm"])
            self.assertTrue(status["fallback_active"])

    def test_generate_assistant_email_styles(self) -> None:
        for style in ASSISTANT_STYLES:
            res = generate_assistant_email(
                objective="Onboard trial users",
                audience="B2B",
                product_name="PulseCRM",
                main_message="Automate customer follow-ups and organize pipeline notes.",
                style=style,
            )
            self.assertEqual(res["style"], style)
            self.assertTrue(len(res["body"]) > 0)
            self.assertTrue(len(res["preview_text"]) > 0)

    def test_all_rewrite_actions_preserve_original(self) -> None:
        for action in REWRITE_ACTIONS:
            rw = rewrite_email(
                subject="Hello",
                body="Hey team, we should leverage this tool. We should leverage this tool.",
                action=action,
                target_tone="Friendly",
            )
            self.assertEqual(rw["original_subject"], "Hello")
            self.assertTrue(len(rw["rewritten_body"]) > 0)

    def test_summarize_reply_strategy_and_quality(self) -> None:
        summary = summarize_email(
            "Please review the contract by Friday. Can you confirm the launch date?"
        )
        self.assertIn("Friday", summary["important_dates"])
        self.assertEqual(len(summary["questions"]), 1)

        reply = generate_reply("Thanks for sending the proposal.", style="Short")
        self.assertTrue(reply["approval_required"])

        strat = plan_campaign_strategy("Launch new analytics dashboard", "PulseCRM", "SaaS")
        self.assertEqual(len(strat["sequence_plan"]), 3)

        qual = analyze_email_quality("PulseCRM Launch", "Short body.", "Get Started", "Sarah")
        self.assertIn("engagement_score", qual)
        self.assertIn("spam_score", qual)


if __name__ == "__main__":
    unittest.main()
