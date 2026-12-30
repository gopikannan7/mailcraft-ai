"""Audience and campaign-based send-time recommendation advisor."""

from typing import Any

from src.config import SEND_TIMES_FILE
from src.storage import read_json
from src.validators import sanitize_text

DEFAULT_SEND_TIMES_DATA = {"audience_types": {}, "campaign_adjustments": {}}

FALLBACK_RECOMMENDATION = {
    "best_days": ["Tuesday", "Wednesday", "Thursday"],
    "best_windows": ["09:30 - 11:30"],
    "avoid": "Late nights and early Monday mornings",
    "rationale": "General mid-week morning baseline used when specific audience data is unavailable.",
}


def load_send_times() -> dict[str, Any]:
    """Load send-time rules from data/send_times.json."""
    data = read_json(SEND_TIMES_FILE, default=DEFAULT_SEND_TIMES_DATA, create_if_missing=False)
    if not isinstance(data, dict):
        return dict(DEFAULT_SEND_TIMES_DATA)
    return {
        "audience_types": (
            data.get("audience_types", {}) if isinstance(data.get("audience_types"), dict) else {}
        ),
        "campaign_adjustments": (
            data.get("campaign_adjustments", {})
            if isinstance(data.get("campaign_adjustments"), dict)
            else {}
        ),
    }


def recommend_send_time(
    audience_type: Any,
    campaign_type: Any = "Product Launch",
    timezone: Any = "UTC",
    send_times_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Recommend optimal send days and time windows based on audience and campaign type.

    Safely falls back to a general baseline if the audience type is unsupported or missing.
    """
    data = send_times_data if isinstance(send_times_data, dict) else load_send_times()
    audiences = data.get("audience_types", {})
    adjustments = data.get("campaign_adjustments", {})

    clean_audience = sanitize_text(audience_type)
    clean_campaign = sanitize_text(campaign_type) or "General"
    clean_tz = sanitize_text(timezone) or "UTC"

    # Case-insensitive lookup for audience type
    matched_key = next(
        (key for key in audiences if key.lower() == clean_audience.lower()),
        None,
    )

    if matched_key and isinstance(audiences[matched_key], dict):
        rule = audiences[matched_key]
        is_fallback = False
        resolved_audience = matched_key
        rationale = rule.get("rationale", FALLBACK_RECOMMENDATION["rationale"])
    else:
        rule = FALLBACK_RECOMMENDATION
        is_fallback = True
        resolved_audience = clean_audience or "General"
        rationale = (
            f"Audience type '{resolved_audience}' is not in the configured dataset; "
            f"using general mid-week baseline. {FALLBACK_RECOMMENDATION['rationale']}"
        )

    matched_campaign_key = next(
        (key for key in adjustments if key.lower() == clean_campaign.lower()),
        None,
    )
    campaign_tip = (
        adjustments[matched_campaign_key]
        if matched_campaign_key
        else "Test sending in the primary window and monitor open patterns."
    )

    return {
        "audience_type": resolved_audience,
        "campaign_type": matched_campaign_key or clean_campaign,
        "timezone": clean_tz,
        "best_days": list(rule.get("best_days", FALLBACK_RECOMMENDATION["best_days"])),
        "best_windows": list(rule.get("best_windows", FALLBACK_RECOMMENDATION["best_windows"])),
        "avoid": rule.get("avoid", FALLBACK_RECOMMENDATION["avoid"]),
        "rationale": rationale,
        "campaign_tip": campaign_tip,
        "is_fallback": is_fallback,
    }
