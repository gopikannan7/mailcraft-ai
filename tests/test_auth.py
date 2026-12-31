"""Unit tests for Stage 3 local authentication, hashing, and user profiles."""

from pathlib import Path
import tempfile
import unittest

from src.auth import (
    authenticate_user,
    change_user_password,
    create_demo_user,
    get_user_history_file,
    get_user_initials,
    hash_password,
    register_user,
    request_password_reset,
    update_user_profile,
    verify_password,
)
from src.config import HISTORY_FILE, USER_DATA_DIR
from src.email_generator import generate_ab_variants, generate_email, generate_sequence
from src.storage import clear_history, load_history
from src.validators import ValidationError


class TestAuth(unittest.TestCase):
    """Verify registration, salted PBKDF2 hashing, login, profiles, and resets."""

    def test_password_hashing_never_stores_plaintext(self) -> None:
        pwd_hash, salt = hash_password("StrongPass123!")
        self.assertNotIn("StrongPass123!", pwd_hash)
        self.assertTrue(verify_password("StrongPass123!", pwd_hash, salt))
        self.assertFalse(verify_password("WrongPass!", pwd_hash, salt))

        with self.assertRaises(ValidationError):
            hash_password("short")

    def test_register_and_authenticate_user(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            users_file = Path(tmpdir) / "users.json"
            user = register_user(
                full_name="Priya Nair",
                email="Priya@Example.com",
                password="SecurePassword123",
                organization="BrightLabs",
                users_file=users_file,
            )
            self.assertEqual(user["email"], "priya@example.com")
            self.assertNotIn("password_hash", user)

            # Duplicate email rejected
            with self.assertRaises(ValidationError):
                register_user(
                    full_name="Priya Duplicate",
                    email="priya@example.com",
                    password="SecurePassword123",
                    users_file=users_file,
                )

            authed = authenticate_user("priya@example.com", "SecurePassword123", users_file=users_file)
            self.assertEqual(authed["user_id"], user["user_id"])

            with self.assertRaises(ValidationError):
                authenticate_user("priya@example.com", "WrongPassword", users_file=users_file)

    def test_update_profile_and_change_password(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            users_file = Path(tmpdir) / "users.json"
            user = register_user(
                full_name="Alex Rivera",
                email="alex@example.com",
                password="OldPassword123",
                users_file=users_file,
            )
            updated = update_user_profile(
                user["user_id"],
                {
                    "full_name": "Alex M. Rivera",
                    "organization": "PulseCRM",
                    "timezone": "America/New_York",
                    "language": "English",
                    "default_tone": "Friendly",
                },
                users_file=users_file,
            )
            self.assertEqual(updated["full_name"], "Alex M. Rivera")
            self.assertEqual(updated["default_tone"], "Friendly")

            change_user_password(
                user["user_id"],
                "OldPassword123",
                "NewPassword456",
                users_file=users_file,
            )
            authed = authenticate_user("alex@example.com", "NewPassword456", users_file=users_file)
            self.assertEqual(authed["user_id"], user["user_id"])

    def test_demo_user_initials_reset_and_isolated_history(self) -> None:
        demo = create_demo_user()
        self.assertTrue(demo["is_demo"])
        self.assertEqual(get_user_initials("Priya Nair"), "PN")
        self.assertEqual(get_user_initials(""), "MC")

        reset = request_password_reset("user@example.com")
        self.assertFalse(reset["sent"])
        self.assertIn("offline", reset["message"].lower())

        path = get_user_history_file("user123")
        self.assertIn("user123", str(path))

        with self.assertRaises(ValidationError):
            get_user_history_file("../escape")

    def test_per_user_history_isolation_and_clear(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            user_a_file = tmp_root / "userA" / "history.json"
            user_b_file = tmp_root / "userB" / "history.json"
            demo_file = tmp_root / "demo_history.json"

            payload_a = {
                "product_name": "AlphaApp",
                "description": "Manage team workflows and customer follow-ups cleanly.",
                "campaign_type": "Welcome email",
                "tone": "Friendly",
                "audience_type": "B2B",
            }
            payload_b = {
                "product_name": "BetaApp",
                "description": "Track analytics dashboards and weekly digests easily.",
                "campaign_type": "Newsletter",
                "tone": "Professional",
                "audience_type": "SaaS",
            }

            generate_email(payload_a, save_to_history=True, history_file=user_a_file)
            generate_ab_variants(payload_b, save_to_history=True, history_file=user_b_file)
            generate_sequence(
                dict(payload_a, sequence_length=2),
                save_to_history=True,
                history_file=demo_file,
            )

            hist_a = load_history(user_a_file)
            hist_b = load_history(user_b_file)
            hist_demo = load_history(demo_file)

            self.assertEqual(len(hist_a), 1)
            self.assertEqual(hist_a[0]["product_name"], "AlphaApp")
            self.assertEqual(len(hist_b), 2)
            self.assertTrue(all(r["product_name"] == "BetaApp" for r in hist_b))
            self.assertEqual(len(hist_demo), 2)

            # Clearing User A must not affect User B or Demo
            clear_history(user_a_file)
            self.assertEqual(load_history(user_a_file), [])
            self.assertEqual(len(load_history(user_b_file)), 2)
            self.assertEqual(len(load_history(demo_file)), 2)

            # Demo vs registered path separation
            self.assertEqual(get_user_history_file("demo"), HISTORY_FILE)
            self.assertEqual(get_user_history_file("acct_1").parent.parent, USER_DATA_DIR)


if __name__ == "__main__":
    unittest.main()
