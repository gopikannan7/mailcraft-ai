"""Explainable email classification and local Smart Mail Workspace storage."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
from typing import Any
from uuid import uuid4

from src.config import DATA_DIR, USER_DATA_DIR
from src.nlp_engine import preprocess_text
from src.spam_detector import analyze_spam_risk
from src.storage import read_json, write_json

MAILBOX_FOLDERS = (
    "Compose",
    "Inbox",
    "Starred",
    "Important",
    "Sent",
    "Drafts",
    "Scheduled",
    "Archive",
    "Spam",
    "Trash",
    "All Mail",
)

DEFAULT_LABELS = (
    "Work",
    "Personal",
    "Customers",
    "Urgent",
    "Follow-up",
    "Marketing",
    "Important",
)

PHISHING_PATTERNS = (
    re.compile(r"https?://\d{1,3}(?:\.\d{1,3}){3}", re.IGNORECASE),
    re.compile(r"verify your account immediately|suspended account|confirm your password", re.IGNORECASE),
    re.compile(r"urgent wire transfer|reset your bank", re.IGNORECASE),
)

PROMO_KEYWORDS = ("discount", "offer", "sale", "promo", "webinar", "trial", "upgrade", "launch")
SOCIAL_KEYWORDS = ("invited you", "commented", "mentioned you", "community", "meetup", "rsvp")
UPDATE_KEYWORDS = ("invoice", "receipt", "statement", "weekly digest", "release notes", "ticket #")
IMPORTANT_KEYWORDS = ("action required", "deadline", "contract", "approval", "meeting", "review")


def get_user_mailbox_file(user_id: str | None) -> Path:
    """Return isolated mailbox JSON path for a user (or default data/mailbox.json)."""
    if not user_id or user_id == "demo":
        return DATA_DIR / "mailbox.json"
    return USER_DATA_DIR / str(user_id) / "mailbox.json"


def classify_email_message(
    subject: str,
    body: str,
    sender_email: str = "",
) -> dict[str, Any]:
    """
    Classify an email into Primary, Promotions, Social, Updates, Spam, Potential Phishing,
    Important, or Low Priority using explainable rules and NLTK/spam signals.
    """
    clean_subj = preprocess_text(subject)
    clean_body = preprocess_text(body)
    combined = f"{clean_subj} {clean_body}".lower()

    spam_res = analyze_spam_risk(subject=clean_subj, body=clean_body)
    spam_score = spam_res["score"]
    reasons: list[str] = []

    # 1. Phishing warning check (advisory only)
    phishing_hits = [pat.pattern for pat in PHISHING_PATTERNS if pat.search(combined)]
    if phishing_hits:
        reasons.append("Suspicious credential/IP-URL pattern detected.")
        return {
            "category": "Potential Phishing",
            "confidence": 0.85,
            "reasons": reasons,
            "spam_score": spam_score,
            "phishing_warning": True,
            "disclaimer": "Warning system only — not a guarantee of safety. Verify sender independently.",
        }

    # 2. Spam check (never auto-deletes important messages)
    if spam_score >= 55:
        reasons.append(f"High spam-trigger score ({spam_score}/100).")
        return {
            "category": "Spam",
            "confidence": round(min(0.95, 0.55 + spam_score / 250), 2),
            "reasons": reasons,
            "spam_score": spam_score,
            "phishing_warning": False,
            "disclaimer": "Rule-based classification; review before discarding.",
        }

    # 3. Important / Actionable
    imp_hits = [kw for kw in IMPORTANT_KEYWORDS if kw in combined]
    if imp_hits:
        reasons.append(f"Actionable keywords found: {', '.join(imp_hits[:3])}.")
        return {
            "category": "Important",
            "confidence": 0.82,
            "reasons": reasons,
            "spam_score": spam_score,
            "phishing_warning": False,
            "disclaimer": "Rule-based classification.",
        }

    # 4. Promotions
    promo_hits = [kw for kw in PROMO_KEYWORDS if kw in combined]
    if promo_hits or spam_score >= 25:
        if promo_hits:
            reasons.append(f"Promotional terms found: {', '.join(promo_hits[:3])}.")
        if spam_score >= 25:
            reasons.append(f"Moderate promotional/spam score ({spam_score}/100).")
        return {
            "category": "Promotions",
            "confidence": 0.78,
            "reasons": reasons,
            "spam_score": spam_score,
            "phishing_warning": False,
            "disclaimer": "Rule-based classification.",
        }

    # 5. Social
    social_hits = [kw for kw in SOCIAL_KEYWORDS if kw in combined]
    if social_hits:
        reasons.append(f"Social/community terms found: {', '.join(social_hits[:3])}.")
        return {
            "category": "Social",
            "confidence": 0.76,
            "reasons": reasons,
            "spam_score": spam_score,
            "phishing_warning": False,
            "disclaimer": "Rule-based classification.",
        }

    # 6. Updates
    update_hits = [kw for kw in UPDATE_KEYWORDS if kw in combined]
    if update_hits:
        reasons.append(f"Transactional/update terms found: {', '.join(update_hits[:3])}.")
        return {
            "category": "Updates",
            "confidence": 0.75,
            "reasons": reasons,
            "spam_score": spam_score,
            "phishing_warning": False,
            "disclaimer": "Rule-based classification.",
        }

    if len(clean_body.split()) < 8 and not sender_email:
        reasons.append("Short message with no urgency or promotional signals.")
        return {
            "category": "Low Priority",
            "confidence": 0.65,
            "reasons": reasons,
            "spam_score": spam_score,
            "phishing_warning": False,
            "disclaimer": "Rule-based classification.",
        }

    reasons.append("Direct conversational message with no spam or bulk-promo signals.")
    return {
        "category": "Primary",
        "confidence": 0.80,
        "reasons": reasons,
        "spam_score": spam_score,
        "phishing_warning": False,
        "disclaimer": "Rule-based classification.",
    }


def _seed_demo_mailbox() -> list[dict[str, Any]]:
    """Create initial local demonstration records for the Smart Mail Workspace."""
    now = datetime.now(timezone.utc)
    seeds = [
        ("Sarah Chen", "sarah@acmecorp.example", "Contract review deadline this Thursday", "Hi team, please review the updated onboarding contract before our Thursday meeting.", "Inbox", False, True, True, ["Work", "Customers"], 0),
        ("CloudFlow Billing", "billing@cloudflow.example", "Your monthly invoice #4021 is ready", "Your statement and receipt for this month are available in your workspace.", "Inbox", True, False, False, ["Updates"], 1),
        ("BrightLabs Events", "events@brightlabs.example", "You're invited: SaaS Growth Meetup", "Join our community webinar and see how teams automate customer follow-ups.", "Inbox", False, False, False, ["Marketing"], 2),
        ("Unknown Sender", "alerts@verify-now.example", "URGENT: Verify your account immediately", "Click http://192.168.1.55/login to confirm your password or your suspended account will close.", "Spam", False, False, False, ["Urgent"], 3),
        ("Alex Rivera", "alex@pulsecrm.example", "Welcome to PulseCRM onboarding", "Draft welcome email ready for final review before scheduling.", "Drafts", True, True, False, ["Follow-up"], 4),
    ]
    messages: list[dict[str, Any]] = []
    for idx, (s_name, s_email, subj, body, folder, is_read, is_star, is_imp, labels, days) in enumerate(seeds):
        cls = classify_email_message(subj, body, s_email)
        messages.append({
            "id": f"msg_{idx + 1:03d}",
            "sender_name": s_name,
            "sender_email": s_email,
            "recipient": "workspace@mailcraft.local",
            "subject": subj,
            "body": body,
            "folder": folder,
            "is_read": is_read,
            "is_starred": is_star,
            "is_important": is_imp,
            "has_attachment": idx == 0,
            "labels": labels,
            "received_at": (now - timedelta(days=days)).strftime("%Y-%m-%d %H:%M"),
            "classification": cls,
            "is_demo_record": True,
        })
    return messages


def load_mailbox(mailbox_file: Path | str) -> dict[str, Any]:
    """Load local mailbox messages and custom labels, seeding demo records on first run."""
    default_box = {"messages": _seed_demo_mailbox(), "labels": list(DEFAULT_LABELS)}
    data = read_json(mailbox_file, default=default_box, create_if_missing=True)
    if not isinstance(data, dict) or not isinstance(data.get("messages"), list):
        write_json(mailbox_file, default_box)
        return default_box
    data.setdefault("labels", list(DEFAULT_LABELS))
    return data


def save_mailbox(mailbox_file: Path | str, mailbox: dict[str, Any]) -> None:
    """Persist mailbox state atomically."""
    write_json(mailbox_file, mailbox)


def add_mailbox_message(
    mailbox_file: Path | str,
    sender_name: str,
    sender_email: str,
    recipient: str,
    subject: str,
    body: str,
    folder: str = "Drafts",
    labels: list[str] | None = None,
) -> dict[str, Any]:
    """Create and classify a new local mailbox message."""
    mailbox = load_mailbox(mailbox_file)
    cls = classify_email_message(subject, body, sender_email)
    msg = {
        "id": f"msg_{uuid4().hex[:8]}",
        "sender_name": preprocess_text(sender_name) or "Local User",
        "sender_email": preprocess_text(sender_email) or "local@mailcraft.local",
        "recipient": preprocess_text(recipient),
        "subject": preprocess_text(subject) or "(No Subject)",
        "body": str(body).strip(),
        "folder": folder,
        "is_read": True,
        "is_starred": False,
        "is_important": cls["category"] == "Important",
        "has_attachment": False,
        "labels": list(labels or []),
        "received_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "classification": cls,
        "is_demo_record": False,
    }
    mailbox["messages"].insert(0, msg)
    save_mailbox(mailbox_file, mailbox)
    return msg


def filter_mailbox_messages(
    messages: list[dict[str, Any]],
    folder: str = "Inbox",
    search_query: str = "",
    read_filter: str = "All",
    label_filter: str = "All",
    risk_filter: str = "All",
) -> list[dict[str, Any]]:
    """Filter mailbox messages by folder, search query, read status, label, and spam risk."""
    results: list[dict[str, Any]] = []
    q = search_query.strip().lower()

    for msg in messages:
        msg_folder = msg.get("folder", "Inbox")
        if folder == "Starred":
            if not msg.get("is_starred") or msg_folder == "Trash":
                continue
        elif folder == "Important":
            if not msg.get("is_important") or msg_folder == "Trash":
                continue
        elif folder == "All Mail":
            if msg_folder == "Trash":
                continue
        elif folder != "Compose" and msg_folder != folder:
            continue

        if read_filter == "Unread" and msg.get("is_read"):
            continue
        if read_filter == "Read" and not msg.get("is_read"):
            continue
        if label_filter != "All" and label_filter not in msg.get("labels", []):
            continue
        if risk_filter != "All":
            spam_score = msg.get("classification", {}).get("spam_score", 0)
            level = "High" if spam_score >= 55 else ("Medium" if spam_score >= 25 else "Low")
            if level != risk_filter:
                continue

        if q:
            haystack = " ".join([
                str(msg.get("sender_name", "")),
                str(msg.get("sender_email", "")),
                str(msg.get("subject", "")),
                str(msg.get("body", "")),
            ]).lower()
            if q not in haystack:
                continue

        results.append(msg)

    return results
