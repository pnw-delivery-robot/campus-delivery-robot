"""What the cart's own sensors say, from where it truly is: the L2 and C1 lidars, the two curb sensors, wheels, gyro and level. SIMULATION ONLY.

Mounts come from params/cart.yaml. The models of the L2 and the C1 are those of the position work (rounds 1 to 4): the maker's own scan
pattern, ranges on dark things, a share of lost returns. Nothing here was measured on a sensor.

What it flatters: no glass, no sun in the C1's or the curb sensors' eyes, no rain, a curb sensor looks along one ray per zone and not over
15 degrees, and a cloud is taken in four parts from where the cart stands at each.
"""
from __future__ import annotations

import math

import numpy as np

from campus import Campus
from people import People

DT = 0.05
SWEEPS, IN_SWEEP, PER_TURN = 78, 152, 1.0137           # half sweeps and points in one turn of the L2 (Unitree's SDK); each turn starts a little on
LOST, LOST_IN_LEAVES, LEAVES = .03, .5, .20            # share of returns lost; m of scatter in a tree's crown. Assumed
IMU_NOISE = math.radians(.3)
GYRO_NOISE, GYRO_WALK = math.radians(.04), math.radians(.0005)    # rad/s per reading; rad/s per root second
WHEEL_NOISE = .005                                     # m/s
SHAKE = math.radians(.25)                              # how far the cart nods and rolls at full speed on a rough walk. Assumed


def turn(roll: float, pitch: float, yaw: float) -> np.ndarray:
    cr, sr, cp, sp, cy, sy = (f(a) for a in (roll, pitch, yaw) for f in (math.cos, math.sin))
    return np.array([[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr], [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr], [-sp, cp * sr, cp * cr]])


class Sensors:
    def __init__(self, params: dict, plan: dict, campus: Campus, people: People | None, seed: int):
        s, body = params["sensors"], params["body"]
        self.campus, self.people, self.plan, self.g = campus, people, plan, np.random.default_rng([seed, 32])
        tilt = turn(math.radians(plan["tilt_roll_deg"]), math.radians(plan["tilt_pitch_deg"]), 0.0)
        self.l2_at, self.l2_turn = np.array(s["lidar3d"]["pose"][:3]), tilt @ turn(*s["lidar3d"]["pose"][3:])
        self.l2_up = math.radians(s["lidar3d"]["elevation_min_deg"]), math.pi / 2
        self.l2_far = s["lidar3d"]["range_max"]
        self.c1_at, self.c1_open = np.array(s["lidar"]["pose"][:3]), math.radians(s["lidar"]["fov_deg"] / 2)
        self.c1_step = math.radians(360 / 500)
        self.c1_far = s["lidar"]["range_max"] - 2      # dark clothes and wet asphalt: assumed
        self.tof_at = [np.array(p[:3]) for p in s["tof"]["poses"]]
        self.tof_down = [p[4] + math.radians(d) for p in s["tof"]["poses"] for d in (s["tof"]["zone_offset_deg"], -s["tof"]["zone_offset_deg"])]
        self.tof_far = s["tof"]["range_max"]
        self.antenna = np.array(s["gnss"]["antenna_pose"][:3])
        half, back = params["drivetrain"]["track_width"] / 2, params["caster"]["pin_x"] - params["caster"]["trail"]
        self.wheels = np.array([(0, half), (0, -half), (back, params["caster"]["pin_y"]), (back, -params["caster"]["pin_y"])])
        frame, bucket, mast = body["frame"], body["bucket"], body["mast"]
        self.own = [(bucket["x_min"], bucket["x_max"], bucket["y"] / 2, bucket["z_min"], bucket["z_max"]),
                    (frame["x_min"], frame["x_max"], frame["y"] / 2, frame["z_min"], frame["z_max"]),
                    (mast["x"] - .01, mast["x"] + .01, .01, frame["z_min"], mast["z_max"])]
        self.on_cart = self._own_ranges()
        self.phase, self.bias = self.g.uniform(0, 2 * math.pi), math.radians(plan["gyro_bias"])
        self.odom = [0.0, 0.0, 0.0]
        self.at, self.rotation, self.roll, self.pitch = np.zeros(3), np.eye(3), 0.0, 0.0

    def stand(self, x: float, y: float, yaw: float, leaning: tuple[float, float], v: float, t: float) -> np.ndarray:
        """Puts the cart on the ground under its wheels. -> the ground's height under each wheel"""
        c, s = math.cos(yaw), math.sin(yaw)
        w = self.wheels
        z = self.campus.ground(x + c * w[:, 0] - s * w[:, 1], y + s * w[:, 0] + c * w[:, 1])
        front, back = (z[0] + z[1]) / 2, (z[2] + z[3]) / 2
        shake = SHAKE * min(1.0, abs(v) / .55)
        self.pitch = -math.atan2(front - back, w[0, 0] - w[2, 0]) + leaning[1] + shake * math.sin(11 * t + 1)
        self.roll = math.atan2(z[0] - z[1], w[0, 1] - w[1, 1]) + leaning[0] + shake * math.sin(9 * t)
        self.at, self.rotation = np.array([x, y, front]), turn(self.roll, self.pitch, yaw)
        return z

    def _cast(self, mount: np.ndarray, rays: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """rays: directions in base_link -> range, whether it met leaves"""
        origin, world = self.at + self.rotation @ mount, rays @ self.rotation.T
        r, leaves = self.campus.cast(np.tile(origin, (len(rays), 1)), world)
        if self.people is None:
            return r, leaves
        r, somebody = self.people.cast(origin, world, r)
        return r, leaves & ~somebody

    def _own_ranges(self) -> np.ndarray:
        """Range at which the L2's rays meet the cart itself, for each of its elevations and every half degree round its axis"""
        up, round_ = np.meshgrid(np.linspace(*self.l2_up, IN_SWEEP), np.arange(720) * math.pi / 360, indexing="ij")
        rays = np.stack([np.cos(up) * np.cos(round_), np.cos(up) * np.sin(round_), np.sin(up)], -1).reshape(-1, 3) @ self.l2_turn.T
        best = np.full(len(rays), np.inf)
        for x0, x1, half, z0, z1 in self.own:
            with np.errstate(divide="ignore", invalid="ignore"):
                a, b = (np.array([x0, -half, z0]) - self.l2_at) / rays, (np.array([x1, half, z1]) - self.l2_at) / rays
            low, high = np.fmin(a, b).max(1), np.fmax(a, b).min(1)
            best = np.where((high >= low) & (low > 1e-3), np.minimum(best, low), best)
        return best.reshape(up.shape)

    def l2(self, parts: int = 4) -> np.ndarray:
        """The points of one part of a turn, in the sensor's frame, in the order they were taken"""
        sweeps = SWEEPS // parts
        k = np.arange(sweeps * IN_SWEEP)
        round_, up = self.phase + 2 * math.pi * PER_TURN * k / (SWEEPS * IN_SWEEP), np.tile(np.linspace(*self.l2_up, IN_SWEEP), sweeps)
        self.phase += 2 * math.pi * PER_TURN * sweeps / SWEEPS
        own = np.c_[np.cos(up) * np.cos(round_), np.cos(up) * np.sin(round_), np.sin(up)]
        rays = own @ self.l2_turn.T
        r, leaves = self._cast(self.l2_at, rays)
        hidden = self.on_cart[k % IN_SWEEP, np.round(round_ * 360 / math.pi).astype(int) % 720] < r
        r = np.where(hidden, np.inf, r) + self.g.normal(size=len(r)) * np.where(leaves, LEAVES, self.plan["l2_noise"])
        good = (r > .15) & (r < self.l2_far) & (self.g.random(len(r)) > np.where(leaves, LOST_IN_LEAVES, LOST))
        return (own[good] * r[good, None]).astype("<f4")

    def c1(self) -> np.ndarray:
        """500 ranges round the cart from -180 degrees on; behind the open arc it sees the cart's own frame"""
        a = -math.pi + np.arange(500) * self.c1_step
        r, _ = self._cast(self.c1_at, np.c_[np.cos(a), np.sin(a), 0 * a])
        r = np.where(np.abs(a) > self.c1_open, np.minimum(r, .12 / np.maximum(-np.cos(a), .3)), r) + self.g.normal(size=500) * self.plan["c1_noise"]
        return np.where(r < self.c1_far, r, np.inf)

    def tof(self) -> list[list[float]]:
        """[near, far] for the left and the right curb sensor"""
        out = []
        for i, at in enumerate(self.tof_at):
            down = np.array(self.tof_down[2 * i:2 * i + 2])
            r, _ = self._cast(at, np.c_[np.cos(down), 0 * down, -np.sin(down)])
            r = r + self.g.normal(size=2) * self.plan["tof_noise"]
            out.append([float(q) if q < self.tof_far else math.inf for q in r])
        return out

    def wheels_and_gyro(self, wheel_v: float, true_w: float) -> tuple[float, float]:
        """Adds one tick to /odom: distance by the wheels, turning by the gyro. -> the speeds they report"""
        self.bias += GYRO_WALK * self.g.normal() * math.sqrt(DT)
        v = wheel_v * (1 + self.plan["wheel_scale"]) + (self.g.normal() * WHEEL_NOISE if abs(wheel_v) > .01 else 0.0)
        w = true_w + self.bias + GYRO_NOISE * self.g.normal()
        o = self.odom
        o[0], o[1] = o[0] + v * math.cos(o[2] + w * DT / 2) * DT, o[1] + v * math.sin(o[2] + w * DT / 2) * DT
        o[2] += w * DT
        return v, w

    def level(self) -> tuple[float, float]:
        return self.roll + IMU_NOISE * self.g.normal(), self.pitch + IMU_NOISE * self.g.normal()
