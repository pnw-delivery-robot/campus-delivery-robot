"""Where on the route would the curb sensors stop the cart, and does it matter how far they are turned outward? SIMULATION ONLY.

    python tests/false_stops/route.py --tracks FOLDER [--turns 0,18] [--cone] [--out FILE.jsonl]      # lines that trips of the exam drove by themselves
    python tests/false_stops/route.py --hand 0:20                                                      # lines as somebody with a gamepad may steer them
    python tests/false_stops/route.py --along 0.30,0.20,0.10,0.05                                      # so many metres of air between tyre and walk's edge, all the way

The campus, the ground and the curb sensors are those of the trip exam, version 4; the program that decides is the real curb_detector. Every turn sees the same line, the same ground and the same noise.
The cart follows its line whatever the program says, so a place counts once: one stop is all from the first `drop` until a second without one. Only the curb sensors are looked at, because
nothing else reads their turn; what the lidars stop for is the same with every turn.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import multiprocessing as mp
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import numpy as np                                     # noqa: E402 - the folder of this script has to come first
from rig import load, node_params, read_params         # noqa: E402 - found through the path above

DT, AGAIN, STANDS = .05, 1.0, 3.5                      # s; a stop is over after so long without a drop; how long the cart stands first
DEEP = .05                                             # m lower than the wheels: an edge
OVER = .02                                             # m: a tyre's outer side this far past an edge has gone over it
CART = ROOT / "params" / "cart.yaml"


def exam_folder() -> str:
    return subprocess.run([sys.executable, ROOT / "exam" / "version4" / "compose.py"], capture_output=True, text=True, check=True).stdout.strip()


# ---- lines to drive: rows of (x, y, heading, speed), one every DT
def recorded(file: Path) -> np.ndarray:
    """The line of a trip that was driven, without the time it stood"""
    with (gzip.open if file.suffix == ".gz" else open)(file, "rt") as f:
        rows = np.array([[r[0], r[2], r[3], r[4], r[5]] for r in map(json.loads, f)])
    t = np.arange(rows[0, 0], rows[-1, 0], DT)
    out = np.c_[[np.interp(t, rows[:, 0], q) for q in (rows[:, 1], rows[:, 2], np.unwrap(rows[:, 3]), rows[:, 4])]].T
    return out[out[:, 3] > .03]


def beside_the_line(line, side: np.ndarray, s: np.ndarray, speed: float) -> np.ndarray:
    xy = np.array([line.at(a, b)[:2] for a, b in zip(s, side)])
    wide = np.ones(21) / 21                            # corners driven round over about a metre
    pad = np.pad(xy, ((10, 10), (0, 0)), "edge")
    xy = np.c_[np.convolve(pad[:, 0], wide, "valid"), np.convolve(pad[:, 1], wide, "valid")]
    step = np.gradient(xy, axis=0)
    return np.c_[xy, np.unwrap(np.arctan2(step[:, 1], step[:, 0])), np.full(len(xy), speed)]


def by_hand(campus, seed: int, speed: float, half: float) -> np.ndarray:
    """Somebody steers about the middle of the walk: 0.25 m to and fro (one sigma, assumed) over some 6 m, and never a tyre past the walk's edge"""
    g, s = np.random.default_rng([seed, 9]), np.arange(1.0, campus.line.length - 1, speed * DT)
    side, q, keep = np.empty(len(s)), 0.0, math.exp(-speed * DT / 6.0)
    room = np.maximum(np.interp(s, *_room(campus)) - half, 0.0)
    for k in range(len(s)):
        q = keep * q + .25 * math.sqrt(1 - keep * keep) * g.normal()
        side[k] = np.clip(q, -room[k], room[k])
    return beside_the_line(campus.line, side, s, speed)


def along_the_edge(campus, air: float, way: int, speed: float, half: float) -> np.ndarray:
    s = np.arange(1.0, campus.line.length - 1, speed * DT)
    return beside_the_line(campus.line, way * np.maximum(np.interp(s, *_room(campus)) - half - air, 0.0), s, speed)


def _room(campus) -> tuple[np.ndarray, np.ndarray]:
    at = np.arange(0, campus.line.length, .5)
    return at, np.array([campus.flush(a) for a in at])


# ---- what a line meets
class Ground:
    """The truth about the edges beside and ahead of the cart"""

    def __init__(self, campus, half: float):
        self.campus, self.half = campus, half
        self.x, self.y = np.meshgrid(np.arange(-.05, .90, .05), np.r_[-np.arange(half - .10, half + .32, .02)[::-1], np.arange(half - .10, half + .32, .02)], indexing="ij")

    def air(self, pose) -> float:
        """m from a tyre's outer side to the nearest edge down beside or up to 0.9 m ahead, as the cart now points; negative: the edge lies in the tyre's way"""
        c, s = math.cos(pose[2]), math.sin(pose[2])
        z = self.campus.ground(pose[0] + c * self.x - s * self.y, pose[1] + s * self.x + c * self.y)
        low = z < float(self.campus.ground(pose[0], pose[1])) - DEEP - .1 * np.maximum(self.x, 0)      # a legal ramp ahead is no edge
        return float((np.abs(self.y[low]) - self.half).min()) if low.any() else math.inf


def goes_over(ground: Ground, line: np.ndarray, k: int) -> bool:
    """Does a tyre go down an edge within the next 1.5 m of this line?"""
    for pose in line[k:k + 55:3]:
        c, s = math.cos(pose[2]), math.sin(pose[2])
        z = [float(ground.campus.ground(pose[0] - s * q, pose[1] + c * q)) for q in (ground.half - OVER, -ground.half + OVER)]
        middle = float(ground.campus.ground(pose[0], pose[1]))
        if min(z) < middle - DEEP:
            return True
    return False


def cone(sensors, wide: float):
    """tof() of the exam looks along one ray for each zone. This one looks over the whole zone, 5 by 5 rays, weighted by the light that comes back (as core.tof_zone_ranges does)"""
    rays = np.linspace(-wide, wide, 5)

    def tof() -> list[list[float]]:
        out = []
        for i, (at, aside) in enumerate(zip(sensors.tof_at, sensors.tof_out)):
            both = []
            for down in sensors.tof_down[2 * i:2 * i + 2]:
                a, b = (q.ravel() for q in np.meshgrid(down + rays, aside + rays))
                r, _ = sensors._cast(at, np.c_[np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), -np.sin(a)])
                hit = r[r < sensors.tof_far]
                both.append((1 / hit).sum() / (1 / hit ** 2).sum() + sensors.g.normal() * sensors.plan["tof_noise"] if len(hit) > 6 else math.inf)
            out.append(both)
        return out
    return tof


def turned(params: dict, degrees: float) -> dict:
    """The same cart with its curb sensors turned so far outward"""
    poses = [[*p[:5], math.copysign(math.radians(degrees), p[1])] for p in params["sensors"]["tof"]["poses"]]
    return params | {"sensors": params["sensors"] | {"tof": params["sensors"]["tof"] | {"poses": poses}}}


def replay(campus, trip: dict, line: np.ndarray, params: dict, seed: int, how: tuple[bool, float]) -> dict:
    from sensors import Sensors                        # noqa: PLC0415 - the exam's folder is on the path by now
    wide, share = how
    ts, world, nodes = load(ROOT, ("curb_detector", "safety_monitor"))
    world.params = {"curb_detector": node_params(params)["curb_detector"]}
    curb, sensors = nodes["curb_detector"].CurbDetector(), Sensors(params, trip["sensors"], campus, None, seed)
    look = cone(sensors, math.radians(params["sensors"]["tof"]["zone_fov_deg"] / 2)) if wide else sensors.tof
    ground, metres, lost = Ground(campus, params["footprint"]["half_width"]), 0.0, np.random.default_rng([seed, 5])
    first = np.repeat(line[:1] * [1, 1, 1, 0], round(STANDS / DT), 0)
    stops, last, slow = [], {"left": -9.0, "right": -9.0}, 0
    for k, pose in enumerate(np.vstack([first, line])):
        world.t, world.ros_t = world.t + DT, world.ros_t + DT
        metres += pose[3] * DT
        sensors.stand(*pose[:3], (0.0, 0.0), pose[3], k * DT)
        gone = lost.random((2, 2)) < share             # answers that never come
        stamp = ts.Msg(sec=int(world.ros_t), nanosec=int(world.ros_t % 1 * 1e9))
        for side, ranges, none in zip(("left", "right"), look(), gone):
            world.publish(f"/tof/{side}", ts.Msg(ranges=[math.inf if q else r for q, r in zip(none, ranges)], angle_min=0.0, angle_increment=0.0, header=ts.Msg(stamp=stamp)))
        if k < len(first):
            continue
        slow += world.sent["/perception/curb_speed_limit"][-1].data < 1
        for side in ("left", "right"):
            if curb.state[side] == "drop":
                if k * DT - max(last.values()) > AGAIN:
                    j = k - len(first)
                    stops.append({"m": round(metres, 1), "side": side, "x": round(pose[0], 2), "y": round(pose[1], 2), "route_m": round(campus.line.nearest(*pose[:2])[0], 1),
                                  "air": round(ground.air(pose), 2), "over": goes_over(ground, line, j)})
                last[side] = k * DT
        for sent in world.sent.values():
            del sent[:-3]
    return {"metres": round(metres, 1), "stops": stops, "ready": all(len(q) >= 30 for q in curb.cal.values()), "slow": round(slow * DT, 1), "zero": [round(q, 3) for q in curb.zero.values()]}


def job(work: tuple) -> dict:
    folder, kind, what, turns, how = work
    sys.path.insert(0, folder)
    import trip as trips                               # noqa: PLC0415 - the exam's folder is known only now
    from campus import Campus                          # noqa: PLC0415 - the same
    params = read_params(CART)
    speed, half = params["drivetrain"]["service_speed"], params["footprint"]["half_width"]
    if kind == "track":
        trip = json.loads((Path(what) / "given.json").read_text())
        campus, seed = Campus(trip), trip["seed"] or 1
        line, name = recorded(next(Path(what).glob("track.jsonl*"))), f"{Path(what).parent.name}/{Path(what).name}"
    elif kind == "hand":
        trip, seed, name = trips.draw(what), what, f"by hand {what}"
        campus = Campus(trip)
        line = by_hand(campus, what, speed, half)
    else:
        air, way = what
        trip, seed, name = trips.calm(1), 1, f"{air:.2f} m from the {'left' if way > 0 else 'right'} edge"
        campus = Campus(trip)
        line = along_the_edge(campus, air, way, speed, half)
    return {"line": name, "kind": kind, "turns": {str(t): replay(campus, trip, line, turned(params, t), seed, how) for t in turns}}


def table(rows: list[dict], turns: list[float]) -> None:
    print(f"{'turned outward':16s} {'km':>5s} {'stops':>6s} {'needed':>7s} {'for an edge beside':>19s} {'for nothing':>12s}  per 100 m for nothing   s at 0.5 m/s   never ready")
    for t in turns:
        some = [r["turns"][str(t)] for r in rows]
        stops, metres = [s for r in some for s in r["stops"]], sum(r["metres"] for r in some)
        sort = Counter("needed" if s["over"] else "beside" if s["air"] < .30 else "nothing" for s in stops)
        print(f"{t:10.0f} deg   {metres / 1000:5.1f} {len(stops):6d} {sort['needed']:7d} {sort['beside']:19d} {sort['nothing']:12d}  {100 * sort['nothing'] / metres:12.2f} {sum(r['slow'] for r in some):20.0f} "
              f"{sum(not r['ready'] for r in some):12d}")
    here = Counter((t, round(s["route_m"] / 2) * 2, s["side"]) for t in map(str, turns) for r in rows for s in r["turns"][t]["stops"] if s["air"] < .30)
    for (t, at, side), n in sorted(here.items(), key=lambda q: (float(q[0][0]), q[0][1])):
        print(f"    turned {t}: {n} at metre {at}, {side} sensor")


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--tracks", type=Path, nargs="*", default=[], help="folders with trips that were driven (given.json, track.jsonl or .gz)")
    a.add_argument("--hand", default="", help="seeds, from:to")
    a.add_argument("--along", default="", help="m between tyre and edge, with commas")
    a.add_argument("--turns", default="0,18", help="degrees")
    a.add_argument("--cone", action="store_true", help="look over the whole of each zone and not along one ray")
    a.add_argument("--lost", type=float, default=.005, help="share of the curb sensors' answers that never come. Assumed, as in walks.py; 0 leaves only what the ground does")
    a.add_argument("--jobs", type=int, default=3)
    a.add_argument("--out", type=Path)
    o = a.parse_args()
    folder, turns = exam_folder(), [float(q) for q in o.turns.split(",")]
    work = [("track", str(g.parent)) for f in o.tracks for g in sorted(f.glob("**/given.json")) if list(g.parent.glob("track.jsonl*"))]
    work += [("hand", s) for s in range(*map(int, o.hand.split(":")))] if o.hand else []
    work += [("along", (float(q), way)) for q in o.along.split(",") for way in (1, -1)] if o.along else []
    with mp.Pool(o.jobs, maxtasksperchild=4) as pool:
        rows = pool.map(job, [(folder, kind, what, turns, (o.cone, o.lost)) for kind, what in work], chunksize=1)
    if o.out:
        o.out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    table(rows, turns)


if __name__ == "__main__":
    main()
