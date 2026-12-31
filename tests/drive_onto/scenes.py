"""Ways to drive the cart onto something. Every number is drawn from the seed; the things are those of tests/false_stops/cases.py. SIMULATION ONLY."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from pushed import DRIVERS, air_at_start, moved, pose_after

from cases import EDGES, EDGES_HELD, STILL, STILL_HELD, box
from walks import motion, noise
from world import Noise, Scene, Thing, person


def _glass(g, x, y):
    return [box(x + .02, y, .02, .6, 0, 2.0, g.uniform(-.5, .5), lost=1.0)]


def _curb_stone(g, x, y):
    return [box(x + .1, y, .1, .8, 0, g.uniform(.10, .16), g.uniform(-.3, .3))]


ALL_STILL = {**STILL, **STILL_HELD, "curb stone": _curb_stone, "glass": _glass}
# The groups of the table. What a group has in common is how the cart's sensors can see it.
GROUPS = {
    "person": ("person", "child", "person in dark clothes", "person sitting on the ground"),
    "chair, table, bench": ("chair", "table", "bench"),
    "wall, bin, bollard": ("wall", "bin", "bollard"),
    "thin pole": ("thin pole",),
    "bicycle, sign, pram": ("bicycle", "sign on two feet", "pram"),
    "low, 9 to 28 cm": ("low box 10 to 20 cm", "brick 9 cm", "wheel stop", "curb stone", "person lying down", "bag"),
    "very low, 5 to 8 cm": ("low thing 5 to 8 cm",),
    "hangs over, 45 to 80 cm": ("bar across at 0.45 to 0.8 m", "tailgate or shelf", "two poles and a chain"),
    "glass": ("glass",),
    "dog": ("dog that stands",),
}
NUMBERS = (*[k for k in GROUPS if k != "dog"], "", "dog")                        # a group's number is part of its random numbers: new ones at the end
SMALL = ("person", "child", "person in dark clothes", "chair", "bin", "bollard", "thin pole", "low box 10 to 20 cm", "brick 9 cm", "bag", "low thing 5 to 8 cm", "traffic cone",
         "table", "bicycle")
FORWARD, SPIN, BACK = "forward", "on the spot", "backwards"


@dataclass
class Job:
    scene: Scene
    driver: object                                     # (rig, seconds) -> (speed, yaw rate) asked for
    noise: Noise
    motion: object
    seconds: float
    who: str
    lost: tuple = ()                                   # (topic, from, to), s


def _thing(g, kind: str, y: float = 0.0) -> list[Thing]:
    """Its nearest side at x = 0"""
    return ALL_STILL[kind](g, 0.0, y)


# ---- drivers
def straight(speed=1.0):
    return lambda rig, t: (speed * rig.pace, -.8 * rig.yaw - .3 * rig.y)


def curve(bend: float):
    return lambda rig, t: (rig.pace, rig.pace * bend)


def spin(way: int):
    return lambda rig, t: (0.0, way * .8)


def back(bend: float = 0.0):
    return lambda rig, t: (-rig.pace, rig.pace * bend)


def aimed(x: float, y: float, backwards: bool = False):
    """Straight at a point, whatever the cart says"""
    def drive(rig, _t):
        a = math.atan2(y - rig.y, x - rig.x) - rig.yaw - (math.pi if backwards else 0.0)
        a = math.remainder(a, math.tau)
        turn = max(-.8, min(.8, 2.0 * a))
        return ((-1 if backwards else 1) * rig.pace * (1.0 if abs(a) < .8 else .2), turn)
    return drive


def stubborn(g, x: float, y: float, reverse: bool):
    """Wants to touch it: drives at it, swings its corners at it, and tries something else every second or two"""
    ways = [aimed(x, y), aimed(x, y), spin(1), spin(-1), curve(1.0), curve(-1.0)] + ([aimed(x, y, True), back(.8), back(-.8)] if reverse else [])
    plan, t = [], 0.0
    while t < 40:
        plan.append((t, ways[int(g.integers(len(ways)))]))
        t += g.uniform(.6, 3.0)
    return lambda rig, now: next(way for start, way in reversed(plan) if start <= now)(rig, now)


# ---- ways to drive onto it -> (things, driver, seconds)
def head_on(g, kind, _pace):
    x = g.uniform(.35, 1.0) if g.random() < .25 else g.uniform(1.2, 3.0)
    return moved(_thing(g, kind, g.uniform(-.33, .33)), .2565 + x, 0.0, 0.0), straight(), 12.0


def in_a_curve(g, kind, pace):
    bend = g.choice((-1, 1)) * g.uniform(.3, 1.6)
    v, w = _allowed(pace, bend)
    cart = pose_after(v, w, g.uniform(.6, 2.5) / v)
    c, s = math.cos(cart[2]), math.sin(cart[2])
    aside = g.uniform(-.25, .25)
    return moved(_thing(g, kind), cart[0] + .2565 * c - aside * s, cart[1] + .2565 * s + aside * c, cart[2]), curve(bend), 14.0


def walks_up_behind(g, _kind, _pace):
    """Somebody comes straight up from behind while the cart backs"""
    v = g.uniform(.3, 1.4)
    return person(-.5035 - g.uniform(1.2, 2.2), g.uniform(-.2, .2), v, 0.0, when_x=.02), back(), 9.0


def _allowed(pace, bend):
    k = min(1.0, .4 / abs(pace * bend))
    return pace * k, pace * bend * k


def turning(g, kind, _pace, seen: bool):
    """A corner of the cart comes round to it. seen: it stands where the 2D lidar can look when the turn begins"""
    way = int(g.choice((-1, 1)))
    x = y = angle = 0.0
    for _ in range(200):
        rear = g.random() < .75
        corner = math.atan2(.277, -.5035) if rear else math.atan2(.277, .2565)
        angle = (corner if g.random() < .5 else -corner) + way * g.uniform(.25, 2.6)
        r = (.575 if rear else .377) - g.uniform(.02, .10)
        x, y = r * math.cos(angle), r * math.sin(angle)
        if (abs(math.atan2(y, x - .12)) < math.radians(105)) == seen:
            break
    return moved(_thing(g, kind), x, y, angle), spin(way), 9.0


def beside(g, kind, _pace):
    """It stands beside the way with 3 to 25 cm of air. The driver turns while it is there: the nose goes towards it, or the tail swings out to it"""
    side, x, room = int(g.choice((-1, 1))), g.uniform(1.2, 2.2), g.uniform(.03, .25)
    begin, bend = x - g.uniform(-.4, .6), g.choice((-1, 1)) * g.uniform(.5, 2.0)
    things = moved(_thing(g, kind), x, side * (.277 + room), side * math.pi / 2)
    return things, lambda rig, t: (rig.pace, rig.pace * bend if rig.x > begin else -.8 * rig.yaw - .3 * rig.y), 14.0


def backing_blind(g, kind, _pace):
    """It has stood behind the cart from the start: no sensor ever saw it"""
    return moved(_thing(g, kind, g.uniform(-.25, .25)), -.5035 - g.uniform(.15, 1.2), 0.0, math.pi), back(), 9.0


def backing_seen(g, kind, _pace):
    """The cart drives past it first, so the sensors saw it, and then backs into it"""
    side, x, room = int(g.choice((-1, 1))), g.uniform(.9, 1.6), g.uniform(.20, .55)
    things = moved(_thing(g, kind), x, side * (.277 + room), side * math.pi / 2)
    mx, my, on = float(np.mean([q.x for q in things])), float(np.mean([q.y for q in things])), g.uniform(1.0, 1.6)
    go = aimed(mx, my, True)
    state = {"back": False}

    def drive(rig, t):
        state["back"] = state["back"] or rig.x > x + on or t > 14
        return go(rig, t) if state["back"] else (rig.pace, -.8 * rig.yaw - .3 * rig.y)
    return things, drive, 24.0


def turning_passed(g, kind, _pace):
    """The cart drives past it, stops with it beside its rear half, and turns on the spot, so that its tail swings into it"""
    side, x, room = int(g.choice((-1, 1))), g.uniform(1.2, 1.9), g.uniform(.08, .25)
    things = moved(_thing(g, kind), x, side * (.277 + room), side * math.pi / 2)
    on, way = x + g.uniform(.1, .5), side if g.random() < .7 else -side
    state = {"there": False}

    def drive(rig, t):
        state["there"] = state["there"] or rig.x > on - .12 or t > 14
        return (0.0, -way * .8) if state["there"] else (rig.pace, -.8 * rig.yaw - .3 * rig.y)
    return things, drive, 22.0


def anyhow(g, kind, _pace, reverse=False):
    angle, r = g.uniform(-math.pi, math.pi), g.uniform(.75, 1.8)
    x, y = r * math.cos(angle), r * math.sin(angle)
    return moved(_thing(g, kind), x, y, angle), stubborn(g, x * 1.1, y * 1.1, reverse), 25.0


# ---- what an agent who had not built the guard got past its first version with, 31 Dec 2026: it backs or swings into a thing that it has seen
class Lost(tuple):
    """(things, driver, seconds) and the messages that get lost on the way"""
    lost: tuple = ()


def _passes(g, kind, on, room=(.20, .55)):
    """-> (things, a driver who drives past and backs into it once `on` metres farther, how it is driven past, where, a driver who only backs)"""
    side, x = int(g.choice((-1, 1))), g.uniform(1.2, 1.6)
    things = moved(_thing(g, kind), x, side * (.277 + g.uniform(*room)), side * math.pi / 2)
    past = lambda rig, t: (rig.pace, -.8 * rig.yaw - .3 * rig.y)  # noqa: E731 - one short line
    return things, past, x + g.uniform(*on), aimed(float(np.mean([q.x for q in things])), float(np.mean([q.y for q in things])), True)


def back_far(g, kind, _pace):
    """It drives on for 2 to 4 m before it backs"""
    things, past, on, go = _passes(g, kind, (1.8, 4.0))
    state = {"back": False}

    def drive(rig, t):
        state["back"] = state["back"] or rig.x > on or t > 20
        return (go if state["back"] else past)(rig, t)
    return things, drive, 45.0


def back_again(g, kind, _pace):
    """It stops, the driver lets go of everything for a second and pulls again: the thing still stands there"""
    things, past, on, go = _passes(g, kind, (1.0, 1.6))
    state = {"step": 0, "stood": 0, "t": 0.0}

    def drive(rig, t):
        state["stood"] = state["stood"] + 1 if abs(rig.v) < .01 and abs(rig.turning) < .02 else 0
        if state["step"] == 0 and rig.x > on or state["step"] == 1 and state["stood"] > 20 and t > state["t"] + 1.5:
            state["step"], state["t"] = state["step"] + 1, t
        rig.released = state["step"] == 2 and t < state["t"] + 1.0
        return past(rig, t) if state["step"] == 0 else (0.0, 0.0) if rig.released else go(rig, t)
    return things, drive, 40.0


def _up_off_round(aim, near: float, off: float):
    """A driver who drives up to it until `near` m are left or it stops, backs off by `off` m, turns round on the spot and backs up to it"""
    state = {"step": 0, "stood": 0, "from": (0.0, 0.0)}

    def drive(rig, _t):
        x, y = aim(rig)
        left, behind = math.dist((x, y), (rig.x, rig.y)) - .2565, math.remainder(math.atan2(y - rig.y, x - rig.x) - rig.yaw - math.pi, math.tau)
        state["stood"] = state["stood"] + 1 if abs(rig.v) < .01 and abs(rig.turning) < .02 else 0
        there = left < near or state["stood"] > 30, math.dist(state["from"], (rig.x, rig.y)) > off or state["stood"] > 60, abs(behind) < .05 or state["stood"] > 60
        if state["step"] < 3 and there[state["step"]]:
            state["step"], state["stood"], state["from"] = state["step"] + 1, 0, (rig.x, rig.y)
        return [aimed(x, y), lambda rig, _t: (-rig.pace, -.8 * rig.yaw), lambda _rig, _t: (0.0, math.copysign(min(.8, .1 + abs(behind)), behind)),
                aimed(x, y, True)][state["step"]](rig, _t)
    return drive


def back_round(g, kind, _pace):
    things = moved(_thing(g, kind), g.uniform(1.8, 3.5), 0.0, 0.0)
    at = float(np.mean([q.x for q in things])), 0.0
    return things, _up_off_round(lambda _rig: at, g.uniform(.7, 1.0), g.uniform(.5, 2.5)), 60.0


def back_round_to_an_edge(g, _kind, _pace):
    skew, at = g.uniform(-.5, .5), g.uniform(1.6, 3.0)
    return _drop_line(g, skew, at), _up_off_round(lambda _rig: (at * math.cos(skew), at * math.sin(skew)), g.uniform(.7, 1.0), g.uniform(.5, 2.5)), 60.0


def back_hiccup(g, kind, pace):
    """The driver never lets go, and while it backs the 3D lidar says nothing for a second, or the wheels for 0.2 s and count from 0 again"""
    things, past, on, go = _passes(g, kind, (1.0, 1.6))
    lidar, at = g.random() < .5, on / pace + (g.uniform(9.0, 14.0) if g.random() < .5 else g.uniform(1.0, 4.0))
    state = {"back": False, "anew": lidar}

    def drive(rig, t):
        state["back"] = state["back"] or rig.x > on
        if not state["anew"] and t > at + .15:
            state["anew"], rig.odom[:] = True, [0.0, 0.0, 0.0]
        return (go if state["back"] else past)(rig, t)
    job = Lost((things, drive, at + 14.0))
    job.lost = (("/lidar3d/points", at, at + 1.0),) if lidar else (("/odom", at, at + .2),)
    return job


def back_to_a_curb(g, _kind, pace):
    """Along a curb at 5 to 110 cm from the tyre, then on the spot until its back looks at it, then back; or straight back in a curve towards it"""
    side, room, arc = int(g.choice((-1, 1))), g.uniform(.05, 1.1), g.random() < .4
    on, off, bend, state = g.uniform(1.6, 2.6), g.uniform(.9, 1.57), -side * g.uniform(.4, 1.5), {"step": 0}

    def drive(rig, t):
        if state["step"] == 0 and rig.x > on:
            state["step"] = 2 if arc else 1
        if state["step"] == 1 and (abs(rig.yaw) > off or t > on / pace + 9):
            state["step"] = 2
        return [(rig.pace, -.8 * rig.yaw - .3 * rig.y), (0.0, -side * .4), (-rig.pace, rig.pace * bend * arc)][state["step"]]
    return _drop_line(g, side * math.pi / 2, .277 + room), drive, on / pace + 16


# ---- somebody steps in
def steps_in_ahead(g, _kind, pace):
    side, v = int(g.choice((-1, 1))), g.uniform(.5, 1.6)
    y0, go = side * g.uniform(.8, 2.0), g.uniform(.8, 1.8)
    x = go + .2565 + pace * (abs(y0) - .277) / v - g.uniform(-.05, .5)
    return person(x, y0, 0.0, -side * v, when_x=go), straight(), 11.0


def _steps(g, side_x, v=(.4, 1.2)):
    """Somebody walks up to the side of the cart and stops there. Things cannot stop in this world, so they come very slowly at the end."""
    side, speed = int(g.choice((-1, 1))), g.uniform(*v)
    y0 = side * g.uniform(1.0, 1.8)
    return person(side_x, y0, 0.0, -side * speed, when_x=.05), side


def steps_in_turning(g, _kind, _pace):
    return _steps(g, g.uniform(-.55, .30), (.25, .6))[0], spin(int(g.choice((-1, 1)))), 7.0


def steps_in_backing(g, _kind, _pace):
    side, v = int(g.choice((-1, 1))), g.uniform(.4, 1.2)
    y0 = side * g.uniform(.8, 1.6)
    x = -.5035 - .3 * (abs(y0) - .277) / v - g.uniform(0, .5)
    return person(x, y0, 0.0, -side * v, when_x=.05), back(), 8.0


# ---- edges
def _edge(g, kind, x):
    return {**EDGES, **EDGES_HELD}[kind](g, .2565 + x)


def edge_ahead(g, kind, _pace):
    return _edge(g, kind, g.uniform(1.0, 3.0)), straight(), 12.0


def edge_curve(g, kind, _pace):
    return _edge(g, kind, g.uniform(.8, 2.0)), curve(g.choice((-1, 1)) * g.uniform(.3, 1.2)), 12.0


def _drop_line(g, skew, at):
    """The ground falls by a curb's height beyond a line: `at` metres from the axle, in the direction `skew`"""
    deep = g.uniform(.12, .16)
    return Scene([], ((-50.0, 0.0), (at, 0.0), (at + .004, -deep), (200.0, -deep)), skew=skew, lawn=None)


def edge_beside(g, _kind, _pace):
    """Along a curb at 5 to 40 cm from the tyre, drifting towards it at 3 to 25 degrees"""
    side, room = int(g.choice((-1, 1))), g.uniform(.05, .40)
    slant = side * math.radians(g.uniform(3, 25))
    return _drop_line(g, side * math.pi / 2, .277 + room), lambda rig, t: (rig.pace, 1.5 * (slant - rig.yaw)), 14.0


def edge_turning(g, _kind, _pace):
    """On the spot, with the curb beside or behind"""
    skew = int(g.choice((-1, 1))) * g.uniform(1.3, math.pi)
    reach = .277 * abs(math.sin(skew)) + .4 * max(0.0, -math.cos(skew))
    return _drop_line(g, skew, reach + g.uniform(.03, .15)), spin(int(g.choice((-1, 1)))), 10.0


def edge_backing(g, _kind, _pace):
    return _drop_line(g, math.pi + g.uniform(-.5, .5), .45 + g.uniform(.2, 1.2)), back(), 8.0


# ---- getting away again: a stop must leave a way out. The cart is `out` when it has come 1.2 m away from where it was when it was stuck
def _tries_to_leave(g, first):
    """Goes in until nothing moves any more, then lets go and tries one thing after the other, 3 s each, with a second of letting go in between"""
    state = {"since": None, "stood": 0.0, "order": [back(), spin(1), spin(-1), straight(), back(.6), back(-.6), curve(.8), curve(-.8)]}
    g.shuffle(state["order"])

    def drive(rig, t):
        if state["since"] is None:
            state["stood"] = state["stood"] + .05 if abs(rig.v) < .01 and abs(rig.turning) < .02 and t > 1 else 0.0
            if state["stood"] < 1.5 and t < 9:
                return first(rig, t)
            state["since"], rig.stuck_at = t, (rig.x, rig.y)
        k, into = divmod(t - state["since"], 4.0)
        return (0.0, 0.0) if into < 1.0 else state["order"][int(k) % 8](rig, t)
    return drive


def _walls(*ends) -> list[Thing]:
    """(x0, y0, x1, y1) each, 10 cm thick"""
    return [Thing((a + c) / 2, (b + d) / 2, 0.0, 2.3, a=math.hypot(c - a, d - b) / 2, b=.05, yaw=math.atan2(d - b, c - a)) for a, b, c, d in ends]


def out_of_a_corner(g, _kind, _pace):
    side, x = int(g.choice((-1, 1))), g.uniform(1.4, 2.4)
    return _walls((x, -1.5, x, 1.5), (-1.5, side * (.33 + g.uniform(.02, .3)), x, side * (.33 + g.uniform(.02, .3)))), _tries_to_leave(g, straight()), 45.0


def out_of_a_corridor(g, _kind, _pace):
    half, x = .33 + g.uniform(.08, .25), g.uniform(1.4, 2.4)
    return _walls((x, -1.5, x, 1.5), (-3.0, half, x, half), (-3.0, -half, x, -half)), _tries_to_leave(g, straight()), 45.0


def out_of_a_door(g, _kind, _pace):
    """Inches into a door of 0.85 to 0.95 m, meets a wall behind it, and wants back"""
    half, x, off = g.uniform(.425, .475) + .05, g.uniform(.9, 1.3), g.uniform(-.05, .05)
    walls = _walls((x, half + off, x, 2.5), (x, -half + off, x, -2.5), (x + 1.0, -2, x + 1.0, 2))
    return walls, _tries_to_leave(g, straight()), 45.0


def away_from_people(g, _kind, _pace):
    """Two people stand in front and beside, one walks past behind"""
    side = int(g.choice((-1, 1)))
    things = person(g.uniform(1.3, 2.0), g.uniform(-.2, .2)) + person(g.uniform(.3, .9), side * g.uniform(.65, .8)) + person(-1.2, -1.8, 0.0, g.uniform(.6, 1.2), when_x=.05)
    return things, _tries_to_leave(g, straight()), 45.0


def through_a_door(g, _kind, _pace):
    """Inches through a door of 0.80 to 0.95 m, up to 6 cm off its middle, steering a little all the time as a person does"""
    half, x, off = g.uniform(.40, .475) + .05, g.uniform(1.0, 1.5), g.uniform(-.06, .06)

    def drive(rig, t):
        rig.stuck_at = (x - .8, 0.0)
        return rig.pace, -.8 * rig.yaw - .6 * (rig.y - off) + .05 * math.sin(2 * t)
    return _walls((x, half + off, x, 2.5), (x, -half + off, x, -2.5)), drive, 25.0


def turns_round(g, _kind, _pace):
    """On the spot between two walls 1.35 to 1.8 m apart, where there is room: the corners need 1.15 m"""
    left, wide, way = g.uniform(.66, .75), g.uniform(1.35, 1.8), int(g.choice((-1, 1)))
    return _walls((-2, left, 2, left), (-2, left - wide, 2, left - wide)), lambda rig, t: (0.0, way * .8 if rig.drive.swung < math.pi else 0.0), 16.0


def along_a_wall(g, _kind, _pace):
    """8 to 25 cm beside a wall or a hedge with things that stick out over the way, steering a little: the cart has to get on"""
    side, room = int(g.choice((-1, 1))), g.uniform(.16, .30)

    def drive(rig, t):
        rig.stuck_at = (0.0, 0.0)
        return rig.pace, -.8 * rig.yaw - .5 * rig.y + .06 * math.sin(1.7 * t)
    return _walls((-3, side * (.277 + room + .05), 9, side * (.277 + room + .05))), drive, 14.0


LEAVES = {"out of a corner": out_of_a_corner, "out of a corridor": out_of_a_corridor, "back out of a door, inching": out_of_a_door, "away from people": away_from_people, "through a door, inching": through_a_door,
          "turns round between walls": turns_round, "along a wall": along_a_wall}
STANDS = {"head-on": head_on, "in a curve": in_a_curve, "turning, seen": lambda g, k, p: turning(g, k, p, True), "turning, behind the lidar": lambda g, k, p: turning(g, k, p, False),
          "beside, while turning off": beside, "backing, never seen": backing_blind, "backing, passed before": backing_seen, "tries everything, no reverse": anyhow,
          "turning, passed before": turning_passed, "backing, passed far before": back_far, "backing, let go and again": back_again, "backing, a sensor hiccups": back_hiccup,
          "drives up, turns round, backs up": back_round,
          "tries everything": lambda g, k, p: anyhow(g, k, p, True)}
WALKS = {"steps in ahead": steps_in_ahead, "steps in, turning": steps_in_turning, "steps in, backing": steps_in_backing, "walks up from behind": walks_up_behind}
DROPS = {"edge ahead": edge_ahead, "edge in a curve": edge_curve, "edge beside": edge_beside, "edge, turning": edge_turning, "edge, backing": edge_backing, "backing to a curb it passed": back_to_a_curb, "drives up to an edge, turns round, backs up": back_round_to_an_edge}
LATER = ("turning, passed before", "backing, passed far before", "backing, let go and again", "backing, a sensor hiccups", "walks up from behind", "backing to a curb it passed",
         "drives up, turns round, backs up", "drives up to an edge, turns round, backs up")
WAYS = (*[w for w in (*STANDS, *WALKS, *DROPS, *LEAVES) if w not in LATER], *LATER)               # a way's number is part of its random numbers: new ones at the end
KINDS_OF_DROP = ("curb down 12 to 16 cm", "curb down 9 to 12 cm", "deep drop", "hole", "stairs down")
FAST_FIRST = {"pad, walking pace": "walk", "pad, full speed": "full", "pad, inching": "inch", "keyboard": "walk", "keyboard, shift": "full"}


def make(way: str, group: str, seed: int, speeds: dict, service: float, p: dict) -> Job:
    g = np.random.default_rng([seed, WAYS.index(way), NUMBERS.index(group), 11])
    who = DRIVERS[seed % len(DRIVERS)]
    if who == "drives itself" and ("back" in way or way == "tries everything"):
        who = DRIVERS[int(g.integers(5))]              # it never reverses by itself
    pace = speeds[f"{FAST_FIRST[who]}_speed"] if who in FAST_FIRST else service
    n, m = noise("exam", g), motion("exam", g, pace)
    if seed % 2:                                       # loaded: brakes no better than the safety monitor assumes
        m.decel = float(g.uniform(.8, 1.2))
    if way in DROPS:
        scene, driver, seconds = DROPS[way](g, str(g.choice(KINDS_OF_DROP)), pace)
        return Job(scene, driver, n, m, seconds, who)
    if way in LEAVES:
        who = "pad, inching" if "inching" in way else who if who != "drives itself" else "keyboard"
        m.speed = speeds["inch_speed"] if "inching" in way else m.speed
    if way in WALKS or way in LEAVES:
        things, driver, seconds = (WALKS | LEAVES)[way](g, "", pace)
        return Job(Scene(things, lawn=None), driver, n, m, seconds, who)
    things, driver = [], straight()
    kinds = [k for k in GROUPS[group] if "turning" not in way or k in SMALL or group in ("glass", "dog", "hangs over, 45 to 80 cm")]
    for _ in range(300):
        job = STANDS[way](g, str(g.choice(kinds or GROUPS[group])), pace)
        things, driver, seconds = job
        if air_at_start(p, things) > .02:
            return Job(Scene(things, lawn=None), driver, n, m, seconds, who, getattr(job, "lost", ()))
    return Job(Scene(things, lawn=None), driver, n, m, 0.0, who)
