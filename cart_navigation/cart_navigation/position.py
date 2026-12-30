"""Where the cart is on the campus map, and whether it really knows. ROS-free, tested in test/test_position.py.

Wheels and gyro move the estimate. The 3D lidar, matched to a saved map, and GPS that claims centimetres hold it. The state is x, y, heading,
wheel scale and gyro bias, in a Kalman filter.

A wrong place that nobody notices is worse than no place, so most of this file is about doubt:
- every cloud speaks for or against the present place, and that is added up. Too much against: the cart is not here, and it looks for the place that fits;
- GPS is compared with the wheels over the last 12 and 30 s. When they part, one of them is wrong; the lidar decides, or nobody;
- a receiver that jumps while it claims centimetres is not believed again until the lidar bears it out.
`state()` says "sure" or why not. What it still gets wrong: docs/ideas/2026-12-26-position.md"""
from __future__ import annotations

import math
from collections import deque

import numpy as np

from cart_navigation import cloud_match as cm
from cart_navigation.cloud_match import Place, distance, turned
from cart_navigation.gps_jumps import AGAIN, AWAY, BACK, GpsJumps
from cart_navigation.saved_map import SavedMap, View, seen_from, upright_faces
from cart_navigation.surroundings import Surroundings

ENOUGH, PLENTY = 40, 100                               # upright points: so many say something; so many say it clearly
UNSURE = 0.40                                          # m: standard deviation above which the place counts as unknown
LOOKED = 2.0                                           # s of clouds after GPS and the wheels parted, before the lidar is asked which one is right
SETTLED = 25                                           # fixes in a row, 5 s, until GPS and the wheels count as together again
CREPT = 0.40                                           # m that GPS has to go another way before it is blamed: an honest receiver can wander 0.2 m
ALONE = 5.0                                            # s that wheels and gyro count alone while GPS is known to be wrong
NEVER = -99.0                                          # s
X, Y, HEADING, SCALE, BIAS = range(5)


def _has_twin(best: Place, others: list[Place]) -> bool:
    return any(distance(q.state, best.state) > .8 and q.fit > best.fit - .06 for q in others)


class Position:
    def __init__(self, saved: SavedMap, start, spread: tuple[float, float, float], antenna_x: float, lidar, witnesses: bool = False):
        """start: x, y, heading by hand; spread: how far off that may be (m, m, rad); antenna_x, lidar: where they sit in base_link (m)
        witnesses: when GPS and the wheels part, what the wheels lead back to and what stands round the cart settle it (gps_jumps.py, surroundings.py),
        and while GPS and the wheels agree, a lidar that knows nothing here is not enough to doubt the place or to leap"""
        self.saved, self.antenna_x, self.lidar = saved, antenna_x, np.asarray(lidar, float)
        self.x = np.r_[np.asarray(start, float), 1., 0.]
        self.cov = np.diag([spread[0]**2, spread[1]**2, spread[2]**2, .03**2, math.radians(.03)**2])
        self.t, self.found = 0.0, False                # s since the start; found: the first place is confirmed
        self.notes: list[tuple] = []                   # what happened, for the log
        # wheels and gyro alone, from the start
        self.wheels, self.driven, self.moving, self.still_for = np.zeros(3), 0.0, 0.0, 0.0       # moving: s
        # lidar
        self.heard_at, self.fitted_at, self.pulled_at = 0.0, NEVER, NEVER
        self.fit, self.upright, self.bad_clouds = 0.0, 0, 0
        self.pulls: deque[np.ndarray] = deque(maxlen=5)
        self.elsewhere: list[tuple[float, float, float]] = []        # (when, x, y) of a place far off that fits well
        self.elsewhere_at = self.alike_at = NEVER      # alike: two places fitted as well as each other
        # doubt: how much speaks against the present place
        self.against, self.doubting, self.best_fit, self.fit_dropped = 0.0, False, 0.0, False
        self.candidate: tuple[float, float, int] | None = None       # (dx, dy, times seen in a row)
        # GPS
        self.gps_place: tuple[float, np.ndarray] | None = None       # (when, where it puts the cart)
        self.gps_off: tuple[float, np.ndarray] | None = None         # (when, how far from the estimate)
        self.gps_shift = np.zeros(2)                   # m: the map and the GPS base lie a little beside each other
        self.gps_agreed, self.gps_refused = 0, []      # fixes in a row that agree; when the last ones were refused
        self.gps_trusted, self.gps_jumped, self.gps_blamed = True, False, False
        self.gps_used_at, self.clash_at = NEVER, NEVER
        self.history: deque[tuple] = deque(maxlen=400)
        self.parted_at, self.strong_at = NEVER, NEVER  # GPS and wheels went different ways; the lidar last fitted well
        self.split, self.split_at = 0, NEVER           # GPS and wheels went different ways: so many fixes have to agree again; since when
        self.split_from: tuple = ()                    # the entry of history from 12 s before that
        self.split_sudden = False                      # it happened within 3 s
        self.jumps, self.around = (GpsJumps(), Surroundings()) if witnesses else (None, None)
        self.borne_out_at = NEVER                      # the map or what stands round the cart last agreed with the wheels

    # ---- wheels and gyro ---------------------------------------------------------------------------------------------

    def move(self, dt: float, forward: float, sideways: float, turn: float) -> None:
        """In dt s the cart moved so many m, by the wheels, and turned so many rad, by the gyro."""
        self._learn_bias(dt, abs(forward) + abs(sideways), turn)
        x, y, heading, scale, bias = self.x
        turn = turn - bias * dt
        self.driven += abs(forward)
        self.moving += dt * (abs(forward) > .05 * dt)
        middle = self.wheels[2] + turn / 2
        self.wheels += [scale * (math.cos(middle) * forward - math.sin(middle) * sideways),
                        scale * (math.sin(middle) * forward + math.cos(middle) * sideways), turn]
        middle = heading + turn / 2
        c, s = math.cos(middle), math.sin(middle)
        dx, dy = c * forward - s * sideways, s * forward + c * sideways
        self.x = np.array([x + scale * dx, y + scale * dy, heading + turn, scale, bias])
        f = np.eye(5)
        f[X, HEADING], f[Y, HEADING], f[X, SCALE], f[Y, SCALE], f[HEADING, BIAS] = -scale * dy, scale * dx, dx, dy, -dt
        self.cov = f @ self.cov @ f.T + self._wheel_noise(dt, abs(forward), c, s)
        self.t += dt

    def _agree_round_it(self) -> bool:
        """For 5 s now what stands round the cart has moved past it as the wheels say."""
        around = self.around
        return around is not None and around.agree and around.held_since is not None and self.t - around.held_since > 5.

    @staticmethod
    def _wheel_noise(dt: float, m: float, c: float, s: float) -> np.ndarray:
        along, across = .008 * m + 1e-8, .0004 * m + 1e-8
        q = np.zeros((5, 5))
        q[X, X], q[Y, Y], q[X, Y] = c * c * along + s * s * across, s * s * along + c * c * across, c * s * (along - across)
        q[Y, X] = q[X, Y]
        q[HEADING, HEADING] = math.radians(.05)**2 * m + math.radians(.01)**2 * dt
        q[SCALE, SCALE] = 1e-7 * m
        q[BIAS, BIAS] = math.radians(.0005)**2 * dt
        return q

    def _learn_bias(self, dt: float, moved: float, turn: float) -> None:
        """While the wheels stand still, what the gyro says is its error."""
        if moved >= 2e-4 or abs(turn) >= math.radians(.5) * dt:
            self.still_for = 0.0
            return
        self.still_for += dt
        if self.still_for > 1.0:
            gain = self.cov[:, BIAS] / (self.cov[BIAS, BIAS] + math.radians(.1)**2 / dt * .05)
            self.x = self.x + gain * (turn / dt - self.x[BIAS])
            self.cov = self.cov - np.outer(gain, self.cov[BIAS])

    def blind(self, dt: float) -> None:
        """No word from the wheels for dt s: the cart can have driven on."""
        self.cov[:2, :2] += np.eye(2) * (.6 * dt)**2
        self.cov[HEADING, HEADING] += (.3 * dt)**2
        self.t += dt
        self.history.clear()
        if self.jumps is not None:
            self.jumps.forget()                        # from a place before the gap the wheels do not lead here

    # ---- lidar -------------------------------------------------------------------------------------------------------

    def cloud(self, points: np.ndarray, roll: float, pitch: float) -> None:
        """points: in base_link as it stands now, with the cart's own motion taken out"""
        self.upright, self.heard_at = 0, self.t
        if len(points) < 300:
            return
        p, facing = upright_faces(points, roll, pitch)
        if self.around is not None:
            self._look_at_surroundings(p, facing)
        z = self.saved.ground_height(*self.x[:2])
        if self.saved.car_parks is not None:
            p = p[~self.saved.car_parks.hold(cm.on_map(p, self.x, z), z)]
        self.upright = len(p)
        enough = self.upright >= ENOUGH
        if self.found and enough and self._doubt(p, z, seen_from(points, self.lidar, roll, pitch)):
            return                                     # found again somewhere else
        # It looks round only when it does not know. With the wheels and the gyro still good, things that fit nowhere are people, or new
        if not self.found or not self.doubting and self.bad_clouds >= 5 and enough and self.sigma() > .3:
            if enough:
                self._look_for_start(p, z, seen_from(points, self.lidar, roll, pitch))
        elif self.upright >= 12:
            self._follow(p, z)
        if self.fitted_at == self.t and self.fit > .45 and self.upright >= PLENTY and self.sigma() < .15:
            self.borne_out_at = self.t

    def _look_at_surroundings(self, p: np.ndarray, facing: np.ndarray) -> None:
        """Every upright point counts here, parked cars and all."""
        self.around.cloud(self.t, p, facing, self.wheels, self.driven)
        if self.around.moved_at == self.t and not (self.gps_agreed >= SETTLED and self.gps_place and self.t - self.gps_place[0] < 1.):
            # with GPS that has agreed until now there is no need to listen: if the cart was pushed, GPS and the wheels part
            self._note("the cart moved, and not by its wheels")
            self.jumps.forget()
            self.jumps.wrong, self.split, self.split_at, self.split_from = False, SETTLED, self.t, ()
            self.history.clear()                   # what lies on two sides of a push is not compared
        if self._agree_round_it():
            self.borne_out_at = self.t

    def _follow(self, p: np.ndarray, z: float) -> None:
        """The usual case: the place is about right, and the cloud pulls it straight."""
        m = cm.match(self.saved, p, self.x, self.cov, z)
        e, self.fit = self._change(m), m.fit
        fits = m.fit > .45 and m.found >= 8 or m.fit > .25 and m.fit * self.upright > 60
        if fits and e @ np.linalg.solve(self.cov[:3, :3] + np.diag([.01, .01, .0004]), e) < 14:
            self.pulls.append(e[:2])
            if np.hypot(*sum(self.pulls)) > .6:
                self.pulled_at = self.t                # always the same way: the wheels tell something else
            self.x, self.cov, self.bad_clouds = m.state, m.cov, 0
            if self.upright >= ENOUGH:
                self.fitted_at = self.t
        elif self.upright >= ENOUGH:
            self.bad_clouds += 1

    def _change(self, place: Place) -> np.ndarray:
        e = place.state[:3] - self.x[:3]
        e[2] = turned(e[2])
        return e

    def _look_for_start(self, p: np.ndarray, z: float, view: View) -> None:
        """At the start, and when the place got lost: which place round here fits?"""
        spread = self.sigma()
        turn = min(28., max(8., 3 * math.degrees(math.sqrt(self.cov[HEADING, HEADING]))))
        places = cm.look_round(self.saved, p, self.x, self.cov, z, min(4., max(1.4, 3 * spread)), turn, max(spread, .3))
        good = [q for q in places if q.fit > .5]
        self.bad_clouds = 2
        if not good:
            return
        nearest = min(distance(q.state, self.x) for q in good)
        if self.found and nearest > .5:
            self.against, self.doubting = max(self.against, 11.), True
        if not self.found and nearest > .6:
            self.elsewhere_at = self.t
        best, e = good[0], self._change(good[0])
        alike = _has_twin(best, good[1:])
        if self._too_little(best, alike):
            return
        near = e @ np.linalg.solve(self.cov[:3, :3] + np.diag([.01, .01, .0003]), e) < 16
        if near and not alike:
            self._settle(best, "found", e)
            return
        self._note("two places fit" if alike else "fits only far away", round(best.fit, 2))
        if not alike and best.fit > .75 and spread < 1.:
            self._seen_elsewhere(*best.state[:2])
        if self._started_elsewhere(p, z, view, best):
            self._settle(best, "started somewhere else", e)

    def _started_elsewhere(self, p: np.ndarray, z: float, view: View, best: Place) -> bool:
        return len(self.elsewhere) >= 4 and cm.speaks_against(self.saved, p, best.state, z, view, best.fit) < -1.

    def _too_little(self, best: Place, alike: bool) -> bool:
        """So far off, half a fit is not enough, nor one that had a twin a moment ago."""
        if alike:
            self.alike_at = self.t
        return self.jumps is not None and distance(best.state, self.x) > .5 and (best.fit < .7 or not alike and self.t - self.alike_at < 10.)

    def _seen_elsewhere(self, x: float, y: float) -> None:
        """Put down somewhere else than it was told: four times the same place, and it is believed."""
        self.elsewhere = [q for q in self.elsewhere if math.hypot(q[1] - x, q[2] - y) < .4 and self.t - q[0] < 9.] + [(self.t, x, y)]

    def _settle(self, place: Place, why: str, moved: np.ndarray) -> None:
        """This is the place: take it, and forget what spoke against the old one."""
        cov = place.cov
        cov[:3, 3:] = cov[3:, :3] = 0
        cov[3:, 3:] = np.diag([min(.02**2, self.cov[SCALE, SCALE]), math.radians(.02)**2])
        self.x, self.cov = np.r_[place.state[:3], self.x[3:]], cov
        self.found, self.fitted_at, self.fit, self.best_fit = True, self.t, place.fit, place.fit
        self.doubting = self.fit_dropped = self.gps_blamed = False
        self.against, self.candidate, self.bad_clouds, self.parted_at, self.split = 0.0, None, 0, NEVER, 0
        self.history.clear()
        if self.jumps is not None:
            self.jumps.forget()
        self.pulls.clear()
        self._note(why, round(place.fit, 2), np.round(moved[:2], 2).tolist())

    # ---- doubt -------------------------------------------------------------------------------------------------------

    def _doubt(self, p: np.ndarray, z: float, view: View) -> bool:
        """True when the cart turned out to be somewhere else, and that place was taken."""
        fit = cm.share(self.saved, p, self.x, z)
        self._weigh(p, z, view, fit)
        parted = self.t - self.parted_at < 3 or self.gps_blamed and self.against > 2.       # the lidar has to say which one is right
        return (self.doubting or parted) and self.upright >= PLENTY and self._find_again(p, z, view, fit)

    def _weigh(self, p: np.ndarray, z: float, view: View, fit: float) -> None:
        """Adds up what the clouds say against the present place."""
        says = cm.speaks_against(self.saved, p, self.x, z, view, fit)
        if self.gps_trusted and self._gps_puts_it(self.x, .25):
            says = min(says, .6)                       # GPS says the same place: more likely that things here have moved
            if self.jumps is not None and self.doubting and self.gps_agreed >= 4 * SETTLED:
                says = min(says, -.3)                  # it stands and doubts, and GPS has said the same for 20 s without parting from the wheels
        if self.upright >= PLENTY:
            if fit < .62 * self.best_fit and self.best_fit > .5 and cm.share(self.saved, p, self.x, z, 2.) > .7:
                says = max(says, 0.) + 5.              # it fitted well a moment ago and now it does not: something moved the cart
            self.best_fit = max(fit, self.best_fit - .03)
            self.fit_dropped = fit < .75 * self.best_fit
        self.against = min(20., max(0., self.against + says))
        if self.against > 10. and not self.doubting:
            self.doubting, self.candidate = True, None
            self._note("this is not where I am")
        if self.against < 4. and self.doubting:
            self.doubting = False
            self._note("here after all")

    def _find_again(self, p: np.ndarray, z: float, view: View, fit: float) -> bool:
        """Looks within 4 m for the place that fits. It must be the only one, fit much better, and be seen twice (once if GPS agrees)."""
        places = cm.look_round(self.saved, p, self.x, self.cov, z, 4., 16., 3.)
        seen, self.candidate = self.candidate, None
        if not places or any(q.fit > places[0].fit - .08 and distance(q.state, places[0].state) > .8 for q in places[1:]):
            return False
        best = places[0]
        moved = best.state[:2] - self.x[:2]
        far, gps = math.hypot(*moved), self._gps_puts_it(best.state, .5)
        if far < .5:
            if best.fit > .45:
                self.against = min(self.against, 5.)   # looked everywhere, and here fits best
            return False
        if best.fit < (.5 if gps else .7) or best.fit < fit + .2 or far > 2.3 and best.fit < .85:
            return False
        if cm.speaks_against(self.saved, p, best.state, z, view, best.fit) > -1.:
            return False
        same = seen is not None and math.hypot(seen[0] - moved[0], seen[1] - moved[1]) < .35
        times = 1 + (seen[2] if seen is not None and same else 0)
        self.candidate = (moved[0], moved[1], times)
        if times < (1 if gps else 2):
            return False
        self._settle(best, "found again", moved)
        return True

    def _gps_puts_it(self, x: np.ndarray, within: float) -> bool:
        return self.gps_place is not None and self.t - self.gps_place[0] < 1. and distance(self.gps_place[1], x) < within

    # ---- GPS ---------------------------------------------------------------------------------------------------------

    def gps(self, antenna, fixed: bool) -> None:
        """antenna: where the receiver puts it on the map; fixed: it claims centimetres. Without that it wanders by metres, which is no
        help to a cart that knows its place to 0.3 m."""
        antenna = np.asarray(antenna, float) - self.gps_shift
        if not fixed or not np.isfinite(antenna).all():
            return
        c, s = math.cos(self.x[HEADING]), math.sin(self.x[HEADING])
        h = np.array([[1, 0, -self.antenna_x * s, 0, 0], [0, 1, self.antenna_x * c, 0, 0]])
        off = antenna - self.x[:2] - self.antenna_x * np.array([c, s])
        spread, lidar = h @ self.cov @ h.T, self.t - self.fitted_at < 3.
        strong = lidar and self.fit > .45 and self.upright >= PLENTY and self.sigma() < .15
        held = lidar if self.jumps is None else strong           # by the lidar, so well that GPS has to come near
        good = off @ np.linalg.solve(spread + np.eye(2) * .12**2, off) < (11.8 if self.found else 6.) and (not held or np.hypot(*off) < .45)
        if strong and not self.fit_dropped:
            self.strong_at = self.t
        cart = antenna - self.antenna_x * np.array([c, s])
        if self.jumps is not None and self._jumped(cart, strong):
            return
        self.gps_place = (self.t, cart)
        self._compare(cart)
        if self.jumps is not None and self.jumps.wrong:
            return
        jumped = self.gps_off is not None and self.t - self.gps_off[0] < 1. and np.hypot(*(off - self.gps_off[1])) > .35
        self.gps_off = (self.t, off)
        if good:
            self._agree(off, h, spread, lidar, strong)
        else:
            self._refuse(jumped, strong)

    def _jumped(self, cart: np.ndarray, strong: bool) -> bool:
        """Settles a jump in GPS, once. True while GPS is known to be wrong: then nobody listens to it."""
        if self.found and self.state() == "sure":
            self.jumps.remember(self.moving, self.x, self.wheels, self.driven)
        word = self.jumps.fix(self.t, self.moving, cart, self.x[HEADING], self.wheels, self.driven)
        if word:
            self._note(word)
        if word in (AWAY, BACK):
            self._forget_the_split()
        if word == AGAIN:
            self.gps_jumped = False
            if not strong:                             # it comes back where the wheels lead to; the place can have been pulled aside since
                self._allow(cart)
        if word == AGAIN and (self.t - self.parted_at < 35. or self.t - self.clash_at < 35.):
            self.history.clear()                       # what it said before the gap does not matter any more
            self.gps_refused, self.parted_at, self.clash_at, self.split = [], NEVER, NEVER, 0
        if word == BACK and not strong:                # GPS and the wheels since then agree, and GPS that was off may have pulled the place along
            known = self.jumps.by_wheels(self.moving, self.wheels, self.driven)
            self.x[:2] = cart
            self.cov[:2, :] = self.cov[:, :2] = 0
            self.cov[:2, :2] = np.eye(2) * (known[1] / 3)**2
        return self.jumps.wrong

    def _settled(self, cart: np.ndarray) -> bool:
        """GPS and the wheels went different ways. True when it turns out to be GPS: 2 s later the lidar finds the cart where the wheels lead, on the
        saved map or among what stands round it. Asked at once, the last cloud can be from before somebody pushed the cart."""
        if not self.split:
            self.split_at, self.split_from = self.t, next(u for u in self.history if self.t - u[0] <= 12.)
            step = self._apart(cart, 3., 2.)
            self.split_sudden = step is not None and math.hypot(*step[:2]) > .25
        on_map = bool(self.split_from) and self.strong_at > self.split_at + LOOKED and math.dist(cart, self.x[:2]) > .5
        if not on_map and not self._borne_out_since(self.split_from):
            return False
        self._note("GPS creeps away")
        known = self.jumps.by_wheels(self.moving, self.wheels, self.driven)
        if known is not None and not on_map:           # GPS may have pulled the place along
            self.x[:2] = known[0]
            self.cov[:2, :2] += np.eye(2) * (known[1] / 3)**2
        self.jumps.wrong = True
        self._forget_the_split()
        return True

    def _borne_out_since(self, then: tuple) -> bool:
        """What stands round the cart agrees with the wheels and not with GPS, from an entry of the history until just after the split. Later it has
        forgotten what happened then."""
        now, seen = self.history[-1], self.around
        if not then or seen.held_since is None or seen.held_since > then[0] - 1. or not self.split_at + LOOKED <= seen.heard_at <= self.split_at + 3 * LOOKED:
            return False
        ways = []
        for x, y, h in ((1, 2, then[5] + then[6]), (3, 4, then[5]), (8, 9, then[10])):       # by GPS, by the wheels, by what stands round the cart
            dx, dy = now[x] - then[x], now[y] - then[y]
            ways.append((math.cos(h) * dx + math.sin(h) * dy, -math.sin(h) * dx + math.cos(h) * dy))
        gps, wheels, around = ways
        return math.dist(gps, around) >= max(CREPT, 3 * math.dist(wheels, around))

    def _forget_the_split(self) -> None:
        self.history.clear()                           # what lies on two sides of a jump is not compared
        self.gps_agreed, self.gps_refused, self.gps_off, self.gps_place = 0, [], None, None
        self.gps_trusted = self.gps_blamed = False
        self.gps_jumped = self.jumps.wrong             # and after a gap it is still the receiver that was caught lying
        self.clash_at, self.parted_at, self.split = NEVER, NEVER, 0

    def _agree(self, off: np.ndarray, h: np.ndarray, spread: np.ndarray, lidar: bool, strong: bool) -> None:
        self.gps_agreed += 1
        self.gps_refused = []
        # one that jumped is believed again only where the lidar bears it out, or after a minute
        backed = not self.gps_jumped or lidar and self.sigma() < .2
        again = self.gps_agreed >= (25 if backed else 300)
        if strong and self.gps_trusted:
            self.gps_shift += .01 * off
        if self.gps_trusted or again:
            self.gps_trusted, self.gps_jumped, self.gps_blamed = True, False, False
            noise = np.eye(2) * (.45 if not lidar or self.upright < 150 else .80)**2         # its errors last for minutes, so each fix counts little
            gain = self.cov @ h.T @ np.linalg.inv(spread + noise)
            self.x = self.x + gain @ off
            keep = np.eye(5) - gain @ h
            self.cov = keep @ self.cov @ keep.T + gain @ noise @ gain.T
            self.gps_used_at, self.clash_at = self.t, NEVER
            self.gps_off = (self.t, off - h @ gain @ off)
        narrow = self.sigma() < .2 and self.cov[HEADING, HEADING] < math.radians(6)**2
        if not self.found and self.gps_agreed > 10 and self.t - self.elsewhere_at > 5. and narrow:
            self.found = True                          # GPS is enough to start with; the heading comes with the first metres

    def _refuse(self, jumped: bool, strong: bool) -> None:
        self.gps_agreed, self.gps_trusted = 0, False
        self.gps_jumped = self.gps_jumped or bool(jumped)
        if not self.found:
            self.elsewhere_at = self.t
        self.gps_refused = [u for u in [*self.gps_refused, self.t] if self.t - u < 6.]
        if len(self.gps_refused) >= 25 and not strong and not self.gps_jumped:
            self.clash_at = self.t                     # GPS did not jump, and what the cart sees does not settle it: one of the two is wrong

    def _compare(self, cart: np.ndarray) -> None:
        """GPS against wheels and gyro over the last 12 and 30 s."""
        around = () if self.around is None else self.around.place(self.wheels)
        self.history.append((self.t, *cart, *self.wheels, self.x[HEADING] - self.wheels[2], self.driven, *around))
        if self.split and self._too_small_to_matter(cart):
            self._note("GPS and the wheels parted by too little to matter")
            self.split, self.parted_at, self.gps_jumped = 0, NEVER, False
            self.history.clear()
            return
        seconds = next((q for q in (12., 30.) if self._parted(cart, q)), None)
        if seconds is None:
            self._still_split(cart)
            return
        if self.jumps is not None and self._settled(cart):
            return
        self.gps_trusted, self.gps_agreed, self.gps_jumped = False, 0, True
        if self.fit_dropped:
            self.gps_blamed = False
        elif self.jumps is None and self.t - self.strong_at < 6.:
            self.gps_blamed = True                     # the lidar held the wheels all along: it is the GPS
        if not self.gps_blamed:
            if self.t - self.parted_at > 12.:          # here, or where GPS says: both are possible until something settles it
                self._allow(cart)
            self.parted_at, self.split = self.t, SETTLED if self.jumps is not None else 0

    def _still_split(self, cart: np.ndarray) -> None:
        """GPS and the wheels went different ways, and nothing has settled which is right. That the split is too old to be seen in the last
        30 s settles nothing. GPS has to come back to where the wheels lead."""
        if self.split and not self._settled(cart):
            known = self.jumps.by_wheels(self.moving, self.wheels, self.driven)
            on_map = self.t - self.strong_at < 1.      # GPS and the map against the wheels
            if not self.split_from or on_map:          # the cart moved without its wheels, so they lead nowhere: does GPS put it here?
                known = self.x[:2], .3
            self.split = self.split - 1 if known is not None and math.dist(known[0], cart) <= known[1] else SETTLED
            if not self.split:
                self.history.clear()                   # settled: the last 30 s would only open it again

    def _allow(self, cart: np.ndarray) -> None:
        """The cart can be where GPS says as well."""
        r = cart - self.x[:2]
        r *= min(1., 2. / max(np.hypot(*r), .01))
        self.cov[:2, :2] += np.outer(r, r)

    def _apart(self, cart: np.ndarray, seconds: float, least: float) -> tuple[float, float, float] | None:
        """How far GPS and the wheels moved apart in the last so many seconds: along the way, across it, and the metres driven. least: s of history without
        which nothing is said"""
        then = next((u for u in self.history if self.t - u[0] <= seconds), None)
        if then is None or self.t - then[0] < least:
            return None
        frame = (then[6] + self.x[HEADING] - self.wheels[2]) / 2         # from the wheels' own frame to the map
        c, s = math.cos(frame), math.sin(frame)
        d = self.wheels[:2] - np.array(then[3:5])
        moved = np.array([c * d[0] - s * d[1], s * d[0] + c * d[1]])
        e = cart - np.array(then[1:3]) - moved
        way = self.x[HEADING] if math.hypot(*d) < .5 else math.atan2(moved[1], moved[0])
        return abs(e[0] * math.cos(way) + e[1] * math.sin(way)), abs(-e[0] * math.sin(way) + e[1] * math.cos(way)), self.driven - then[7]

    def _parted(self, cart: np.ndarray, seconds: float) -> bool:
        apart = self._apart(cart, seconds, seconds - 1.5 if self.jumps is None else 3.)
        if apart is None:
            return False
        along, across, m = apart
        if self.jumps is not None:
            return along > .25 + (.02 + math.sqrt(self.cov[SCALE, SCALE])) * m or across > .25 + .02 * m
        # wheels can miscount along the way, never sideways
        return along > .30 + (.04 + 3 * math.sqrt(self.cov[SCALE, SCALE])) * m or across > .25 + .035 * m

    def _too_small_to_matter(self, cart: np.ndarray) -> bool:
        """The wheels slipped at an edge, or GPS made a small step: it happened at once, whoever was right the cart is less than half a metre from both places,
        and since then the two have moved together. GPS that creeps away slowly is not meant: the place can have been pulled along already."""
        if not self.split_sudden:
            return False
        since = self._apart(cart, 8., 7.)
        known = self.jumps.by_wheels(self.moving, self.wheels, self.driven)
        near = known is not None and math.dist(known[0], cart) < .7                     # small steps must not add up to a big one
        return since is not None and math.hypot(*since[:2]) < .10 and math.dist(cart, self.x[:2]) < .5 and near

    # ---- how sure ----------------------------------------------------------------------------------------------------

    def sigma(self) -> float:
        """m: standard deviation in the worst direction"""
        return math.sqrt(np.linalg.eigvalsh(self.cov[:2, :2])[1])

    def state(self) -> str:
        if not self.found:
            return "unsure: not found yet"
        if self.doubting:
            return "unsure: what the lidar sees does not belong here"
        if self.split or self.t - self.clash_at < 5. or self.t - self.parted_at <= 3.:
            return "unsure: GPS, wheels and the map disagree"
        if self.jumps is not None and self.jumps.wrong and self.t - self.borne_out_at > ALONE:
            return "unsure: GPS is wrong, and nothing bears out the wheels"
        silent = self.t - self.heard_at >= 4. and self.t - self.gps_used_at >= 2.
        if self.sigma() >= UNSURE or self.t - self.pulled_at <= 2. or silent:
            return "unsure: nothing to hold on to for too long"
        return "sure"

    def _note(self, *what) -> None:
        self.notes.append((round(self.t, 1), *what))
