"""Unit tests for Stage 8 Smart Automation rules and workspace alert evaluation."""

from pathlib import Path
import tempfile
import unittest

from src.notification_service import (
    create_automation_rule,
    delete_automation_rule,
    evaluate_workspace_alerts,
    load_automation_rules,
    toggle_automation_rule,
)
from src.validators import ValidationError


class TestNotificationService(unittest.TestCase):
    """Verify local automation rules CRUD and workspace alert evaluation."""

    def test_automation_rule_crud(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            rules_file = Path(tmpdir) / "automations.json"
            rule = create_automation_rule(
                rules_file,
                name="Welcome Reminder",
                rule_type="Welcome sequence planner",
                delay_days=3,
            )
            self.assertTrue(rule["enabled"])

            toggled = toggle_automation_rule(rules_file, rule["id"])
            self.assertFalse(toggled["enabled"])

            delete_automation_rule(rules_file, rule["id"])
            self.assertEqual(load_automation_rules(rules_file), [])

            with self.assertRaises(ValidationError):
                create_automation_rule(rules_file, name="", rule_type="Welcome sequence planner")

    def test_evaluate_workspace_alerts(self) -> None:
        alerts = evaluate_workspace_alerts(
            history_records=[{"spam_risk_level": "High", "engagement_score": 45}],
            campaigns=[{"status": "Draft"}],
        )
        titles = {a["title"] for a in alerts}
        self.assertIn("Incomplete Campaign Drafts", titles)
        self.assertIn("Spam-Risk Alert", titles)
        self.assertIn("Draft Improvement Suggestion", titles)

        healthy = evaluate_workspace_alerts(history_records=[], campaigns=[])
        self.assertEqual(healthy[0]["title"], "Workspace Healthy")


if __name__ == "__main__":
    unittest.main()
