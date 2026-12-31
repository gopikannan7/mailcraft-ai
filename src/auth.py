"""Local authentication, salted password hashing, and user profile management."""

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import hmac
from pathlib import Path
import secrets
from typing import Any
from uuid import uuid4

from src.config import HISTORY_FILE, SUPPORTED_TIMEZONES, SUPPORTED_TONES, USER_DATA_DIR, USERS_FILE
from src.storage import read_json, write_json
from src.validators import (
    ValidationError,
    sanitize_text,
    validate_choice,
    validate_email_address,
    validate_non_empty,
    validate_optional_text,
)

SUPPORTED_LANGUAGES = ("English", "Spanish", "French", "German", "Hindi")
PBKDF2_ITERATIONS = 260_000


def hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    if not isinstance(password, str) or len(password) < 8:
        raise ValidationError("Password must be at least 8 characters long.")
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return digest.hex(), salt.hex()


def verify_password(password: str, expected_hash_hex: str, salt_hex: str) -> bool:
    """Verify a password against a stored PBKDF2-HMAC-SHA256 hash using constant-time compare."""
    if not password or not expected_hash_hex or not salt_hex:
        return False
    try:
        salt = bytes.fromhex(salt_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
        return hmac.compare_digest(actual.hex(), expected_hash_hex)
    except (ValueError, TypeError):
        return False


def _load_users(users_file: Path | str = USERS_FILE) -> list[dict[str, Any]]:
    """Load registered user records safely from JSON."""
    data = read_json(users_file, default=[], create_if_missing=True)
    return data if isinstance(data, list) else []


def _sanitize_public_user(user: dict[str, Any]) -> dict[str, Any]:
    """Strip password hash and salt before returning user info to the UI."""
    public = deepcopy(user)
    public.pop("password_hash", None)
    public.pop("password_salt", None)
    return public


def get_user_initials(full_name: str) -> str:
    """Compute 1-2 uppercase initials from a user's full name."""
    parts = [p for p in sanitize_text(full_name).split() if p]
    if not parts:
        return "MC"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def register_user(
    full_name: str,
    email: str,
    password: str,
    organization: str = "",
    timezone_name: str = "UTC",
    language: str = "English",
    default_tone: str = "Professional",
    users_file: Path | str = USERS_FILE,
) -> dict[str, Any]:
    """Register a new local user account with salted PBKDF2 password hashing."""
    clean_name = validate_non_empty(full_name, "Full Name", max_length=80)
    clean_email = validate_email_address(email, required=True).lower()
    clean_org = validate_optional_text(organization, "Organization Name", max_length=80)
    clean_tz = validate_choice(timezone_name, SUPPORTED_TIMEZONES, "Timezone")
    clean_lang = validate_choice(language, SUPPORTED_LANGUAGES, "Language")
    clean_tone = validate_choice(default_tone, SUPPORTED_TONES, "Default Tone")

    users = _load_users(users_file)
    if any(str(u.get("email", "")).lower() == clean_email for u in users):
        raise ValidationError(f"An account with email '{clean_email}' already exists.")

    pwd_hash, salt_hex = hash_password(password)
    record = {
        "user_id": uuid4().hex[:12],
        "full_name": clean_name,
        "email": clean_email,
        "organization": clean_org or "Personal Workspace",
        "timezone": clean_tz,
        "language": clean_lang,
        "default_tone": clean_tone,
        "notifications": {
            "draft_reminders": True,
            "spam_alerts": True,
            "campaign_updates": True,
        },
        "is_demo": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "password_hash": pwd_hash,
        "password_salt": salt_hex,
    }
    users.append(record)
    write_json(users_file, users)
    return _sanitize_public_user(record)


def authenticate_user(
    email: str,
    password: str,
    users_file: Path | str = USERS_FILE,
) -> dict[str, Any]:
    """Authenticate an existing local user by email and password."""
    clean_email = validate_email_address(email, required=True).lower()
    if not password:
        raise ValidationError("Password is required.")

    users = _load_users(users_file)
    for user in users:
        if str(user.get("email", "")).lower() == clean_email:
            if verify_password(
                password,
                str(user.get("password_hash", "")),
                str(user.get("password_salt", "")),
            ):
                return _sanitize_public_user(user)
            raise ValidationError("Incorrect email or password.")

    raise ValidationError("Incorrect email or password.")


def create_demo_user() -> dict[str, Any]:
    """Return a clearly labelled local demo workspace profile (no production auth)."""
    return {
        "user_id": "demo",
        "full_name": "Demo Marketer",
        "email": "demo@mailcraft.local",
        "organization": "MailCraft Demo Workspace",
        "timezone": "UTC",
        "language": "English",
        "default_tone": "Professional",
        "notifications": {
            "draft_reminders": True,
            "spam_alerts": True,
            "campaign_updates": True,
        },
        "is_demo": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def update_user_profile(
    user_id: str,
    updates: dict[str, Any],
    users_file: Path | str = USERS_FILE,
) -> dict[str, Any]:
    """Update profile fields for a registered user (or return updated demo profile)."""
    clean_name = validate_non_empty(updates.get("full_name"), "Full Name", max_length=80)
    clean_org = validate_optional_text(updates.get("organization", ""), "Organization Name", max_length=80)
    clean_tz = validate_choice(updates.get("timezone", "UTC"), SUPPORTED_TIMEZONES, "Timezone")
    clean_lang = validate_choice(updates.get("language", "English"), SUPPORTED_LANGUAGES, "Language")
    clean_tone = validate_choice(updates.get("default_tone", "Professional"), SUPPORTED_TONES, "Default Tone")
    notifications = updates.get("notifications")
    if not isinstance(notifications, dict):
        notifications = {"draft_reminders": True, "spam_alerts": True, "campaign_updates": True}

    if user_id == "demo":
        demo = create_demo_user()
        demo.update({
            "full_name": clean_name,
            "organization": clean_org or "MailCraft Demo Workspace",
            "timezone": clean_tz,
            "language": clean_lang,
            "default_tone": clean_tone,
            "notifications": notifications,
        })
        return demo

    users = _load_users(users_file)
    for idx, user in enumerate(users):
        if user.get("user_id") == user_id:
            users[idx]["full_name"] = clean_name
            users[idx]["organization"] = clean_org or "Personal Workspace"
            users[idx]["timezone"] = clean_tz
            users[idx]["language"] = clean_lang
            users[idx]["default_tone"] = clean_tone
            users[idx]["notifications"] = notifications
            write_json(users_file, users)
            return _sanitize_public_user(users[idx])

    raise ValidationError("User account not found.")


def change_user_password(
    user_id: str,
    current_password: str,
    new_password: str,
    users_file: Path | str = USERS_FILE,
) -> None:
    """Change password for a registered local account after verifying current password."""
    if user_id == "demo":
        raise ValidationError("Demo workspace password cannot be changed.")

    users = _load_users(users_file)
    for idx, user in enumerate(users):
        if user.get("user_id") == user_id:
            if not verify_password(
                current_password,
                str(user.get("password_hash", "")),
                str(user.get("password_salt", "")),
            ):
                raise ValidationError("Current password is incorrect.")
            new_hash, new_salt = hash_password(new_password)
            users[idx]["password_hash"] = new_hash
            users[idx]["password_salt"] = new_salt
            write_json(users_file, users)
            return

    raise ValidationError("User account not found.")


def request_password_reset(email: str) -> dict[str, Any]:
    """
    Validate email for password reset and return an honest offline implementation status.
    """
    clean_email = validate_email_address(email, required=True).lower()
    return {
        "email": clean_email,
        "sent": False,
        "message": (
            "Offline local mode: MailCraft AI does not send password-reset emails via SMTP. "
            "To regain access locally, register a new account or ask your workspace "
            "administrator to reset the local user record."
        ),
    }


def get_user_history_file(user_id: str | None) -> Path:
    """Return an isolated history.json path inside data/users/ for a registered user, or default for demo."""
    if not user_id or user_id == "demo":
        return HISTORY_FILE
    safe_id = sanitize_text(user_id)
    if not safe_id or not all(ch.isalnum() or ch in ("_", "-") for ch in safe_id):
        raise ValidationError("Invalid user identifier.")
    target = (USER_DATA_DIR / safe_id / "history.json").resolve()
    if USER_DATA_DIR.resolve() not in target.parents:
        raise ValidationError("Invalid user history path.")
    return target
