"""Progress JSON store tests using a temporary directory. Offline only."""

from src import progress

EMPTY = {"version": 1, "quiz_results": [], "completed_tasks": []}


def test_missing_file_returns_empty(tmp_path):
    assert progress.load(tmp_path / "progress.json") == EMPTY


def test_save_quiz_result_persists(tmp_path):
    path = tmp_path / "progress.json"
    progress.save_quiz_result("Fractions", 4, 5, path)
    data = progress.load(path)
    assert len(data["quiz_results"]) == 1
    assert data["quiz_results"][0]["score"] == 4
    assert data["quiz_results"][0]["total"] == 5


def test_mark_task_complete_is_idempotent(tmp_path):
    path = tmp_path / "progress.json"
    progress.mark_task_complete("p1", "t1", path)
    progress.mark_task_complete("p1", "t1", path)
    data = progress.load(path)
    assert len(data["completed_tasks"]) == 1


def test_completed_task_stores_readable_title(tmp_path):
    path = tmp_path / "progress.json"
    progress.mark_task_complete("p1", "t1", path, title="Read chapter 1")
    row = progress.load(path)["completed_tasks"][0]
    assert row["title"] == "Read chapter 1"


def test_only_quiz_and_task_keys_are_stored(tmp_path):
    path = tmp_path / "progress.json"
    progress.save_quiz_result("x", 1, 1, path)
    data = progress.load(path)
    assert set(data.keys()) == {"version", "quiz_results", "completed_tasks"}


def test_corrupt_file_is_backed_up_and_reset(tmp_path):
    path = tmp_path / "progress.json"
    path.write_text("{not valid json", encoding="utf-8")
    data = progress.load(path)
    assert data == EMPTY
    assert (tmp_path / "progress.json.corrupt").exists()


def test_atomic_save_leaves_no_temp_files(tmp_path):
    path = tmp_path / "progress.json"
    progress.save_quiz_result("x", 1, 1, path)
    assert list(tmp_path.glob("progress-*.tmp")) == []


def test_timestamp_is_iso_utc(tmp_path):
    path = tmp_path / "progress.json"
    progress.save_quiz_result("x", 2, 3, path)
    row = progress.load(path)["quiz_results"][0]
    assert row["timestamp"].endswith("Z")