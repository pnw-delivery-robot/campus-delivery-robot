"""Never onto something (around.py inside safety_monitor.py), through the messages: the 3D lidar's cloud, front_clearance, the 2D scan, /odom, the command.
A made-up cart that rolls as it is told, on the fake ROS of test_silence.py. Most of these are failures that somebody who did not write the guard
found on 31 Dec 2026 (docs/reports/2026-12-31-never-onto-things). SIMULATION ONLY."""
import math

import numpy as np
import pytest

from cart_perception import core
from test_silence import FLAT, OUTLINE, Msg, cart  # noqa: F401 - cart is a fixture

BACK, FRONT, HALF = OUTLINE["body_x_min"], OUTLINE["body_x_max"], OUTLINE["body_half_width"]
EARS = {"near_names": ["near_1", "near_2"], "near_poses": [-0.444, 0.15, math.pi, -0.444, -0.15, math.pi]}
TILE = np.stack(np.meshgrid(np.arange(-3.0, 6.0, 0.05), np.arange(-3.0, 3.0, 0.05)), -1).reshape(-1, 2)      # the pavement round the start
LOW, POST = 0.14, 0.80                                                                                       # m high: only the 3D lidar sees the first


class Rolling:
    """The cart in a world of boxes (x0, x1, y0, y1, height) on a pavement that ends at y = edge"""

    def __init__(self, cart, boxes=(), edge=math.inf, at=(0.0, 0.0, 0.0), ears=False):  # noqa: F811
        self.c, self.boxes, self.edge, self.at, self.ears = cart, list(boxes), edge, at, ears
        self.count = (0.0, 0.0, 0.0)                    # added to what the wheels count, as after a new start of their program
        self.told, self.wheels_count, self.sees_3d, self.closest, self.inch = (0.0, 0.0), True, True, math.inf, False
        if ears:
            cart.w.params["safety_monitor"].update(EARS)
        self.go(4.0)

    def _cloud(self):
        rng = np.random.default_rng(1)
        p = np.c_[TILE, rng.normal(0.0, 0.004, len(TILE))]
        p[p[:, 1] > self.edge, 2] -= 0.14
        for x0, x1, y0, y1, high in self.boxes:
            inside = (p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1)
            p = p[~inside]
            x, y, z = (np.arange(a, b + 1e-6, 0.03) for a, b in ((x0, x1), (y0, y1), (0.03, high)))
            sides = [np.array([(q, r, s) for q in x for r in (y0, y1) for s in z]), np.array([(q, r, s) for q in (x0, x1) for r in y for s in z])]
            p = np.vstack([p, *sides])
        q = p.copy()
        q[:, 0], q[:, 1] = core.to_base(p[:, 0], p[:, 1], self.at)
        a, far = np.arctan2(q[:, 1], q[:, 0] - 0.09), np.hypot(q[:, 0] - 0.09, q[:, 1])
        return q[(np.abs(a) < math.radians(85)) & (far < 2.6) & (far > 0.30)]           # it hangs over the nose and does not see behind itself

    def _scan(self):
        x, y, yaw = self.at
        x, y = x + 0.09 * math.cos(yaw), y + 0.09 * math.sin(yaw)
        a = yaw - math.radians(115) + np.arange(319) * math.radians(230) / 318
        r = np.full(319, 9.0)
        with np.errstate(divide="ignore", invalid="ignore"):
            for x0, x1, y0, y1, high in self.boxes:
                if high < 0.3:                          # its beam goes over it
                    continue
                tx, ty = np.sort([(x0 - x) / np.cos(a), (x1 - x) / np.cos(a)], 0), np.sort([(y0 - y) / np.sin(a), (y1 - y) / np.sin(a)], 0)
                near, far = np.maximum(tx[0], ty[0]), np.minimum(tx[1], ty[1])
                r = np.where((near < far) & (near > 0), np.minimum(r, near), r)
        return list(r)

    def air(self):
        """m between the cart and the nearest box or the edge"""
        out = math.inf
        for x0, x1, y0, y1, _ in self.boxes:
            p = np.array([(x, y) for x in np.linspace(x0, x1, 9) for y in np.linspace(y0, y1, 9)])
            bx, by = core.to_base(p[:, 0], p[:, 1], self.at)
            out = min(out, float(np.min(np.hypot(np.maximum(np.maximum(BACK - bx, bx - FRONT), 0), np.maximum(np.abs(by) - HALF, 0)))))
        corners = [self.at[1] + bx * math.sin(self.at[2]) + by * math.cos(self.at[2]) for bx in (BACK, FRONT) for by in (-HALF, HALF)]
        return min(out, self.edge - max(corners))

    def go(self, seconds, v=0.0, w=0.0, until=lambda s: False):
        for k in range(round(seconds / 0.05)):
            x, y, yaw = self.at
            u, turn = self.told
            self.at = (x + u * math.cos(yaw) * 0.05, y + u * math.sin(yaw) * 0.05, yaw + turn * 0.05)
            self.closest = min(self.closest, self.air())
            counted = (*core.to_fixed(*self.at[:2], self.count), self.at[2] + self.count[2])
            self.c.pose, self.c.odom_v, self.c.odom_w = (counted if self.wheels_count else None), u, turn
            if self.ears and k % 2 == 0:
                name = ("near_1", "near_2")[k // 2 % 2]
                self.c.w.publish("/near/ranges", Msg(header=Msg(stamp=self.c.header("scan").stamp, frame_id=name), range=self.hears(name), min_range=0.02, max_range=1.5))
            if self.inch:
                self.c.w.publish("/drive/inch", Msg(data=True))
            self.told = self.c.run(0.05, v, w, scan=self._scan(), cloud=None if not self.sees_3d or k % 2 else self._cloud(), left=FLAT, right=FLAT)
            if until(self):
                break
        return self.told

    def hears(self, name):
        x, y, yaw = self.at
        ear = core.to_fixed(-0.444, 0.15 if name == "near_1" else -0.15, self.at)
        out = math.inf
        for x0, x1, y0, y1, _ in self.boxes:
            for px in np.linspace(x0, x1, 9):
                for py in np.linspace(y0, y1, 9):
                    off = abs(math.remainder(math.atan2(py - ear[1], px - ear[0]) - yaw - math.pi, math.tau))
                    if off < math.radians(30):
                        out = min(out, math.dist(ear, (px, py)))
        return out if out < 1.5 else math.inf

    @property
    def word(self):
        return self.c.last("/perception/safety").split()[0]


# boxes that the cart passes on its left and that it cannot see once it has: the 3D lidar alone saw the first one
CRATE, PILLAR = (1.0, 1.4, 0.45, 0.85, LOW), (1.0, 1.4, 0.45, 0.85, POST)


def passed(cart, box, on=1.25, **k):  # noqa: F811
    r = Rolling(cart, [box], **k)
    r.go(12.0, 0.4, until=lambda s: s.at[0] > box[1] + on)
    r.go(1.0)
    assert r.at[0] > box[1] + on - 0.1, r.word
    return r


@pytest.mark.parametrize("box", [CRATE, PILLAR])
def test_a_turn_on_the_spot_stops_before_what_stands_beside_the_tail(cart, box):  # noqa: F811
    r = passed(cart, box, on=0.05)
    r.go(6.0, w=-0.4)                                   # the tail swings to the left, where the box is
    assert r.told == (0.0, 0.0) and r.word == "too-close-to-turn" and 0.0 < r.closest < 0.20
    assert r.go(2.0, w=0.4)[1] > 0.1 and r.closest > 0  # and away from it stays free


def behind(cart, box=(0.9, 1.3, -0.25, 0.25, LOW), **k):  # noqa: F811
    """It has seen the box ahead, turned its back to it, and nobody looks there any more"""
    r = Rolling(cart, [box], **k)
    r.go(15.0, w=0.4, until=lambda s: s.at[2] > math.pi - 0.03)
    r.go(1.0)
    return r


def backs_until_it_stops(r, most=20.0):
    speeds = []
    r.go(most, v=-0.3, until=lambda s: speeds.append(-s.told[0]) or len(speeds) > 40 and s.told == (0.0, 0.0))
    assert r.told == (0.0, 0.0) and 0.0 < r.closest, (r.word, r.closest)
    return speeds


def test_backing_slows_down_and_stops_before_what_it_saw_minutes_ago(cart):  # noqa: F811
    r = behind(cart)
    speeds = backs_until_it_stops(r)
    assert r.word == "too-close-behind" and r.closest < 0.30
    assert max(speeds) == 0.3 and len({round(q, 2) for q in speeds if 0.0 < q < 0.29}) >= 3         # in steps, not at once
    assert r.go(2.0, v=0.4)[0] > 0.2                    # forward is free


def test_an_edge_beside_the_way_is_never_crossed_backwards_or_by_the_tail(cart):  # noqa: F811
    r = Rolling(cart, edge=0.60)
    r.go(6.0, v=0.4)
    r.go(6.0, w=-0.4)
    assert r.told == (0.0, 0.0) and r.closest > 0.0
    r.go(4.0, v=0.4, w=0.0)
    r.go(12.0, v=-0.3, w=0.12)
    r.go(6.0, v=-0.3)
    assert r.closest > 0.0, r.word


# Every one of these made the first version forget, and back into the box (31 Dec 2026)
@pytest.mark.parametrize("trouble", ["wheels silent for half a second", "wheels counted anew", "3D lidar silent for a second"])
def test_a_hiccup_does_not_make_it_forget(cart, trouble):  # noqa: F811
    r = behind(cart)
    r.go(1.0, v=-0.3)
    if trouble.startswith("3D"):
        r.inch, r.sees_3d = True, False
        r.go(4.0, v=-0.3)                               # the person keeps pulling and holds the inch button: the stop is the monitor's, not theirs
        r.sees_3d = True
    elif trouble.endswith("anew"):
        r.count = (4.0, -7.0, 1.3)
    else:
        r.wheels_count = False
        r.go(0.5, v=-0.3)
        r.wheels_count = True
    backs_until_it_stops(r)


def test_the_way_out_of_a_wrong_memory(cart):  # noqa: F811
    r = behind(cart, (0.9, 1.1, -0.1, 0.1, LOW))
    backs_until_it_stops(r)
    r.boxes.clear()                                     # somebody took it away behind the cart's back
    assert r.go(3.0, v=-0.3) == (0.0, 0.0)
    r.inch = True
    r.go(3.3)                                           # the button, and the stick in the middle
    r.go(1.5, v=-0.3)
    assert -0.16 < r.told[0] < -0.1


def test_the_ultrasonic_sensors_stop_it_before_what_no_lidar_ever_saw(cart):  # noqa: F811
    r = Rolling(cart, [(-1.8, -1.5, -0.25, 0.25, POST)], ears=True)
    assert "behind=heard" in cart.last("/perception/safety")
    speeds = backs_until_it_stops(r)
    assert max(speeds) == 0.3 and r.word == "too-close-behind"


def test_without_them_it_does_not_know_and_says_so(cart):  # noqa: F811
    r = Rolling(cart)
    assert "behind=nobody-looks" in cart.last("/perception/safety") and r.go(2.0, v=-0.3)[0] == -0.3


def test_one_that_falls_silent_is_nobody_looking_and_backing_goes_on_slowly(cart):  # noqa: F811
    r = Rolling(cart, ears=True)
    assert r.go(1.0, v=-0.3)[0] == -0.3
    r.ears = False
    assert r.go(3.0, v=-0.3)[0] == pytest.approx(-0.2, abs=0.01) and "behind=nobody-looks" in cart.last("/perception/safety")
