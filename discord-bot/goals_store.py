"""Goal storage for the team bot. Plain SQLite, no Discord imports, so it can be tested offline.

A goal has: id (RG-A1 style, or G-12 for new ones), title, team, owner (free text), owner_ids (Discord user
ids, comma separated), status, due (YYYY-MM-DD), why, find (bullet text), done_when, sources, thread_id,
created_by, created_at, updated_at. Every change is kept in the history table.
"""
from __future__ import annotations

import datetime as dt
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

import yaml

STATUSES = ("todo", "in_progress", "blocked", "done")
STATUS_LABEL = {"todo": "To do", "in_progress": "In progress", "blocked": "Blocked", "done": "Done"}
EDITABLE = ("title", "team", "owner", "due", "why", "find", "done_when", "sources")

SCHEMA = """
CREATE TABLE IF NOT EXISTS goals (
  id TEXT PRIMARY KEY, title TEXT NOT NULL, team TEXT DEFAULT '', owner TEXT DEFAULT '',
  owner_ids TEXT DEFAULT '', status TEXT DEFAULT 'todo', due TEXT DEFAULT '', why TEXT DEFAULT '',
  find TEXT DEFAULT '', done_when TEXT DEFAULT '', sources TEXT DEFAULT '', thread_id INTEGER,
  created_by TEXT DEFAULT '', created_at TEXT, updated_at TEXT, deleted INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS history (
  n INTEGER PRIMARY KEY AUTOINCREMENT, goal_id TEXT, at TEXT, who TEXT, action TEXT, detail TEXT
);
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
"""


class GoalError(ValueError):
    """A user-facing problem: bad id, bad status, bad date."""


@dataclass
class Goal:
    id: str
    title: str
    team: str = ""
    owner: str = ""
    owner_ids: list[int] = field(default_factory=list)
    status: str = "todo"
    due: str = ""
    why: str = ""
    find: str = ""
    done_when: str = ""
    sources: str = ""
    thread_id: int | None = None
    created_by: str = ""
    created_at: str = ""
    updated_at: str = ""

    def is_overdue(self, today: dt.date) -> bool:
        return bool(self.due) and self.status != "done" and dt.date.fromisoformat(self.due) < today

    def days_left(self, today: dt.date) -> int | None:
        return (dt.date.fromisoformat(self.due) - today).days if self.due else None


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def check_date(value: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    try:
        return dt.date.fromisoformat(value).isoformat()
    except ValueError as e:
        raise GoalError(f"Due date must look like 2026-12-12, got '{value}'.") from e


class GoalStore:
    def __init__(self, path: str | Path):
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.db.commit()

    # ---------------------------------------------------------------- reading
    def _row(self, r: sqlite3.Row) -> Goal:
        ids = [int(x) for x in (r["owner_ids"] or "").split(",") if x.strip()]
        return Goal(id=r["id"], title=r["title"], team=r["team"], owner=r["owner"], owner_ids=ids,
                    status=r["status"], due=r["due"], why=r["why"], find=r["find"], done_when=r["done_when"],
                    sources=r["sources"], thread_id=r["thread_id"], created_by=r["created_by"],
                    created_at=r["created_at"], updated_at=r["updated_at"])

    def get(self, goal_id: str) -> Goal:
        r = self.db.execute("SELECT * FROM goals WHERE id = ? COLLATE NOCASE AND deleted = 0",
                            (goal_id.strip(),)).fetchone()
        if r is None:
            raise GoalError(f"No goal with id {goal_id}. Use /goal list to see ids.")
        return self._row(r)

    def list(self, status: str | None = None, team: str | None = None, owner_id: int | None = None,
             include_done: bool = True) -> list[Goal]:
        rows = self.db.execute("SELECT * FROM goals WHERE deleted = 0").fetchall()
        goals = [self._row(r) for r in rows]
        if status:
            goals = [g for g in goals if g.status == status]
        elif not include_done:
            goals = [g for g in goals if g.status != "done"]
        if team:
            goals = [g for g in goals if g.team.lower() == team.lower()]
        if owner_id:
            goals = [g for g in goals if owner_id in g.owner_ids]
        order = {s: i for i, s in enumerate(("blocked", "in_progress", "todo", "done"))}
        return sorted(goals, key=lambda g: (order.get(g.status, 9), g.due or "9999", g.id))

    def teams(self) -> list[str]:
        return sorted({g.team for g in self.list() if g.team})

    def history(self, goal_id: str, limit: int = 20) -> list[sqlite3.Row]:
        return self.db.execute("SELECT * FROM history WHERE goal_id = ? COLLATE NOCASE ORDER BY n DESC LIMIT ?",
                               (goal_id, limit)).fetchall()

    # ---------------------------------------------------------------- writing
    def _log(self, goal_id: str, who: str, action: str, detail: str = "") -> None:
        self.db.execute("INSERT INTO history (goal_id, at, who, action, detail) VALUES (?, ?, ?, ?, ?)",
                        (goal_id, _now(), who, action, detail))

    def _next_id(self) -> str:
        n = int((self.db.execute("SELECT v FROM meta WHERE k = 'next'").fetchone() or ["1"])[0])
        while self.db.execute("SELECT 1 FROM goals WHERE id = ?", (f"G-{n}",)).fetchone():
            n += 1
        self.db.execute("INSERT OR REPLACE INTO meta (k, v) VALUES ('next', ?)", (str(n + 1),))
        return f"G-{n}"

    def add(self, title: str, who: str, team: str = "", owner: str = "", owner_ids: list[int] | None = None,
            due: str = "", why: str = "", find: str = "", done_when: str = "", sources: str = "",
            goal_id: str | None = None) -> Goal:
        title = (title or "").strip()
        if not title:
            raise GoalError("A goal needs a title.")
        due = check_date(due)
        gid = (goal_id or "").strip() or self._next_id()
        if self.db.execute("SELECT 1 FROM goals WHERE id = ? COLLATE NOCASE AND deleted = 0", (gid,)).fetchone():
            raise GoalError(f"Goal {gid} already exists.")
        self.db.execute("DELETE FROM goals WHERE id = ? COLLATE NOCASE AND deleted = 1", (gid,))
        now = _now()
        self.db.execute(
            "INSERT INTO goals (id, title, team, owner, owner_ids, status, due, why, find, done_when, sources,"
            " created_by, created_at, updated_at) VALUES (?, ?, ?, ?, ?, 'todo', ?, ?, ?, ?, ?, ?, ?, ?)",
            (gid, title, team.strip(), owner.strip(), ",".join(str(i) for i in owner_ids or []), due, why.strip(),
             find.strip(), done_when.strip(), sources.strip(), who, now, now))
        self._log(gid, who, "created", title)
        self.db.commit()
        return self.get(gid)

    def edit(self, goal_id: str, who: str, **changes: str) -> tuple[Goal, list[str]]:
        g = self.get(goal_id)
        done = []
        for key, value in changes.items():
            if value is None:
                continue
            if key not in EDITABLE:
                raise GoalError(f"Can't edit '{key}'.")
            value = check_date(value) if key == "due" else value.strip()
            if key == "title" and not value:
                raise GoalError("Title can't be empty.")
            if getattr(g, key) != value:
                self.db.execute(f"UPDATE goals SET {key} = ?, updated_at = ? WHERE id = ?", (value, _now(), g.id))
                self._log(g.id, who, f"edited {key}", value[:300])
                done.append(key)
        self.db.commit()
        return self.get(g.id), done

    def set_status(self, goal_id: str, status: str, who: str, note: str = "") -> Goal:
        status = status.strip().lower().replace(" ", "_")
        if status not in STATUSES:
            raise GoalError(f"Status must be one of: {', '.join(STATUSES)}.")
        g = self.get(goal_id)
        self.db.execute("UPDATE goals SET status = ?, updated_at = ? WHERE id = ?", (status, _now(), g.id))
        self._log(g.id, who, f"status {g.status} -> {status}", note)
        self.db.commit()
        return self.get(g.id)

    def assign(self, goal_id: str, who: str, user_id: int, name: str, remove: bool = False) -> Goal:
        g = self.get(goal_id)
        ids = [i for i in g.owner_ids if i != user_id] if remove else sorted(set(g.owner_ids) | {user_id})
        self.db.execute("UPDATE goals SET owner_ids = ?, updated_at = ? WHERE id = ?",
                        (",".join(map(str, ids)), _now(), g.id))
        self._log(g.id, who, "unassigned" if remove else "assigned", name)
        self.db.commit()
        return self.get(g.id)

    def note(self, goal_id: str, who: str, text: str) -> Goal:
        g = self.get(goal_id)
        if not text.strip():
            raise GoalError("The note is empty.")
        self.db.execute("UPDATE goals SET updated_at = ? WHERE id = ?", (_now(), g.id))
        self._log(g.id, who, "note", text.strip()[:1500])
        self.db.commit()
        return g

    def set_thread(self, goal_id: str, thread_id: int) -> None:
        self.db.execute("UPDATE goals SET thread_id = ? WHERE id = ?", (thread_id, goal_id))
        self.db.commit()

    def delete(self, goal_id: str, who: str) -> Goal:
        g = self.get(goal_id)
        self.db.execute("UPDATE goals SET deleted = 1, updated_at = ? WHERE id = ?", (_now(), g.id))
        self._log(g.id, who, "deleted", g.title)
        self.db.commit()
        return g

    def restore(self, goal_id: str, who: str) -> Goal:
        r = self.db.execute("SELECT id FROM goals WHERE id = ? COLLATE NOCASE AND deleted = 1", (goal_id,)).fetchone()
        if r is None:
            raise GoalError(f"No deleted goal with id {goal_id}.")
        self.db.execute("UPDATE goals SET deleted = 0, updated_at = ? WHERE id = ?", (_now(), r["id"]))
        self._log(r["id"], who, "restored")
        self.db.commit()
        return self.get(r["id"])

    def import_yaml(self, path: str | Path, who: str) -> tuple[list[str], list[str]]:
        """Add goals from a YAML file. Existing ids are skipped, never overwritten."""
        data = yaml.safe_load(Path(path).read_text())
        added, skipped = [], []
        for item in data.get("goals", []):
            gid = item["id"]
            try:
                self.get(gid)
                skipped.append(gid)
                continue
            except GoalError:
                pass
            find = item.get("find") or []
            sources = item.get("sources") or []
            self.add(title=item["title"], who=who, team=item.get("team", ""), owner=item.get("owner", ""),
                     due=str(item.get("due", "") or ""), why=item.get("why", ""),
                     find="\n".join(f"- {f}" for f in find) if isinstance(find, list) else str(find),
                     done_when=item.get("done_when", ""),
                     sources="\n".join(sources) if isinstance(sources, list) else str(sources), goal_id=gid)
            added.append(gid)
        return added, skipped

    def export_yaml(self) -> str:
        out = []
        for g in self.list():
            out.append({k: v for k, v in {
                "id": g.id, "title": g.title, "team": g.team, "owner": g.owner, "status": g.status,
                "due": g.due, "why": g.why, "find": g.find, "done_when": g.done_when, "sources": g.sources,
            }.items() if v})
        return yaml.safe_dump({"goals": out}, sort_keys=False, allow_unicode=True)
