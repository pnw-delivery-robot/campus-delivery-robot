"""Offline tests: storage, rendering and the slash-command definitions. No Discord connection needed."""
import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import render  # noqa: E402
from goals_store import GoalError, GoalStore  # noqa: E402

SEED = Path(__file__).resolve().parents[2] / "goals" / "research_goals.yaml"
TODAY = dt.date(2026, 12, 9)


@pytest.fixture
def store(tmp_path):
    return GoalStore(tmp_path / "g.db")


def test_add_edit_status_delete_restore(store):
    g = store.add("Pick a wheel", "jih", team="Mechatronics", owner="Ian", due="2026-12-12")
    assert g.id == "G-1" and g.status == "todo"
    g, changed = store.edit(g.id, "jih", title="Pick a 150 mm wheel", due="2026-12-15", team=None)
    assert changed == ["title", "due"] and g.due == "2026-12-15"
    g = store.set_status("g-1", "In Progress", "ian")          # case and spacing tolerated
    assert g.status == "in_progress"
    store.delete(g.id, "jih")
    with pytest.raises(GoalError):
        store.get(g.id)
    assert store.restore(g.id, "jih").title == "Pick a 150 mm wheel"
    actions = [r["action"] for r in store.history(g.id)]
    assert actions[0] == "restored" and "created" in actions


def test_validation(store):
    with pytest.raises(GoalError):
        store.add("", "jih")
    with pytest.raises(GoalError):
        store.add("x", "jih", due="12/12/2026")
    g = store.add("x", "jih")
    with pytest.raises(GoalError):
        store.set_status(g.id, "finished", "jih")
    with pytest.raises(GoalError):
        store.edit(g.id, "jih", status="done")                  # status only via set_status
    with pytest.raises(GoalError):
        store.add("y", "jih", goal_id="G-1")                    # duplicate id


def test_ids_never_reused(store):
    a = store.add("a", "jih")
    store.delete(a.id, "jih")
    b = store.add("b", "jih")
    assert b.id != a.id


def test_import_seed_file(store):
    added, skipped = store.import_yaml(SEED, "jih")
    assert len(added) >= 10 and not skipped
    assert {"RG-A1", "RG-D1", "RG-E1", "RG-R1"} <= set(added)
    g = store.get("rg-a1")
    assert g.team == "Mechanical" and g.owner == "Adrian" and g.due == "2026-12-12"
    assert g.find.startswith("- ") and "ntrs.nasa.gov" in g.sources
    added2, skipped2 = store.import_yaml(SEED, "jih")           # idempotent
    assert not added2 and len(skipped2) == len(added)


def test_assign_and_mine(store):
    g = store.add("a", "jih")
    store.assign(g.id, "jih", 111, "Ian")
    store.assign(g.id, "jih", 222, "Hunter")
    assert store.get(g.id).owner_ids == [111, 222]
    assert [x.id for x in store.list(owner_id=111)] == [g.id]
    store.assign(g.id, "jih", 111, "Ian", remove=True)
    assert store.get(g.id).owner_ids == [222]


def test_board_and_digest(store):
    store.import_yaml(SEED, "jih")
    store.set_status("RG-A5", "done", "adrian")
    store.set_status("RG-D6", "blocked", "hunter")
    goals = store.list()
    sections = dict(render.board(goals, TODAY))
    assert any(k.startswith("Mechanical") for k in sections)
    mech = next(v for k, v in sections.items() if k.startswith("Mechanical"))
    assert "RG-A5" not in mech and "1 done" in mech              # done goals collapse to a count
    assert all(len(v) <= 1024 for v in sections.values())      # Discord field limit
    text = render.digest(store.list(include_done=False), TODAY)
    assert "Overdue" in text and "RG-R1" in text               # due 2026-12-10 -> due soon on Dec 9
    assert "Blocked" in text and "RG-D6" in text
    assert "overdue" in render.summary_counts(goals, TODAY)


def test_export_roundtrip(store, tmp_path):
    store.import_yaml(SEED, "jih")
    out = tmp_path / "e.yaml"
    out.write_text(store.export_yaml())
    other = GoalStore(tmp_path / "o.db")
    added, _ = other.import_yaml(out, "jih")
    assert len(added) == len(store.list())


def test_slash_commands_build():
    """The command tree serializes the way Discord will receive it (names, options, limits)."""
    import bot
    payload = bot.goal_group.to_dict(bot.bot.tree)
    names = {c["name"] for c in payload["options"]}
    assert names == {"add", "edit", "status", "note", "assign", "list", "mine", "show", "delete",
                     "restore", "import", "export", "board", "history"}
    for c in payload["options"]:
        assert len(c["description"]) <= 100
        for o in c.get("options", []):
            assert len(o["name"]) <= 32 and len(o.get("description", "")) <= 100
    status = next(c for c in payload["options"] if c["name"] == "status")
    assert [ch["value"] for ch in next(o for o in status["options"] if o["name"] == "status")["choices"]] == \
        ["todo", "in_progress", "blocked", "done"]
    btn = bot.StatusButton("RG-A1", "done")
    assert btn.item.custom_id == "goal:RG-A1:done"
    assert bot.StatusButton.__discord_ui_compiled_template__.fullmatch("goal:RG-A1:in_progress")
