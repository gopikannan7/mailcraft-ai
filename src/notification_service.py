"""Local smart automation rules and workspace quality/reminder notifications."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from src.config import DATA_DIR, USER_DATA_DIR
from src.storage import read_json, write_json
from src.validators import ValidationError, sanitize_text, validate_non_empty

AUTOMATION_TYPES = (
    "Welcome sequence planner",
    "Follow-up reminder planner",
    "Re-engagement sequence planner",
    "Incomplete campaign reminders",
    "Spam-risk alerts",
    "Draft improvement suggestions",
    "Campaign quality checks",
    "Scheduled draft reminders",
)


def get_user_automations_file(user_id: str | None) -> Path:
    """Return isolated automations JSON path for a user."""
    if not user_id or user_id == "demo":
        return DATA_DIR / "automations.json"
    return USER_DATA_DIR / str(user_id) / "automations.json"


def load_automation_rules(rules_file: Path | str) -> list[dict[str, Any]]:
    """Load local automation rules safely from JSON."""
    data = read_json(rules_file, default=[], create_if_missing=True)
    return data if isinstance(data, list) else []


def create_automation_rule(
    rules_file: Path | str,
    name: str,
    rule_type: str,
    trigger_condition: str = "On draft save",
    delay_days: int = 2,
    enabled: bool = True,
) -> dict[str, Any]:
    """Create and persist a local workspace automation rule (no external sending)."""
    clean_name = validate_non_empty(name, "Rule Name", max_length=100)
    if rule_type not in AUTOMATION_TYPES:
        raise ValidationError(f"Unsupported automation type: {rule_type}")

    rule = {
        "id": f"auto_{uuid4().hex[:8]}",
        "name": clean_name,
        "rule_type": rule_type,
        "trigger_condition": sanitize_text(trigger_condition) or "On draft save",
        "delay_days": max(0, int(delay_days)),
        "enabled": bool(enabled),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    rules = load_automation_rules(rules_file)
    rules.insert(0, rule)
    write_json(rules_file, rules)
    return rule


def toggle_automation_rule(rules_file: Path | str, rule_id: str) -> dict[str, Any]:
    """Toggle an automation rule's enabled state."""
    rules = load_automation_rules(rules_file)
    for idx, rule in enumerate(rules):
        if rule.get("id") == rule_id:
            rules[idx]["enabled"] = not bool(rule.get("enabled", True))
            write_json(rules_file, rules)
            return rules[idx]
    raise ValidationError("Automation rule not found.")


def delete_automation_rule(rules_file: Path | str, rule_id: str) -> None:
    """Delete an automation rule by ID."""
    rules = load_automation_rules(rules_file)
    write_json(rules_file, [r for r in rules if r.get("id") != rule_id])


def evaluate_workspace_alerts(
    history_records: list[dict[str, Any]],
    campaigns: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Evaluate local drafts and campaigns to produce actionable workspace alerts."""
    alerts: list[dict[str, str]] = []

    drafts = [c for c in campaigns if c.get("status") == "Draft"]
    if drafts:
        alerts.append({
            "severity": "info",
            "title": "Incomplete Campaign Drafts",
            "detail": f"{len(drafts)} campaign(s) are still in 'Draft' status and ready for review.",
        })

    high_spam = [
        h for h in history_records
        if str(h.get("spam_risk_level", "")).lower() in ("medium", "high")
    ]
    if high_spam:
        alerts.append({
            "severity": "warning",
            "title": "Spam-Risk Alert",
            "detail": f"{len(high_spam)} saved email(s) flagged with Medium or High spam risk.",
        })

    weak_eng = [
        h for h in history_records
        if isinstance(h.get("engagement_score"), (int, float)) and h["engagement_score"] < 60
    ]
    if weak_eng:
        alerts.append({
            "severity": "warning",
            "title": "Draft Improvement Suggestion",
            "detail": f"{len(weak_eng)} saved email(s) scored below 60/100 on heuristic engagement.",
        })

    if not alerts:
        alerts.append({
            "severity": "success",
            "title": "Workspace Healthy",
            "detail": "No pending draft warnings or high spam-risk alerts detected.",
        })

    return alerts
