import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class TaskStore:
    """Small SQLite store for tasks created through Aegis tools."""

    def __init__(self, db_path: str | Path = "data/aegis_tasks.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP
                )
                """
            )

    @staticmethod
    def _as_dict(row: sqlite3.Row) -> dict:
        return dict(row)

    def add(self, title: str) -> dict:
        title = title.strip()
        if not title:
            raise ValueError("Task title must not be empty")

        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO tasks (title) VALUES (?)",
                (title,),
            )
            row = connection.execute(
                "SELECT * FROM tasks WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
        return self._as_dict(row)

    def list(self, status: str = "pending") -> list[dict]:
        if status not in {"pending", "completed", "all"}:
            raise ValueError("Status must be pending, completed or all")

        with self._connect() as connection:
            if status == "all":
                rows = connection.execute(
                    "SELECT * FROM tasks ORDER BY id ASC"
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT * FROM tasks WHERE status = ? ORDER BY id ASC",
                    (status,),
                ).fetchall()
        return [self._as_dict(row) for row in rows]

    def complete(self, task_id: int) -> dict:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE tasks
                SET status = 'completed', completed_at = CURRENT_TIMESTAMP
                WHERE id = ? AND status = 'pending'
                """,
                (task_id,),
            )
            if cursor.rowcount == 0:
                raise ValueError(f"Pending task {task_id} was not found")
            row = connection.execute(
                "SELECT * FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
        return self._as_dict(row)
