"""ROS-free perception logic, unit-tested in test/test_core.py.

Frames: base_link is x forward, y left, z up, origin on the ground under the middle of the drive axle.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


# ---------------------------------------------------------------- LiDAR -> points -> clusters
def scan_to_points(ranges, angle_min, angle_inc, mount=(0.0, 0.0, 0.0), rmin=0.05, rmax=12.0, body=None, body_margin=0.03):
    """LaserScan ranges to (x, y, bearing_index) in base_link. mount = (x, y, yaw) of the LiDAR.

    body = (x_min, x_max, half_width) of the cart's own footprint: returns that land inside it (plus a small
    margin) are the cart seeing itself, a bracket or a wheel, and are dropped. Without this the cart's own
    front corners become obstacles 0.15 m away and the safety monitor never lets it move."""
    mx, my, myaw = mount
    pts = []
    for i, r in enumerate(ranges):
        if not (rmin <= r <= rmax) or math.isnan(r):
            continue
        a = angle_min + i * angle_inc + myaw
        x, y = mx + r * math.cos(a), my + r * math.sin(a)
        if body and body[0] - body_margin <= x <= body[1] + body_margin and abs(y) <= body[2] + body_margin:
            continue
        pts.append((x, y, i))
    return pts


@dataclass
class Cluster:
    x: float
    y: float
    width: float
    n: int
    first: int
    last: int

    @property
    def range(self):
        return math.hypot(self.x, self.y)


def segment(points, gap=0.35, min_points=2):
    """Split consecutive scan points where neighbours are farther apart than `gap`.
    Two legs 20 cm apart stay one cluster; a person 1 m in front of a wall does not merge with it."""
    clusters, cur = [], []
    for p in points:
        if cur and (math.dist(p[:2], cur[-1][:2]) > gap or p[2] - cur[-1][2] > 3):
            clusters.append(cur)
            cur = []
        cur.append(p)
    if cur:
        clusters.append(cur)
    out = []
    for c in clusters:
        if len(c) < min_points:
            continue
        xs, ys = [p[0] for p in c], [p[1] for p in c]
        width = math.dist(c[0][:2], c[-1][:2])
        out.append(Cluster(sum(xs) / len(xs), sum(ys) / len(ys), width, len(c), c[0][2], c[-1][2]))
    return out


def split_obstacles(clusters, max_width=1.8):
    """Small clusters are obstacles (people, poles, bins, benches); long ones are structure (walls)."""
    obs = [c for c in clusters if c.width <= max_width]
    structure = [c for c in clusters if c.width > max_width]
    return obs, structure


# ---------------------------------------------------------------- tracking
@dataclass
class Track:
    id: int
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    width: float = 0.3
    hits: int = 1
    t_last: float = 0.0
    history: list = field(default_factory=list)

    @property
    def speed(self):
        return math.hypot(self.vx, self.vy)


class Tracker:
    """Nearest-neighbour tracker with an alpha-beta filter, in a world-fixed frame (odom)."""

    def __init__(self, gate=0.9, alpha=0.6, beta=0.25, max_age=1.0, confirm=2):
        self.gate, self.alpha, self.beta, self.max_age, self.confirm = gate, alpha, beta, max_age, confirm
        self.tracks: list[Track] = []
        self.next_id = 1
        self.t = None

    def update(self, dets, t):
        """dets: list of (x, y, width) in the fixed frame. Returns confirmed tracks."""
        dt = 0.0 if self.t is None else max(0.0, t - self.t)
        self.t = t
        for tr in self.tracks:  # predict
            tr.x += tr.vx * dt
            tr.y += tr.vy * dt
        pairs = sorted(((math.dist((tr.x, tr.y), d[:2]), ti, di) for ti, tr in enumerate(self.tracks)
                        for di, d in enumerate(dets)), key=lambda p: p[0])
        used_t, used_d = set(), set()
        for dist, ti, di in pairs:
            if dist > self.gate or ti in used_t or di in used_d:
                continue
            used_t.add(ti)
            used_d.add(di)
            tr, (x, y, w) = self.tracks[ti], dets[di]
            rx, ry = x - tr.x, y - tr.y
            tr.x += self.alpha * rx
            tr.y += self.alpha * ry
            if dt > 0:
                tr.vx += self.beta * rx / dt
                tr.vy += self.beta * ry / dt
            tr.width = 0.7 * tr.width + 0.3 * w
            tr.hits += 1
            tr.t_last = t
        for di, (x, y, w) in enumerate(dets):
            if di not in used_d:
                self.tracks.append(Track(self.next_id, x, y, width=w, t_last=t))
                self.next_id += 1
        self.tracks = [tr for tr in self.tracks if t - tr.t_last <= self.max_age]
        return [tr for tr in self.tracks if tr.hits >= self.confirm and tr.t_last == t]


def to_fixed(x, y, pose):
    """base_link point -> fixed frame, pose = (px, py, yaw) of base_link in the fixed frame."""
    px, py, yaw = pose
    return px + x * math.cos(yaw) - y * math.sin(yaw), py + x * math.sin(yaw) + y * math.cos(yaw)


def to_base(x, y, pose):
    px, py, yaw = pose
    dx, dy = x - px, y - py
    return dx * math.cos(yaw) + dy * math.sin(yaw), -dx * math.sin(yaw) + dy * math.cos(yaw)


# ---------------------------------------------------------------- ToF curb / drop-off
RAMP_SLOPE = 1.0 / 12.0     # steepest legal curb ramp (ADA 405.2 / 406)


def tof_expected_range(z, pitch):
    """Range to flat ground for a sensor at height z pitched down by `pitch` radians."""
    return z / math.sin(pitch)


def tof_lookahead(z, pitch, sensor_x):
    """Where a ToF ray pitched down by `pitch` meets flat ground, in base_link x."""
    return sensor_x + z / math.tan(pitch)


def tof_zone_ranges(ranges, angle_min, angle_increment, zone_half, offset):
    """(near, far) readings of a VL53L1X read as two zones.

    The real driver sends two ranges: they pass straight through. The simulator sends a fan of rays in the
    vertical plane (angle = elevation, negative = steeper down); a zone's reading is then the mean of its rays
    weighted by returned signal (1/r^2). Rays past the sensor's range bring no signal back and are left out;
    with fewer than a quarter of the rays returning, the zone has no reading (inf)."""
    if len(ranges) == 2:
        return ranges[0], ranges[1]

    def zone(centre):
        num = den = 0.0
        hit = miss = 0
        for i, r in enumerate(ranges):
            if abs(angle_min + i * angle_increment - centre) <= zone_half + 1e-6:
                if r == r and math.isfinite(r) and r > 0:
                    num, den, hit = num + r / (r * r), den + 1 / (r * r), hit + 1
                else:
                    miss += 1
        return num / den if hit and hit >= 0.25 * (hit + miss) else math.inf
    return zone(-offset), zone(offset)


def tof_slope(r_near, r_far, z, pitch, offset):
    """How steeply the ground falls away between the two zones' ground points, as the cart sees it
    (+ = falling, - = rising, 0 = flat; 1/12 is a legal ramp starting ahead). None without a far reading."""
    if not (math.isfinite(r_near) and math.isfinite(r_far)):
        return None
    xn, zn = r_near * math.cos(pitch + offset), z - r_near * math.sin(pitch + offset)
    xf, zf = r_far * math.cos(pitch - offset), z - r_far * math.sin(pitch - offset)
    if xf - xn < 0.02:
        return -math.inf            # the far zone hit something nearer than the near zone: a wall or a step up
    return -(zf - zn) / (xf - xn)


def classify_slope(slope, zero=0.0, limit=RAMP_SLOPE + 0.035):
    """'drop', 'rise' or 'ok'. Anything up to a legal 1:12 ramp, either way, is 'ok': the limit is 1:12 plus
    three standard deviations of the slope noise (5 mm range noise at the mounted pose gives about 0.011).
    No far reading at all (slope None) is a drop: nothing came back from where ground should be."""
    if slope is None:
        return "drop"
    if slope - zero > limit:
        return "drop"
    if slope - zero < -limit:
        return "rise"
    return "ok"


# ---------------------------------------------------------------- safety corridor
def stopping_distance(v, decel=0.8, react=0.3, buffer=0.6, minimum=0.8):
    v = max(0.0, v)
    return max(minimum, v * v / (2 * decel) + v * react + buffer)


def corridor_min_distance(points, front_x, half_width):
    """Closest point straight ahead inside the cart's swept width, measured from the front bumper."""
    best = math.inf
    for x, y, *_ in points:
        if x > front_x and abs(y) <= half_width:
            best = min(best, x - front_x)
    return best


def speed_scale(clear, stop_dist, slow_dist):
    """1 when the corridor is clear beyond slow_dist, 0 inside stop_dist, linear in between."""
    if clear <= stop_dist:
        return 0.0
    if clear >= slow_dist:
        return 1.0
    return (clear - stop_dist) / (slow_dist - stop_dist)


# ---------------------------------------------------------------- camera projection
def intrinsics(width, height, hfov):
    f = (width / 2) / math.tan(hfov / 2)
    return f, width / 2, height / 2


def project_box(x, y, width, cam, K, z0=0.0, z1=1.7):
    """Project an upright box at base_link (x, y) into the image. cam = (cx, cy, cz) camera position,
    looking along +x. Returns (u0, v0, u1, v1) or None when behind the camera."""
    f, u0c, v0c = K
    xc = x - cam[0]
    if xc < 0.3:
        return None
    yl, yr = y + width / 2 - cam[1], y - width / 2 - cam[1]
    zt, zb = z1 - cam[2], z0 - cam[2]
    u_left, u_right = u0c - f * yl / xc, u0c - f * yr / xc
    v_top, v_bot = v0c - f * zt / xc, v0c - f * zb / xc
    return min(u_left, u_right), v_top, max(u_left, u_right), v_bot


def height_above_wheel_plane(x: float, y: float, pitch: float, roll: float, lidar_x: float, lidar_z: float) -> float:
    """Height of a LiDAR return above the flat plane the wheels stand on, for a tilted cart.

    x, y: the return in base_link. pitch > 0 is nose down, roll > 0 is right side down (ROS convention).
    A level cart gives lidar_z everywhere. On a curb ramp the scan plane tilts, and a few metres out it meets
    the ground: those returns come out near zero (or near the other ground level, +-0.15 m on this campus).
    """
    return lidar_z - (x - lidar_x) * math.sin(pitch) + y * math.sin(roll)


def possible_ground(x: float, y: float, pitch: float, roll: float, lidar_x: float, lidar_z: float,
                    tilt_min: float = 0.026, margin: float = 0.20) -> bool:
    """True when the cart is tilted more than tilt_min (1.5 deg) and the return is within `margin` of the ground.

    This only LABELS a track. Nothing is discarded: a leg seen from a ramp can land in the same band.
    """
    return math.hypot(pitch, roll) > tilt_min and height_above_wheel_plane(x, y, pitch, roll, lidar_x, lidar_z) < margin
