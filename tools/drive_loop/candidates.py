"""Turns a lost drive into a case for the simulator (exam/cases/FORMAT.md), and keeps a list of its own of those that fail again. SIMULATION ONLY.

    python tools/drive_loop/candidates.py keep FOUND.json AGAIN --list tools/drive_loop/cases     # after live.sh --cases FOUND.json --times 3 --out AGAIN

A simulated drive gives the exact stretch: same cart, same people, same edges. A real drive gives only what its log knows (where, how long, how far off); the
rest, such as the height of an edge, is a number of ours and the case says so. No list is ever edited: a longer one is a new file, learned_v2.json, so results stay
comparable. The frozen exam's own files are not touched.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import judge as j
import numpy as np
import small_log as sl
import yaml
from from_exam import track_of
from where import EXAM, place

sys.path.insert(0, str(EXAM))
import causes_after
import report
from trip import ROUTE
from trips import case_name
from trips import cases as cases_of

BEFORE, AFTER = 20.0, 15.0                             # m before and beyond the place, as in exam/quick.py
WHEELBASE_ISH = 0.4                                    # m the casters roll behind the axle, about
EDGE_MM, DROP_MM = 25.0, -40.0                         # heights nobody measured: one that holds the casters, one that the curb sensors take for a drop
ENOUGH, MOSTLY = 2, 0.5                                # a case is kept if it is lost again for its cause so many times, and in that share of its drives
SAME_PLACE, ALIKE = 5.0, 0.25                          # m between two losses, and how far their numbers may differ (mm of an edge, s of a gap), to be one case
MEANS = {j.DROP: (j.LIP, j.NOTHING)}                   # what the exam, which knows the truth, calls a cause that only a cart would name


def shape(detail: str) -> str:
    """The detail of a cause without its numbers"""
    return re.sub(r"\d+", "#", detail)


def case(name: str, words: str, seed: int, piece: tuple[float, float], given: dict, about: dict) -> dict:
    """about: cause, detail and lost_at_m, which the exam does not read and `keep` does"""
    return {"name": name, "words": words, "chance": "seen once", "basis": "assumed", "expect": "arrive", "seeds": [seed],
            "from_m": round(max(0.0, piece[0]), 1), "to_m": round(min(ROUTE, piece[1]), 1), "calm": True, "set": given, **about}


def _holds(plan: dict, whole: dict, cause) -> bool:
    """Is what the trip was lost to in the stretch at all? Only GPS trouble can have begun long before"""
    what = {j.LIED: "lies", j.GAP: "gaps"}.get(cause.group)
    return what is None or bool(plan["gps"][what]) or not whole["gps"][what]


def of_simulation(folder: Path, cause, at_m: float) -> dict:
    """The stretch of a simulated trip where it was lost, exactly as it stood. Needs the exam's own environment (exam/setup.sh)"""
    import quick                                       # noqa: PLC0415 - it loads ROS, which reading a drive does not need
    drive, usual = quick.whole(folder), quick.AT_ONCE
    plan = quick.piece(drive)
    try:
        while not _holds(plan, drive["trip"], cause) and quick.AT_ONCE < 1000:
            quick.AT_ONCE *= 2                         # look for its beginning farther back
            plan = quick.piece(drive)
    finally:
        quick.AT_ONCE = usual
    given = {k: v for k, v in plan.items() if k not in ("seed", "from_m", "to_m")}
    speed = yaml.safe_load((EXAM.parent / "params" / "cart.yaml").read_text(encoding="utf-8"))["drivetrain"]["service_speed"]
    tall = cause.group == j.LIP and report.too_tall({"speed": speed, "trip": {**plan, "lips": [q for q in plan["lips"] if abs(q["s"] - at_m) < 2]}})
    words = f"{cause.group}: {cause.detail or 'no other sign'}. From a simulated trip.{' No speed climbs this edge: only other casters or another line pass it.' if tall else ''}"
    about = {"cause": cause.group, "detail": cause.detail, "lost_at_m": at_m}
    return {**case(f"{short(cause.group)} {folder.name}", words, plan["seed"], (0, 0), given, about), "from_m": plan["from_m"], "to_m": plan["to_m"]}


def short(group: str) -> str:
    return re.sub(r"^lost its place: ", "", group).replace(",", "")


def _spell(log: dict, now: float) -> tuple[float, float] | None:
    """The last stretch without GPS before the trouble began: from, to"""
    began = j.unsure_since(log, now)
    return next(((a, b) for a, b, words in reversed(sl.spans(log, "gps")) if words == "none" and a <= began), None)


def _lie(log: dict, now: float) -> dict | None:
    """What a GPS that lied did, measured against the cart's own place: where it began, how long, how far, which way, how fast it grew"""
    rows = [q for q in j.fixed(log, log["rows"]) if q[sl.T] <= now and q[sl.GPS_X] is not None and q[sl.X] is not None]
    off = np.array([[q[sl.GPS_X] - q[sl.X], q[sl.GPS_Y] - q[sl.Y]] for q in rows])
    if len(rows) < 50:
        return None
    off = off - np.median(off[:max(25, len(rows) // 4)], 0)
    far = np.hypot(*off.T)
    top = int(far.argmax())
    if far[top] < .3:
        return None
    began = next((k for k in range(top, -1, -1) if far[k] < .15), 0)
    grown = next((k for k in range(began, top + 1) if far[k] > .8 * far[top]), top)
    at = place(log, rows[began][sl.T])
    growth = rows[grown][sl.T] - rows[began][sl.T]
    return None if at is None else {"at_m": at, "seconds": round(max(20.0, now - rows[began][sl.T] + 10), 1), "offset_m": round(float(far[top]), 2),
                                    "bearing_deg": round(math.degrees(math.atan2(off[top][1], off[top][0])) % 360, 0), "growth_s": round(growth, 1) if growth > 2 else 0.0}


def of_cart(log: dict, end: j.Ending, own: j.Reading, seed: int = 41) -> dict | None:
    """What the log of a real drive is enough for, or None"""
    at = place(log, end.t)
    if at is None:
        return None
    guess, given, start = "", {}, at
    if own.group == j.LIP:
        given, guess = {"lips": [{"s": round(at - WHEELBASE_ISH, 2), "height_mm": EDGE_MM, "skew_deg": 0.0, "side": "all"}]}, f"the edge's height is not known, {EDGE_MM:.0f} mm is tried"
    elif own.group == j.DROP:
        given, guess = {"lips": [{"s": round(at + .8, 2), "height_mm": DROP_MM, "skew_deg": 0.0, "side": "all"}]}, f"whether there was a step is not known, {-DROP_MM:.0f} mm down is tried"
    elif own.group == j.GAP and (gone := _spell(log, end.t)):
        start = place(log, gone[0]) or at
        given, guess = {"gps": {"gaps": [{"at_m": start, "seconds": round(gone[1] - gone[0], 1)}]}}, "place and length are measured"
    elif own.group == j.LIED and (lie := _lie(log, end.t)):
        start, given, guess = lie["at_m"], {"gps": {"lies": [lie]}}, "place, size and direction are measured, how long it would have lasted is not"
    elif own.group == j.CHANGED:
        given, guess = {"cars": {"changed": .9}}, "how many cars had changed is not known, 90 of 100 stalls are tried"
    elif own.group == j.NO_WAY:
        given, guess = {"things": [{"kind": "bin", "s": round(at + 1.0, 1), "side_m": 0.0, "turn_deg": 0.0}]}, "what stood there is not known, a bin in the middle is tried"
    if not given:
        return None
    unsure = f" The log cannot tell it from: {', '.join(own.maybe)}." if own.maybe else ""
    words = f"{own.group}: {own.detail or 'by the log'}. From the cart's own log; {guess}. The cart, its sensors and an empty walk are those of seed {seed}.{unsure}"
    return case(f"{short(own.group)} {log['name']}", words, seed, (start - BEFORE, at + AFTER), given, {"cause": own.group, "detail": own.detail, "lost_at_m": at})


# ---- the list

def newest(folder: Path) -> tuple[int, dict | None]:
    found = max(((int(m[1]), f) for f in folder.glob("learned_v*.json") if (m := re.fullmatch(r"learned_v(\d+)", f.stem))), default=None)
    return (found[0], json.loads(found[1].read_text(encoding="utf-8"))) if found else (0, None)


def as_text(listed: dict) -> str:
    """One case on a line, so that a new one is one new line in git"""
    head = json.dumps({k: v for k, v in listed.items() if k != "cases"})[:-1]
    return head + ', "cases": [\n' + ",\n".join(json.dumps(c) for c in listed["cases"]) + "\n]}\n"


def known(c: dict, cases: list[dict]) -> bool:
    """Is there a case like it: lost to the same cause, in the same way, at the same place?"""
    def numbers(q: dict) -> list[int]:
        return [int(n) for n in re.findall(r"\d+", q["detail"])]

    def alike(q: dict) -> bool:
        near = abs(q["lost_at_m"] - c["lost_at_m"]) < SAME_PLACE and all(abs(a - b) <= ALIKE * max(a, b) for a, b in zip(numbers(q), numbers(c)))
        return q["cause"] == c["cause"] and shape(q["detail"]) == shape(c["detail"]) and near
    return any(alike(q) for q in cases)


def drives_of(name: str, again: Path) -> list[Path]:
    """The folders of the drives of one case: each time it was driven, the second go where the computer spoiled the first"""
    out = {}
    for f in sorted(again.glob("*/result.json")):
        found = re.fullmatch(re.escape(name) + r"(\.\d+)?(\.again)?", f.parent.name)
        if found:
            out[found[1]] = f.parent                   # sorted: ".again" comes after the first go
    return list(out.values())


def failed_again(c: dict, name: str, trip: dict, again: Path) -> tuple[int, int, Counter]:
    """-> times it was lost for its own cause, times it was driven, what it was lost to otherwise"""
    same, n, other = 0, 0, Counter()
    for folder in drives_of(name, again):
        given, r = (json.loads((folder / file).read_text(encoding="utf-8")) for file in ("given.json", "result.json"))
        if given != json.loads(json.dumps(trip)):
            raise SystemExit(f"{folder} is a drive of another case of that name")
        if r["harness_fault"] or not r["end"]:
            continue
        n += 1
        if r["end"]["kind"] != "pass":
            cause = causes_after.cause(given, r, track_of(folder))
            if cause.group in MEANS.get(c["cause"], (c["cause"],)):
                same += 1
            else:
                other[cause.group] += 1
    return same, n, other


def keep(found: Path, again: Path, folder: Path) -> str:
    """Writes the next version of the list with the cases that failed again. -> what to print"""
    listed, trips = cases_of(found)
    version, old = newest(folder)
    cases, told = list(old["cases"]) if old else [], []
    if not any(drives_of(name, again) for name in trips):
        raise SystemExit(f"{again} holds no drive of any case in {found}")
    for c in listed["cases"]:
        name = case_name(listed, c, c["seeds"][0])
        same, n, other = failed_again(c, name, trips[name], again)
        there = known(c, cases)
        told.append(f"{c['name']}: lost {same} of {n} times for the same cause" + (f", else to {dict(other)}" if other else "") + ("; there is one like it already" if there else ""))
        if same >= ENOUGH and same >= MOSTLY * n and not there:
            cases.append({**c, "chance": f"failed {same} of {n} times when it was driven again"})
    if len(cases) > len(old["cases"] if old else []):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"learned_v{version + 1}.json").write_text(as_text({"name": "learned", "version": version + 1, "cases": cases}), encoding="utf-8")
        told.append(f"written: learned_v{version + 1}.json with {len(cases)} cases")
    else:
        told.append("no new case; the list stays as it is")
    return "\n".join(told)


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("do", choices=("keep",))
    a.add_argument("found", type=Path)
    a.add_argument("again", type=Path)
    a.add_argument("--list", type=Path, default=Path(__file__).with_name("cases"))
    args = a.parse_args()
    print(keep(args.found, args.again, args.list))


if __name__ == "__main__":
    main()
