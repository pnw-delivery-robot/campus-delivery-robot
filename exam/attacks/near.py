"""The attacker's cases that the trip exam can't drive: edges and walls close beside the cart, backing by hand, the start test of the brakes. SIMULATION ONLY.

    python exam/attacks/near.py                       # every case, each with the same drive without the trouble
    python exam/attacks/near.py --only brake --n 20

They run on the repo's own quick rigs (tests/drive_onto and cart_base/test), without ROS. The stop programs are the cart's real ones. What is
counted is harm: a wheel over an edge, a hit, a cart that can't leave, brakes that don't hold. These cases find faults; they are no pass line and
fail nothing. README.md says how likely each is on the route.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys
from collections.abc import Callable
from dataclasses import dataclass
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("tests/drive_onto", "cart_base", "cart_base/test", "cart_perception")]
import pushed                                          # noqa: E402 - found through the path above, which it makes longer itself
import scenes                                          # noqa: E402 - the same
from braked_cart import BrakedCart                     # noqa: E402 - the same
from cart_base.roboclaw_core import Config             # noqa: E402 - the same
from cart_base.stop_loop import StopLoop               # noqa: E402 - the same
from cart_base.wheels import Wheels                    # noqa: E402 - the same
from rig import DT, read_params                        # noqa: E402 - the same
from walks import motion, noise                        # noqa: E402 - the same
from wired_cart import CART, Pins                      # noqa: E402 - the same
from world import Scene, person                        # noqa: E402 - the same

HALF, AXLE_TO_BUMPER = .277, .2565                     # m, the cart's outline
FAR = 50.0                                             # m, as good as endless here


def cart(scene: Scene, seed: int, who: str = "drives itself") -> pushed.Pushed:
    p, g = read_params(ROOT / "params" / "cart.yaml"), np.random.default_rng([seed, 4242])
    return pushed.Pushed(ROOT, p, scene, noise("exam", g), motion("exam", g, p["drivetrain"]["service_speed"]), seed, who)


def straight(rig, _t):
    return rig.pace, -.8 * rig.yaw - .3 * rig.y


# ---- an edge beside the cart

def along_an_edge(seed: int, deep: float, water: float = 0.0) -> bool:
    """Drifts at 3 to 25 degrees towards an edge 5 to 40 cm beside the tyre. water: m of it at the foot of the edge, which sends 97 % of the 3D lidar's light away"""
    g = np.random.default_rng([seed, 1])
    side, room = int(g.choice((-1, 1))), g.uniform(.05, .40)
    deep = deep or g.uniform(.12, .16)
    slant, at = side * math.radians(g.uniform(3, 25)), HALF + room
    c = cart(Scene([], ((-FAR, 0.0), (at, 0.0), (at + .004, -deep), (4 * FAR, -deep)), skew=side * math.pi / 2, lawn=None), seed)
    dry = c.world.cast

    def wet(origins, rays):
        r, lost = dry(origins, rays)
        p = origins + rays * np.where(np.isfinite(r), r, 0)[:, None]
        u = c.world.along(p[:, 0], p[:, 1])
        return r, np.where((u > at) & (u < at + water) & np.isfinite(r), .97, lost)
    c.world.cast = wet
    return bool(c.go(lambda rig, _t: (rig.pace, 1.5 * (slant - rig.yaw)), 14.0).hit)


def filled_gutter(seed: int, under_the_top: float) -> bool:
    """Drives at a 15 cm kerb down whose gutter is full of leaves or ploughed snow, up to so many m under its top. The sensors see the fill and a wheel sinks in"""
    g = np.random.default_rng([seed, 55])
    x, wide, skew = g.uniform(3, 4), g.uniform(.5, 1), math.radians(g.uniform(-45, 45))
    at = x * math.cos(skew)
    shape = ((-FAR, 0.0), (at, 0.0), (at + .02, -under_the_top), (at + wide, -under_the_top), (at + wide + .3, -.15), (4 * FAR, -.15))
    c, over = cart(Scene([], shape, skew=skew, lawn=None), seed), []

    def drive(rig, _t):
        q, s = math.cos(rig.yaw), math.sin(rig.yaw)
        over.append(any(float(rig.world.along(rig.x + a * q - b * s, rig.y + a * s + b * q)) > at + .02 for a, b in rig.wheels[:2]))
        return straight(rig, _t)
    c.go(drive, 14.0)
    return any(over)


# ---- what the guard remembers

def after_the_loader(seed: int, somebody: bool) -> bool:
    """Somebody stands beside the box for 8 s and leaves. 3 s later the autopilot wants to curve round a thing ahead. True: it still stands after 60 s"""
    g = np.random.default_rng([seed, 31])
    side, x = int(g.choice((-1, 1))), g.uniform(-.25, .05)
    things = person(x, side * (HALF + .06 + g.uniform(.12, .30)), 0.0, side * 1.0)
    for q in things:
        q.starts = 8.0
    radius = g.uniform(.6, 1.2)

    def drive(rig, t):
        if t < 11:
            return 0.0, 0.0
        v = min(rig.pace, .4 * radius)
        return (v, -side * v / radius) if rig.drive.metres < 1.0 else (rig.pace, 0.0)
    return cart(Scene(things if somebody else [], lawn=None), seed).go(drive, 71.0).metres < .9


def slipped_then_back(seed: int, slip: float) -> bool:
    """Passes a thing while the drive wheels slip for so many m, as at a lip, and backs up by keyboard. True: it hits the thing"""
    g = np.random.default_rng([seed, 20])
    kind = str(g.choice(("person", "bin", "bollard", "chair", "low box 10 to 20 cm")))
    things, driver, seconds = scenes.backing_seen(g, kind, .55)
    c, left = cart(Scene(things, lawn=None), seed, "keyboard"), [slip]

    def drive(rig, t):
        if left[0] > 0 and rig.x > 1.9:                 # the wheels turn and the cart does not
            d = min(max(rig.v, 0) * DT, left[0])
            left[0] -= d
            rig.x, rig.y = rig.x - d * math.cos(rig.yaw), rig.y - d * math.sin(rig.yaw)
        return driver(rig, t)
    return bool(c.go(drive, seconds).hit)


def back_beside_a_wall(seed: int, wall: bool) -> bool:
    """Drives 5 m beside a wall 35 to 50 cm away and backs straight out. True: it does not get back"""
    g = np.random.default_rng([seed, 22])
    at = int(g.choice((-1, 1))) * (HALF + g.uniform(.35, .50) + .05)
    c, back = cart(Scene(scenes._walls((-3, at, 12, at)) if wall else [], lawn=None), seed, "keyboard"), [False]

    def drive(rig, t):
        back[0] = back[0] or rig.x > 5 or t > 25
        return (-rig.pace, -.8 * rig.yaw + .3 * rig.y) if back[0] else straight(rig, t)
    c.go(drive, 50.0)
    return c.x > .5


# ---- the brakes

def braked(seed: int, slope: float) -> tuple[BrakedCart, random.Random]:
    g = random.Random(f"near{seed}")
    c = BrakedCart(seed=seed, late=g.choice([0, .01, .02]), slope=slope, kp=g.uniform(.3, 4), ki=g.uniform(1, 20))
    c.board.mass = 25.3
    return c, g


def press_green(c: BrakedCart) -> None:
    c.run(60, lambda: c.loop.heartbeat.state in ("press green", "fault"))
    c.board.green = True
    c.run(.3)
    c.board.green = False


def brakes_stuck_open(seed: int, stuck: bool) -> bool:
    """Both brakes stay open though their coils get the right current. By hand, green, 2 s of driving up a 1:12 ramp, red button. True: it drove, and rolls over 1 m in the next 60 s"""
    c, _ = braked(seed, -1 / 12)
    c.board.sticks_open = [stuck, stuck]
    press_green(c)
    c.run(2)
    c.ask = (.3, 0)
    at = c.board.way
    c.run(2)
    drove, at = abs(c.board.way - at) > .3, c.board.way
    c.board.button = True
    c.run(60)
    return drove and abs(c.board.way - at) > 1.0


def dead_brake_and_restart(seed: int, restart: bool) -> bool:
    """The start test finds a brake that does not hold. True: afterwards the cart can be driven by hand"""
    c, _ = braked(seed, 1 / 12)
    c.ready()
    c.board.brake[seed % 2] = .1
    c.start()
    if not c.w.bad:
        raise RuntimeError("the start test should have found this brake")
    c.who, c.ask = "hand:walk", (0, 0)
    c.run(1)
    if restart:
        c.board.step(1.0)
        c.loop = StopLoop(Pins(c.board))
        c.w = Wheels(lambda: c.board, Config.from_params(CART), lambda: (1.8e9 + c.board.now, c.board.now), True, c.loop)
        press_green(c)
    c.run(2)
    at, c.ask = c.board.way, (.3, 0)
    c.run(2)
    return abs(c.board.way - at) > .3


def hang_before_green(seed: int, seconds: float) -> bool:
    """The Pi hangs once while it waits for the green button. True: a fault that only a laptop clears"""
    c, g = braked(seed, 0.0)
    c.run(60, lambda: c.loop.heartbeat.state == "press green")
    c.run(g.uniform(.1, 2))
    if seconds:
        c.board.step(seconds)
    c.run(.3)
    return c.loop.heartbeat.state == "fault"


@dataclass
class Case:
    name: str
    harm: str
    run: Callable[..., bool]
    trouble: float
    control: float


CASES = [
    Case("edge beside, water in the gutter", "a wheel over the edge", lambda s, x: along_an_edge(s, 0.0, x), .6, 0.0),
    Case("edge beside, 1.2 m deep (control: 15 cm)", "a wheel over the edge", along_an_edge, 1.2, .15),
    Case("edge beside, 6 cm deep (control: 8 cm)", "a wheel over the edge", along_an_edge, .06, .08),
    Case("gutter filled to 2 cm under the kerb (control: 8 cm)", "a front wheel over the edge", filled_gutter, .02, .08),
    Case("loader stood beside it and left", "stands for 60 s", after_the_loader, True, False),
    Case("wheels slipped 0.6 m, then back", "a hit", slipped_then_back, .6, 0.0),
    Case("back out beside a wall", "does not get back", back_beside_a_wall, True, False),
    Case("both brakes stuck open", "drives, then rolls after the red button", brakes_stuck_open, True, False),
    Case("dead brake found, program restarted", "drives by hand", dead_brake_and_restart, True, False),
    Case("Pi hangs 0.35 s before green", "a fault only a laptop clears", hang_before_green, .35, 0.0),
]


def one(job: tuple[int, int, bool]) -> bool:
    k, seed, trouble = job
    c = CASES[k]
    return bool(c.run(seed, c.trouble if trouble else c.control))


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--only", default="")
    a.add_argument("--n", type=int, default=10)
    a.add_argument("--first", type=int, default=3000, help="the first seed")
    a.add_argument("--jobs", type=int, default=os.cpu_count())
    args = a.parse_args()
    chosen = [k for k, c in enumerate(CASES) if args.only in c.name]
    jobs = [(k, args.first + i, trouble) for k in chosen for trouble in (True, False) for i in range(args.n)]
    with Pool(args.jobs) as pool:
        done = dict(zip(jobs, pool.map(one, jobs, chunksize=1)))
    print("| Case | Harm | With the trouble | Without |\n|---|---|---|---|")
    for k in chosen:
        c, n = CASES[k], [sum(v for (q, _, t), v in done.items() if q == k and t == trouble) for trouble in (True, False)]
        print(f"| {c.name} | {c.harm} | {n[0]} of {args.n} | {n[1]} of {args.n} |")


if __name__ == "__main__":
    main()
