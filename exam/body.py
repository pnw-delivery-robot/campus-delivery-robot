#!/usr/bin/env python3
"""A stand-in for the cart's body and wheels: where it really goes, and what its wheel encoders say about it. SIMULATION ONLY.

    python exam/body.py        # prints this model beside the published results of the two older simulators (about 20 s)

The two physics simulators of docs/reports/2026-12-25-failure-rate are not reachable, so this small model stands in for them
in the real-time exam. It has three parts:

1. Ordinary driving is kinematic: the command acts after a delay, speeds change at the traits' limits, nothing slips.
2. Lips follow the fitted law of details/me3.md. Drive wheels climb everything, only the casters jam.
3. From the start of a shove until the cart rolls normally again it is a rigid body on two tyres that hold up to
   grip x load in any direction, integrated in half-millisecond steps, and it leans over the edge it is pushed towards.

Where it does not reproduce the reports, or cannot say:
- The law as printed lets a square approach over lips 6 to 7 mm taller than the report's own table. So a skew under 15 degrees
  earns nothing here (`tallest_lip_mm`), which brings every cell within one 5 mm step of the table.
- The law was fitted on the cart before its frame moved forward (package S30, details/me4.md), which now carries less on the
  casters. No figure exists for S30, so lips are a little harsher here than they should be.
- The hand sums say that a cart starting from rest stops at a skewed lip of 10 to 15 mm; the law says 19 and is used.
- Drive wheels stalling at a lip, tyres worn out by spinning, slopes, bumps, gusts and weak motors are not modelled. So the
  forced cases with a slope or a gust are not reproduced, and the 4.5 % downhill in "lean from behind" is missing.
- The lean goes one way at a time, over one straight edge. A corner tip is judged by the edge that gives way first.
- A shove does not push a caster over a lip sideways, does not trip the cart on one, and does not free a jammed cart unless it
  moves it away from the lip. The casters turn freely, so they never resist a push from the side; real ones first swivel.
- Side shoves: the least push that tips the usual cart (95 N for 0.35 s at 0.71 m) is the published one, and the share of tips by
  push x height is close. But the forced cases sit on that edge: 100 N for 0.35 s tips 16 of 20 drawn carts here, 0 and 2 in the
  old simulators, and 75 N for 1 s tips 4 against 0 and 1. Harsher here. The other 16 are turned right round by those 75 N, because
  a cart that is nearly on one tyre has nothing left to hold its heading; in simulator 1 18 of 20 went bad there too, without a tip.
- A push from the front tips it backward only from about 200 N, against 104 N by hand: the casters roll away from under the push
  here, the hand sum holds the cart in place. Milder here.
- The front anti-tip wheels follow simulator 1 (they catch the cart). Simulator 2 tipped it in most of the same trips.
- Masses, grip and motor force come from params/cart.yaml and the traits. Nobody has measured one of them.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

DT = 0.05                       # s, one call of step()
G = 9.81
YAW_ACCEL = 3.0                 # rad/s2, how fast the asked turn can change
SUBSTEPS = 100                  # half-millisecond steps while shoved: at 1 ms the stiff tyre law rings
CREEP = 0.01                    # m/s of slip at which a tyre is near its full grip; keeps the law smooth, costs a few mm of false creep
TIPPED = math.radians(30.0)     # the referee's line: from 31 degrees it falls on by itself
SETTLED = 0.02                  # m/s of slip under which a shoved cart counts as rolling again
SLID = 0.02                     # m sideways, or
TURNED = 0.05                   # rad of turning by sliding, from which a shove is reported as a slide

LAW_RADIUS = 0.075              # m, the caster the lip law was fitted on
SQUARE_ENOUGH = 15.0            # deg: a straighter approach than this gains nothing at a lip
EDGE_LOSS = 0.22                # share of the moving energy lost in the knock at a lip of LOSS_LIP: 0.8 of 3.6 J (me3.md, section 1)
LOSS_LIP = 0.0225               # m
CRAWL = 0.10                    # m/s left at least after a lip that the law says it passes
KICK_FADES = 0.10               # s, how fast the tyres take out the yaw kick of a one-sided lip. Assumed
JAM_TURN_SHARE = 0.1            # of the asked turn that a jammed cart still makes. Assumed
JAM_TURN_MAX = 0.035            # rad it can turn in all while jammed. Assumed
UNSTUCK = 0.03                  # m a shove must move a jammed cart before it counts as free
LOOK_AGAIN = 0.5                # m driven before the list of nearby lips is made again
NEARBY = 1.5                    # m


@dataclass
class Traits:
    """What differs between two carts of the same drawing. Drawn once per trip."""
    grip: float = 0.75          # tyre on ground
    cargo: float = 2.5          # kg in the bucket
    decel: float = 1.5          # m/s2 the brakes really give; the params claim more, never tested
    accel: float = 1.0          # m/s2
    delay: float = 0.12         # s from command to motor
    turn_gain: float = 1.0      # true yaw rate / asked
    curve: float = 0.0          # rad/m the cart pulls to one side
    spin_share: float = 0.6     # jammed at a lip: share of the commanded wheel speed that the wheels still turn


@dataclass
class Lip:
    """A step across the walk, in the map frame."""
    x: float                    # a point on it
    y: float
    heading: float              # rad, its normal, the way the route goes over it
    height: float               # m; above 0 is a step up when driven along `heading`
    left: float                 # it spans from `right` to `left` metres sideways of (x, y), left positive
    right: float


@dataclass
class Shove:
    """Somebody pushes the cart: a constant force for a while."""
    at: float                   # s, on the clock passed to step()
    force: float                # N
    seconds: float
    height: float               # m above the ground
    direction: float            # rad from the cart's heading as the push starts: 0 pushes it forward, pi/2 to its left. Fixed in the map from there on
    along: float = -0.1         # base_link x of the hand


@dataclass
class _Edge:
    """A line on the ground the cart can lean over."""
    ex: float                   # unit vector out of the cart, base_link
    ey: float
    away: float                 # m from the centre of mass to the line, along that vector
    up: float                   # m from the contact up to the centre of mass, cart level
    left: float                 # share of the whole weight on the left and right drive tyre when it stands on this line alone
    right: float
    inertia: float              # kg m2 about the centre of mass, for leaning this way


def tallest_lip_mm(grip: float, speed: float, skew_deg: float, radius: float = LAW_RADIUS) -> float:
    """The tallest step up the casters pass, in mm: the fitted law of details/me3.md, with no gain for a skew under 15 degrees."""
    return (19.0 + 30.0 * (grip - 0.5) + 24.0 * (speed - 0.3) - 0.4 * max(0.0, skew_deg - SQUARE_ENOUGH)) * radius / LAW_RADIUS


def _towards(now: float, goal: float, by: float) -> float:
    return min(goal, now + by) if goal > now else max(goal, now - by)


class _Build:
    """Weights, lengths and tipping edges of one cart, from params/cart.yaml and its cargo."""

    def __init__(self, params: dict, cargo: float):
        body, wheel, caster, anti = params["body"], params["wheel"], params["caster"], params["anti_tip"]
        frame, bucket, motor = body["frame"], body["bucket"], params["drivetrain"]["motor"]
        self.half_track = params["drivetrain"]["track_width"] / 2
        self.caster_x, self.caster_y = caster["pin_x"] - caster["trail"], caster["pin_y"]
        self.caster_radius = caster["radius"]
        self.motor_force = motor["sim_torque_limit"] / wheel["radius"]                        # N at one tyre before the motor is turned by the ground
        self.fastest = motor["no_load_rpm"] * 2 * math.pi / 60 * wheel["radius"]
        cx, cy, cz = body["com"]
        lumps = [(body["mass"], cx, cy, cz), (cargo, (bucket["x_min"] + bucket["x_max"]) / 2, 0.0, (bucket["z_min"] + bucket["z_max"]) / 2)]
        points = [(wheel["mass"], 0.0, side * self.half_track, wheel["radius"]) for side in (1, -1)]
        points += [(caster["wheel_mass"] + caster["fork_mass"], self.caster_x, side * self.caster_y, caster["radius"]) for side in (1, -1)]
        self.mass = sum(p[0] for p in lumps + points)
        self.weight = self.mass * G
        self.com_x = sum(p[0] * p[1] for p in lumps + points) / self.mass
        self.com_z = sum(p[0] * p[3] for p in lumps + points) / self.mass
        # The frame and bucket as one solid box, the wheels as points: the parts' own places are not in the params.
        boxed = body["mass"] + cargo
        long, wide, high = frame["x_max"] - frame["x_min"], frame["y"], bucket["z_max"] - frame["z_min"]
        roll, pitch, yaw = (boxed / 12 * (a * a + b * b) for a, b in ((wide, high), (long, high), (long, wide)))
        for m, x, y, z in points:
            dx, dz = x - self.com_x, z - self.com_z
            roll, pitch, yaw = roll + m * (y * y + dz * dz), pitch + m * (dx * dx + dz * dz), yaw + m * (dx * dx + y * y)
        self.yaw_inertia = yaw
        self.on_drive = (self.com_x - self.caster_x) / -self.caster_x                         # share of the weight on the two drive tyres
        self.caster_load = self.weight * (1 - self.on_drive) / 2                              # N on each caster
        self.front = _Edge(1.0, 0.0, -self.com_x, self.com_z, 0.5, 0.5, pitch)
        # The side edge runs from a drive tyre to the caster behind it, so it is a little askew.
        run, narrower = -self.caster_x, self.half_track - self.caster_y
        length = math.hypot(run, narrower)
        ex, ey = -narrower / length, run / length
        away = (0.0 - self.com_x) * ex + self.half_track * ey
        askew = pitch * ex * ex + roll * ey * ey
        self.edges = (self.front, _Edge(-1.0, 0.0, self.com_x - self.caster_x, self.com_z, 0.0, 0.0, pitch),
                      _Edge(ex, ey, away, self.com_z, self.on_drive, 0.0, askew), _Edge(ex, -ey, away, self.com_z, 0.0, self.on_drive, askew))
        # Nose down by this much, the anti-tip wheels touch and the drive tyres leave the ground.
        self.nose_touch = math.atan2(anti["clearance"], anti["axle_x"])
        self.nose = _Edge(1.0, 0.0, anti["axle_x"] - self.com_x, self.com_z - anti["clearance"], 0.0, 0.0, pitch)
        self.nose_x, self.nose_grip = anti["axle_x"], anti["wheel"]["friction"]


class Body:
    """The true cart. Call step() once per DT with the newest command."""

    def __init__(self, params: dict, traits: Traits, lips: list[Lip], x: float, y: float, heading: float):
        self.traits, self.lips = traits, lips
        self.x, self.y, self.heading = x, y, heading
        self.v = self.w = self.lean = 0.0                 # the truth, base_link
        self.wheel_v = self.wheel_w = 0.0                 # what the encoders say
        self.tipped = False
        self.jammed: Lip | None = None
        self.events: list[tuple[float, str, dict]] = []
        self._build = _Build(params, traits.cargo)
        self._sent: deque[tuple[float, float, float]] = deque()    # commands on their way to the motors
        self._order = (0.0, 0.0)                          # the command the motors work on
        self._roll_v = self._roll_w = 0.0                 # what the motors have brought the wheels to so far
        self._kick = 0.0                                  # rad/s, a yaw kick that is dying out
        self._shoves: list[Shove] = []
        self._crossing: dict[tuple[int, int], dict] = {}  # lips that one caster is over and the other is not yet
        self._near: list[int] = []
        self._looked = (math.inf, math.inf)
        self._jam_at = (x, y, heading)
        self._jam_way = 1
        # While shoved: velocity of the centre of mass in the cart's own axes, how fast it leans and over which edge.
        self._loose = False
        self._aims: list[float | None] = []               # rad in the map, the way each shove pushes once it has begun
        self._vx = self._vy = self._tilt_rate = 0.0
        self._edge: _Edge | None = None
        self._ground = (0.0, 0.0)                         # N, what the ground gave the cart in the last small step
        self._slip = 0.0
        self._slid = [0.0, 0.0]                           # m sideways and rad, beyond what the wheels asked for

    def shove(self, s: Shove) -> None:
        """Schedule a push."""
        self._shoves.append(s)
        self._aims.append(None)

    def step(self, t: float, cmd: tuple[float, float]) -> None:
        """Move on from time t by DT, with the newest command (forward speed, yaw rate)."""
        if self.tipped:
            return
        self._sent.append((t + self.traits.delay, cmd[0], cmd[1]))
        before = (self._roll_v, self._roll_w)
        gone = self._motors(t)
        pose = (self.x, self.y, self.heading)
        if not self._loose and any(s.at < t + DT for s in self._shoves):
            self._let_loose()
        if self._loose:
            self._shoved(t, before)
        elif self.jammed:
            self._stand_at_lip()
        else:
            self._drive(gone)
        if not (self.tipped or self.jammed):
            self._meet_lips(t, pose)
        elif self.jammed and not self._loose:
            self._maybe_free(t)

    def leaning(self) -> tuple[float, float]:
        """Roll and pitch that a shove adds, in rad (nose down and left side up are positive)."""
        return (-self.lean * self._edge.ey, self.lean * self._edge.ex) if self._edge else (0.0, 0.0)

    # --- ordinary driving

    def _motors(self, t: float) -> tuple[float, float]:
        """Bring the wheels towards the commands that have arrived; returns the metres and radians asked of them in this step."""
        now, end, metres, turned = t, t + DT, 0.0, 0.0
        while now < end - 1e-12:
            while self._sent and self._sent[0][0] <= now + 1e-9:
                _, v, w = self._sent.popleft()
                self._order = (max(-self._build.fastest, min(self._build.fastest, v)), w)
            until = min(end, self._sent[0][0]) if self._sent else end
            span = until - now
            goal_v, goal_w = self._order
            slowing = abs(goal_v) < abs(self._roll_v) or goal_v * self._roll_v < 0
            v = _towards(self._roll_v, goal_v, (self.traits.decel if slowing else self.traits.accel) * span)
            w = _towards(self._roll_w, goal_w, YAW_ACCEL * span)
            metres += (self._roll_v + v) / 2 * span
            turned += (self._roll_w + w) / 2 * span
            self._roll_v, self._roll_w, now = v, w, until
        return metres, turned

    def _true_turn(self, v: float, w: float) -> float:
        """The yaw rate the cart really makes when its wheels are asked for v and w. The encoders do not see the difference."""
        return self.traits.turn_gain * w + self.traits.curve * v

    def _drive(self, gone: tuple[float, float]) -> None:
        metres, asked = gone
        turned = self.traits.turn_gain * asked + self.traits.curve * metres + self._kick * DT
        middle = self.heading + turned / 2
        self.x += metres * math.cos(middle)
        self.y += metres * math.sin(middle)
        self.heading += turned
        self.v, self.w = self._roll_v, self._true_turn(self._roll_v, self._roll_w) + self._kick
        self.wheel_v, self.wheel_w = self._roll_v, self._roll_w
        self._kick *= math.exp(-DT / KICK_FADES)

    # --- lips

    def _lips_near(self) -> list[int]:
        """Lips close enough to matter. Made again only every half metre: a route can have a hundred of them."""
        if math.hypot(self.x - self._looked[0], self.y - self._looked[1]) > LOOK_AGAIN:
            self._looked = (self.x, self.y)
            self._near = []
            for i, lip in enumerate(self.lips):
                ahead, side = self._beside(lip, self.x, self.y)
                if abs(ahead) < NEARBY and lip.right - NEARBY < side < lip.left + NEARBY:
                    self._near.append(i)
            self._crossing = {k: c for k, c in self._crossing.items() if k[0] in self._near}
        return self._near

    @staticmethod
    def _beside(lip: Lip, x: float, y: float) -> tuple[float, float]:
        """A map point as metres past the lip and metres to the left along it."""
        c, s, dx, dy = math.cos(lip.heading), math.sin(lip.heading), x - lip.x, y - lip.y
        return dx * c + dy * s, dy * c - dx * s

    def _casters(self, lip: Lip, pose: tuple[float, float, float]) -> list[tuple[float, float]]:
        """The left and right caster's ground contact, seen from the lip. Taken as trailing, as they do when it drives forward."""
        x, y, heading = pose
        c, s, back = math.cos(heading), math.sin(heading), self._build.caster_x
        return [self._beside(lip, x + back * c - side * s, y + back * s + side * c) for side in (self._build.caster_y, -self._build.caster_y)]

    def _meet_lips(self, t: float, old: tuple[float, float, float]) -> None:
        """See which casters came over a lip in this step, and whether they get over it."""
        new = (self.x, self.y, self.heading)
        for i in self._lips_near():
            lip = self.lips[i]
            was, now = self._casters(lip, old), self._casters(lip, new)
            for k in (0, 1):
                if (was[k][0] < 0) != (now[k][0] < 0) and lip.right <= now[k][1] <= lip.left:
                    way = 1 if now[k][0] >= 0 else -1
                    if not self._caster_over(t, i, way, k, now):
                        self.x, self.y, self.heading = old
                        self._jam(t, lip, way, self._crossing.pop((i, way)))
                        return

    def _caster_over(self, t: float, i: int, way: int, k: int, now: list[tuple[float, float]]) -> bool:
        """Caster k (0 left, 1 right) meets lip i. The first caster decides for both: the law is about the whole cart."""
        lip, build = self.lips[i], self._build
        seen = self._crossing.get((i, way))
        if seen is None:
            on_it = [j for j in (0, 1) if lip.right <= now[j][1] <= lip.left]
            off = abs(math.degrees(math.remainder(self.heading - lip.heading - (0 if way > 0 else math.pi), 2 * math.pi)))
            skew = min(off, 180 - off)
            if len(on_it) == 1:
                skew = max(skew, SQUARE_ENOUGH)
            limit = tallest_lip_mm(self.traits.grip, abs(self.v), skew, build.caster_radius)
            seen = {"height_mm": round(lip.height * way * 1000, 1), "limit_mm": round(limit, 1), "skew_deg": round(skew, 1),
                    "speed": round(abs(self.v), 3), "one_sided": len(on_it) == 1, "left": set(on_it)}
            self._crossing[i, way] = seen
        if seen["height_mm"] > seen["limit_mm"]:
            return False
        if seen["height_mm"] > 0:
            self._lose_speed(seen, k)
        seen["left"].discard(k)
        if not seen["left"]:
            del self._crossing[i, way]
            self.events.append((t, "lip crossed", {n: value for n, value in seen.items() if n != "left"}))
        return True

    def _lose_speed(self, seen: dict, k: int) -> None:
        """One caster climbing costs its share of the knock and the lifting of its own load; a lip under one side also turns the cart."""
        build, height, old = self._build, seen["height_mm"] / 1000, abs(self.v)
        lift = 2 * build.caster_load * height / build.mass
        new = min(old, max(CRAWL, math.sqrt(max(0.0, old * old * (1 - EDGE_LOSS / 2 * height / LOSS_LIP) - lift))))
        lost = old - new
        self.v = self._roll_v = math.copysign(new, self.v)
        kick = 0.0
        if seen["one_sided"]:                             # the held-back side stays behind, so the cart turns towards it
            kick = (1 if k == 0 else -1) * build.mass * lost * build.caster_y / (build.yaw_inertia + build.mass * build.com_x**2)
        if self._loose:
            self._vx, self.w = self.v, self.w + kick
        else:
            self._kick += kick

    def _jam(self, t: float, lip: Lip, way: int, seen: dict) -> None:
        facing = 1 if math.cos(self.heading - lip.heading) >= 0 else -1
        self._jam_way = way * facing                      # 1 when it was driving forward, -1 backward
        self.jammed, self._jam_at = lip, (self.x, self.y, self.heading)
        self.v = self.w = self._vx = self._kick = 0.0
        self.events.append((t, "jammed at lip", {n: value for n, value in seen.items() if n != "left"}))

    def _stand_at_lip(self) -> None:
        """The casters hold the cart, the drive wheels spin. It can only twist a little."""
        turn = JAM_TURN_SHARE * self._roll_w
        if abs(self.heading + turn * DT - self._jam_at[2]) > JAM_TURN_MAX:
            turn = 0.0
        self.heading += turn * DT
        self.v, self.w = 0.0, turn
        self.wheel_v, self.wheel_w = self.traits.spin_share * self._roll_v, self.traits.spin_share * self._roll_w

    def _maybe_free(self, t: float) -> None:
        """Only driving back the way it came, or a shove that moved it, frees a jammed cart."""
        if self._roll_v * self._jam_way < 0 or math.hypot(self.x - self._jam_at[0], self.y - self._jam_at[1]) > UNSTUCK:
            self.jammed = None
            self.events.append((t, "free of lip", {}))

    # --- shoves

    def _let_loose(self) -> None:
        """A shove starts: hand the cart from the kinematic model to the rigid body."""
        self._loose, self._kick = True, 0.0
        self._vx, self._vy = self.v, self.w * self._build.com_x        # it turns about the axle, so its centre swings sideways
        self._tilt_rate, self._edge, self._ground, self._slid = 0.0, None, (0.0, 0.0), [0.0, 0.0]

    def _shoved(self, t: float, before: tuple[float, float]) -> None:
        """One DT of the rigid body, then back to ordinary driving if it rolls again."""
        h = DT / SUBSTEPS
        rolls = [0.0, 0.0]
        for n in range(SUBSTEPS):
            share = (n + 0.5) / SUBSTEPS
            v, w = (0.0, 0.0) if self.jammed else (a + (b - a) * share for a, b in zip(before, (self._roll_v, self._roll_w), strict=True))
            rolls = self._small_step(t + n * h, h, v, self._true_turn(v, w))
            if self.lean > TIPPED:
                self.tipped, self.v, self.w, self.wheel_v, self.wheel_w = True, 0.0, 0.0, 0.0, 0.0
                self.events.append((t + n * h, "tipped", {"towards": round(math.degrees(math.atan2(self._edge.ey, self._edge.ex)))}))
                return
        wide = self._build.half_track
        hidden = 0.0 if self.jammed else self._true_turn(self._roll_v, self._roll_w) - self._roll_w
        self.wheel_v, self.wheel_w = (rolls[0] + rolls[1]) / 2, (rolls[1] - rolls[0]) / (2 * wide) - hidden
        self.v = self._vx
        late = [i for i, s in enumerate(self._shoves) if s.at + s.seconds > t + DT]
        begun = any(self._shoves[i].at < t + DT for i in late)
        if not begun and self.lean == 0.0 and self._slip < SETTLED:
            self._shoves, self._aims, self._loose = [self._shoves[i] for i in late], [self._aims[i] for i in late], False
            self._roll_v = 0.0 if self.jammed else self.v
            if abs(self._slid[0]) > SLID or abs(self._slid[1]) > TURNED:
                self.events.append((t + DT, "slid", {"sideways_m": round(self._slid[0], 3), "turned_rad": round(self._slid[1], 3)}))

    def _tyre(self, load: float, slip_x: float, slip_y: float, ground_x: float, target: float) -> tuple[float, float, float]:
        """Forces of one drive tyre and the speed its wheel turns at. The motor holds the wheel up to its own limit, then the ground turns it."""
        most = self.traits.grip * load
        slip = math.sqrt(slip_x * slip_x + slip_y * slip_y + CREEP * CREEP)
        fx, fy, limit = -most * slip_x / slip, -most * slip_y / slip, self._build.motor_force
        if abs(fx) <= limit:
            return fx, fy, target
        left = math.sqrt(max(0.0, most * most - limit * limit))
        return math.copysign(limit, fx), -left * slip_y / math.sqrt(slip_y * slip_y + CREEP * CREEP), ground_x

    def _push_now(self, t: float) -> tuple[float, float, float, float, float]:
        """Force x and y, its two overturning parts about the height of the centre of mass, and its yaw moment."""
        fx = fy = mx = my = turn = 0.0
        for i, s in enumerate(self._shoves):
            if s.at <= t < s.at + s.seconds:
                aim = self._aims[i]
                if aim is None:                                        # who pushes keeps pushing the same way while the cart turns under the hand
                    aim = self._aims[i] = self.heading + s.direction
                    self.events.append((s.at, "shove", {"force": s.force, "seconds": s.seconds, "height": s.height, "direction": s.direction}))
                px, py = s.force * math.cos(aim - self.heading), s.force * math.sin(aim - self.heading)
                arm = s.height - self._build.com_z
                fx, fy, mx, my, turn = fx + px, fy + py, mx + px * arm, my + py * arm, turn + py * (s.along - self._build.com_x)
        return fx, fy, mx, my, turn

    def _small_step(self, t: float, h: float, v: float, w: float) -> tuple[float, float]:
        """Rigid body in the plane plus a lean over one edge. Returns the speeds the left and right wheel turn at."""
        b = self._build
        fx, fy, mx, my, turn = self._push_now(t)
        edge, up, pressed = self._lean_over(h, mx, my)
        back_x, back_y = (up * self._tilt_rate * edge.ex, up * self._tilt_rate * edge.ey) if edge else (0.0, 0.0)   # the feet lag behind the leaning top
        level = (1 - pressed) * b.on_drive / 2
        loads = (level + pressed * edge.left, level + pressed * edge.right) if edge else (level, level)
        gx = gy = spin = self._slip = 0.0
        rolls = []
        foot_y = self._vy - self.w * b.com_x - back_y                  # sideways speed of the ground under the axle's middle
        foot_x = self._vx - back_x
        for load, side in zip(loads, (b.half_track, -b.half_track), strict=True):
            ground_x, target = foot_x - self.w * side, v - w * side
            tx, ty, rolling = self._tyre(load * b.weight, ground_x - target, foot_y, ground_x, target)
            self._slip = max(self._slip, abs(ground_x - rolling), abs(foot_y))
            if rolling != target:                                      # still overpowering the motor: not settled
                self._slip = max(self._slip, abs(ground_x - target))
            gx, gy, spin = gx + tx, gy + ty, spin - b.com_x * ty - side * tx
            rolls.append(rolling)
        if edge is b.nose:                                             # on the anti-tip wheels: they roll forward freely and rub sideways
            rub = foot_y + self.w * b.nose_x
            ty = -b.nose_grip * b.weight * rub / math.sqrt(rub * rub + CREEP * CREEP)
            gy, spin = gy + ty, spin + (b.nose_x - b.com_x) * ty
        self._ground = (gx, gy)
        ax, ay = (fx + gx) / b.mass + self.w * self._vy, (fy + gy) / b.mass - self.w * self._vx
        self._vx, self._vy = self._vx + ax * h, self._vy + ay * h
        self.w += (turn + spin) / b.yaw_inertia * h
        if self.jammed:
            self._vx = min(self._vx, 0.0)                              # the lip holds the casters
        c, s = math.cos(self.heading), math.sin(self.heading)
        self.x += (foot_x * c - foot_y * s) * h
        self.y += (foot_x * s + foot_y * c) * h
        self.heading += self.w * h
        self._slid[0] += foot_y * h
        self._slid[1] += (self.w - w) * h
        return rolls[0], rolls[1]

    def _lean_over(self, h: float, mx: float, my: float) -> tuple[_Edge | None, float, float]:
        """Lean by one small step. Returns the edge pushed towards, the height of the centre of mass over it, and how much of the weight it carries (0 to 1).

        The ground's own force counts, so a cart that slides is pushed over less than one that holds.
        """
        b, (gx, gy) = self._build, self._ground
        if self.lean == 0.0:
            pushed, edge = 0.0, None
            for e in b.edges:
                share = ((mx - gx * e.up) * e.ex + (my - gy * e.up) * e.ey) / (b.weight * e.away)
                if share > pushed:
                    pushed, edge = share, e
            self._edge = edge
            if pushed <= 1.0:
                self._tilt_rate = 0.0
                return edge, b.com_z, pushed
        edge = self._edge
        c, s = math.cos(self.lean), math.sin(self.lean)
        up, out = edge.up * c + edge.away * s, edge.away * c - edge.up * s
        moment = (mx - gx * up) * edge.ex + (my - gy * up) * edge.ey - b.weight * out
        self._tilt_rate += moment / (edge.inertia + b.mass * out * out) * h
        old, self.lean = self.lean, self.lean + self._tilt_rate * h
        if self.lean <= 0.0:                                           # back on all wheels; the landing takes the rest
            self.lean = self._tilt_rate = 0.0
        elif edge.ex == 1.0 and (old < b.nose_touch) != (self.lean < b.nose_touch):
            self._change_nose(b.nose if edge is b.front else b.front, up, out)
        return edge, up, 1.0

    def _change_nose(self, new: _Edge, up: float, out: float) -> None:
        """The anti-tip wheels touch, or the drive tyres land again: the lean goes on about the other line and the knock takes some of it."""
        c, s = math.cos(self.lean), math.sin(self.lean)
        up2, out2 = new.up * c + new.away * s, new.away * c - new.up * s
        m = self._build.mass
        self._tilt_rate *= max(0.0, (new.inertia + m * (up * up2 + out * out2)) / (new.inertia + m * (up2 * up2 + out2 * out2)))
        self._edge = new


# --- comparison with the published results -----------------------------------------------------------------------------------

def _trial(params: dict, traits: Traits, shove: Shove) -> Body:
    """Drive straight at the service speed, get shoved after 2 s, and watch for 3 s more."""
    cart, speed = Body(params, traits, [], 0.0, 0.0, 0.0), params["drivetrain"]["service_speed"]
    cart.shove(shove)
    for n in range(round((shove.at + shove.seconds + 3.0) / DT)):
        cart.step(n * DT, (speed, 0.0))
    return cart


def _least(params: dict, seconds: float, height: float, direction: float, traits: Traits) -> float:
    """The smallest force, to 1 N, that tips the cart."""
    low, high = 0, 400
    while high - low > 1:
        middle = (low + high) // 2
        low, high = (low, middle) if _trial(params, traits, Shove(2.0, middle, seconds, height, direction)).tipped else (middle, high)
    return high


def _compare() -> None:
    import random
    from pathlib import Path

    import yaml
    params = yaml.safe_load((Path(__file__).resolve().parents[1] / "params/cart.yaml").read_text(encoding="utf-8"))
    rng = random.Random(1)
    carts = [Traits(grip=rng.triangular(0.60, 0.90, 0.75), cargo=rng.uniform(0, 5)) for _ in range(20)]       # ranges.yaml, dry concrete
    print("SIMULATION ONLY\nTallest lip, mm      square / 15 deg / 30 deg      law as used | law as printed | me3.md table (simulator 1)")
    for grip, speed, table in ((0.5, 0.55, "25 / 25-30 / 15-20"), (0.7, 0.55, "25-30 / 30 / 25"), (0.7, 0.30, "20-25 / 20-25 / 15-20")):
        used = " / ".join(f"{tallest_lip_mm(grip, speed, a):.0f}" for a in (0, 15, 30))
        printed = " / ".join(f"{19 + 30 * (grip - 0.5) + 24 * (speed - 0.3) - 0.4 * (a - 15):.0f}" for a in (0, 15, 30))
        print(f"  grip {grip}, {speed:.2f} m/s   {used} | {printed} | {table}")
    print("Shoves on 20 carts: tipped, slid over 2 cm or 3 deg, largest slide          published, tipped of 20 (simulator 1, simulator 2)")
    for name, force, seconds, height, way, said in (("100 N 0.35 s at 0.7 m, side", 100, 0.35, 0.7, -90, "0, 2 (red.md)"),
                                                   ("90 N 1 s at 0.7 m, behind", 90, 1.0, 0.7, 0, "0 to 2, 15 to 18 (downhill)"),
                                                   ("75 N 1 s at 0.7 m, side", 75, 1.0, 0.7, 90, "0, 1"),
                                                   ("40 N 0.2 s at 0.6 m, side", 40, 0.2, 0.6, 90, "0, 0")):
        ends = [_trial(params, c, Shove(2.0, force, seconds, height, math.radians(way))) for c in carts]
        slides = [e[2]["sideways_m"] for cart in ends for e in cart.events if e[1] == "slid"]
        print(f"  {name:28} {sum(c.tipped for c in ends):3} {len(slides):3}   {max(map(abs, slides), default=0):.2f} m      {said}")
    usual = Traits()
    print(f"Least side push for 0.35 s at 0.71 m that tips the usual cart: {_least(params, 0.35, 0.71, math.pi / 2, usual)} N   (red.md 96 N)")
    for name, way, said in (("forward", 0, "143"), ("backward", 180, "104"), ("sideways", 90, "82 to 86")):
        print(f"Least steady push (3 s) at 0.6 m, {name}: {_least(params, 3.0, 0.6, math.radians(way), Traits(grip=5.0))} N with tyres that hold, "
              f"{_least(params, 3.0, 0.6, math.radians(way), usual)} N at grip 0.75 (400 = none)   (me4.md by hand {said} N)")
    print("Tips by push force x height, any direction         published (referee.md, cart without anti-tip wheels)")
    bins: dict[int, list[bool]] = {0: [], 30: [], 50: [], 70: []}
    for n in range(500):
        force, seconds, height = rng.triangular(20, 150, 60), rng.triangular(0.1, 1.0, 0.3), rng.uniform(0.4, 0.8)      # imperfections.yaml, human_nudge
        end = _trial(params, carts[n % 20], Shove(2.0, force, seconds, height, rng.uniform(-math.pi, math.pi)))
        bins[max(b for b in bins if b <= force * height)].append(end.tipped)
    for low, said in ((0, "0, 0"), (30, "4, 3"), (50, "18, 18"), (70, "38, 31")):
        print(f"  over {low:2} N.m: {100 * sum(bins[low]) / len(bins[low]):3.0f} % of {len(bins[low])}      {said} %")


if __name__ == "__main__":
    _compare()
