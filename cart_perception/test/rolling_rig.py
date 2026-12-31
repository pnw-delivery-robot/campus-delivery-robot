"""A made-up cart that rolls as it is told, in a world of boxes and edges, on the fake ROS of test_silence.py: the 3D lidar's cloud, the 2D scan, /odom and the
command go through the real front_clearance and safety_monitor. SIMULATION ONLY."""
import math

import numpy as np
from test_silence import FLAT, OUTLINE, Msg

from cart_perception import core

BACK, FRONT, HALF = OUTLINE["body_x_min"], OUTLINE["body_x_max"], OUTLINE["body_half_width"]
EARS = {"near_names": ["near_1", "near_2"], "near_poses": [-0.444, 0.15, math.pi, -0.444, -0.15, math.pi]}
TILE = np.stack(np.meshgrid(np.arange(-3.0, 6.0, 0.05), np.arange(-3.0, 3.0, 0.05)), -1).reshape(-1, 2)      # the pavement round the start
LOW, POST = 0.14, 0.80                                                                                       # m high: only the 3D lidar sees the first


class Rolling:
    """The cart in a world of boxes (x0, x1, y0, y1, height) on a pavement that ends at y = edge"""

    def __init__(self, cart, boxes=(), edge=math.inf, at=(0.0, 0.0, 0.0), ears=False):
        self.c, self.boxes, self.edge, self.at, self.ears = cart, list(boxes), edge, at, ears
        self.count = (0.0, 0.0, 0.0)                    # added to what the wheels count, as after a new start of their program
        self.told, self.wheels_count, self.sees_3d, self.closest, self.inch = (0.0, 0.0), True, True, math.inf, False
        if ears:
            cart.w.params["safety_monitor"].update(EARS)
        self.hand = True                                # somebody holds a hand in front of both ultrasonic sensors
        self.go(1.0)
        self.hand = False
        self.go(3.0)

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
        ear, yaw = core.to_fixed(-0.444, 0.15 if name == "near_1" else -0.15, self.at), self.at[2]
        out = 0.2 if self.hand else math.inf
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
