"""Makes the saved map the position program needs: one simulated drive along the walk on the day the map was made. SIMULATION ONLY.

    python exam/make_map.py        # writes exam/saved_map.npz (about a minute)

Every 0.25 m the L2 looks round once. Where each cloud is put on the map is wrong by a few centimetres that change slowly along the way, as
after a mapping drive with good GPS; the parked cars stand as on that day, and nobody is about. A trip meets a campus that has changed since.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import yaml

import trip
from campus import Campus
from sensors import Sensors, turn

HERE = Path(__file__).parent
SEED = 4242                                            # used for nothing else
STEP, GRID = 0.25, 0.20                                # m between two clouds; m of a cell that keeps one point
OFF, TURNED, OVER = 0.05, math.radians(.3), 30.0       # m and rad of slow error, and the metres over which it changes. Assumed


def slow_error(g: np.random.Generator, n: int, size: float) -> np.ndarray:
    k = math.exp(-STEP / OVER)
    out = np.empty(n)
    out[0] = g.normal()
    for i in range(1, n):
        out[i] = out[i - 1] * k + g.normal() * math.sqrt(1 - k * k)
    return out * size


def main() -> None:
    params = yaml.safe_load((HERE.parent / "params" / "cart.yaml").read_text(encoding="utf-8"))
    plan = trip.calm(SEED)
    campus = Campus(trip.changed(plan, {"cars": {"changed": 0.0}, "walk": {"width_m": 2.7}}))
    look = Sensors(params, {**plan["sensors"], "tilt_pitch_deg": 0.0, "tilt_roll_deg": 0.0, "l2_noise": .012}, campus, None, SEED)
    g, metres = np.random.default_rng(SEED), np.arange(-2.0, campus.line.length + 2.0, STEP)
    errors = [slow_error(g, len(metres), size) for size in (OFF / math.sqrt(2), OFF / math.sqrt(2), TURNED)]
    cells: dict[tuple[int, int, int], np.ndarray] = {}
    for s, dx, dy, wrong in zip(metres, *errors):
        x, y, h = campus.line.at(s)
        look.stand(x, y, h, (0.0, 0.0), 0.0, 0.0)
        p = look.l2(1) @ look.l2_turn.T + look.l2_at
        p = p @ turn(look.roll, look.pitch, h + wrong).T + look.at + [dx, dy, 0.0]
        for cell, q in zip(map(tuple, np.floor(p / GRID).astype(int)), p):
            cells.setdefault(cell, q)
    points = np.round(np.array(list(cells.values())), 3)
    np.savez_compressed(HERE / "saved_map.npz", points=points.astype(np.float32))
    print(f"{len(points)} points from {len(metres)} clouds")


if __name__ == "__main__":
    main()
