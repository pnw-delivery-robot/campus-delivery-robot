"""How far outward should the curb sensors look, what does a badly fitted one do, and would a third one in the middle help? SIMULATION ONLY.

    python docs/reports/2026-12-31-curb-sensors-outward/angles.py

A quicker cart than that of tests/false_stops/outward.py: only the curb program decides, the lidars are left out, and the cart stands 0.27 m after the first `drop` (0.15 s, then 0.8 m/s2). So its counts are
higher: some holes the 3D lidar sees as well. Each number is how often a tyre or a caster went over.
"""
from __future__ import annotations

import copy
import math
import multiprocessing as mp
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests" / "false_stops"))
import numpy as np                                     # noqa: E402 - the folder of the tests has to come first
from cases import HALF                                 # noqa: E402 - found through the path above
from outward import edge, hole                         # noqa: E402 - the same
from rig import DT, load, node_params, read_params     # noqa: E402 - the same
from route import CART, turned                         # noqa: E402 - the same
from world import Noise, World                         # noqa: E402 - the same

SPEED, ROOM = .55, .55 * .15 + .55 ** 2 / 1.6          # m/s; m from the first `drop` until the cart stands
KERBS, HOLES, OFF = (45, 70, 80, 84, 87, 88), (.3, .4, .5), (0.0, .05, .10, .15, .20)
SEEDS = range(12)
# degrees outward; a third sensor in the middle?; then degrees by which both sit less outward and look further down than drawn
VERSIONS = [(t, False, 0, 0) for t in (0, 6, 8, 10, 12, 14, 18, 22)] + [(18, True, 0, 0)] + [(t, False, a, b) for t in (0, 8, 10, 12, 18) for a, b in ((3, 0), (0, 3), (0, -3))]


def goes_over(version: tuple, scene, seed: int) -> bool:
    degrees, third, less, lower = version
    p = turned(read_params(CART), degrees)
    middle = copy.deepcopy(p)
    middle["sensors"]["tof"]["poses"] = [[*p["sensors"]["tof"]["poses"][0][:1], 0.0, *p["sensors"]["tof"]["poses"][0][2:5], 0.0]] * 2
    ts, w, nodes = load(ROOT, ("curb_detector", "safety_monitor"))
    w.params = {"curb_detector": node_params(p)["curb_detector"]}
    pairs = []
    for params, number in ((p, seed), (middle, seed + 500))[:1 + third]:
        w.subs = {}
        looks = World(params, scene, Noise(), number)
        looks.tof_out = [a - math.copysign(math.radians(less), a) for a in looks.tof_out]
        looks.tof_down = [a + math.radians(lower) for a in looks.tof_down]
        pairs.append((looks, nodes["curb_detector"].CurbDetector(), w.subs))
    back = p["caster"]["pin_x"] - p["caster"]["trail"]
    wheels = [(0.0, HALF), (0.0, -HALF), (back, p["caster"]["pin_y"]), (back, -p["caster"]["pin_y"])]
    x, y, stands = 0.0, float(np.random.default_rng(seed).uniform(-.03, .03)), math.inf
    for k in range(400):
        w.t, w.ros_t, moving = w.t + DT, w.ros_t + DT, k > 70
        x += SPEED * DT * moving
        stamp = ts.Msg(sec=int(w.ros_t), nanosec=int(w.ros_t % 1 * 1e9))
        for looks, _, ears in pairs:
            looks.stand(x, y, 0.0, SPEED * moving, k * DT)
            for side, ranges in zip(("left", "right"), looks.tof()):
                for hear in ears[f"/tof/{side}"]:
                    hear(ts.Msg(ranges=ranges, angle_min=0.0, angle_increment=0.0, header=ts.Msg(stamp=stamp)))
        if moving and stands == math.inf and any("drop" in curb.state.values() for _, curb, _ in pairs):
            stands = x + ROOM
        if min(float(pairs[0][0].ground(x + a, y + b)) for a, b in wheels) < -.05:
            return True
        if x >= min(stands, 9.0):
            break
    return False


def count(version: tuple) -> tuple[tuple, list[int], list[int]]:
    side = lambda s: 1 if s % 2 else -1                # noqa: E731 - one short line, used twice below
    kerbs = [sum(goes_over(version, edge(np.random.default_rng([s, 3]), d, -.10, side(s)), s) for s in SEEDS) for d in KERBS]
    holes = [sum(goes_over(version, hole(np.random.default_rng([s, 3]), size, off, side(s)), s) for s in SEEDS for off in OFF) for size in HOLES]
    return version, kerbs, holes


if __name__ == "__main__":
    print(f"outward, third sensor, less outward, lower | kerbs met {KERBS} degrees off square, over of {len(SEEDS)} | holes of {HOLES} m, over of {len(SEEDS) * len(OFF)}")
    with mp.Pool(3) as pool:
        for version, kerbs, holes in pool.imap(count, VERSIONS):
            print(version, "|", kerbs, "|", holes, flush=True)
