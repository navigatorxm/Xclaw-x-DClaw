"""
XClaw Memory — persistent task/session/execution storage using SQLite.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class Memory:
    """
    Lightweight persistent memory for XClaw sessions, tasks, and executions.
    Uses SQLite for zero-dependency persistence.
    """

    def __init__(self, db_path: str = "memory/xclaw.db", context_path: str = "memory/context.md") -> None:
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._db_path      = db_path
        self._context_path = Path(context_path)
        self._context_path.parent.mkdir(parents=True, exist_ok=True)
        if not self._context_path.exists():
            self._context_path.write_text("# XClaw Context\n")
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS messages (
                    id          TEXT PRIMARY KEY,
                    session_id  TEXT NOT NULL,
                    role        TEXT NOT NULL,
                    content     TEXT NOT NULL,
                    created_at  TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS tasks (
                    id          TEXT PRIMARY KEY,
                    session_id  TEXT NOT NULL,
                    title       TEXT NOT NULL,
                    status      TEXT NOT NULL DEFAULT 'todo',
                    priority    TEXT NOT NULL DEFAULT 'medium',
                    created_at  TEXT NOT NULL,
                    updated_at  TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS executions (
                    id          TEXT PRIMARY KEY,
                    session_id  TEXT NOT NULL,
                    summary     TEXT NOT NULL,
                    results     TEXT NOT NULL,
                    executed_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id);
                CREATE INDEX IF NOT EXISTS idx_tasks_session    ON tasks(session_id);
                CREATE INDEX IF NOT EXISTS idx_execs_session    ON executions(session_id);
            """)

    # ── Messages ──────────────────────────────────────────────────────────────

    def add_message(self, session_id: str, role: str, content: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO messages VALUES (?,?,?,?,?)",
                (uuid.uuid4().hex, session_id, role, content, _now()),
            )

    def get_recent_messages(self, session_id: str, limit: int = 10) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT role, content FROM messages WHERE session_id=? ORDER BY created_at DESC LIMIT ?",
                (session_id, limit),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    # ── Tasks ─────────────────────────────────────────────────────────────────

    def add_task(self, session_id: str, title: str, priority: str = "medium") -> str:
        task_id = uuid.uuid4().hex[:8]
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO tasks VALUES (?,?,?,?,?,?,?)",
                (task_id, session_id, title, "todo", priority, _now(), _now()),
            )
        return task_id

    def update_task_status(self, task_id: str, status: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE tasks SET status=?, updated_at=? WHERE id=?",
                (status, _now(), task_id),
            )

    def get_tasks(self, session_id: str) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM tasks WHERE session_id=? ORDER BY created_at DESC",
                (session_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_all_tasks(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM tasks ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]

    # ── Executions ────────────────────────────────────────────────────────────

    def save_execution(self, session_id: str, summary: str, results: list[str]) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO executions VALUES (?,?,?,?,?)",
                (uuid.uuid4().hex, session_id, summary[:200], json.dumps(results), _now()),
            )

    def get_executions(self, session_id: str, limit: int = 10) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM executions WHERE session_id=? ORDER BY executed_at DESC LIMIT ?",
                (session_id, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    # ── Context ───────────────────────────────────────────────────────────────

    def get_context(self) -> str:
        return self._context_path.read_text()

    def append_context(self, text: str) -> None:
        with open(self._context_path, "a") as f:
            f.write(f"\n{text}\n")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
