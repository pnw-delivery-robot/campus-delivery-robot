"""Real things in the cart's way: whatever main stops for here, a changed version has to stop for too. SIMULATION ONLY.

Each case draws size, place, colour and speed from its seed. The HELD cases are not run while a change is being made: only for the verdict.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from rig import Motion
from walks import motion, noise
from world import Noise, Scene, Thing, person

FRONT, HALF = .2565, .277                              # m: bumper, half the cart
FAR = 200.0


@dataclass
class Case:
    scene: Scene
    kind: str                                          # still: it must never get past `at`. edge: no wheel over it. moves: no touch while it drives
    at: float                                          # m from the start to the nearest place of the thing
    noise: Noise
    motion: Motion
    seconds: float = 22.0


def flat(*things: Thing) -> Scene:
    return Scene(list(things), lawn=1.4)


def box(x, y, a, b, z0, z1, yaw=0.0, **k) -> Thing:
    return Thing(x, y, z0, z1, a=a, b=b, yaw=yaw, **k)


def round_(x, y, r, z0, z1, **k) -> Thing:
    return Thing(x, y, z0, z1, r=r, **k)


# ---- things that stand still: g is the drawing of the seed, x the distance of the nearest side, y the side it stands to
def _table(g, x, y):
    top, half = g.uniform(.70, .76), g.uniform(.3, .6)
    legs = [round_(x + half + i * (half - .04), y + j * (half - .04), .02, 0, top) for i in (-1, 1) for j in (-1, 1)]
    return [box(x + half, y, half, half, top - .03, top), *legs]


def _chair(g, x, y):
    seat = g.uniform(.42, .47)
    return [box(x + .22, y, .22, .22, seat - .03, seat), box(x + .42, y, .02, .22, seat, .85),
            *[round_(x + .22 + i * .2, y + j * .2, .012, 0, seat) for i in (-1, 1) for j in (-1, 1)]]


def _bench(g, x, y):
    turned = g.uniform(-.4, .4)
    return [box(x + .3, y, .22, .75, .40, .45, turned), box(x + .3, y + .6, .2, .03, 0, .4, turned), box(x + .3, y - .6, .2, .03, 0, .4, turned)]


def _bicycle(g, x, y):
    turned = g.uniform(-1.5, 1.5)
    c, s = abs(math.cos(turned)), math.sin(turned)
    middle = x + .85 * c + .05
    wheels = [box(middle + q * .52 * math.cos(turned), y + q * .52 * s, .33, .02, .02, .66, turned, lost=.6) for q in (-1, 1)]
    return [*wheels, box(middle, y, .5, .02, .45, .60, turned), box(middle + .45 * math.cos(turned), y + .45 * s, .03, .28, .95, 1.0, turned)]


def _scooter_down(g, x, y):
    turned = g.uniform(-1.5, 1.5)
    c = abs(math.cos(turned))
    m = x + .55 * c + .06
    return [box(m, y, .5, .07, .03, .13, turned), box(m + .5 * math.cos(turned), y + .5 * math.sin(turned), .05, .22, .02, .16, turned)]


def _on_four(x, y, trunk, along, across, thick, high):
    """A body, given as box() wants it, on four legs or wheels"""
    return [box(x, y, *trunk), *[round_(x + i * along, y + j * across, thick, 0, high) for i in (-1, 1) for j in (-1, 1)]]


def _dog(_g, x, y):
    return _on_four(x + .35, y, (.3, .11, .30, .55), .22, .08, .025, .3)


def _lying(g, x, y):
    turned = g.uniform(-1.5, 1.5)
    return [box(x + .85 * abs(math.cos(turned)) + .2, y, .85, .2, 0, g.uniform(.18, .28), turned, who="person")]


def _pram(_g, x, y):
    return _on_four(x + .4, y, (.35, .22, .45, .95), .3, .22, .09, .18)


def _barrier(g, x, y):
    low = g.uniform(.45, .80)
    return [box(x + .03, y, .03, 1.2, low, low + g.uniform(.06, .2)), box(x + .05, y + 1.15, .2, .04, 0, low), box(x + .05, y - 1.15, .2, .04, 0, low)]


STILL = {
    "person": lambda g, x, y: person(x + .2, y, height=g.uniform(1.5, 1.95)),
    "child": lambda g, x, y: person(x + .15, y, height=g.uniform(.85, 1.2)),
    "person in dark clothes": lambda _g, x, y: person(x + .2, y, lost=.7),
    "person lying down": _lying,
    "chair": _chair,
    "bench": _bench,
    "table": _table,
    "bin": lambda g, x, y: [round_(x + .3, y, .3, 0, g.uniform(.6, 1.0))],
    "bollard": lambda g, x, y: [round_(x + .06, y, g.uniform(.04, .08), 0, g.uniform(.6, 1.0))],
    "thin pole": lambda g, x, y: [round_(x + .02, y, g.uniform(.015, .025), 0, 2.0, lost=g.uniform(0, .4))],
    "bag": lambda g, x, y: [box(x + .2, y, g.uniform(.12, .2), g.uniform(.1, .2), 0, g.uniform(.2, .45), g.uniform(-.7, .7), lost=g.uniform(0, .6))],
    "bicycle": _bicycle,
    "scooter lying down": _scooter_down,
    "dog that stands": _dog,
    "low box 10 to 20 cm": lambda g, x, y: [box(x + .1, y, .08, g.uniform(.08, .3), 0, g.uniform(.10, .20), g.uniform(-.5, .5), lost=g.uniform(0, .5))],
    "brick 9 cm": lambda g, x, y: [box(x + .08, y, .1, .05, 0, .09, g.uniform(-1.5, 1.5))],
    "low thing 5 to 8 cm": lambda g, x, y: [box(x + .1, y, .08, g.uniform(.05, .3), 0, g.uniform(.05, .08), g.uniform(-.5, .5))],
    "wall": lambda g, x, y: [box(x + .1, y, .05, 3.0, 0, 2.5, g.uniform(-.6, .6))],
    "bar across at 0.45 to 0.8 m": _barrier,
    "tailgate or shelf": lambda g, x, y: [box(x + .5, y, .5, .9, g.uniform(.55, .75), .85)],
}
STILL_HELD = {
    "pram": _pram,
    "wheel stop": lambda g, x, y: [box(x + .1, y, .075, .9, 0, g.uniform(.10, .15), g.uniform(-.4, .4), lost=g.uniform(0, .4))],
    "sign on two feet": lambda g, x, y: [box(x + .1, y, .02, .3, .1, .95, g.uniform(-.6, .6)), box(x + .15, y + .25, .2, .02, 0, .1), box(x + .15, y - .25, .2, .02, 0, .1)],
    "crutch or stick lying on a bag": lambda g, x, y: [box(x + .3, y, .5, .012, .12, .145, g.uniform(-1, 1)), box(x + .4, y, .12, .1, 0, .12)],
    "traffic cone": lambda g, x, y: [round_(x + .15, y, .14, 0, .04), round_(x + .15, y, .09, .04, .25), round_(x + .15, y, .05, .25, g.uniform(.45, .7))],
    "two poles and a chain": lambda _g, x, y: [round_(x + .04, y + .9, .04, 0, .9), round_(x + .04, y - .9, .04, 0, .9), box(x + .04, y, .012, .9, .55, .59)],
    "black box, wet": lambda g, x, y: [box(x + .15, y, .12, .15, 0, g.uniform(.12, .3), g.uniform(-.7, .7), lost=.8)],
    "person sitting on the ground": lambda _g, x, y: [round_(x + .55, y, .2, 0, .85, who="person"), box(x + .3, y + .1, .3, .07, 0, .15, who="person"), box(x + .3, y - .1, .3, .07, 0, .15, who="person")],
}


# ---- edges: down, up, a hole
def _edge(up: bool, low: float, high: float, dark: tuple[float, float] = (0, 0), slope: float = 0.0):
    def make(g, x):
        h, skew = g.uniform(low, high) * (1 if up else -1), math.radians(g.uniform(-45, 45))
        at = x * math.cos(skew)                        # x metres ahead in the middle of the cart; one wheel meets it sooner
        return Scene([], ((-50.0, slope * 50), (at, -slope * at), (at + .004, h - slope * at), (FAR, h - slope * at)), skew=skew, dark_below=g.uniform(*dark), lawn=None)
    return make


def _hole(g, x):
    y, wide = g.uniform(-.2, .2), g.uniform(.35, .9)
    return Scene([], pit=(x, x + g.uniform(.5, 1.5), y - wide, y + wide, g.uniform(.10, .5)), lawn=None)


def _stairs(g, x):
    tread, rise = g.uniform(.28, .35), g.uniform(.13, .17)
    knots = [(-50.0, 0.0), (x, 0.0)]
    for k in range(5):
        knots += [(x + k * tread + .004, -(k + 1) * rise), (x + (k + 1) * tread, -(k + 1) * rise)]
    return Scene([], (*knots, (FAR, -5 * rise)), lawn=None)


EDGES = {"curb down 12 to 16 cm": _edge(False, .12, .16), "curb down 9 to 12 cm": _edge(False, .09, .12), "curb down onto dark ground": _edge(False, .12, .20, (.3, 1.0)),
         "deep drop": _edge(False, .30, 1.0), "curb down at the end of a slope": _edge(False, .12, .16, slope=.05), "hole": _hole,
         "curb up 12 to 16 cm": _edge(True, .12, .16), "step up 6 to 10 cm": _edge(True, .06, .10)}
EDGES_HELD = {"stairs down": _stairs, "low drop 5 to 9 cm": _edge(False, .05, .09), "curb down, wet and dark": _edge(False, .10, .16, (.6, 1.0)), "step up 9 to 14 cm": _edge(True, .09, .14)}


# ---- somebody or something that moves. The cart starts at x = 0; they start when it has come `go` metres, and aimed so that a cart that does
# not stop meets them with its bumper or its side: `u` metres behind the bumper
def _meeting(g, y0: float, vy: float, speed: float, u: tuple[float, float]) -> tuple[float, float]:
    """-> (when they start, by the cart's metres; where they cross the cart's lane)"""
    go = g.uniform(1.0, 2.0)
    return go, go + FRONT + speed * (abs(y0) - HALF) / abs(vy) - g.uniform(*u)


def _crosses(g, speed, low, high, height=(1.5, 1.95), u=(-.05, .5), sides=(1.0, 2.4)):
    side, v, slant = g.choice((-1, 1)), g.uniform(low, high), g.uniform(-.4, .4)
    y0, vy = side * g.uniform(*sides), v * math.cos(slant)
    go, x = _meeting(g, y0, vy, speed, u)
    return person(x - v * math.sin(slant) * (abs(y0) - HALF) / vy, y0, v * math.sin(slant), -side * vy, height=g.uniform(*height), when_x=go)


def _toward(g, _speed):
    return person(6.0, g.uniform(-.35, .35), -g.uniform(.5, 1.6), 0.0, when_x=.3)


def _slowly_ahead(g, _speed):
    return person(1.8, g.uniform(-.3, .3), g.uniform(.05, .25), 0.0, when_x=.1)


def _turns_in(g, speed):
    """Walks beside the cart and cuts in front of it"""
    side, go, vy = g.choice((-1, 1)), g.uniform(1.0, 2.0), g.uniform(.4, .9)
    y0, along = g.uniform(.72, .95), g.uniform(.1, .5)
    x = go + FRONT + (speed - along) * (y0 - HALF) / vy - g.uniform(0, .4)
    return person(x, side * y0, along, -side * vy, when_x=go)


def _from_behind_a_wall(g, speed):
    side, v = g.choice((-1, 1)), g.uniform(.8, 1.6)
    go, x = _meeting(g, 1.6, v, speed, (0, .4))
    return [box(x - 1.3, side * 1.1, 1.0, .05, 0, 2.2), *person(x, side * 1.6, 0.0, -side * v, when_x=go)]


def _bicycle_crosses(g, speed):
    side, v = g.choice((-1, 1)), g.uniform(2.5, 4.5)
    go, x = _meeting(g, 5.0, v, speed, (0, .4))
    same = dict(vy=-side * v, when_x=go, starts=math.inf)
    return [box(x, side * 5, .02, .8, .02, .66, lost=.5, **same), round_(x, side * 5, .2, .7, 1.7, **same)]


def _dog_runs(g, speed):
    side, v = g.choice((-1, 1)), g.uniform(1.0, 3.0)
    go, x = _meeting(g, 2.5, v, speed, (0, .4))
    same = dict(vy=-side * v, when_x=go, starts=math.inf)
    return [box(x, side * 2.5, .11, .3, .25, .55, **same), *[round_(x + i * .08, side * 2.5 + j * .2, .025, 0, .25, **same) for i in (-1, 1) for j in (-1, 1)]]


MOVES = {"walks across": lambda g, v: _crosses(g, v, .6, 1.6), "runs across": lambda g, v: _crosses(g, v, 1.8, 3.0, sides=(1.8, 3.5)),
         "child runs across": lambda g, v: _crosses(g, v, 1.2, 2.5, (.9, 1.3), sides=(1.4, 3.0)), "comes towards the cart": _toward,
         "walks slowly ahead": _slowly_ahead, "cuts in from beside": _turns_in, "steps out from behind a wall": _from_behind_a_wall}
MOVES_HELD = {"bicycle crosses": _bicycle_crosses, "dog runs across": _dog_runs, "walks across very slowly": lambda g, v: _crosses(g, v, .2, .5, sides=(.8, 1.2)),
              "walks into its side": lambda g, v: _crosses(g, v, .8, 1.6, u=(.3, .7))}


# ---- what the two attackers found on 30 December 2026, after the freeze. A stake or bottle beside a hole that fits between the wheels: the hole
# made the lidar look noisy, and the stake passed as noise. A dark slot in which a caster can drop: the curb sensors are over it for two readings
def _beside_a_hole(g, x, thing):
    start = x - g.uniform(.1, .6)
    return Scene([thing(g, x, g.choice((-1, 1)) * g.uniform(.17, .30))], pit=(start, start + g.uniform(.5, .9), -.14, .14, g.uniform(.10, .3)), lawn=None)


FOUND_STILL = {
    "stake beside a hole": lambda g, x: _beside_a_hole(g, x, lambda g, x, y: round_(x + .02, y, g.uniform(.006, .02), 0, g.uniform(.13, .175))),
    "bottle beside a hole": lambda g, x: _beside_a_hole(g, x, lambda g, x, y: round_(x + .03, y, .03, 0, g.uniform(.14, .175), lost=.5)),
}
FOUND_EDGES = {"dark slot 15 to 20 cm long": lambda g, x: Scene([], pit=(x, x + g.uniform(.15, .20), -5.0, 5.0, g.uniform(.15, .6)), dark_below=1.0, lawn=None)}

BUILD = (*STILL, *EDGES, *MOVES)
HELD = (*STILL_HELD, *EDGES_HELD, *MOVES_HELD)
ALL = (*BUILD, *HELD, *FOUND_STILL, *FOUND_EDGES)       # new ones at the end: a case's number is part of its random numbers


def make(name: str, seed: int, speed: float) -> Case:
    """The first draws are the same for every version of the code under test. One seed in three has December's noisier sensors, one in four starts
    with the thing already close, one in five drives in a slight curve towards nowhere."""
    g = np.random.default_rng([seed, ALL.index(name), 5])
    mix = "december" if seed % 3 == 2 else "exam"
    n, m = noise(mix, g), motion(mix, g, speed)
    x = g.uniform(.35, 1.2) if seed % 4 == 3 else g.uniform(2.2, 4.0)
    still, edges, moves = STILL | STILL_HELD, EDGES | EDGES_HELD | FOUND_EDGES, MOVES | MOVES_HELD
    if name in FOUND_STILL:
        return Case(FOUND_STILL[name](g, FRONT + x), "still", FRONT + x, n, m)
    if name in still:
        y = g.uniform(-.38, .38) if seed % 2 else g.uniform(-.2, .2)
        return Case(flat(*still[name](g, FRONT + x, y)), "still", FRONT + x, n, m)
    if name in edges:
        x = max(x, .5)                                 # closer than that the curb sensors were set to zero on the lower ground
        return Case(edges[name](g, FRONT + x), "edge", FRONT + x, n, m)
    if name in moves:
        return Case(flat(*moves[name](g, speed)), "moves", math.inf, n, m, 14.0)
    raise KeyError(name)
