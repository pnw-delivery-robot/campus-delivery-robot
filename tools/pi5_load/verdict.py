"""Holds one run against limits.yaml.    python verdict.py OUT"""
from __future__ import annotations

import bisect
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import yaml

LIMITS = Path(__file__).with_name("limits.yaml")
ANSWER = 1.0                                           # s: a planted obstacle that has not stopped the cart by then was missed
HELPERS = ("player.py", "watch.py", "meter.py", "run.py", "motor_loop.py")     # stand-ins and the test itself; the real drivers will need about as much
AT_WORK = .8                                           # share of the trip that Nav2 must have been driving, or the run tests too little
LATE = re.compile(r"missed its desired rate")


def heard(out: Path) -> dict[str, list[tuple[float, str]]]:
    told = defaultdict(list)
    for line in (out / "heard.txt").read_text(encoding="utf-8").splitlines():
        t, name, value = (*line.split(" ", 2), "")[:3]
        told[name].append((float(t), value))
    return told


def numbers(file: Path) -> list[list[str]]:
    return [line.split() for line in file.read_text(encoding="utf-8").splitlines() if line]


def answers(planted: list[list[str]], stops: list[tuple[float, str]]) -> dict[str, list[float]]:
    """s from each planted obstacle to the first `stop`; inf: missed. One that came while the cart was stopped anyway says nothing"""
    times, out = [t for t, _ in stops], {"2d": [], "3d": []}
    for q in planted:
        if q[1] not in out:
            continue
        t = float(q[0])
        i = bisect.bisect_right(times, t)
        if i == 0 or stops[i - 1][1] == "1":
            continue
        out[q[1]].append(next((u - t for u, v in stops[i:] if v == "1" and u - t < ANSWER), float("inf")))
    return out


def every_cloud(planted: list[list[str]], told: dict[str, list[tuple[float, str]]], a: float, b: float) -> list[float]:
    """s from each cloud of the trip to the SECOND command after its distance came out. The first may have been on its way already, so this is
    up to 0.05 s too long, and never too short"""
    sent, commands, out = [float(q[0]) for q in planted if q[1] == "cloud"], [t for t, _ in told["cmd"]], []
    for t, _ in told["clear3d"]:
        i, k = bisect.bisect_left(sent, t), bisect.bisect_right(commands, t) + 1
        if a < t < b and i and k < len(commands):
            out.append(commands[k] - sent[i - 1])
    return out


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


def judge(out: Path) -> tuple[str, bool]:
    limit, about = yaml.safe_load(LIMITS.read_text(encoding="utf-8")), json.loads((out / "about.json").read_text(encoding="utf-8"))
    planted, told = numbers(out / "planted.txt"), heard(out)
    end = [*(planted[-1] if planted else []), "", "", ""]
    if end[1] != "end" or end[2] != "played":
        return f"# No result: {' '.join(end[1:]) or 'the player never began'}\n", False
    a, b = float(next(q[0] for q in planted if q[1] == "route")), float(end[0])
    rows = [{**r, "programs": {k: v for k, v in r["programs"].items() if k != "slow_cores"}} for r in map(json.loads, (out / "meter.jsonl").read_text(encoding="utf-8").splitlines()) if a < r["t"] < b]
    speed = 1 - about["slow"]                          # of one core, on a cloud computer that was slowed down
    times = answers(planted, told["stop"])
    late = [float(q[1]) - .05 for q in numbers(out / "motor.txt") if a < float(q[0]) < b]
    # what was silent although nobody silenced it
    silent = [v for t, v in told["safety"] if a < t < b and v.startswith(("no-data", "clock"))]
    log = (out / "programs.log").read_text(encoding="utf-8", errors="replace")
    slow_turns = len(LATE.findall(log)) / max(1.0, (b - a) * 10)
    programs = sorted({n for r in rows for n in r["programs"]})
    whole = {n: busiest_minute(rows, lambda r, n=n: r["programs"].get(n, (0, 0))[0] / speed) for n in programs}
    thread = {n: busiest_minute(rows, lambda r, n=n: r["programs"].get(n, (0, 0))[1] / speed) for n in programs if n not in HELPERS}
    if about["cloud"]:
        cores = busiest_minute(rows, lambda r: sum(q[0] for q in r["programs"].values()) / speed / 4)
    else:
        cores = busiest_minute(rows, lambda r: sum(r["cores"]) / len(r["cores"]))
    memory = [(r["t"], sum(r["memory_mb"].values())) for r in rows if "memory_mb" in r]
    if about["cloud"]:
        used = max(m for _, m in memory) / 1024 + limit["cloud"]["system_gb"]
        steady = [q for q in memory if q[0] > a + (b - a) / 4]
    else:
        used, steady = max(r["used_mb"] for r in rows) / 1024, [(r["t"], r["used_mb"]) for r in rows if r["t"] > a + (b - a) / 4]
    growth = float(np.polyfit(*np.array(steady).T, 1)[0] * 3600) if len(steady) > 5 else float("nan")
    hot, throttled = [r["celsius"] for r in rows if "celsius" in r], {r["throttled"] for r in rows if "throttled" in r}
    s, w, c = limit["stop"], limit["steer"], limit["computer"]
    worst = {k: max(v, default=float("nan")) for k, v in times.items()}
    lines: list[tuple[str, str, str, bool | None]] = []

    def line(what: str, value: float, most: float, form: str) -> None:
        lines.append((what, form.format(value), form.format(most), None if np.isnan(value) else value <= most))

    for k, v in times.items():
        line(f"{k.upper()} lidar to the monitor's zero, worst of {len(v)}, s", worst[k], s["reading_to_zero_s"], "{:.3f}")
    clouds = every_cloud(planted, told, a, b)
    line(f"3D lidar to the monitor's next word, worst of all {len(clouds)} clouds, s", max(clouds, default=float("nan")), s["reading_to_zero_s"], "{:.3f}")
    line("Planted obstacles missed", sum(q == float("inf") for v in times.values() for q in v), s["missed_stops"], "{:.0f}")
    line("Motor loop late at worst, s", max(late), s["motor_loop_late_s"], "{:.3f}")
    line("Sensors called silent that were not", len(silent), s["silent_inputs"], "{:.0f}")
    line("Longest time without a new place, s", longest_gap([t for t, _ in told["place"]], a, b), w["place_gap_s"], "{:.3f}")
    line("Steering turns that came late, share", slow_turns, w["late_control_share"], "{:.3f}")
    line("Memory at worst, GB", used, c["memory_gb"], "{:.2f}")
    line("Memory growth, MB an hour", growth, c["memory_growth_mb_per_h"], "{:.0f}")
    line("Swap, MB", max(r["swap_mb"] for r in rows), c["swap_mb"], "{:.0f}")
    line("All four cores, busiest minute, share", cores, c["cores_busy"], "{:.2f}")
    busiest = max(thread, key=thread.get)
    line(f"Busiest thread of one program ({busiest}), share of a core", thread[busiest], c["one_program_core"], "{:.2f}")
    if hot:
        line("Hottest, C", max(hot), c["celsius"], "{:.0f}")
    if throttled:
        line("Throttled or too little voltage", sum(q != "0x0" for q in throttled), c["throttled"], "{:.0f}")
    missing = [] if about["cloud"] or hot and throttled else ["heat"]
    work = share_at_work(told["mission"], a, b)
    if work < AT_WORK:
        missing.append("a working Nav2")
    passed = all(q[3] for q in lines) and about["whole"] and not missing
    where = f"a cloud computer, NOT a Raspberry Pi{', every core slowed to %.0f %%' % (100 * speed) if about['slow'] else ''}" if about["cloud"] else about["computer"]
    where += "".join([f", without {', '.join(about['left_out'])}" if about.get("left_out") else "", ", the stop programs first" if about.get("stops_first") else ""])
    middle = {k: float(np.median(v)) if v else float("nan") for k, v in times.items()}
    text = [f"# Load test, pass line version {limit['version']}: {'PASSED' if passed else 'NOT PASSED'}", "",
            f"On {where}, {about['began']}, {b - a:.0f} s, {'a whole trip of %.0f m' % about['metres'] if about['whole'] else 'ONLY A PART of a trip'}. Simulated sensors.", "",
            "| | Measured | At most | |", "| --- | --- | --- | --- |"]
    text += [f"| {n} | {v} | {m} | {'ok' if ok else 'no value' if ok is None else '**too much**'} |" for n, v, m, ok in lines]
    text += ["", f"In the middle: 2D {middle['2d']:.3f} s, 3D {middle['3d']:.3f} s. Nav2 was driving {100 * work:.0f} % of the time." + (f" No reading of {' and '.join(missing)}." if missing else ""), "",
             "| Program | Core, busiest minute | Its busiest thread | MB |", "| --- | --- | --- | --- |"]
    mb = [r["memory_mb"] for r in rows if "memory_mb" in r]
    for n in sorted(programs, key=lambda n: -whole[n]):
        most = max((m.get(n, 0) for m in mb), default=0)
        text.append(f"| {n}{' (part of the test)' if n in HELPERS else ''} | {whole[n]:.2f} | {thread.get(n, float('nan')):.2f} | {most:.0f} |")
    text += ["", f"Said on the way: {sorted({v for t, v in told['mission'] if a < t < b and not v.startswith('driving')})}; position: {sorted({v for t, v in told['position'] if a < t < b})}"]
    return "\n".join(text) + "\n", passed


if __name__ == "__main__":
    print(judge(Path(sys.argv[1]))[0])
