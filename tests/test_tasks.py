import pytest

from aegis.tools.tasks import TaskStore


def test_tasks_can_be_added_listed_and_completed(tmp_path):
    tasks = TaskStore(tmp_path / "tasks.db")
    task = tasks.add("Submit the project report")

    assert task["title"] == "Submit the project report"
    assert task["status"] == "pending"
    assert [item["id"] for item in tasks.list()] == [task["id"]]

    completed = tasks.complete(task["id"])

    assert completed["status"] == "completed"
    assert completed["completed_at"] is not None
    assert tasks.list() == []
    assert tasks.list("completed")[0]["id"] == task["id"]
    assert tasks.list("all")[0]["id"] == task["id"]


def test_tasks_survive_store_reopen(tmp_path):
    db_path = tmp_path / "tasks.db"
    TaskStore(db_path).add("Review the benchmark")

    assert TaskStore(db_path).list()[0]["title"] == "Review the benchmark"


def test_task_store_rejects_empty_title_and_unknown_status(tmp_path):
    tasks = TaskStore(tmp_path / "tasks.db")

    with pytest.raises(ValueError, match="title must not be empty"):
        tasks.add("   ")
    with pytest.raises(ValueError, match="Status must be"):
        tasks.list("started")


def test_completing_missing_or_already_completed_task_returns_error(tmp_path):
    tasks = TaskStore(tmp_path / "tasks.db")

    with pytest.raises(ValueError, match="was not found"):
        tasks.complete(99)

    task = tasks.add("Send application")
    tasks.complete(task["id"])
    with pytest.raises(ValueError, match="was not found"):
        tasks.complete(task["id"])
