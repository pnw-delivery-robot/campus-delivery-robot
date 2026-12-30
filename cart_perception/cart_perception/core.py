"""ROS-free perception logic, unit-tested in test/test_core.py.

Frames: base_link is x forward, y left, z up, origin on the ground under the middle of the drive axle.
"""
from __future__ import annotations

import math
from collections import deque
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
        if body and on_cart(x, y, body, body_margin):
            continue
        pts.append((x, y, i))
    return pts


def on_cart(x, y, body, margin=0.03):
    return body[0] - margin <= x <= body[1] + margin and abs(y) <= body[2] + margin


def whole_view(ranges, angle_min, angle_inc, yaw, arc, max_hole=math.radians(5)):
    """Did the rays of the whole arc (radians, centred on straight ahead) arrive? False when a stretch wider than max_hole
    is missing or marked as an error (NaN, 0, -inf): a scan that was cut short, or a covered sector. "Nothing in range"
    (inf, REP 117) counts as arrived. However many points the rest has, the missing part may hide somebody."""
    if not (math.isfinite(angle_min) and math.isfinite(angle_inc)):
        return False
    bearings = (math.remainder(angle_min + i * angle_inc + yaw, math.tau) for i, r in enumerate(ranges) if r > 0)
    seen = sorted([-arc / 2, arc / 2, *(a for a in bearings if abs(a) <= arc / 2)])
    return max(b - a for a, b in zip(seen, seen[1:])) <= max_hole


def empty_scan_alive(ranges, angle_min, angle_inc, mount, body, open_arc, own_min=30, open_share=0.9,
                     max_hole=math.radians(5)):
    """An almost empty scan: does the LiDAR look out over an open lawn (True), or is it dead or covered (False)?

    open_arc (radians, centred on straight ahead) is where the cart's own parts are out of the way; behind it stand
    the uprights and the battery. A sensor that works sees both: nearly every ray of the open arc arrives and says
    "nothing in range" (inf, REP 117) or hits something off the cart, and at least own_min rays behind it hit the cart.
    Dead: no returns from the cart either. Covered: the open arc is full of returns from right in front of the
    sensor, or the driver marks them as errors (NaN, 0, -inf). Nor may the missing rays lie side by side over more than
    max_hole: a strip of tape dead ahead hides a person and is far less than a tenth of the arc.
    A scan without the rear part proves nothing: False.
    NOT caught: a cover over the front only that swallows the light, so that nothing at all comes back."""
    seen, own = [-open_arc / 2, open_arc / 2], 0        # bearings of the open rays, and the arc's two ends
    for i, r in enumerate(ranges):
        a = math.remainder(angle_min + i * angle_inc + mount[2], math.tau)
        ahead = abs(a) <= open_arc / 2
        if not r > 0:                                   # NaN, 0, -inf: an error, not a "nothing there"
            continue
        off_cart = r == math.inf or not on_cart(mount[0] + r * math.cos(a), mount[1] + r * math.sin(a), body)
        if ahead and off_cart:
            seen.append(a)
        own += not ahead and not off_cart
    seen.sort()
    return (own >= own_min and (len(seen) - 2) * abs(angle_inc) >= open_share * open_arc
            and max(b - a for a, b in zip(seen, seen[1:])) <= max_hole)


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
    near_side: deque = field(default_factory=lambda: deque(maxlen=13))  # (t, x, y) of their point nearest to the cart's line, by note_near_sides
    at: tuple = (0.0, 0.0)                                              # where it was measured last, not filtered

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
            tr.at = x, y
        for di, (x, y, w) in enumerate(dets):
            if di not in used_d:
                self.tracks.append(Track(self.next_id, x, y, width=w, t_last=t, at=(x, y)))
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


def move_tracks(tracks, old, new):
    """The cart's pose in the fixed frame jumps from `old` to `new`: keep every track where it is beside the cart."""
    for tr in tracks:
        tr.x, tr.y = to_fixed(*to_base(tr.x, tr.y, old), new)
        tr.vx, tr.vy = to_fixed(tr.vx, tr.vy, (0.0, 0.0, new[2] - old[2]))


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
    if not (math.isfinite(r_near) and math.isfinite(r_far) and r_near > 0 and r_far > 0):
        return None                 # nothing came back, or a driver's 0 for "no reading"
    xn, zn = r_near * math.cos(pitch + offset), z - r_near * math.sin(pitch + offset)
    xf, zf = r_far * math.cos(pitch - offset), z - r_far * math.sin(pitch - offset)
    if xf - xn < 0.02:
        return -math.inf            # the far zone hit something nearer than the near zone: a wall or a step up
    return -(zf - zn) / (xf - xn)


def tof_near_height(r_near, z, pitch, offset, zero=0.0):
    """Height of the near zone's ground point over the ground the wheels stand on (- = lower). `zero` is the slope that
    flat ground showed at start-up: a sensor mounted a little off sees all ground tilted by that much.

    The slope alone is blind close to an edge: with less than about 0.5 m left BOTH points lie on the lower ground,
    which is flat. The deepest near point on a legal 1:12 ramp is 4.7 cm down (ramp starting right at the wheels),
    6 to 7 cm with the cart's nose 2 deg up; a curb is 15 cm (tools/campus_ground.py)."""
    return z - r_near * (math.sin(pitch + offset) - zero * math.cos(pitch + offset))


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


def only_lost(slopes, lost, zero, limit, enough):
    """Are the last readings of one curb sensor no more than an answer or two that never came, with no sign of a fall?

    slopes: the last three, inf where nothing came back or the ground right ahead lies low; lost: which of the last few had no answer.
    False, so a drop, as soon as one of them measured a fall, or when `enough` of the newest `enough` + 1 went without an answer: ground too deep
    or too dark to answer does that at once, a reading lost by chance stands alone. 2 is how it was until 30 December 2026."""
    lost = list(lost)
    if any(not gone and slope - zero > limit for slope, gone in zip(slopes, lost[-len(slopes):])):
        return False
    return sum(lost[-enough - 1:]) < enough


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


# ---------------------------------------------------------------- the cart's outline along a curve
def outline_gap(x, y, outline):
    """Distance from a base_link point to the cart, 0 inside it. outline = (x_min, x_max, half_width)."""
    return math.hypot(max(outline[0] - x, 0.0, x - outline[1]), max(abs(y) - outline[2], 0.0))


def driven(v, w, t):
    """Where the cart is, (x, y, yaw) seen from where it was, after t seconds at (v, w)."""
    a = w * t
    return (v * t, 0.0, 0.0) if abs(a) < 1e-6 else (v / w * math.sin(a), v / w * (1 - math.cos(a)), a)


def turn_touches(points, v, w, outline, margin, seconds, view, look_on=math.radians(60)):
    """Would turning at (v, w) bring the cart's outline to within `margin` of one of the /scan points?

    Looked at over `seconds`, the reaction and stopping time at this speed. A point that is about to drop out of
    view = (lidar_x, lidar_y, open_arc), within twice that time, is looked at over `look_on` radians: the rear corners
    get there long after the scan has lost it, so this is the last time to say no.
    Only what the turn itself brings closer counts: the same drive without the turn is the comparison, so a point that
    is inside the margin already blocks one direction and not the other, and never straight driving.
    NOT seen: whatever is outside the open arc from the start."""
    if not w:
        return False
    speed = abs(v) + abs(w) * math.hypot(max(-outline[0], outline[1]), outline[2])      # of the fastest corner
    # looking on ends where a driving cart has passed by with its whole length
    far = max(seconds, min(look_on / abs(w), (outline[1] - outline[0] + margin) / abs(v) if v else math.inf))
    soon = driven(v, w, 2 * seconds)

    def in_view(x, y):
        bx, by = to_base(x, y, soon)
        return abs(math.atan2(by - view[1], bx - view[0])) <= view[2] / 2

    def path(until):
        n = math.ceil(until * speed / 0.02)                     # steps of 2 cm at most
        return [(until * k / n, driven(v, w, until * k / n)) for k in range(n + 1)]

    def touches(x, y, poses):
        closest = min(outline_gap(*to_base(x, y, cart), outline) for _, cart in poses)
        return closest < margin and closest < min(outline_gap(x - v * t, y, outline) for t, _ in poses) - 0.001

    near, long = path(seconds), path(far)
    for x, y, *_ in points:
        gap = outline_gap(x, y, outline)
        if gap <= margin + speed * far:
            seen_on = in_view(x, y)
            if gap <= margin + speed * (seconds if seen_on else far) and touches(x, y, near if seen_on else long):
                return True
    return False


# ---------------------------------------------------------------- people walking in
def moving_things(tracks, pose, age, min_speed=0.4, fastest=7.0, max_width=1.2):
    """Tracks (fixed frame, `age` seconds old) that clearly move -> (x, y, vx, vy, radius) in base_link, brought up to
    now. Wide or impossibly fast ones are left out: a wall's visible end "moves" when the cart does."""
    out = []
    for tr in tracks:
        if min_speed <= tr.speed <= fastest and tr.width <= max_width:
            x, y = to_base(tr.x + tr.vx * age, tr.y + tr.vy * age, pose)
            vx, vy = to_base(tr.vx, tr.vy, (0.0, 0.0, pose[2]))
            out.append((x, y, vx, vy, tr.width / 2))
    return out


def note_near_sides(tracks, points, pose, t, reach=0.45):
    """Write down for every track seen at time t which of the points round it lies nearest to the line that the cart drives along.

    A lidar sees legs. When one hides the other, or two tracks swap legs, a track jumps sideways by a leg's distance and looks like somebody who
    walks in at half a metre a second. The side of a person that is nearest to the cart does not jump. points: (x, y, ...) in base_link."""
    for tr in tracks:
        if tr.t_last == t:
            x0, y0 = to_base(tr.at[0], tr.at[1], pose)
            side = [(abs(y), x, y) for x, y, *_ in points if abs(x - x0) <= reach and abs(y - y0) <= reach]
            if side:
                _, x, y = min(side)
                tr.near_side.append((t, *to_fixed(x, y, pose)))


def _speed_towards(seen, still):
    """(time, distance) of the last scans -> how fast the distance shrinks, m/s: by all of them, or by the newest step once that is more than noise"""
    t0, y0 = sum(t for t, _ in seen) / len(seen), sum(y for _, y in seen) / len(seen)
    fit = -sum((t - t0) * (y - y0) for t, y in seen) / sum((t - t0) ** 2 for t, _ in seen)
    (t1, y1), (t2, y2) = seen[-2:]
    return max(0.0, fit, (y1 - y2) / (t2 - t1) if y1 - y2 > 1.5 * still else 0.0)


def coming_nearer(track, pose, lately=0.25, still=0.015, jump=0.10, walks=0.4):
    """How fast does the near side of whoever this track follows come nearer to the cart's line? -> (m/s, metres to the line now, does it surely
    walk in?); 0 m/s when it is no nearer than it was before the last quarter second. None when that can't be told yet: then the track's own speed
    has to do.

    The newest step counts as soon as it is more than noise, so somebody who steps in is seen at once. A single jump of more than `jump` can be a
    step in or a leg that comes out from behind the other: the next scan tells. Surely: two fresh steps of over 5 cm, at a walk."""
    seen = [(t, abs(to_base(x, y, pose)[1])) for t, x, y in track.near_side]
    now = [q for q in seen if track.t_last - q[0] < lately]
    before = seen[:len(seen) - len(now)]
    if len(before) < 2 or not now:
        return None
    edge, was = min(y for _, y in now), min(y for _, y in before)
    if was - edge <= still:
        return 0.0, edge, False
    steps = [a[1] - b[1] for a, b in zip(seen, seen[1:]) if track.t_last - b[0] < 2 * lately]
    big, inward = max(steps), sum(step for step in steps if step > 0)
    if big > jump and inward - big <= jump / 2:
        return None
    speed, fresh = _speed_towards([before[-1], *now], still), sorted(steps[-len(now):])
    return speed, edge, len(before) >= 4 and len(fresh) > 1 and fresh[-2] > jump / 2 and was - edge > jump and speed > walks


def time_to_touch(things, v, w, body, margin=0.12, horizon=1.8, step=0.1):
    """Seconds until the cart, driven at (v, w), comes within `margin` of a moving thing that keeps its speed and
    direction; inf if not within `horizon`. body = (x_min, x_max, half_width). Whoever is already closer than the
    margin (walking beside the cart) counts only when they would touch it."""
    limits = [margin if outline_gap(x, y, body) - r > margin else 0.0 for x, y, _, _, r in things]
    for k in range(1, round(horizon / step) + 1):
        t = k * step
        cart = driven(v, w, t)
        if any(outline_gap(*to_base(x + vx * t, y + vy * t, cart), body) - r <= limit
               for (x, y, vx, vy, r), limit in zip(things, limits)):
            return t
    return math.inf


# ---------------------------------------------------------------- silence means stop
# Every time `t` below comes from a steady clock (time.monotonic), never from ROS time: simulated time that nobody
# publishes stands at 0, and then nothing ever looks old.
LIDARS = frozenset(("2d-lidar", "3d-lidar"))


def may_creep(silent):
    """May a person creep the cart along by hand with these required inputs silent? Only if a LiDAR is all that is missing:
    without the curb sensors, the wheel sensors or the clock the cart stays where it is."""
    return bool(silent) and LIDARS.issuperset(silent)


def silent_inputs(last_seen, timeouts, t):
    """Names in `timeouts` that never gave usable data (None or missing in last_seen) or not within their timeout."""
    return [n for n, limit in timeouts.items() if last_seen.get(n) is None or t - last_seen[n] > limit]


class ClockCheck:
    """Does ROS time advance? Not until it has been seen to, and not again once it stands still for `timeout` s."""

    def __init__(self):
        self.last = self.moved_at = None

    def update(self, ros_t, t, timeout=0.5):
        if self.last is not None and ros_t != self.last:
            self.moved_at = t
        self.last = ros_t
        return self.moved_at is not None and t - self.moved_at <= timeout


class DataAge:
    """How old is a message's measurement, in seconds, by its own time stamp? One per topic.

    0.0 (it counts from its arrival) while the stamp cannot be trusted: none set, from the future, or, before the
    clocks have ever agreed (to within `agree`, either way), old. A stamp seen before is the same message sent again,
    and ages from the first time it came, whatever clock it is from. Once they have agreed an old stamp means old data,
    however old: a queue that falls further and further behind must not turn fresh again."""

    def __init__(self, agree=1.0):
        self.agree, self.agreed = agree, False
        self.last, self.came = None, 0.0

    def update(self, stamp, now):
        """stamp: a header's builtin_interfaces/Time; now: ROS time in seconds."""
        t = stamp.sec + stamp.nanosec * 1e-9
        if t <= 0:
            return 0.0
        if t != self.last:
            self.last, self.came = t, now
        age = now - t
        self.agreed = self.agreed or abs(age) <= self.agree     # a sensor's clock may run a little ahead of ours
        return max(age if self.agreed else 0.0, now - self.came, 0.0)


class StopHold:
    """A stop that ends only after `resume_after` seconds without a reason to stop. Starts stopped."""

    def __init__(self):
        self.stopped, self.clear_since, self.stops = True, None, 0

    def update(self, stop, t, resume_after):
        if stop:
            self.stops += not self.stopped
            self.stopped, self.clear_since = True, None
        elif self.stopped:
            if self.clear_since is None:
                self.clear_since = t
            self.stopped = t - self.clear_since < resume_after
        return self.stopped


def limit_command(v, w, reverse_limit, yaw_limit):
    """Slow a command down until neither the reverse speed nor the yaw rate is over its limit. Speed and yaw rate
    shrink together, so the cart keeps to the curve that was asked for instead of running wide of it."""
    k = 1.0
    if v < 0:
        k = min(k, reverse_limit / -v)
    if w:
        k = min(k, yaw_limit / abs(w))
    return v * k, w * k


def wheel_speeds(v, w, track):
    """(left, right) wheel speed in m/s for a cart speed v and yaw rate w (left turn positive)."""
    return v - w * track / 2, v + w * track / 2


class WheelFault:
    """Wheel speed commanded against measured, for ONE wheel: a dead motor, a jam, a loose encoder plug, a runaway.

    A wheel needs time to follow, so any speed between the command and a slow follower of it (`accel`) is right,
    give or take `tolerance`. Outside that band for `hold` seconds is a fault. It stays a fault until reset():
    a person's act, with the cart standing still. No reading (None, NaN) counts as outside the band.
    It judges only when called: the caller must also stop when the measurement itself goes quiet.
    It cannot see a stripped gearbox or a slipping hub: the encoder sits on the motor.
    The numbers are provisional, never tried on the real motors.
    """

    def __init__(self, tolerance=0.15, hold=0.2, accel=0.5):
        self.tolerance, self.hold, self.accel = tolerance, hold, accel
        self.reset()

    def reset(self):
        self.fault, self.follower, self.t, self.bad_since = False, 0.0, None, None

    def update(self, commanded, measured, t):
        """Speeds in m/s, t in seconds. Returns True while the cart must stand still."""
        step = self.accel * (0.0 if self.t is None else t - self.t)
        self.follower += max(-step, min(step, commanded - self.follower))
        self.t = t
        lo, hi = sorted((commanded, self.follower))
        if measured is not None and lo - self.tolerance <= measured <= hi + self.tolerance:
            self.bad_since = None
        else:
            if self.bad_since is None:
                self.bad_since = t
            self.fault = self.fault or t - self.bad_since >= self.hold
        return self.fault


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
