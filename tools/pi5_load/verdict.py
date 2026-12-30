"""Holds one run against limits.yaml.    python verdict.py OUT"""
from __future__ import annotations

import bisect
import json
import math
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

LIMITS = Path(__file__).with_name("limits.yaml")
WALL = 0.5                                             # m: a planted obstacle stands at 0.40
ANSWER = 1.0                                           # s: a planted obstacle that has not stopped the cart by then was missed
HELPERS = ("player.py", "watch.py", "meter.py", "run.py", "motor_loop.py")     # stand-ins and the test itself; the real drivers will need about as much
AT_WORK = .8                                           # share of the trip that Nav2 must have been driving, or the run tests too little
LATE = re.compile(r"missed its desired rate")
DIED = re.compile(r"\[(\S+?)-\d+\]: process has died")
ENOUGH = 20                                            # planted obstacles of each kind that must have been judged
ALWAYS = {"twist_mux", "hand_drive", "front_clearance", "lidar_obstacles", "curb_detector", "safety_monitor", "ground_points", "route_feed", "controller_server", "planner_server",
          "behavior_server", "bt_navigator", "collision_monitor", "lifecycle_manager", "cart_position", "route_server", "cart_log.py", "player.py", "watch.py", "motor_loop.py"}


def heard(out: Path) -> dict[str, list[tuple[float, str]]]:
    told = defaultdict(list)
    for line in (out / "heard.txt").read_text(encoding="utf-8").splitlines():
        t, name, value = (*line.split(" ", 2), "")[:3]
        told[name].append((float(t), value))
    return told


def numbers(file: Path) -> list[list[str]]:
    return [line.split() for line in file.read_text(encoding="utf-8").splitlines() if line]


def answers(planted: list[list[str]], stops: list[tuple[float, str]], words: list[tuple[float, str]]) -> tuple[dict[str, list[float]], int]:
    """s from each planted obstacle until the monitor said "obstacle"; inf: it never did. And how many say nothing, because the cart stood
    already or something else stopped it first"""
    stop_at, word_at, out, nothing = [t for t, _ in stops], [t for t, _ in words], {"2d": [], "3d": []}, 0
    for q in planted:
        if q[1] not in out:
            continue
        t = float(q[0])
        i, k = bisect.bisect_right(stop_at, t), bisect.bisect_right(word_at, t)
        if i == 0 or stops[i - 1][1] == "1" or k == 0:
            nothing += 1
            continue
        seen = next((u - t for u, v in words[k:] if v == "obstacle" and u - t < ANSWER), math.inf)
        if words[k - 1][1] == "obstacle" or seen == math.inf and any(v == "1" and u - t < ANSWER for u, v in stops[i:]):
            nothing += 1                               # stopped, but not by what was planted
            continue
        out[q[1]].append(seen)
    return out, nothing


def pairs_of(clouds: list[float], marks: list[int], said: list[tuple[float, float]]) -> list[tuple[int, int]]:
    """Which distance belongs to which cloud, known where an obstacle was planted: the first cloud with it is the first distance under WALL"""
    out = []
    for m in (m for m in marks if m < len(clouds)):
        first = (i for i, (t, v) in enumerate(said) if i and clouds[m] < t < clouds[m] + ANSWER and v < WALL < said[i - 1][1])
        out += [(m, k) for k in [next(first, None)] if k is not None]
    return out


def every_cloud(planted: list[list[str]], told: dict[str, list[tuple[float, str]]], a: float, b: float) -> tuple[list[float], int]:
    """s from each cloud to the SECOND command after its distance came out: the first may have been on its way already, so this is up to 0.05 s
    too long. And how many clouds were never answered. From one known pair of cloud and distance to the next they go together by their order"""
    clouds, marks = [], []                             # marks: numbers of the clouds that were the first to hold an obstacle
    for q in planted:
        if q[1] == "3d":
            marks.append(len(clouds))
        elif q[1] == "cloud":
            clouds.append(float(q[0]))
    said, commands = [(t, float(v)) for t, v in told["clear3d"]], [t for t, _ in told["cmd"]]
    pairs = pairs_of(clouds, marks, said)
    if not pairs:
        return [], 0
    lost = sum((n - m) - (j - k) for (m, k), (n, j) in zip(pairs, pairs[1:]))
    starts, ends = [(0, pairs[0][1] - pairs[0][0]), *pairs[1:]], [*(m for m, _ in pairs[1:]), len(clouds)]
    together = [(n, k + n - m) for (m, k), end in zip(starts, ends) for n in range(m, end) if 0 <= k + n - m < len(said) and a < clouds[n] < b]
    after = [(clouds[n], bisect.bisect_right(commands, said[i][0]) + 1) for n, i in together]
    return [commands[c] - t for t, c in after if c < len(commands)], lost


def gone(rows: list[dict], log: str, motor: list[float], a: float, b: float, left_out: list[str]) -> list[str]:
    """Programs that did not run from the first to the last second: a dead one costs nothing and would make the run look better"""
    out = [f"{n} at {r['t'] - a:.0f} s" for n in sorted(ALWAYS - set(left_out)) for r in rows if n not in r["programs"]]
    once = list({q.split(" at ")[0]: q for q in reversed(out)}.values())
    once += [f"{n} (died)" for n in DIED.findall(log.split("signal_handler", 1)[0]) if n not in left_out]
    return once + (["the motor loop"] if not motor or motor[-1] < b - 1 or motor[0] > a + 1 else [])


def longest_gap(times: list[float], a: float, b: float) -> float:
    t = np.array([a, *[u for u in times if a < u < b], b])
    return float(np.diff(t).max())


def share_at_work(mission: list[tuple[float, str]], a: float, b: float) -> float:
    """Share of the trip in which Nav2 had somewhere to drive to: a run with Nav2 idle tests nothing"""
    said = [(max(t, a), v) for t, v in mission if t < b] + [(b, "")]
    return sum(u - t for (t, v), (u, _) in zip(said, said[1:]) if v.startswith("driving")) / (b - a)


def busiest_minute(rows: list[dict], value) -> float:
    v = np.array([value(r) for r in rows])
    n = min(60, len(v))
    return float(np.convolve(v, np.ones(n) / n, "valid").max()) if n else float("nan")


@dataclass
class Run:
    """What one run left in its files"""

    about: dict
    planted: list[list[str]]
    told: dict[str, list[tuple[float, str]]]
    motor: list[list[str]]
    log: str
    rows: list[dict]                                   # of the meter, once a second
    a: float                                           # s: the cart got its route
    b: float                                           # s: the trip was played


def read(out: Path) -> Run | str:
    """The run, or why there is none"""
    about, planted = json.loads((out / "about.json").read_text(encoding="utf-8")), numbers(out / "planted.txt")
    end = [*(planted[-1] if planted else []), "", "", ""]
    if end[1] != "end" or end[2] != "played":
        return " ".join(end[1:]).strip() or "the player never began"
    a, b = float(next(q[0] for q in planted if q[1] == "route")), float(end[0])
    rows = [json.loads(q) for q in (out / "meter.jsonl").read_text(encoding="utf-8").splitlines()]
    rows = [{**r, "programs": {k: v for k, v in r["programs"].items() if k != "slow_cores"}} for r in rows if a < r["t"] < b]
    log = (out / "programs.log").read_text(encoding="utf-8", errors="replace")
    return Run(about, planted, heard(out), [q for q in numbers(out / "motor.txt") if len(q) == 2], log, rows, a, b)


class Load:
    """Processor and memory of a run"""

    def __init__(self, r: Run, system_gb: float):
        cloud, speed = r.about["cloud"], 1 - r.about["slow"]       # speed: of one core, on a cloud computer that was slowed down
        programs = sorted({n for q in r.rows for n in q["programs"]})
        self.whole = {n: busiest_minute(r.rows, lambda q, n=n: q["programs"].get(n, (0, 0))[0] / speed) for n in programs}
        self.thread = {n: busiest_minute(r.rows, lambda q, n=n: q["programs"].get(n, (0, 0))[1] / speed) for n in programs if n not in HELPERS}
        self.busiest = max(self.thread, key=lambda n: self.thread[n])
        sizes = [q["memory_mb"] for q in r.rows if "memory_mb" in q]
        self.mb = {n: max((m.get(n, 0) for m in sizes), default=0) for n in programs}
        if cloud:
            self.cores = busiest_minute(r.rows, lambda q: sum(v[0] for v in q["programs"].values()) / speed / 4)
            used = [(q["t"], sum(q["memory_mb"].values())) for q in r.rows if "memory_mb" in q]
        else:
            self.cores = busiest_minute(r.rows, lambda q: sum(q["cores"]) / len(q["cores"]))
            used = [(q["t"], q["used_mb"]) for q in r.rows]
        self.gb = max(m for _, m in used) / 1024 + (system_gb if cloud else 0)
        steady = [q for q in used if q[0] > r.a + (r.b - r.a) / 4]
        self.growth = float(np.polyfit(*np.array(steady).T, 1)[0] * 3600) if len(steady) > 5 else float("nan")


Line = tuple[str, str, str, bool | None]           # what, measured, at most, and whether that is fine; None: no value


def line(what: str, value: float, most: float, form: str) -> Line:
    return what, form.format(value), form.format(most), None if np.isnan(value) else bool(value <= most)


def held(r: Run, load: Load, limit: dict, times: dict[str, list[float]], clouds: list[float]) -> list[Line]:
    """Every limit beside what was measured"""
    s, w, c = limit["stop"], limit["steer"], limit["computer"]
    late = [float(q[1]) - .05 for q in r.motor if r.a < float(q[0]) < r.b]
    silent = [v for t, v in r.told["safety"] if r.a < t < r.b and v.startswith(("no-data", "clock"))]     # although nobody silenced anything
    hot, throttled = [q["celsius"] for q in r.rows if "celsius" in q], [int(q["throttled"], 16) for q in r.rows if "throttled" in q]
    out = [line(f"{k.upper()} lidar to the monitor's zero, worst of {len(v)}, s", max(v, default=float("nan")), s["reading_to_zero_s"], "{:.3f}") for k, v in times.items()]
    out += [
        line(f"3D lidar to the monitor's next word, worst of all {len(clouds)} clouds, s", max(clouds, default=float("nan")), s["reading_to_zero_s"], "{:.3f}"),
        line("Planted obstacles missed", sum(q == math.inf for v in times.values() for q in v), s["missed_stops"], "{:.0f}"),
        line("Motor loop late at worst, s", max(late), s["motor_loop_late_s"], "{:.3f}"),
        line("Sensors called silent that were not", len(silent), s["silent_inputs"], "{:.0f}"),
        line("Longest time without a new place, s", longest_gap([t for t, _ in r.told["place"]], r.a, r.b), w["place_gap_s"], "{:.3f}"),
        line("Steering turns that came late, share", len(LATE.findall(r.log)) / max(1.0, (r.b - r.a) * 10), w["late_control_share"], "{:.3f}"),
        line("Memory at worst, GB", load.gb, c["memory_gb"], "{:.2f}"),
        line("Memory growth, MB an hour", load.growth, c["memory_growth_mb_per_h"], "{:.0f}"),
        line("Swap used since the start, MB", max(q["swap_mb"] for q in r.rows) - r.rows[0]["swap_mb"], c["swap_mb"], "{:.0f}"),
        line("All four cores, busiest minute, share", load.cores, c["cores_busy"], "{:.2f}"),
        line(f"Busiest thread of one program ({load.busiest}), share of a core", load.thread[load.busiest], c["one_program_core"], "{:.2f}")]
    if hot:
        out.append(line("Hottest, C", max(hot), c["celsius"], "{:.0f}"))
    if throttled:
        out.append(line("Throttled or too little voltage", sum(bool(q & 0xF or q & ~throttled[0]) for q in throttled), c["throttled"], "{:.0f}"))
    return out


def requests(r: Run) -> tuple[int, int]:
    """How often the Route Server was asked, and how often it gave a route"""
    return sum(q[1] == "asked" for q in r.planted[:-1]), sum(q[1] == "answered" and int(q[2]) > 1 for q in r.planted[:-1])


def not_shown(r: Run, times: dict[str, list[float]], clouds: list[float], unanswered: int) -> list[str]:
    """What this run did not show, so that it cannot pass"""
    asked, routes = requests(r)
    heat = r.about["cloud"] or all(any(k in q for q in r.rows) for k in ("celsius", "throttled"))
    out = [] if heat else ["heat"]
    out += ["a working Nav2"] * (share_at_work(r.told["mission"], r.a, r.b) < AT_WORK)
    out += [f"{ENOUGH} judged {k.upper()} obstacles" for k, v in times.items() if len(v) < ENOUGH]
    out += ["how long any cloud took"] * (not clouds) + [f"an answer to {unanswered} clouds"] * bool(unanswered)
    out += [f"a route for {asked - routes} of {asked} requests"] * (routes < asked - 1 or not asked)
    return out + [f"life from {q}" for q in gone(r.rows, r.log, [float(q[0]) for q in r.motor], r.a, r.b, r.about.get("left_out", []))]


def where(about: dict) -> str:
    slowed = f", every core slowed to {100 * (1 - about['slow']):.0f} %" if about["slow"] else ""
    without = f", without {', '.join(about['left_out'])}" if about.get("left_out") else ""
    return (f"a cloud computer, NOT a Raspberry Pi{slowed}" if about["cloud"] else about["computer"]) + without + (", the stop programs first" if about.get("stops_first") else "")


def programs(load: Load) -> list[str]:
    """One row for each program, the busiest first"""
    head = ["| Program | Core, busiest minute | Its busiest thread | MB |", "| --- | --- | --- | --- |"]
    return head + [f"| {n}{' (part of the test)' if n in HELPERS else ''} | {load.whole[n]:.2f} | {load.thread.get(n, float('nan')):.2f} | {load.mb[n]:.0f} |"
                   for n in sorted(load.whole, key=lambda n: -load.whole[n])]


def judge(out: Path) -> tuple[str, bool]:
    limit, r = yaml.safe_load(LIMITS.read_text(encoding="utf-8")), read(out)
    if isinstance(r, str):
        return f"# No result: {r}\n", False
    load, (times, nothing) = Load(r, limit["cloud"]["system_gb"]), answers(r.planted, r.told["stop"], r.told["safety"])
    clouds, unanswered = every_cloud(r.planted, r.told, r.a, r.b - 1)
    lines, missing, (asked, routes) = held(r, load, limit, times, clouds), not_shown(r, times, clouds, unanswered), requests(r)
    passed = all(q[3] for q in lines) and r.about["whole"] and not missing
    seconds, middle = r.b - r.a, {k: float(np.median(v or [np.nan])) for k, v in times.items()}
    unsure = seconds * (1 - share_at_work([(t, "driving" if v.startswith("sure") else "") for t, v in r.told["position"]], r.a, r.b))
    trip = f"a whole trip of {r.about['metres']:.0f} m" if r.about["whole"] else "ONLY A PART of a trip"
    said = {k: sorted({v for t, v in r.told[k] if r.a < t < r.b and not v.startswith("driving")}) for k in ("mission", "position")}
    word = {True: "ok", False: "**too much**", None: "no value"}
    text = [f"# Load test, pass line version {limit['version']}: {'PASSED' if passed else 'NOT PASSED'}", "",
            f"On {where(r.about)}, {r.about['began']}, {seconds:.0f} s, {trip}. Simulated sensors.", "",
            "| | Measured | At most | |", "| --- | --- | --- | --- |", *(f"| {n} | {v} | {m} | {word[ok]} |" for n, v, m, ok in lines), "",
            f"In the middle: 2D {middle['2d']:.3f} s, 3D {middle['3d']:.3f} s. Nav2 was driving {100 * share_at_work(r.told['mission'], r.a, r.b):.0f} % of the time. "
            f"{nothing} more obstacles came while something else had stopped the cart. The cart was unsure of its place for {unsure:.0f} s. "
            f"The Route Server answered {routes} of {asked} requests." + (f" No reading of {' and '.join(missing)}." if missing else ""), "",
            *programs(load), "", f"Said on the way: {said['mission']}; position: {said['position']}"]
    return "\n".join(text) + "\n", passed


if __name__ == "__main__":
    print(judge(Path(sys.argv[1]))[0])
