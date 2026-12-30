"""Unit tests for Phase 1 JSON storage, corruption recovery, and datasets."""

import json
from pathlib import Path
import tempfile
import unittest

from src.config import (
    HISTORY_FILE,
    SEND_TIMES_FILE,
    SPAM_WORDS_FILE,
    TEMPLATES_FILE,
)
from src.storage import append_history_entry, clear_history, load_history, read_json, write_json


class TestStorage(unittest.TestCase):
    """Verify safe JSON reading, writing, and corruption handling."""

    def test_read_json_creates_missing_file_with_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "missing.json"
            data = read_json(target, default={"items": []}, create_if_missing=True)
            self.assertEqual(data, {"items": []})
            self.assertTrue(target.exists())

    def test_read_json_recovers_from_corrupted_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "broken.json"
            target.write_text("{not valid json", encoding="utf-8")

            recovered = read_json(target, default=[], create_if_missing=True)
            self.assertEqual(recovered, [])
            backups = list(Path(tmpdir).glob("broken.json.corrupted.*.bak"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), [])

    def test_read_json_recovers_from_type_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "mismatch.json"
            write_json(target, {"unexpected": "dict"})

            recovered = read_json(target, default=[], create_if_missing=True)
            self.assertEqual(recovered, [])

    def test_append_and_clear_history(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            history_path = Path(tmpdir) / "history.json"
            record = append_history_entry(
                {"product_name": "PulseCRM", "tone": "Friendly"},
                file_path=history_path,
            )
            self.assertIn("id", record)
            self.assertIn("created_at", record)

            loaded = load_history(history_path)
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0]["product_name"], "PulseCRM")

            clear_history(history_path)
            self.assertEqual(load_history(history_path), [])

    def test_initial_datasets_are_valid_json(self) -> None:
        templates = read_json(TEMPLATES_FILE, default={}, create_if_missing=False)
        self.assertIn("subjects", templates)
        self.assertIn("greetings", templates)
        self.assertIn("bodies", templates)
        self.assertIn("ctas", templates)

        spam_words = read_json(SPAM_WORDS_FILE, default={}, create_if_missing=False)
        self.assertIn("categories", spam_words)
        self.assertIn("replacements", spam_words)

        send_times = read_json(SEND_TIMES_FILE, default={}, create_if_missing=False)
        self.assertIn("audience_types", send_times)

        history = read_json(HISTORY_FILE, default=[], create_if_missing=False)
        self.assertIsInstance(history, list)


if __name__ == "__main__":
    unittest.main()
