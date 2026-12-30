"""Clear walks: nothing stands in the cart's lane, so every stop on them is a false one, unless somebody really gets in the way. SIMULATION ONLY."""
from __future__ import annotations

import math

import numpy as np
from rig import Motion
from world import Noise, Scene, Thing, person

LENGTH = 25.0                                          # m of each drive
KINDS = ("people beside", "empty lawn", "walls", "ramps", "steps up to 13 mm", "falling snow")


def triangular(g, low, typical, high):
    return float(g.triangular(low, typical, high))


def signed(g, *lth):
    return triangular(g, *lth) * g.choice((-1, 1))


def noise(mix: str, g) -> Noise:
    """The two sets of guesses.
    december: what the review of 24 December wrote down for the runs behind `about 75 per 100 m` (team_perception.md, 4).
    exam: guesses.yaml of the frozen trip exam, and imperfections.yaml for what the exam leaves out. Nobody has measured either."""
    if mix == "december":
        return Noise(l2=g.uniform(.01, .04), c1=triangular(g, .005, .012, .03), tof=.005, tof_lost=g.uniform(.005, .02), late=g.uniform(.05, .35),
                     curb_late=g.uniform(.03, .10), jitter=.03)
    tilt = tuple(math.radians(signed(g, 0, .5, 1.5)) for _ in range(4))
    return Noise(l2=triangular(g, .008, .012, .020), c1=triangular(g, .005, .010, .030), tof=triangular(g, .003, .005, .010), tof_lost=triangular(g, 0, .005, .02),
                 late=triangular(g, .03, .08, .20), curb_late=triangular(g, .02, .04, .08), jitter=.015, tilt=tilt[:2], c1_tilt=tilt[2:])


def motion(mix: str, g, speed: float) -> Motion:
    if mix == "december":
        return Motion(speed=speed, decel=2.0, delay=g.uniform(.12, .35))
    return Motion(speed=speed, accel=triangular(g, .6, .8, 1.0), decel=triangular(g, .8, 1.5, 2.2), delay=triangular(g, .05, .12, .20),
                  odom_scale=1 + signed(g, 0, .01, .04))


def passers_by(g, room: tuple[float, float, float], every: float, speed: float) -> list[Thing]:
    """People who walk by at `room` metres of air, both ways, one about every `every` metres of the cart's way"""
    out = []
    for k in range(int(LENGTH / every) + 2):
        side, way, v = g.choice((-1, 1)), g.choice((-1, 1)), triangular(g, .8, 1.3, 1.7)
        meet = (k + g.uniform(0, 1)) * every           # where the two pass each other
        x = meet - way * v * meet / speed
        if abs(x) < .8:
            continue
        out += person(x, side * (.277 + .18 + triangular(g, *room)), way * v, 0.0, who=f"passer-by {k}")
    return out


def companion(g, speed: float) -> list[Thing]:
    """The one who always walks beside the cart (trip exam: 0.25 to 0.5 m of air). Walks on when the cart stops: the next one is a passer-by."""
    side = g.choice((-1, 1))
    return person(triangular(g, -.3, -.05, .2), side * (.277 + .18 + triangular(g, .25, .35, .5)), speed, 0.0, who="companion")


def scene(kind: str, g, speed: float) -> Scene:
    if kind == "people beside":
        return Scene(companion(g, speed) + passers_by(g, (.25, .6, 1.5), 6.0, speed), lawn=1.4)
    if kind in ("empty lawn", "falling snow"):
        return Scene([], lawn=1.4)
    if kind == "walls":
        walls = [Thing(12, s * g.uniform(.75, 1.4), 0, 2.5, a=20, b=.05) for s in (-1, 1)]
        return Scene(walls + companion(g, speed)[:0], lawn=None)
    if kind == "ramps":
        x, knots, z = 3.0, [(-50.0, 0.0)], 0.0
        while x < LENGTH + 8:
            rise, run = g.choice((-1, 1)) * .15, g.uniform(1.8, 2.4)
            knots += [(x, z), (x + run, z + rise)]
            x, z = x + run + g.uniform(1.5, 4), z + rise
        return Scene(companion(g, speed), (*knots, (200.0, z)), skew=math.radians(g.uniform(-15, 15)), lawn=None)
    x, knots, z = 1.5, [(-50.0, 0.0)], 0.0
    while x < LENGTH + 8:                              # slabs that stand up or lie low by up to 13 mm, which the casters climb
        up = g.choice((-1, 1)) * g.uniform(.002, .013)
        knots += [(x, z), (x + .003, z + up)]
        x, z = x + g.uniform(1, 3), (z + up) * .5
        knots.append((x - .3, z))
    return Scene(companion(g, speed), (*knots, (200.0, z)), skew=math.radians(g.uniform(-20, 20)), lawn=1.4)


def make(kind: str, mix: str, seed: int, speed: float) -> tuple[Scene, Noise, Motion]:
    g = np.random.default_rng([seed, KINDS.index(kind)])
    n, m = noise(mix, g), motion(mix, g, speed)
    if kind == "falling snow":
        n.stray = g.uniform(.0005, .004)               # share of the beams that meet a flake; a car's lidar counted 0.04 to 2.5 % (CADC)
    return scene(kind, g, speed), n, m
