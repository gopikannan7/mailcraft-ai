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


if __name__ == "__main__":
    unittest.main()
