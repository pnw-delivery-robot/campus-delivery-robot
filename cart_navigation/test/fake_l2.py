"""A made-up scene seen by a made-up Unitree L2, for the tests of this package. SIMULATION ONLY.

Sweeps as the maker's public SDK lays them out: 78 half sweeps of about 150 points a turn. Noise 8 mm; 5 % of the points are
lost. Snow is a guess: `snow` is the part of the beams that hits a flake, most of them within a metre or two. The CADC data set
counts 0.04 to 2.5 % on a car's lidar."""
import numpy as np
from cart_perception.sweep3d import rpy_matrix

MOUNT = (0.03, 0.0, 0.80, 0.0, 1.8326, 0.0)
BODY = (-0.505, 0.130, 0.270)


class Scene:
    def __init__(self, boxes=(), posts=(), ramp=None, hole=None, tilt=0.0, snow=0.0, seed=0):
        """boxes: (x0, x1, y0, y1, z0, z1); posts: (x, y, radius, z0, z1); ramp: (x0, x1, slope); hole: (x0, x1, y0, y1, depth);
        tilt: degrees that the lidar hangs lower than the software thinks"""
        self.boxes, self.posts, self.ramp, self.hole, self.tilt, self.snow = boxes, posts, ramp, hole, np.radians(tilt), snow
        self.random, self.turned = np.random.default_rng(seed), 0.0

    def cloud(self) -> np.ndarray:
        """One turn, in the lidar's own frame."""
        turn = np.repeat(self.turned + np.arange(78) * 2 * np.pi / 78 * 1.0137, 151)
        self.turned += 2.399
        up = np.tile(np.linspace(np.radians(-6), np.pi / 2, 151), 78)
        own = np.stack([np.cos(up) * np.cos(turn), np.cos(up) * np.sin(turn), np.sin(up)], 1)
        d, o = own @ rpy_matrix(0, MOUNT[4] + self.tilt, 0).T, np.array(MOUNT[:3])
        with np.errstate(divide="ignore", invalid="ignore"):
            r = self._ground(o, d)
            for b in self.boxes:
                r = np.minimum(r, self._box(o, d, b))
            for p in self.posts:
                r = np.minimum(r, self._post(o, d, p))
        r += self.random.normal(0, .008, len(r))
        r = np.where(self.random.random(len(r)) < self.snow, np.minimum(r, .25 + self.random.exponential(1.0, len(r))), r)
        seen = np.isfinite(r) & (r > .05) & (r < 15) & (self.random.random(len(r)) < .95)
        return own[seen] * r[seen, None]

    def _ground(self, o, d):
        flat = np.where(d[:, 2] < 0, -o[2] / d[:, 2], np.inf)
        if self.ramp:
            x0, x1, slope = self.ramp
            on = (o[2] + slope * (x0 - o[0])) / (slope * d[:, 0] - d[:, 2])
            x = o[0] + on * d[:, 0]
            top = -(o[2] - slope * (x1 - x0)) / d[:, 2]
            above = np.where((d[:, 2] < 0) & (o[0] + top * d[:, 0] > x1), top, np.inf)
            flat = np.where((on > 0) & (x > x0) & (x < x1), on, np.where(o[0] + flat * d[:, 0] > x0, above, flat))
        if self.hole:
            x0, x1, y0, y1, depth = self.hole
            x, y = o[0] + flat * d[:, 0], o[1] + flat * d[:, 1]
            deep = -(o[2] + depth) / d[:, 2]
            floor = np.where(o[0] + deep * d[:, 0] < x1, deep, (x1 - o[0]) / d[:, 0])
            flat = np.where((x > x0) & (x < x1) & (y > y0) & (y < y1), floor, flat)
        return flat

    @staticmethod
    def _box(o, d, b):
        a, c = (np.array(b[::2]) - o) / d, (np.array(b[1::2]) - o) / d
        near, far = np.minimum(a, c).max(1), np.maximum(a, c).min(1)
        return np.where((near <= far) & (near > 0), near, np.inf)

    @staticmethod
    def _post(o, d, p):
        x, y, radius, z0, z1 = p
        a, b = d[:, 0] ** 2 + d[:, 1] ** 2, (o[0] - x) * d[:, 0] + (o[1] - y) * d[:, 1]
        root = b * b - a * ((o[0] - x) ** 2 + (o[1] - y) ** 2 - radius ** 2)
        t = np.where(root > 0, (-b - np.sqrt(np.maximum(root, 0))) / a, np.inf)
        z = o[2] + t * d[:, 2]
        return np.where((t > 0) & (z > z0) & (z < z1), t, np.inf)
