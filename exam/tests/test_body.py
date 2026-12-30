"""Does the stand-in cart do what the reports of 2026-12-25 say it should? Simulation only."""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "exam"))
from body import DT, Body, Lip, Shove, Traits, tallest_lip_mm

PARAMS = yaml.safe_load((ROOT / "params/cart.yaml").read_text(encoding="utf-8"))
SPEED = 0.5
# me3.md, section 1, simulator 1: (grip, speed, skew in degrees) -> tallest lip passed, as a range in mm
TABLE = {(0.5, 0.55, 0): (25, 25), (0.5, 0.55, 15): (25, 30), (0.5, 0.55, 30): (15, 20),
         (0.7, 0.55, 0): (25, 30), (0.7, 0.55, 15): (30, 30), (0.7, 0.55, 30): (25, 25),
         (0.7, 0.30, 0): (20, 25), (0.7, 0.30, 15): (20, 25), (0.7, 0.30, 30): (15, 20)}


def lip(height: float, heading: float = 0.0, left: float = 2.0, right: float = -2.0) -> Lip:
    return Lip(1.0, 0.0, heading, height, left, right)


def drive(cart: Body, seconds: float, cmd: tuple[float, float] = (SPEED, 0.0), start: float = 0.0) -> float:
    steps = round(seconds / DT)
    for n in range(steps):
        cart.step(start + n * DT, cmd)
    return start + steps * DT


def cart(lips: list[Lip] | None = None, **traits: float) -> Body:
    return Body(PARAMS, Traits(**traits), lips or [], 0.0, 0.0, 0.0)


def names(body: Body) -> list[str]:
    return [e[1] for e in body.events]


def shoved(force: float, seconds: float, height: float, direction: float, **traits: float) -> Body:
    body = cart(**traits)
    body.shove(Shove(2.0, force, seconds, height, direction))
    drive(body, 2.0 + seconds + 3.0)
    return body


def test_reaches_the_speed_and_stops_in_the_room_it_needs():
    body = cart()
    now = drive(body, 3.0)
    assert body.v == pytest.approx(SPEED) and body.wheel_v == pytest.approx(SPEED)
    from_here = body.x
    drive(body, 2.0, (0.0, 0.0), now)
    assert body.v == 0.0
    assert body.x - from_here == pytest.approx(SPEED * body.traits.delay + SPEED**2 / (2 * body.traits.decel), abs=0.002)


def test_a_cart_that_pulls_to_one_side_turns_without_its_encoders_saying_so():
    body = cart(curve=0.05, turn_gain=0.9)
    drive(body, 4.0)
    assert body.w == pytest.approx(0.05 * SPEED) and body.wheel_w == 0.0
    drive(body, 2.0, (SPEED, 0.4), 4.0)
    assert body.wheel_w == pytest.approx(0.4) and body.w == pytest.approx(0.9 * 0.4 + 0.05 * SPEED)


def test_lip_law_against_the_published_table():
    """Every cell within one 5 mm step; the law as printed misses that at a square approach."""
    off = {cell: max(low - tallest_lip_mm(*cell), tallest_lip_mm(*cell) - high, 0.0) for cell, (low, high) in TABLE.items()}
    assert max(off.values()) <= 5.0, off
    printed = {c: 19 + 30 * (c[0] - 0.5) + 24 * (c[1] - 0.3) - 0.4 * (c[2] - 15) - high for c, (_, high) in TABLE.items() if c[2] == 0}
    assert all(gap > 5.0 for gap in printed.values()), printed


def test_a_tall_lip_met_slowly_jams_and_the_wheels_keep_counting():
    body = cart([lip(0.030)])
    now = drive(body, 12.0, (0.3, 0.0))
    assert body.jammed is body.lips[0] and body.v == 0.0
    assert names(body) == ["jammed at lip"]
    assert body.wheel_v == pytest.approx(0.3 * body.traits.spin_share)
    stuck_at = body.x
    now = drive(body, 5.0, (0.3, 0.5), now)
    assert body.x == pytest.approx(stuck_at) and abs(body.heading) < 0.05
    drive(body, 2.0, (-0.2, 0.0), now)
    assert body.jammed is None and body.x < stuck_at - 0.1
    assert names(body) == ["jammed at lip", "free of lip"]


@pytest.mark.parametrize("height", [0.010, -0.030])
def test_a_low_lip_and_a_step_down_pass(height):
    body = cart([lip(height)])
    slowest = SPEED
    for n in range(120):
        body.step(n * DT, (SPEED, 0.0))
        if n > 20:
            slowest = min(slowest, body.v)
    assert names(body) == ["lip crossed"] and body.x > 1.6
    assert (slowest < SPEED - 0.01) == (height > 0)          # climbing costs speed, stepping down does not


def test_the_same_step_driven_the_other_way_is_a_step_down():
    body = cart([lip(0.030, heading=math.pi)])
    drive(body, 6.0)
    assert names(body) == ["lip crossed"]


def test_a_lip_under_one_side_turns_the_cart_and_one_beside_the_path_does_nothing():
    body = cart([lip(0.020, left=0.5, right=0.0)])
    drive(body, 6.0)
    assert names(body) == ["lip crossed"] and body.events[0][2]["skew_deg"] == 15.0
    assert 0.002 < body.heading < 0.1 and body.wheel_w == 0.0
    beside = cart([lip(0.050, left=2.0, right=0.5)])
    drive(beside, 6.0)
    assert not beside.events


@pytest.mark.parametrize("direction", [0.0, math.pi / 2, math.pi, -math.pi / 2])
def test_the_control_bump_is_harmless(direction):
    body = shoved(40.0, 0.2, 0.6, direction)
    assert names(body) == ["shove"] and body.lean == 0.0
    assert abs(body.y) < 0.02 and abs(body.heading) < 0.03 and body.v == pytest.approx(SPEED)


def test_a_big_side_shove_tips():
    for side in (1, -1):
        body = shoved(130.0, 0.5, 0.7, side * math.pi / 2)
        assert body.tipped and names(body)[-1] == "tipped"


def test_the_smallest_side_shove_that_tips_is_near_the_published_one():
    """red.md: 96 N for 0.35 s at 0.71 m."""
    assert not shoved(85.0, 0.35, 0.71, math.pi / 2).tipped
    assert shoved(107.0, 0.35, 0.71, math.pi / 2).tipped


def test_the_anti_tip_wheels_catch_a_lean_from_behind():
    body = shoved(90.0, 1.0, 0.7, 0.0)
    assert not body.tipped and body.lean == 0.0


def test_a_medium_shove_slides_it_sideways_and_the_encoders_see_nothing():
    body = cart(grip=0.45)
    body.shove(Shove(2.0, 110.0, 0.5, 0.35, math.pi / 2))
    for n in range(100):
        body.step(n * DT, (SPEED, 0.0))
        assert n < 24 or (body.wheel_v == pytest.approx(SPEED, abs=0.02) and abs(body.wheel_w) < 0.02)
    slid = next(e[2] for e in body.events if e[1] == "slid")
    assert slid["sideways_m"] > 0.05 and not body.tipped


def test_a_shove_does_not_carry_a_cart_past_a_lip_unseen():
    body = cart([lip(0.040)])
    body.shove(Shove(2.75, 40.0, 0.6, 0.6, math.pi / 2))
    drive(body, 5.0)
    assert body.jammed and body.v == 0.0


def test_two_runs_are_the_same():
    ends = []
    for _ in range(2):
        body = cart([lip(0.015, heading=0.3)], curve=0.01)
        body.shove(Shove(2.2, 90.0, 0.4, 0.6, 1.0))
        drive(body, 6.0, (SPEED, 0.05))
        ends.append((body.x, body.y, body.heading, body.v, body.w, body.wheel_v, body.wheel_w, body.events))
    assert ends[0] == ends[1]


def test_fast_enough_for_real_time():
    """Middle values, because the machine is shared: 0.3 ms ordinary with a route full of lips, 10 ms in a shove."""
    lips = [Lip(float(i), 0.0, 0.0, 0.005, 2.0, -2.0) for i in range(300)]
    body = cart(lips)
    body.shove(Shove(20.0, 60.0, 1.0, 0.6, math.pi / 2))
    took = []
    for n in range(420):
        start = time.perf_counter()
        body.step(n * DT, (SPEED, 0.0))
        took.append(time.perf_counter() - start)
    assert sorted(took[:400])[200] < 0.3e-3 and sorted(took[400:])[10] < 10e-3
