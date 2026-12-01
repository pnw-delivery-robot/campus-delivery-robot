"""Turn goals into the text the bot posts. No Discord imports, so it can be tested offline."""
from __future__ import annotations

import datetime as dt

from goals_store import STATUS_LABEL, Goal

ICON = {"todo": "⬜", "in_progress": "🟦", "blocked": "🟥", "done": "✅"}
DISCORD_FIELD_LIMIT = 1024
DISCORD_DESC_LIMIT = 4096


def clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def owner_text(g: Goal) -> str:
    mentions = " ".join(f"<@{i}>" for i in g.owner_ids)
    if mentions and g.owner:
        return f"{g.owner} ({mentions})"
    return mentions or g.owner or "unassigned"


def due_text(g: Goal, today: dt.date) -> str:
    if not g.due:
        return "no due date"
    days = g.days_left(today)
    if g.status == "done":
        return f"due {g.due}"
    if days < 0:
        return f"**overdue {-days}d** ({g.due})"
    if days == 0:
        return f"**due today** ({g.due})"
    return f"due {g.due} ({days}d)"


def one_line(g: Goal, today: dt.date) -> str:
    return f"{ICON.get(g.status, '•')} **{g.id}** {g.title} · {owner_text(g)} · {due_text(g, today)}"


def board(goals: list[Goal], today: dt.date) -> list[tuple[str, str]]:
    """The live board: one (title, body) section per team. Done goals collapse to a count."""
    by_team: dict[str, list[Goal]] = {}
    for g in goals:
        by_team.setdefault(g.team or "No team", []).append(g)
    sections = []
    for team in sorted(by_team):
        gs = by_team[team]
        open_goals = [g for g in gs if g.status != "done"]
        done = len(gs) - len(open_goals)
        lines = [one_line(g, today) for g in open_goals] or ["Nothing open."]
        if done:
            lines.append(f"✅ {done} done")
        sections.append((f"{team} · {len(open_goals)} open", clip("\n".join(lines), DISCORD_FIELD_LIMIT)))
    return sections


def summary_counts(goals: list[Goal], today: dt.date) -> str:
    c = {s: sum(1 for g in goals if g.status == s) for s in STATUS_LABEL}
    overdue = sum(1 for g in goals if g.is_overdue(today))
    parts = [f"{ICON[s]} {c[s]} {STATUS_LABEL[s].lower()}" for s in ("in_progress", "todo", "blocked", "done")]
    if overdue:
        parts.append(f"⏰ {overdue} overdue")
    return " · ".join(parts)


def detail(g: Goal, today: dt.date) -> list[tuple[str, str]]:
    """Fields for one goal's card."""
    fields = [("Status", f"{ICON.get(g.status, '')} {STATUS_LABEL.get(g.status, g.status)}"),
              ("Owner", owner_text(g)), ("Due", due_text(g, today))]
    if g.team:
        fields.append(("Team", g.team))
    for name, value in (("Why", g.why), ("What to find", g.find), ("Done when", g.done_when), ("Starting points", g.sources)):
        if value:
            fields.append((name, clip(value, DISCORD_FIELD_LIMIT)))
    return fields


def digest(goals: list[Goal], today: dt.date, horizon_days: int = 3) -> str | None:
    """Daily nudge: overdue and due-soon goals. None when there is nothing to say."""
    overdue = [g for g in goals if g.is_overdue(today)]
    soon = [g for g in goals if g.status != "done" and g.due and 0 <= g.days_left(today) <= horizon_days]
    blocked = [g for g in goals if g.status == "blocked"]
    if not (overdue or soon or blocked):
        return None
    out = [f"**Goals check, {today.isoformat()}**"]
    for label, gs in (("Overdue", overdue), (f"Due in the next {horizon_days} days", soon), ("Blocked", blocked)):
        if gs:
            out.append(f"__{label}__")
            out += [one_line(g, today) for g in gs]
    return clip("\n".join(out), 2000)
