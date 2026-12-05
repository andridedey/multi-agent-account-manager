"""Akses data Multi Agent Account Manager (SQLite, tanpa dependensi)."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

AGENT_STATUSES = ("aktif", "sibuk", "istirahat", "nonaktif")
TASK_STATUSES = ("antre", "berjalan", "selesai", "gagal")
PRIORITIES = ("rendah", "normal", "tinggi", "darurat")
PLATFORMS = ("instagram", "facebook", "tiktok", "youtube", "website", "lainnya")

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
CREATE TABLE IF NOT EXISTS content_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL DEFAULT '',
    posted_at TEXT NOT NULL DEFAULT '',
    views INTEGER NOT NULL DEFAULT 0,
    reach INTEGER NOT NULL DEFAULT 0,
    likes INTEGER NOT NULL DEFAULT 0,
    comments INTEGER NOT NULL DEFAULT 0,
    shares INTEGER NOT NULL DEFAULT 0,
    saves INTEGER NOT NULL DEFAULT 0,
    recorded_at TEXT NOT NULL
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


    # ---------- content metrics (analitik sah) ----------
    def add_metric(self, data: dict) -> dict:
        platform = self._check((data.get("platform") or "").lower(),
                               PLATFORMS, "platform")
        title = (data.get("title") or "").strip()
        if not title:
            raise ValueError("title wajib diisi")
        numbers = {}
        for field in ("views", "reach", "likes", "comments", "shares", "saves"):
            value = int(data.get(field) or 0)
            if value < 0:
                raise ValueError(f"{field} tidak boleh negatif")
            numbers[field] = value
        cur = self.conn.execute(
            """INSERT INTO content_metrics
               (platform, title, url, posted_at, views, reach, likes,
                comments, shares, saves, recorded_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (platform, title, data.get("url", ""), data.get("posted_at", ""),
             numbers["views"], numbers["reach"], numbers["likes"],
             numbers["comments"], numbers["shares"], numbers["saves"], _now()),
        )
        self._log(f"Metrik konten dicatat: {platform} - {title}")
        self.conn.commit()
        row = self.conn.execute(
            "SELECT * FROM content_metrics WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return dict(row)

    def list_metrics(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM content_metrics ORDER BY views DESC, id DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def analytics(self) -> dict:
        per_platform = [dict(r) for r in self.conn.execute(
            """SELECT platform, COUNT(*) AS posts, SUM(views) AS views,
                      SUM(reach) AS reach, SUM(likes) AS likes,
                      SUM(comments) AS comments, SUM(shares) AS shares,
                      SUM(saves) AS saves,
                      ROUND(AVG(views), 1) AS avg_views
               FROM content_metrics GROUP BY platform
               ORDER BY views DESC""")]
        top = [dict(r) for r in self.conn.execute(
            "SELECT * FROM content_metrics ORDER BY views DESC LIMIT 10")]
        # Jam posting terbaik dari posted_at format ISO (YYYY-MM-DDTHH:MM)
        hours: dict[int, list[int]] = {}
        for row in self.conn.execute(
                "SELECT posted_at, views FROM content_metrics "
                "WHERE length(posted_at) >= 13"):
            try:
                hour = int(row["posted_at"][11:13])
            except ValueError:
                continue
            hours.setdefault(hour, []).append(row["views"])
        best_hours = sorted(
            ({"hour": h, "posts": len(v),
              "avg_views": round(sum(v) / len(v), 1)}
             for h, v in hours.items()),
            key=lambda x: x["avg_views"], reverse=True)[:5]
        totals = dict(self.conn.execute(
            """SELECT COUNT(*) AS posts, COALESCE(SUM(views),0) AS views,
                      COALESCE(SUM(reach),0) AS reach,
                      COALESCE(SUM(likes),0) AS likes,
                      COALESCE(SUM(comments),0) AS comments,
                      COALESCE(SUM(shares),0) AS shares,
                      COALESCE(SUM(saves),0) AS saves
               FROM content_metrics""").fetchone())
        # Engagement rate = (likes+comments+shares+saves)/views
        totals["engagement_rate"] = (
            round(100 * (totals["likes"] + totals["comments"]
                         + totals["shares"] + totals["saves"])
                  / totals["views"], 2) if totals["views"] else 0)
        return {"totals": totals, "per_platform": per_platform,
                "top_content": top, "best_hours": best_hours}
