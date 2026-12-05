"""Akses data Multi Agent Account Manager (SQLite, tanpa dependensi)."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

AGENT_STATUSES = ("aktif", "sibuk", "istirahat", "nonaktif")
TASK_STATUSES = ("antre", "berjalan", "selesai", "gagal")
PRIORITIES = ("rendah", "normal", "tinggi", "darurat")

SCHEMA = """
CREATE TABLE IF NOT EXISTS agents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL DEFAULT '',
    provider TEXT NOT NULL DEFAULT '',
    model TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'aktif',
    credential_ref TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    agent_id INTEGER REFERENCES agents(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'antre',
    priority TEXT NOT NULL DEFAULT 'normal',
    due_date TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Manager:
    def __init__(self, db_path: str | Path = "manager.db"):
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    # ---------- util ----------
    def _log(self, message: str) -> None:
        self.conn.execute(
            "INSERT INTO activity (message, created_at) VALUES (?, ?)",
            (message, _now()),
        )

    @staticmethod
    def _check(value: str, allowed: tuple[str, ...], field: str) -> str:
        if value not in allowed:
            raise ValueError(f"{field} harus salah satu dari {allowed}, bukan {value!r}")
        return value

    # ---------- agents ----------
    def create_agent(self, data: dict) -> dict:
        name = (data.get("name") or "").strip()
        if not name:
            raise ValueError("name wajib diisi")
        status = self._check(data.get("status", "aktif"), AGENT_STATUSES, "status")
        now = _now()
        cur = self.conn.execute(
            """INSERT INTO agents
               (name, role, provider, model, status, credential_ref, notes,
                created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                name,
                data.get("role", ""),
                data.get("provider", ""),
                data.get("model", ""),
                status,
                data.get("credential_ref", ""),
                data.get("notes", ""),
                now,
                now,
            ),
        )
        self._log(f"Agent ditambah: {name}")
        self.conn.commit()
        return self.get_agent(cur.lastrowid)

    def get_agent(self, agent_id: int) -> dict | None:
        row = self.conn.execute(
            "SELECT * FROM agents WHERE id = ?", (agent_id,)
        ).fetchone()
        return dict(row) if row else None

    def list_agents(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM agents ORDER BY name"
        ).fetchall()
        return [dict(r) for r in rows]

    def update_agent(self, agent_id: int, data: dict) -> dict | None:
        agent = self.get_agent(agent_id)
        if agent is None:
            return None
        fields = ("name", "role", "provider", "model", "status",
                  "credential_ref", "notes")
        updates = {k: data[k] for k in fields if k in data}
        if "status" in updates:
            self._check(updates["status"], AGENT_STATUSES, "status")
        if not updates:
            return agent
        assignments = ", ".join(f"{k} = ?" for k in updates)
        self.conn.execute(
            f"UPDATE agents SET {assignments}, updated_at = ? WHERE id = ?",
            (*updates.values(), _now(), agent_id),
        )
        self._log(f"Agent diubah: {agent['name']}")
        self.conn.commit()
        return self.get_agent(agent_id)

    def delete_agent(self, agent_id: int) -> bool:
        agent = self.get_agent(agent_id)
        if agent is None:
            return False
        self.conn.execute("DELETE FROM agents WHERE id = ?", (agent_id,))
        self._log(f"Agent dihapus: {agent['name']}")
        self.conn.commit()
        return True

    # ---------- tasks ----------
    def create_task(self, data: dict) -> dict:
        title = (data.get("title") or "").strip()
        if not title:
            raise ValueError("title wajib diisi")
        status = self._check(data.get("status", "antre"), TASK_STATUSES, "status")
        priority = self._check(data.get("priority", "normal"), PRIORITIES, "priority")
        agent_id = data.get("agent_id")
        if agent_id is not None and self.get_agent(int(agent_id)) is None:
            raise ValueError(f"agent_id {agent_id} tidak ditemukan")
        now = _now()
        cur = self.conn.execute(
            """INSERT INTO tasks
               (title, description, agent_id, status, priority, due_date,
                created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                title,
                data.get("description", ""),
                agent_id,
                status,
                priority,
                data.get("due_date", ""),
                now,
                now,
            ),
        )
        self._log(f"Tugas dibuat: {title}")
        self.conn.commit()
        return self.get_task(cur.lastrowid)

    def get_task(self, task_id: int) -> dict | None:
        row = self.conn.execute(
            """SELECT t.*, a.name AS agent_name FROM tasks t
               LEFT JOIN agents a ON a.id = t.agent_id WHERE t.id = ?""",
            (task_id,),
        ).fetchone()
        return dict(row) if row else None

    def list_tasks(self) -> list[dict]:
        rows = self.conn.execute(
            """SELECT t.*, a.name AS agent_name FROM tasks t
               LEFT JOIN agents a ON a.id = t.agent_id
               ORDER BY t.created_at DESC, t.id DESC"""
        ).fetchall()
        return [dict(r) for r in rows]

    def update_task(self, task_id: int, data: dict) -> dict | None:
        task = self.get_task(task_id)
        if task is None:
            return None
        fields = ("title", "description", "agent_id", "status",
                  "priority", "due_date")
        updates = {k: data[k] for k in fields if k in data}
        if "status" in updates:
            self._check(updates["status"], TASK_STATUSES, "status")
        if "priority" in updates:
            self._check(updates["priority"], PRIORITIES, "priority")
        if updates.get("agent_id") is not None and \
                self.get_agent(int(updates["agent_id"])) is None:
            raise ValueError(f"agent_id {updates['agent_id']} tidak ditemukan")
        if not updates:
            return task
        assignments = ", ".join(f"{k} = ?" for k in updates)
        self.conn.execute(
            f"UPDATE tasks SET {assignments}, updated_at = ? WHERE id = ?",
            (*updates.values(), _now(), task_id),
        )
        self._log(f"Tugas diubah: {task['title']}")
        self.conn.commit()
        return self.get_task(task_id)

    def delete_task(self, task_id: int) -> bool:
        task = self.get_task(task_id)
        if task is None:
            return False
        self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self._log(f"Tugas dihapus: {task['title']}")
        self.conn.commit()
        return True

    # ---------- summary ----------
    def summary(self) -> dict:
        def counts(table: str, statuses: tuple[str, ...]) -> dict:
            result = {s: 0 for s in statuses}
            for row in self.conn.execute(
                f"SELECT status, COUNT(*) AS n FROM {table} GROUP BY status"
            ):
                result[row["status"]] = row["n"]
            return result

        activity = [
            dict(r) for r in self.conn.execute(
                "SELECT * FROM activity ORDER BY id DESC LIMIT 20"
            )
        ]
        return {
            "agents": counts("agents", AGENT_STATUSES),
            "tasks": counts("tasks", TASK_STATUSES),
            "total_agents": sum(counts("agents", AGENT_STATUSES).values()),
            "total_tasks": sum(counts("tasks", TASK_STATUSES).values()),
            "activity": activity,
        }
