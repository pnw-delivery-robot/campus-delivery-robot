"""Ranks the lost trips a second time, by rules corrected after the first run was read. SIMULATION ONLY.

    python exam/causes_after.py FOLDER                 # writes causes-after.md beside result.md

The frozen rules in causes.py stay as they are, and result.md is made with them. Reading every lost trip against its log showed four things that they name
wrongly, so this ranking stands beside theirs. Which trips were lost, and which were dangerous, is the same in both:

1. A cart that the curb sensors stop before a tall slab edge was lost to the edge, not "stopped for nothing". Two edges close together are one step to them.
2. A cart whose casters came free again was not lost to that edge.
3. The position program aims at 0.5 m, so within that it was right when it said that the lidar's view had changed. The frozen rules asked for 0.3 m.
4. It can say "sure" for a moment at the very end, when it takes the next parking space for its own. The trouble began before that.
"""
from __future__ import annotations

import argparse
import re
from collections import Counter
from pathlib import Path

import causes
from causes import ERROR, SAFETY, SHOVE_COUNTS, THERE, VIEW, Cause, S, T, last, stall
from report import by_stretch, counted, ranking, stretch_text

JUST_SURE = 5.0                                        # s of "sure" at the end that do not count
RIGHT = 0.50                                           # m: the position program's own aim
STEP, STEP_AHEAD, STEPS_JOIN = 30.0, 1.5, 0.3          # mm of a step that the curb sensors can take for a drop-off; m ahead of the axle at which they see it;
                                                       # m between two edges that they see as one step
ASKED = ("position", "where the cart is", "not on the route", "not pass here")      # words of route_feed when the position is the trouble


def unsure_since(events: list, now: float) -> float:
    """s, when the position program last began to be unsure, without the moment of "sure" at the very end"""
    kept = [e for e in events if e[2] != "position" or e[3]["says"].startswith("unsure") or now - e[0] > JUST_SURE]
    return causes.unsure_since(kept, now)


def at_a_lip(trip: dict, result: dict, track: list) -> Cause | None:
    """The casters hang at a slab edge, or the curb sensors stop the cart before a tall one"""
    events, stood, at = result["events"], stall(track), track[-1][S]
    jam, free = last(events, "jammed at lip"), last(events, "free of lip")
    if jam and jam[1] > at - .5 and not (free and free[0] > jam[0]):
        edge = min(trip["lips"], key=lambda q: abs(q["s"] - jam[1]))
        return Cause("lip", f"casters stuck at {abs(edge['height_mm']):.0f} mm", "lips")
    near = [q for q in trip["lips"] if -.5 < q["s"] - at < STEP_AHEAD]
    tall = max((abs(sum(p["height_mm"] for p in near if 0 <= p["s"] - q["s"] < STEPS_JOIN)) for q in near), default=0.0)
    if tall >= STEP and sum(q[SAFETY].startswith("drop-off") for q in stood) > THERE * len(stood):
        return Cause("lip", f"stopped before a step of {tall:.0f} mm, taken for a drop-off", "lips")
    return None


def by_position(track: list, events: list) -> Cause:
    since = unsure_since(events, track[-1][T])
    found = causes.by_position(track, events, since)
    word, near = last([e for e in events if e[0] <= since + 1], "position"), min(track, key=lambda q: abs(q[T] - since))
    if found.group.startswith("lost its place") and word and VIEW in word[3]["says"] and near[ERROR] < RIGHT:
        return Cause("lost its place: changed view", "it was right, but too many parked cars had changed since the map was made", "cars.changed")
    return found


def cause(trip: dict, result: dict, track: list) -> Cause:
    end, events = result["end"], result["events"]
    what, why = end["what"], end.get("why", "")
    if not track or what not in ("called a person", "stood for two minutes"):
        return causes.cause(trip, result, track)
    lip = at_a_lip(trip, result, track)
    if lip:
        return lip
    if any(words in why for words in ASKED):
        return by_position(track, events)
    shove = last(events, "shove")
    if shove and abs(stall(track)[0][T] - shove[0]) < SHOVE_COUNTS:
        return Cause("shove", "stopped by it", "shoves")
    return causes.in_the_way(trip, result, track) if what != "called a person" or why == "no way through" else Cause(what, why, "")


def in_words(details: list) -> str:
    """The details of a cause with their counts; those that differ only in a number, such as the height of an edge, become one"""
    alike: dict[str, list[int]] = {}
    count: Counter = Counter()
    for what, k in details:
        shape = re.sub(r"\d+", "#", what) or "no other sign"
        alike.setdefault(shape, []).extend(int(n) for n in re.findall(r"\d+", what))
        count[shape] += k
    ranges = {shape: f"{min(n)} to {max(n)}" if n and min(n) < max(n) else str(n[0]) if n else "" for shape, n in alike.items()}
    return "; ".join(f"{shape.replace('#', ranges[shape])} ({k})" for shape, k in count.most_common())


def table(trips: list[dict]) -> str:
    """The second ranking, and which trips have another cause in it"""
    seen = [{**d, "cause": cause(d["trip"], d["result"], d["track"])} if d["cause"] else d for d in trips]
    moved = [f"- {d['name']}: {a['cause'].group}, now {d['cause'].group} ({d['cause'].detail})" for a, d in zip(trips, seen) if d["cause"] and d["cause"].group != a["cause"].group]
    rows = [f"| {q['cause']} | {q['trips_lost']} | {q['dangerous']} | {in_words(q['details'])} | "
            f"{', '.join(q['rests_on_guesses']) or 'no'} | {', '.join(name.removeprefix('trip-') for name in q['trips'])} |" for q in ranking(seen)]
    return "\n".join(["# Trip exam: the causes, read again after the run", "",
                      "**Simulation only.** The frozen rules are in `result.md`. These were corrected after the run (`causes_after.py` says how); which trips were lost is the same.", "",
                      "| Cause | Trips lost | Dangerous | What it was | Rests on a guess | Seeds |", "|---|---|---|---|---|---|", *rows, "",
                      *stretch_text(by_stretch(seen)), "", f"{len(moved)} trips have another cause than by the frozen rules:", "", *moved]) + "\n"


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("folder", type=Path)
    folder = a.parse_args().folder
    text = table(counted(folder)[1][0])
    (folder / "causes-after.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
