#!/usr/bin/env python3
"""Domain randomization for the drive test: many flawed copies of the cart on the test track.

Each run draws a random cart and course: payload and where it sits, tyre grip (wet or dusty
concrete), motor strength (battery sag, heat, one weak or dead motor), lip height, commanded speed.
Runs go in parallel, each in its own Gazebo partition. The report says how often the cart still
finishes the course and which flaws make it fail. Simulation only: Gazebo does not model wet
concrete, snow or a real motor's thermal behaviour, so treat the result as "which factors matter",
not as a pass rate for the real cart.

    python tools/dr_batch.py --runs 24 --jobs 2 --seed 1          # this container: ~2 cores
    python tools/dr_batch.py --runs 400 --jobs 32 --seed 1        # a lab workstation

Writes runs/dr_<seed>/results.jsonl, summary.json and summary.png.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WHEELS = ["left", "right"]   # the two driven wheels (D-013)

# Ranges. Keep them physically plausible for a campus sidewalk; widen on purpose to find limits.
RANGES = {
    "payload_kg": (0.0, 5.0),          # params mass.payload_max
    "payload_x": (-0.35, -0.15),       # m, inside the bucket (0.40 long, centred 0.25 m behind the axle)
    "payload_y": (-0.08, 0.08),
    "payload_z": (0.42, 0.55),
    "grip": (0.35, 1.0),               # tyre friction coefficient (dry rubber on concrete ~0.9)
    "motor_torque": (2.29, 4.59),      # N.m per wheel: 25 % of stall .. sim cap (half stall)
    "motor_spread": (0.85, 1.0),       # per-motor variation
    "weak_motor_p": 0.3,               # chance one motor is weak or dead
    "weak_motor_scale": (0.0, 0.5),
    "lip_m": (0.015, 0.035),
    "speed": (0.4, 0.85),
}


def draw(rng: random.Random) -> dict:
    u = lambda k: rng.uniform(*RANGES[k])  # noqa: E731
    grip = u("grip")
    scale = {w: rng.uniform(*RANGES["motor_spread"]) for w in WHEELS}
    weak = None
    if rng.random() < RANGES["weak_motor_p"]:
        weak = rng.choice(WHEELS)
        scale[weak] = rng.uniform(*RANGES["weak_motor_scale"])
    return {
        "payload": {"mass": round(u("payload_kg"), 2), "x": round(u("payload_x"), 3),
                    "y": round(u("payload_y"), 3), "z": round(u("payload_z"), 3)},
        "wheel_friction": {w: round(grip * rng.uniform(0.85, 1.0), 3) for w in WHEELS},
        "wheel_torque_scale": {w: round(v, 3) for w, v in scale.items()},
        "weak_motor": weak,
        "grip": round(grip, 3),
        "torque": round(u("motor_torque"), 3),
        "lip": round(u("lip_m"), 4),
        "speed": round(u("speed"), 2),
    }


def one(i: int, cfg: dict, out: Path) -> dict:
    p = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    p["randomization"] = {k: cfg[k] for k in ("payload", "wheel_friction", "wheel_torque_scale")}
    pf = out / f"params_{i:04d}.yaml"
    pf.write_text(yaml.safe_dump(p))
    cmd = [sys.executable, str(ROOT / "tests/drive_test.py"), "--params", str(pf), "--lip", str(cfg["lip"]),
           "--torque", str(cfg["torque"]), "--speed", str(cfg["speed"]), "--seconds", "40"]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    try:
        res = json.loads(r.stdout[r.stdout.index("{"):])
    except ValueError:
        res = {"error": (r.stdout + r.stderr)[-800:]}
    pf.unlink(missing_ok=True)
    return {"run": i, "cfg": cfg, "result": res, "wall_s": round(time.time() - t0, 1)}


def summarize(rows: list[dict], out: Path) -> dict:
    ok = [r for r in rows if "error" not in r["result"]]
    done = lambda r: bool(r["result"].get("passed_ramp"))  # noqa: E731
    weakest = lambda r: min(r["cfg"]["wheel_torque_scale"].values()) * r["cfg"]["torque"]  # noqa: E731

    def by(name, key, edges):
        table = []
        for lo, hi in zip(edges[:-1], edges[1:]):
            sel = [r for r in ok if lo <= key(r) < hi]
            if sel:
                table.append({"bin": f"{lo:g}-{hi:g}", "runs": len(sel),
                              "finished": round(sum(map(done, sel)) / len(sel), 2)})
        return {name: table}

    s = {"runs": len(rows), "errors": len(rows) - len(ok),
         "finished_course": round(sum(map(done, ok)) / max(len(ok), 1), 3),
         "passed_bump": round(sum(bool(r["result"].get("passed_bump")) for r in ok) / max(len(ok), 1), 3),
         "passed_step": round(sum(bool(r["result"].get("passed_step")) for r in ok) / max(len(ok), 1), 3),
         "note": "simulation only; ranges in tools/dr_batch.py RANGES"}
    s.update(by("grip", lambda r: r["cfg"]["grip"], [0.35, 0.5, 0.65, 0.8, 1.01]))
    s.update(by("lip_mm", lambda r: r["cfg"]["lip"] * 1000, [15, 20, 25, 30, 36]))
    s.update(by("weakest_wheel_torque_nm", weakest, [0, 0.3, 0.6, 0.9, 1.2]))
    s.update(by("payload_kg", lambda r: r["cfg"]["payload"]["mass"], [0, 2.5, 5.01]))
    s.update(by("motor_torque_nm", lambda r: r["cfg"]["torque"], [0.56, 0.75, 0.95, 1.14]))
    (out / "summary.json").write_text(json.dumps(s, indent=2))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 2, figsize=(10, 4))
        for a, (xk, xl) in zip(ax, ((lambda r: r["cfg"]["grip"], "tyre grip (mu)"),
                                    (weakest, "weakest wheel torque (N.m)"))):
            for flag, c, lab in ((True, "#2a9d8f", "finished"), (False, "#e76f51", "stopped")):
                sel = [r for r in ok if done(r) == flag]
                a.scatter([xk(r) for r in sel], [r["cfg"]["lip"] * 1000 for r in sel], c=c, label=lab, s=28)
            a.set_xlabel(xl)
            a.set_ylabel("lip height (mm)")
            a.grid(alpha=0.3)
        ax[0].legend()
        fig.suptitle(f"Domain randomization, {len(ok)} flawed carts on the test track (simulation only)")
        fig.tight_layout()
        fig.savefig(out / "summary.png", dpi=110)
    except Exception as e:  # plotting is optional
        s["plot_error"] = str(e)
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=24)
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    out = Path(a.out or ROOT / f"runs/dr_{a.seed}")
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(a.seed)
    cfgs = [draw(rng) for _ in range(a.runs)]
    rows = []
    with open(out / "results.jsonl", "w") as f, ProcessPoolExecutor(a.jobs) as ex:
        futs = [ex.submit(one, i, c, out) for i, c in enumerate(cfgs)]
        for fu in as_completed(futs):
            row = fu.result()
            rows.append(row)
            f.write(json.dumps(row) + "\n")
            f.flush()
            res = row["result"]
            print(f"run {row['run']:3d}: {'FINISHED' if res.get('passed_ramp') else 'stopped ':8s} "
                  f"x={res.get('x_end_m')} grip={row['cfg']['grip']} lip={row['cfg']['lip']} "
                  f"torque={row['cfg']['torque']} weak={row['cfg']['weak_motor']} ({row['wall_s']} s)", flush=True)
    print(json.dumps(summarize(sorted(rows, key=lambda r: r["run"]), out), indent=2))


if __name__ == "__main__":
    main()
