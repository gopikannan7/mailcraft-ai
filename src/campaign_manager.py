"""Campaign management CRUD, status lifecycle, and 10-category composer template gallery."""

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from src.config import AUDIENCE_TYPES, CAMPAIGN_TYPES, DATA_DIR, USER_DATA_DIR
from src.engagement_estimator import estimate_engagement
from src.spam_detector import analyze_spam_risk
from src.storage import read_json, write_json
from src.validators import ValidationError, sanitize_text, validate_non_empty

CAMPAIGN_STATUSES = (
    "Draft",
    "Ready for Review",
    "Scheduled",
    "Completed",
    "Archived",
)

COMPOSER_TEMPLATES: list[dict[str, str]] = [
    {
        "id": "tpl_welcome",
        "category": "Welcome emails",
        "title": "New Customer Welcome",
        "subject": "Welcome to {Brand} — Let's get you started",
        "body": "Hi there,\n\nThank you for joining us! Here are three quick steps to set up your workspace and start seeing value right away.\n\n1. Complete your profile\n2. Explore your dashboard\n3. Try your first workflow",
        "cta": "Get Started",
    },
    {
        "id": "tpl_launch",
        "category": "Product launches",
        "title": "New Feature / Product Launch",
        "subject": "Introducing our newest release for faster workflows",
        "body": "Hello,\n\nWe are excited to share our latest update designed to save your team hours each week with clearer visibility and streamlined collaboration.",
        "cta": "Explore What's New",
    },
    {
        "id": "tpl_promo",
        "category": "Promotional emails",
        "title": "Seasonal Upgrade Offer",
        "subject": "A special member offer on annual workspace plans",
        "body": "Hi there,\n\nFor a short window, teams upgrading to an annual plan receive extended onboarding support and preferred pricing.",
        "cta": "View Upgrade Options",
    },
    {
        "id": "tpl_newsletter",
        "category": "Newsletters",
        "title": "Monthly Insights Digest",
        "subject": "Monthly Digest: Practical tips and product updates",
        "body": "Hello,\n\nHere is our curated roundup of workflow guides, customer stories, and product improvements from this month.",
        "cta": "Read Full Digest",
    },
    {
        "id": "tpl_followup",
        "category": "Customer follow-ups",
        "title": "Post-Demo Check-In",
        "subject": "Quick follow-up on our conversation",
        "body": "Hi there,\n\nThank you for taking time to connect earlier. I wanted to share a brief recap and see if you had any questions as your team reviews next steps.",
        "cta": "Schedule a Follow-Up",
    },
    {
        "id": "tpl_reengage",
        "category": "Re-engagement",
        "title": "We Miss You Check-In",
        "subject": "See what's improved since your last visit",
        "body": "Hi there,\n\nIt has been a little while since you last logged in. We have added faster tools and cleaner templates to help you get started again.",
        "cta": "Return to Workspace",
    },
    {
        "id": "tpl_event",
        "category": "Event invitations",
        "title": "Live Webinar Invitation",
        "subject": "You're invited: Live Product Walkthrough & Q&A",
        "body": "Hello,\n\nJoin our product team this Thursday at 11:00 AM for a 30-minute live session covering best practices and Q&A.",
        "cta": "Reserve Your Seat",
    },
    {
        "id": "tpl_enquiry",
        "category": "Business enquiries",
        "title": "Partnership & Solutions Enquiry",
        "subject": "Exploring a collaboration between our teams",
        "body": "Dear Partner,\n\nI am reaching out to explore how our teams might collaborate on upcoming initiatives. Would you be open to a brief introductory call next week?",
        "cta": "Book an Intro Call",
    },
    {
        "id": "tpl_appointment",
        "category": "Appointment reminders",
        "title": "Upcoming Session Reminder",
        "subject": "Reminder: Your upcoming consultation tomorrow",
        "body": "Hello,\n\nThis is a friendly reminder of your scheduled consultation tomorrow. Please reply if you need to adjust the time.",
        "cta": "Confirm Attendance",
    },
    {
        "id": "tpl_thankyou",
        "category": "Thank-you emails",
        "title": "Customer Appreciation Note",
        "subject": "Thank you for being part of our community",
        "body": "Hi there,\n\nWe truly appreciate your support and feedback. Thank you for trusting our team with your workflow.",
        "cta": "Share Your Feedback",
    },
]


def get_user_campaigns_file(user_id: str | None) -> Path:
    """Return isolated campaigns JSON path for a user (or default data/campaigns.json)."""
    if not user_id or user_id == "demo":
        return DATA_DIR / "campaigns.json"
    return USER_DATA_DIR / str(user_id) / "campaigns.json"


def load_campaigns(campaigns_file: Path | str) -> list[dict[str, Any]]:
    """Load campaigns list safely from JSON."""
    data = read_json(campaigns_file, default=[], create_if_missing=True)
    return data if isinstance(data, list) else []


def _compute_quality(subject: str, body: str, cta: str) -> dict[str, Any]:
    """Run spam and heuristic engagement checks for a campaign."""
    spam = analyze_spam_risk(subject=subject, body=body)
    eng = estimate_engagement(subject=subject, body=body, cta=cta, spam_score=spam["score"])
    return {
        "spam_score": spam["score"],
        "spam_risk_level": spam["risk_level"],
        "engagement_score": eng["score"],
        "engagement_rating": eng["rating"],
    }


def create_campaign(
    campaigns_file: Path | str,
    name: str,
    campaign_type: str = "Product Launch",
    target_audience: str = "B2B",
    objective: str = "",
    status: str = "Draft",
    subject: str = "",
    body: str = "",
    cta: str = "",
    notes: str = "",
) -> dict[str, Any]:
    """Create and persist a new marketing campaign."""
    clean_name = validate_non_empty(name, "Campaign Name", max_length=100)
    if status not in CAMPAIGN_STATUSES:
        raise ValidationError(f"Invalid campaign status: {status}")

    now_iso = datetime.now(timezone.utc).isoformat()
    clean_subj = sanitize_text(subject)
    clean_body = str(body).strip()
    clean_cta = sanitize_text(cta)

    campaign = {
        "id": f"cmp_{uuid4().hex[:8]}",
        "name": clean_name,
        "campaign_type": campaign_type if campaign_type in CAMPAIGN_TYPES else "Product Launch",
        "target_audience": target_audience if target_audience in AUDIENCE_TYPES else "B2B",
        "objective": sanitize_text(objective),
        "status": status,
        "subject": clean_subj,
        "body": clean_body,
        "cta": clean_cta,
        "notes": str(notes).strip(),
        "associated_emails": [clean_subj] if clean_subj else [],
        "quality_check": _compute_quality(clean_subj, clean_body, clean_cta),
        "activity_history": [f"{now_iso[:19]}Z — Campaign created ({status})"],
        "created_at": now_iso,
        "updated_at": now_iso,
    }
    campaigns = load_campaigns(campaigns_file)
    campaigns.insert(0, campaign)
    write_json(campaigns_file, campaigns)
    return campaign


def update_campaign(
    campaigns_file: Path | str,
    campaign_id: str,
    updates: dict[str, Any],
) -> dict[str, Any]:
    """Update an existing campaign and log the change in activity_history."""
    campaigns = load_campaigns(campaigns_file)
    now_iso = datetime.now(timezone.utc).isoformat()

    for idx, cmp in enumerate(campaigns):
        if cmp.get("id") == campaign_id:
            if "name" in updates:
                cmp["name"] = validate_non_empty(updates["name"], "Campaign Name", max_length=100)
            for key in ("campaign_type", "target_audience", "objective", "status", "subject", "body", "cta", "notes"):
                if key in updates:
                    cmp[key] = updates[key]
            if cmp.get("status") not in CAMPAIGN_STATUSES:
                raise ValidationError(f"Invalid campaign status: {cmp.get('status')}")
            cmp["quality_check"] = _compute_quality(
                cmp.get("subject", ""), cmp.get("body", ""), cmp.get("cta", "")
            )
            cmp["updated_at"] = now_iso
            cmp.setdefault("activity_history", []).append(
                f"{now_iso[:19]}Z — Updated ({cmp['status']})"
            )
            campaigns[idx] = cmp
            write_json(campaigns_file, campaigns)
            return cmp

    raise ValidationError("Campaign not found.")


def duplicate_campaign(campaigns_file: Path | str, campaign_id: str) -> dict[str, Any]:
    """Duplicate an existing campaign as a new Draft copy."""
    campaigns = load_campaigns(campaigns_file)
    now_iso = datetime.now(timezone.utc).isoformat()
    for cmp in campaigns:
        if cmp.get("id") == campaign_id:
            copy_cmp = deepcopy(cmp)
            copy_cmp["id"] = f"cmp_{uuid4().hex[:8]}"
            copy_cmp["name"] = f"{cmp['name']} (Copy)"
            copy_cmp["status"] = "Draft"
            copy_cmp["created_at"] = now_iso
            copy_cmp["updated_at"] = now_iso
            copy_cmp["activity_history"] = [f"{now_iso[:19]}Z — Duplicated from {cmp['id']}"]
            campaigns.insert(0, copy_cmp)
            write_json(campaigns_file, campaigns)
            return copy_cmp
    raise ValidationError("Campaign not found.")


def delete_campaign(campaigns_file: Path | str, campaign_id: str) -> None:
    """Delete a campaign by ID."""
    campaigns = load_campaigns(campaigns_file)
    remaining = [c for c in campaigns if c.get("id") != campaign_id]
    write_json(campaigns_file, remaining)
