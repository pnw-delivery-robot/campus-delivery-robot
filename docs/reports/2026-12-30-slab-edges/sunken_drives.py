"""Random drives towards one step down, or towards a sunken slab, on a made-up walk with slopes, waves, tilted lidar and people. Does the wall come
when it should, and only then? SIMULATION ONLY. Written by the agent that attacked sunken.py, shortened.

    python sunken_drives.py step 300 330       single steps of 22 to 38 mm: a wall is wrong
    python sunken_drives.py slab 300 330       slabs sunk by 27 to 40 mm, 0.3 to 2.5 m long: no wall is wrong
The two numbers are the first seed and the one after the last. 30 drives take about a minute. Needs numpy and cart_navigation/ on the path."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "cart_navigation"))
from cart_navigation.edge_marks import EdgeMarks
from cart_navigation.slab_edges import SlabEdges

LIDAR, TURN, SPEED, EDGE = 0.8, 0.2, 0.45, 5.0         # m, s, m/s, m
STOP, RAYS, NOISE = 0.45, 2500, 0.012                  # m before the edge at which the drive ends; per turn; m
XX, YY = np.meshgrid(np.arange(-1, 13, .01), np.arange(-5, 5, .01), indexing="ij")


def waves(rms: float, seed: int) -> np.ndarray:
    g, z = np.random.default_rng(1000 + seed), 0 * XX
    for _ in range(12):
        long, a, f = math.exp(g.uniform(math.log(.3), math.log(2.0))), g.uniform(0, math.pi), g.uniform(0, 6.3)
        z = z + np.sin(2 * math.pi / long * (XX * math.cos(a) + YY * math.sin(a)) + f)
    return z * rms / z.std()


def ground(kind: str, seed: int) -> tuple[np.ndarray, float, float, str]:
    """-> the walk's height on a grid of 1 cm, how the lidar is tilted along and across, and what it is in words"""
    g = np.random.default_rng(5000 + seed)
    skew, rough, cross, tilt, roll = g.uniform(-40, 40), g.uniform(0, 3.5), g.uniform(-.03, .03), g.uniform(-.03, .03), g.uniform(-.02, .02)
    person, px, py = g.random() < .35, g.uniform(-.5, 2), g.uniform(-1.1, 1.1)
    s, c = math.sin(math.radians(skew)), math.cos(math.radians(skew))
    u, v = (XX - EDGE) * c + YY * s, -(XX - EDGE) * s + YY * c
    if kind == "step":
        h, long = g.uniform(22, 38), math.inf
        low = u > 0
    else:
        h, long, far = g.uniform(27, 40), g.uniform(.3, 2.5), g.uniform(-12, 12)
        low = (u > 0) & (u < long + v * math.tan(math.radians(far)))
    z = -h / 1000 * low + cross * YY + waves(rough / 1000, seed + 300)
    if person:
        z[(abs(XX - EDGE - px) < .15) & (abs(YY - py) < .225)] += 1.7
    return z, tilt, roll, f"{h:.0f} mm, {long:.1f} m, skew {skew:.0f}, rough {rough:.1f} mm{', person' if person else ''}"


def at(z: np.ndarray, x, y) -> np.ndarray:
    return z[np.clip(((np.asarray(x) + 1) * 100).astype(int), 0, z.shape[0] - 1), np.clip(((np.asarray(y) + 5) * 100).astype(int), 0, z.shape[1] - 1)]


def drive(z: np.ndarray, tilt: float, roll: float, seed: int) -> list[bool]:
    """For each turn of the lidar: is there a wall because the ground rises again?"""
    g, finder, marks, out = np.random.default_rng(seed), SlabEdges(), EdgeMarks(.020, .040, .26), []
    far = np.geomspace(.6, 7, 260)
    for x in np.arange(0, EDGE - STOP, SPEED * TURN):
        left, right = float(at(z, x, .24)), float(at(z, x, -.24))
        z0, lean, nose = (left + right) / 2, math.atan2(left - right, .48), math.atan2(float(at(z, x - .4, 0.)) - (left + right) / 2, .4)
        down, turn = g.uniform(.15, 1.2, RAYS), g.uniform(-1.2, 1.2, RAYS)
        ax, ay, az = np.cos(down) * np.cos(turn), np.cos(down) * np.sin(turn), -np.sin(down)
        by, bz = ay * math.cos(lean) - az * math.sin(lean), ay * math.sin(lean) + az * math.cos(lean)
        wx, wz = ax * math.cos(nose) + bz * math.sin(nose), -ax * math.sin(nose) + bz * math.cos(nose)
        ox, oy, oz = LIDAR * math.cos(lean) * math.sin(nose), -LIDAR * math.sin(lean), LIDAR * math.cos(lean) * math.cos(nose)
        over = z0 + oz + wz[:, None] * far - at(z, x + ox + wx[:, None] * far, oy + by[:, None] * far)
        hit, i, k = (over < 0).any(1), np.maximum((over < 0).argmax(1), 1), np.arange(RAYS)
        r = far[i - 1] + (far[i] - far[i - 1]) * np.clip(over[k, i - 1] / np.maximum(over[k, i - 1] - over[k, i], 1e-9), 0, 1)
        r = r[hit] + g.normal(0, NOISE, hit.sum())
        p = np.c_[ax[hit] * r, ay[hit] * r, LIDAR + az[hit] * r]
        p[:, 2] += tilt * p[:, 0] + roll * p[:, 1]
        finder.add(p, (x, 0.0, 0.0))
        marks.walls(finder.edges, (x, 0.0, 0.0), lambda q: abs(q[:, 1]) < 1.35, False, TURN)
        out.append(any(e.rose > 1 and e.rises > .018 and -e.height > .020 for e in marks.marked))
    return out


if __name__ == "__main__":
    kind, first, end = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    wrong = 0
    for n in range(first, end):
        z, tilt, roll, words = ground(kind, n)
        walls = drive(z, tilt, roll, n)
        good = not any(walls) if kind == "step" else all(walls[-5:])          # for a slab: the wall stands for the last half metre
        wrong += not good
        if not good:
            print(n, words, "".join("#" if q else "." for q in walls), flush=True)
    print(f"{kind}: {wrong} of {end - first} wrong")
