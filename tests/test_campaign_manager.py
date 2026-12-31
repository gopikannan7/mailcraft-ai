"""Unit tests for Stage 7 Campaign Management CRUD and Composer Template Gallery."""

from pathlib import Path
import tempfile
import unittest

from src.campaign_manager import (
    COMPOSER_TEMPLATES,
    create_campaign,
    delete_campaign,
    duplicate_campaign,
    load_campaigns,
    update_campaign,
)
from src.validators import ValidationError


class TestCampaignManager(unittest.TestCase):
    """Verify campaign CRUD, quality checks, duplication, deletion, and templates."""

    def test_template_gallery_has_ten_categories(self) -> None:
        self.assertEqual(len(COMPOSER_TEMPLATES), 10)
        for tpl in COMPOSER_TEMPLATES:
            self.assertTrue(tpl["subject"])
            self.assertTrue(tpl["body"])
            self.assertTrue(tpl["cta"])

    def test_campaign_crud_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cmp_file = Path(tmpdir) / "campaigns.json"
            created = create_campaign(
                campaigns_file=cmp_file,
                name="Q1 Welcome",
                campaign_type="Welcome",
                target_audience="B2B",
                objective="Onboard trial users",
                status="Draft",
                subject="Welcome to PulseCRM — get started today",
                body="Hi team, welcome to PulseCRM. Here is your quick-start guide.",
                cta="Get Started",
            )
            self.assertEqual(created["status"], "Draft")
            self.assertIn("engagement_score", created["quality_check"])

            updated = update_campaign(
                cmp_file,
                created["id"],
                {"status": "Ready for Review", "name": "Q1 Welcome Updated"},
            )
            self.assertEqual(updated["status"], "Ready for Review")
            self.assertEqual(updated["name"], "Q1 Welcome Updated")

            dup = duplicate_campaign(cmp_file, created["id"])
            self.assertEqual(dup["status"], "Draft")
            self.assertIn("(Copy)", dup["name"])
            self.assertEqual(len(load_campaigns(cmp_file)), 2)

            delete_campaign(cmp_file, dup["id"])
            self.assertEqual(len(load_campaigns(cmp_file)), 1)

    def test_invalid_campaign_raises_validation_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cmp_file = Path(tmpdir) / "campaigns.json"
            with self.assertRaises(ValidationError):
                create_campaign(cmp_file, name="")
            with self.assertRaises(ValidationError):
                create_campaign(cmp_file, name="Valid", status="InvalidStatus")


if __name__ == "__main__":
    unittest.main()
