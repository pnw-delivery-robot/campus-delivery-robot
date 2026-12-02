#!/usr/bin/env python3
"""Lip-margin sweep: which lever lets the cart cross a 20, 25 or 30 mm lip slowly? SIMULATION ONLY.

Each case is a copy of params/cart.yaml with a few numbers changed, written to a temporary file and driven
over the standard track by tests/drive_test.py (one-sided bump, full-width step, 1:12 ramp). Nothing in the
repo is changed. Runs one simulation at a time; results are cached in sweep_raw.jsonl next to --out, so an
interrupted sweep continues where it stopped.

drive_test.py judges a pass by how far along x the cart got. A cart that is turned by the bump and drives
round the step and the ramp also "passes". This script reads the run's CSV and counts a crossing only when the
caster really went over the bump and the cart was still on the 2 m wide step (|y| <= 0.70 m).

The same case does not always end the same way (the command is sent on wall-clock time), so each case is run
--reps times.

    python docs/reports/2026-12-04-lip-margin/sweep.py --list
    python docs/reports/2026-12-04-lip-margin/sweep.py --out /tmp/lipsweep --reps 2        # everything, 1 to 2 h
    python docs/reports/2026-12-04-lip-margin/sweep.py --out /tmp/lipsweep --only base c200 --speeds 0.3 0.5
    python docs/reports/2026-12-04-lip-margin/sweep.py --out /tmp/lipsweep --summarize     # no runs: sweep.json + tables
"""
from __future__ import annotations

import argparse
import copy
import csv
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
HALF_STALL, STALL = 4.59, 9.18
LIPS = (0.020, 0.025, 0.030)
# speed (m/s) -> simulated seconds given to the run. 0.1 m/s is the stand-in for "from a standstill": the test
# has no option to start against the lip. At 0.1 m/s the run is cut after the step (the ramp is not reached).
SPEEDS = {0.1: 75.0, 0.3: 55.0, 0.5: 34.0, 0.6: 30.0, 0.85: 24.0}
ON_TRACK = 0.70          # the step and the ramp are 2 m wide; the tyres are 0.27 m from the centre line


def _wheel(d_mm: float, mass: float) -> dict:
    r = d_mm / 2000
    return {"wheel.radius": r, "wheel.mass": mass, "footprint.x_max": max(0.130, r)}


# Raising the frame 35 mm is what a 200 mm caster needs to fit under it (gen_model's check: 2 r + 20 mm).
# The mast top stays at 0.825 m so the cart stays inside the 875 mm envelope (the mast gets 35 mm shorter).
C200 = {
    "caster.radius": 0.100, "caster.pin_y": 0.130, "caster.wheel_mass": 0.60, "caster.fork_mass": 0.40,
    "body.frame.z_min": 0.220, "body.frame.z_max": 0.420, "body.deck_z": 0.243,
    "body.bucket.z_min": 0.420, "body.bucket.z_max": 0.670, "body.com": [-0.163, 0.0, 0.314],
}
W250, W260, W300 = _wheel(250, 1.5), _wheel(260, 1.5), _wheel(300, 2.0)
SHARE68 = {"body.com": [-0.130, 0.0, 0.279]}          # the frame about 33 mm further forward on the axle
# One caster on the centre line instead of two (written as two half-weight casters in the same place, because
# the generator always builds a pair). It never meets the one-sided bump; it meets the full-width step.
C1 = {"caster.pin_y": 0.0, "caster.wheel_mass": 0.20, "caster.fork_mass": 0.15}
C1_200 = {**C200, "caster.pin_y": 0.0, "caster.wheel_mass": 0.30, "caster.fork_mass": 0.20}
PAYLOAD5 = {"randomization.payload.mass": 5.0}        # the full payload, in the middle of the bucket
G99 = {"drivetrain.motor.no_load_rpm": 60, "drivetrain.motor.stall_torque": 13.06}    # 5203 99.5:1
G51 = {"drivetrain.motor.no_load_rpm": 117, "drivetrain.motor.stall_torque": 6.71}    # 5203 50.9:1

# name: (what it is, params overrides, wheel torque cap in N.m)
VARIANTS: dict[str, tuple[str, dict, float]] = {
    "base": ("today: 200 mm wheels, 150 mm casters, 71.2:1, half of stall", {}, HALF_STALL),
    "w250": ("250 mm drive wheels", W250, HALF_STALL),
    "w260": ("260 mm drive wheels", W260, HALF_STALL),
    "w300": ("300 mm drive wheels", W300, HALF_STALL),
    "c200": ("200 mm casters, frame 35 mm higher", C200, HALF_STALL),
    "w260_c200": ("260 mm wheels + 200 mm casters", {**W260, **C200}, HALF_STALL),
    "t5.5": ("torque cap 5.5 N.m (60 % of stall)", {}, 5.5),
    "t6.9": ("torque cap 6.9 N.m (75 % of stall)", {}, 6.9),
    "t9.18": ("torque cap 9.18 N.m (stall)", {}, STALL),
    "mu0.6": ("tyre grip 0.6 on all four wheels (wet)", {"wheel.friction": 0.6, "caster.friction": 0.6}, HALF_STALL),
    "mu1.2": ("tyre grip 1.2 on all four wheels", {"wheel.friction": 1.2, "caster.friction": 1.2}, HALF_STALL),
    "share68": ("frame 33 mm further forward: 68 % of the weight on the driven wheels", SHARE68, HALF_STALL),
    "c200_share68": ("200 mm casters + frame 33 mm further forward", {**C200, "body.com": [-0.130, 0.0, 0.314]}, HALF_STALL),
    "c200_t6.9": ("200 mm casters + 6.9 N.m", C200, 6.9),
    "g99": ("99.5:1 gearbox (60 rpm), half of its stall = 6.53 N.m, 200 mm wheels", G99, 6.53),
    "g99_w260": ("99.5:1 gearbox + 260 mm wheels", {**G99, **W260}, 6.53),
    "g51": ("50.9:1 gearbox (117 rpm), half of its stall = 3.35 N.m", G51, 3.35),
    "c1": ("ONE 150 mm caster on the centre line (not in the brief: a diagnostic)", C1, HALF_STALL),
    "c1_share68": ("one centre caster + frame 33 mm further forward", {**C1, **SHARE68}, HALF_STALL),
    "c1_c200": ("one 200 mm centre caster, frame 35 mm higher", C1_200, HALF_STALL),
    "base_p5": ("today's cart with 5 kg in the bucket", PAYLOAD5, HALF_STALL),
    "c1_p5": ("one centre caster, 5 kg in the bucket", {**C1, **PAYLOAD5}, HALF_STALL),
    "c1_mu0.6": ("one centre caster, tyre grip 0.6 (wet)", {**C1, "wheel.friction": 0.6, "caster.friction": 0.6}, HALF_STALL),
}


def set_path(d: dict, dotted: str, value) -> None:
    keys = dotted.split(".")
    make = keys[0] == "randomization"       # the block gen_model reads for a payload; cart.yaml has none
    for k in keys[:-1]:
        d = d.setdefault(k, {}) if make else d[k]
    if keys[-1] not in d and not make:
        raise KeyError(dotted)
    d[keys[-1]] = value


# The cart this sweep starts from: two casters, as on main on 2026-12-02. Written out here so that the sweep
# gives the same answer whatever the caster block of params/cart.yaml says later.
TWO_CASTERS = {"caster.pin_y": 0.155, "caster.radius": 0.075, "caster.wheel_mass": 0.40, "caster.fork_mass": 0.30}


def make_params(name: str, tmp: Path) -> tuple[Path, dict]:
    p = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    for k, v in {**TWO_CASTERS, **VARIANTS[name][1]}.items():
        set_path(p, k, copy.deepcopy(v))
    f = tmp / f"{name}_{os.getpid()}.yaml"
    f.write_text(yaml.safe_dump(p, sort_keys=False))
    return f, p


def model_summary(name: str, params_file: Path, tmp: Path) -> dict:
    """gen_model's own summary and whether its check() passes."""
    out = tmp / f"model_{name}"
    r = subprocess.run([sys.executable, str(ROOT / "tools/gen_model.py"), "--params", str(params_file), "--primitives",
                        "--out", str(out), "--torque-limit", str(VARIANTS[name][2])], capture_output=True, text=True)
    s = yaml.safe_load((out / "summary.yaml").read_text())
    s["param_checks"] = "ok" if r.returncode == 0 else r.stderr.strip().splitlines()[-1].strip(" -")
    if r.returncode != 0:
        s["param_checks"] = " | ".join(x.strip(" -") for x in r.stderr.strip().splitlines() if x.strip().startswith("-"))
    return s


def where(p: dict, lip: float, res: dict, moving: bool) -> str:
    """Name the place where the run ended, from the cart's geometry."""
    if res["passed_ramp"]:
        return "finished"
    x, r, c = res["x_end_m"], p["wheel"]["radius"], p["caster"]
    back = -(c["pin_x"] - c["trail"])                        # caster axle behind the drive axle
    reach = lambda rad: math.sqrt(max(0.0, 2 * rad * lip - lip * lip))   # noqa: E731
    spots = {"drive wheel at the bump": 1.85 - reach(r), "caster at the bump": 1.85 - reach(c["radius"]) + back,
             "drive wheels at the step": 4.0 - reach(r), "casters at the step": 4.0 - reach(c["radius"]) + back}
    best = min(spots, key=lambda k: abs(spots[k] - x))
    if not moving and abs(spots[best] - x) < 0.08:
        return best
    if moving:
        return f"still moving at x = {x:.2f} m when the time ran out"
    return f"stopped at x = {x:.2f} m"


def one(name: str, lip: float, speed: float, tmp: Path, rep: int = 0) -> dict:
    params_file, p = make_params(name, tmp)
    torque = VARIANTS[name][2]
    csv_file = tmp / f"run_{os.getpid()}.csv"
    cmd = [sys.executable, str(ROOT / "tests/drive_test.py"), "--lip", str(lip), "--speed", str(speed),
           "--params", str(params_file), "--seconds", str(SPEEDS[speed]), "--torque", str(torque), "--csv", str(csv_file)]
    head = {"variant": name, "lip_mm": round(lip * 1000), "speed": speed, "rep": rep, "torque_nm": torque}
    for attempt in range(2):      # the test sometimes dies while stopping the simulator; one retry
        r = subprocess.run(cmd, capture_output=True, text=True)
        try:
            res = json.loads(r.stdout[r.stdout.index("{"):])
            break
        except ValueError:
            res = None
    if res is None:
        return {**head, "error": (r.stderr or r.stdout)[-300:]}
    rows = [[float(v) for v in row] for row in list(csv.reader(csv_file.open()))[1:]]   # t, x, z, pitch, roll, y
    rows = [q for q in rows if q[0] >= 2.0]
    tail = [q for q in rows if q[0] >= rows[-1][0] - 2.0]
    moving = len(tail) > 1 and math.hypot(tail[-1][1] - tail[0][1], tail[-1][5] - tail[0][5]) > 0.02
    c = p["caster"]
    back = -(c["pin_x"] - c["trail"])
    # does a caster run over the one-sided bump (y from 0.05 to 0.65 m) when the cart drives straight?
    bump_meets_caster = c["pin_y"] + c["width"] / 2 > 0.05
    on_bump = [q for q in rows if 1.85 + back - 0.03 <= q[1] <= 2.15 + back + 0.03]
    tilt = max((max(abs(q[3]), abs(q[4])) for q in on_bump), default=0.0)
    caster_over_bump = (not bump_meets_caster) or tilt >= 0.5 * lip / back
    # how long the caster took from touching the bump to being on top of it (or to the end of the run)
    touch = 1.85 - math.sqrt(max(0.0, 2 * c["radius"] * lip - lip * lip)) + back
    t_touch = next((q[0] for q in rows if q[1] >= touch - 0.01), None)
    t_up = next((q[0] for q in rows if q[1] >= 1.85 + back + 0.02), None)
    climb_s = None if (t_touch is None or not bump_meets_caster) else round((t_up if t_up is not None else rows[-1][0]) - t_touch, 1)
    y_step = max((abs(q[5]) for q in rows if 3.5 <= q[1] <= 6.6), default=None)
    y_ramp = max((abs(q[5]) for q in rows if q[1] >= 8.0), default=None)
    on_step = y_step is not None and y_step <= ON_TRACK
    crossed = bool(res["passed_bump"] and res["passed_step"] and caster_over_bump and on_step)
    by_x = bool(res["passed_bump"] and res["passed_step"])
    ramp = None
    if res["passed_ramp"]:
        ramp = bool(crossed and y_ramp is not None and y_ramp <= ON_TRACK)
    elif not (by_x and moving):
        ramp = False
    if crossed:
        ended = "finished" if res["passed_ramp"] else where(p, lip, res, moving)
    elif by_x:
        ended = ("went round: off the step" if not on_step else "went round the bump with its caster")
    else:
        ended = where(p, lip, res, moving)
        if "stopped at" in ended and max(abs(q[5]) for q in rows) > ON_TRACK:
            ended = "turned off the track"
    return {
        **head, "passed_bump": res["passed_bump"], "passed_step": res["passed_step"], "passed_ramp": res["passed_ramp"],
        "crossed_lips": crossed,                     # bump and step, on the track, caster over the bump
        "ramp_climbed": ramp,                        # None: not reached in the time given (0.1 m/s runs)
        "x_end_m": res["x_end_m"], "ended": ended,
        "y_max_on_step_m": None if y_step is None else round(y_step, 3),
        "y_max_on_ramp_m": None if y_ramp is None else round(y_ramp, 3),
        "caster_tilt_on_bump_deg": round(math.degrees(tilt), 2),
        "caster_seconds_at_bump": climb_s,           # touching the bump until on top of it, or until the run ended
        "sideways_drift_m": res["sideways_drift_m"], "pitch_peak_deg": res["body_pitch_peak_overall_deg"],
        "sim_seconds": res["sim_seconds"], "wall_seconds": res["wall_seconds"],
    }


SHORT = {"caster at the bump": "caster stuck at the bump", "drive wheel at the bump": "drive wheel stuck at the bump",
         "drive wheels at the step": "drive wheels stuck at the step", "casters at the step": "casters stuck at the step",
         "went round: off the step": "turned by the bump, missed the step",
         "went round the bump with its caster": "caster went round the bump", "turned off the track": "turned off the track"}


def cell(runs: list[dict]) -> str:
    """One table cell: how many of the runs crossed both lips on the track, and what happened otherwise."""
    if not runs:
        return "not run"
    n = sum(1 for d in runs if d.get("crossed_lips"))
    text = f"{n} of {len(runs)}"
    why = sorted({SHORT.get(d.get("ended", ""), d.get("ended", "error")) for d in runs if not d.get("crossed_lips")})
    if why:
        text += ": " + "; ".join(why)
    if any(d.get("crossed_lips") and d.get("ramp_climbed") is False for d in runs):
        text += " (then drifted off the side of the ramp)"
    return text


def tables(models: dict, runs: list[dict]) -> str:
    by = {}
    for d in runs:
        by.setdefault((d["variant"], d["lip_mm"], d["speed"]), []).append(d)
    speeds = sorted({d["speed"] for d in runs})
    out = []
    for sp in speeds:
        names = [n for n in models if any((n, lip, sp) in by for lip in (20, 25, 30))]
        if not names:
            continue
        out += ["", f"### At {sp} m/s" + (" (the stand-in for a standing start)" if sp == 0.1 else ""), "",
                "| Case | 20 mm | 25 mm | 30 mm |", "| --- | --- | --- | --- |"]
        for n in names:
            out.append(f"| `{n}`: {models[n]['label']} | " + " | ".join(cell(by.get((n, lip, sp), [])) for lip in (20, 25, 30)) + " |")
    out += ["", "### What each case does to the cart", "",
            "| Case | Wheel torque cap | Force at the tyre at that cap, per wheel | Top speed, no load | Mass | On the driven wheels | "
            "Forward-tip limit, worst case (need 3.75) | Length x width x height | Tyre top below the LiDAR plane | Param checks |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for n, m in models.items():
        out.append(f"| `{n}` | {m['torque_cap_nm']} N.m | {m['wheel_force_at_cap_n']} N | {m['top_speed_no_load_mps']} m/s | {m['mass_kg']} kg | "
                   f"{round(m['drive_wheel_load_share'] * 100)} % | {m['tip_limit_worst_mps2']} m/s2 | "
                   f"{round(m['length_m'] * 1000)} x {round(m['width_m'] * 1000)} x {round(m['height_m'] * 1000)} mm | "
                   f"{round(m['tyre_top_below_lidar_plane_m'] * 1000)} mm | {m['param_checks']} |")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/lipsweep")
    ap.add_argument("--only", nargs="*", default=None, help="variant names (default: all)")
    ap.add_argument("--speeds", nargs="*", type=float, default=[0.1, 0.3, 0.5])
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--lips", nargs="*", type=float, default=list(LIPS))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--summarize", action="store_true", help="run nothing: write sweep.json and tables.md from the cache")
    a = ap.parse_args()
    if a.list:
        for k, (label, over, tq) in VARIANTS.items():
            print(f"{k:14} {tq:5.2f} N.m  {label}")
        return
    out = Path(a.out)
    (out / "tmp").mkdir(parents=True, exist_ok=True)
    raw = out / "sweep_raw.jsonl"
    done = {}
    if raw.exists():
        for line in raw.read_text().splitlines():
            d = json.loads(line)
            done[(d["variant"], d["lip_mm"], d["speed"], d["rep"])] = d
    names = [] if a.summarize else (a.only or list(VARIANTS))
    for name in names:
        for lip in a.lips:
            for speed in a.speeds:
                for rep in range(a.reps):
                    key = (name, round(lip * 1000), speed, rep)
                    if key in done and "error" not in done[key]:
                        continue
                    d = one(name, lip, speed, out / "tmp", rep)
                    done[key] = d
                    with raw.open("a") as f:
                        f.write(json.dumps(d) + "\n")
                    print(json.dumps(d), flush=True)
    models = {}
    for name in VARIANTS:
        pf, p = make_params(name, out / "tmp")
        s = model_summary(name, pf, out / "tmp")
        r, m = p["wheel"]["radius"], p["drivetrain"]["motor"]
        models[name] = {
            "label": VARIANTS[name][0], "overrides": VARIANTS[name][1], "torque_cap_nm": VARIANTS[name][2],
            "wheel_force_at_cap_n": round(VARIANTS[name][2] / r, 1),
            "top_speed_no_load_mps": s["top_speed_no_load_mps"],
            "mass_kg": s["mass_total_kg"], "drive_wheel_load_share": s["drive_wheel_load_share"],
            "tip_limit_worst_mps2": min(s["tip_forward_braking_mps2"].values()),
            "tip_limit_needed_mps2": 1.5 * p["drivetrain"]["max_decel"],
            "length_m": s["overall_length_m"], "width_m": s["overall_width_m"], "height_m": s["overall_height_m"],
            "tyre_top_below_lidar_plane_m": round(p["sensors"]["lidar"]["pose"][2] - 2 * r, 3),
            "param_checks": s["param_checks"],
        }
    runs = [done[k] for k in sorted(done, key=lambda k: (list(VARIANTS).index(k[0]) if k[0] in VARIANTS else 99, k[1], k[2], k[3]))
            if k[0] in VARIANTS]
    (out / "sweep.json").write_text(json.dumps({
        "note": "SIMULATION ONLY: Gazebo Harmonic, DART, rigid tyres, a flat wheel torque cap, no motor heating.",
        "track": "tests/drive_test.py: a one-sided bump at x = 2 m, a full-width step at x = 4 m, a 1:12 ramp at x = 8 m",
        "speeds": {str(k): f"{v} simulated seconds" for k, v in SPEEDS.items()},
        "crossed_lips": "true only if the cart got past the bump and the step, its caster went over the bump "
                        f"(not round it) and it stayed within {ON_TRACK} m of the centre line on the step",
        "variants": models,
        "cells": {n: {f"{lip} mm at {sp} m/s": cell([d for d in runs if (d["variant"], d["lip_mm"], d["speed"]) == (n, lip, sp)])
                      for lip in (20, 25, 30) for sp in sorted({d["speed"] for d in runs if d["variant"] == n})}
                  for n in models if any(d["variant"] == n for d in runs)},
        "runs": runs}, indent=1) + "\n")
    (out / "tables.md").write_text(tables(models, runs))
    print(f"wrote {out / 'sweep.json'} and tables.md ({len(runs)} runs)")


if __name__ == "__main__":
    main()
