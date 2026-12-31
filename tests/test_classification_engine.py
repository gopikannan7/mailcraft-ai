"""Unit tests for Stage 5 email classification and Smart Mail Workspace."""

from pathlib import Path
import tempfile
import unittest

from src.classification_engine import (
    add_mailbox_message,
    classify_email_message,
    filter_mailbox_messages,
    load_mailbox,
)


class TestClassificationEngine(unittest.TestCase):
    """Verify explainable email classification and local mailbox operations."""

    def test_classify_phishing_spam_promo_and_primary(self) -> None:
        phish = classify_email_message(
            "Verify your account immediately",
            "Click http://192.168.1.50/login to confirm your password.",
        )
        self.assertEqual(phish["category"], "Potential Phishing")
        self.assertTrue(phish["phishing_warning"])

        spam = classify_email_message(
            "URGENT ACT NOW 100% FREE CASH BONUS!!!",
            "Click here for a guaranteed miracle winner deal. Buy now! Risk free!",
        )
        self.assertEqual(spam["category"], "Spam")

        promo = classify_email_message(
            "Spring Sale on PulseCRM",
            "Enjoy a 20% discount on annual upgrade plans.",
        )
        self.assertEqual(promo["category"], "Promotions")

        primary = classify_email_message(
            "Quick question about tomorrow",
            "Hi Sarah, let me know when you have a moment to chat.",
            sender_email="alex@example.com",
        )
        self.assertEqual(primary["category"], "Primary")

    def test_mailbox_seed_add_and_filters(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            mb_file = Path(tmpdir) / "mailbox.json"
            mb = load_mailbox(mb_file)
            self.assertGreaterEqual(len(mb["messages"]), 5)

            added = add_mailbox_message(
                mb_file,
                sender_name="Maya",
                sender_email="maya@example.com",
                recipient="team@example.com",
                subject="Contract deadline Friday",
                body="Please review the contract before Friday.",
                folder="Inbox",
                labels=["Work"],
            )
            self.assertEqual(added["classification"]["category"], "Important")

            reloaded = load_mailbox(mb_file)
            inbox_work = filter_mailbox_messages(
                reloaded["messages"],
                folder="Inbox",
                label_filter="Work",
            )
            self.assertTrue(any(m["id"] == added["id"] for m in inbox_work))


if __name__ == "__main__":
    unittest.main()
