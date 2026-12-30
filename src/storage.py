"""Safe JSON persistence layer with corruption recovery and atomic writes."""

from copy import deepcopy
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import shutil
from typing import Any
from uuid import uuid4

from src.config import HISTORY_FILE

logger = logging.getLogger(__name__)


class JSONStorageError(Exception):
    """Raised when a JSON file cannot be written due to an OS or serialization error."""


def _backup_corrupted_file(file_path: Path) -> Path | None:
    """Copy a corrupted JSON file to a timestamped .bak file before resetting it."""
    if not file_path.exists():
        return None
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_path = file_path.with_name(f"{file_path.name}.corrupted.{timestamp}.bak")
    try:
        shutil.copy2(file_path, backup_path)
        logger.warning("Backed up corrupted JSON file to %s", backup_path)
        return backup_path
    except OSError as exc:
        logger.warning("Could not back up corrupted file %s: %s", file_path, exc)
        return None


def read_json(
    file_path: Path | str,
    default: Any = None,
    create_if_missing: bool = True,
) -> Any:
    """
    Safely read a JSON file, recovering gracefully if it is missing or corrupted.

    Args:
        file_path: Target JSON file path.
        default: Fallback data structure returned (and optionally written) on failure.
        create_if_missing: When True and default is provided, initializes missing/corrupted files.

    Returns:
        Parsed JSON data, or a deep copy of `default`.
    """
    path = Path(file_path)
    fallback = deepcopy(default) if default is not None else {}

    if not path.exists():
        logger.info("JSON file not found at %s; using default.", path)
        if create_if_missing and default is not None:
            write_json(path, fallback)
        return fallback

    try:
        raw_text = path.read_text(encoding="utf-8").strip()
        if not raw_text:
            raise json.JSONDecodeError("Empty JSON file", raw_text, 0)
        data = json.loads(raw_text)

        # Guard against unexpected top-level types (e.g. list when dict is expected)
        if default is not None and not isinstance(data, type(default)):
            raise ValueError(
                f"Expected {type(default).__name__} in {path}, got {type(data).__name__}."
            )
        return data
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
        logger.warning("Corrupted or invalid JSON in %s (%s); recovering.", path, exc)
        _backup_corrupted_file(path)
        if create_if_missing and default is not None:
            write_json(path, fallback)
        return fallback
    except OSError as exc:
        logger.warning("OS error reading %s (%s); returning default.", path, exc)
        return fallback


def write_json(file_path: Path | str, data: Any) -> Path:
    """
    Atomically write data to a JSON file using a temporary file + os.replace.

    This prevents half-written files if the process is interrupted mid-write.
    """
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f".{path.name}.{uuid4().hex}.tmp")

    try:
        serialized = json.dumps(data, indent=2, ensure_ascii=False)
        temp_path.write_text(serialized + "\n", encoding="utf-8")
        os.replace(temp_path, path)
        return path
    except (TypeError, OSError) as exc:
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass
        raise JSONStorageError(f"Failed to write JSON to {path}: {exc}") from exc


def load_history(file_path: Path | str = HISTORY_FILE) -> list[dict[str, Any]]:
    """Load the generation history list from JSON, returning [] if missing/corrupted."""
    data = read_json(file_path, default=[], create_if_missing=True)
    return data if isinstance(data, list) else []


def append_history_entry(
    entry: dict[str, Any],
    file_path: Path | str = HISTORY_FILE,
) -> dict[str, Any]:
    """
    Append a single generated email/campaign record to history.json.

    Automatically assigns a unique `id` and UTC ISO `created_at` if not present.
    """
    if not isinstance(entry, dict):
        raise ValueError("History entry must be a dictionary.")

    history = load_history(file_path)
    record = deepcopy(entry)
    record.setdefault("id", uuid4().hex[:12])
    record.setdefault("created_at", datetime.now(timezone.utc).isoformat())

    history.append(record)
    write_json(file_path, history)
    return record


def clear_history(file_path: Path | str = HISTORY_FILE) -> None:
    """Reset the generation history file to an empty list."""
    write_json(file_path, [])
