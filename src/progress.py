"""Local JSON progress storage (no database).

Stores ONLY quiz scores and completed study-plan tasks. It never stores the
mentor chat history. Writes are atomic so a crash cannot leave a half-written
file behind.
"""

from __future__ import annotations

import datetime
import json
import os
import shutil
import tempfile
from pathlib import Path

from src import config

SCHEMA_VERSION = 1


def _now() -> str:
    """Current UTC time as an ISO-8601 string ending in 'Z'."""
    moment = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    return moment.isoformat().replace("+00:00", "Z")


def _empty() -> dict:
    return {"version": SCHEMA_VERSION, "quiz_results": [], "completed_tasks": []}


def _resolve_path(path) -> Path:
    return Path(path) if path is not None else Path(config.PROGRESS_FILE)


def _backup_corrupt(path: Path) -> None:
    """Keep a copy of a broken file before starting fresh."""
    try:
        shutil.copy2(path, path.with_name(path.name + ".corrupt"))
    except OSError:
        # Backing up is best-effort; never let it stop the app.
        pass


def load(path=None) -> dict:
    """Read progress from disk, recovering safely from a missing/broken file."""
    file_path = _resolve_path(path)

    if not file_path.exists():
        return _empty()

    try:
        with file_path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        if not isinstance(data, dict):
            raise ValueError("progress file must contain a JSON object")
    except (json.JSONDecodeError, ValueError, OSError):
        _backup_corrupt(file_path)
        return _empty()

    # Fill in anything missing so old/partial files keep working.
    data.setdefault("version", SCHEMA_VERSION)
    data.setdefault("quiz_results", [])
    data.setdefault("completed_tasks", [])
    return data


def save(data: dict, path=None) -> None:
    """Write progress atomically (temp file, then replace)."""
    file_path = _resolve_path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    descriptor, temp_name = tempfile.mkstemp(
        dir=str(file_path.parent), prefix="progress-", suffix=".tmp"
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
        os.replace(temp_name, file_path)
    finally:
        if os.path.exists(temp_name):
            os.remove(temp_name)


def save_quiz_result(topic: str, score: int, total: int, path=None) -> dict:
    """Append a quiz result and return the updated data."""
    data = load(path)
    data["quiz_results"].append(
        {"topic": topic, "score": score, "total": total, "timestamp": _now()}
    )
    save(data, path)
    return data


def mark_task_complete(
    plan_id: str, task_id: str, path=None, title: str | None = None
) -> dict:
    """Record a completed task once (duplicates are ignored).

    ``title`` is optional but recommended so the Progress view can show a
    readable task name instead of an internal id.
    """
    data = load(path)
    for item in data["completed_tasks"]:
        if item.get("plan_id") == plan_id and item.get("task_id") == task_id:
            return data

    data["completed_tasks"].append(
        {
            "plan_id": plan_id,
            "task_id": task_id,
            "title": title or "",
            "completed_at": _now(),
        }
    )
    save(data, path)
    return data