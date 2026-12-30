"""The two curb sensors: starts them, asks them in turn, and decides which readings may go out. No ROS. Not tested on hardware.

Each side runs by itself as a generator that yields the seconds until it wants to go on, so a dead sensor does not hold up the other one.
A side gives a Pair for the near and the far spot on the ground. No light came back from a spot: inf, which curb_detector takes for a drop. Any doubt about
the sensor itself: "no ground" twice, which stops the cart at once, then nothing at all, which keeps it standing. Never the last value again.

DISTANCES ARE CORRECTED. How far down a spot really looks depends on the bracket, the board and the chip, a few degrees each, and 3 degrees make a 9.5 cm edge look like 7. So a
person measures both spots once on a flat floor (judge), that gives the true angles, and Mount works out what a sensor that sits as drawn would have read.

ECHOES OF THE PULSE BEFORE. From some 2.3 m on a strong echo can come back as a short distance that counts as good (ST community 39377). Lower ground then looks level only if the near
spot is over 4.5 m and the far one over 6.5 m away (test_tof.py works it out), and ST's own reach with this many pads is 1.2 m on grey and some 3 m on white. Glass or a
reflector down there could do it.
"""
from __future__ import annotations

import math
import time
from collections.abc import Generator
from statistics import fmean, median, pstdev
from typing import NamedTuple

from cart_sensors.vl53l1x import ACROSS, BOOT, BUDGET_MS, FIRST, ZONES, Chip, Echo, Fault

OWN = {"left": 0x2A, "right": 0x2B}                    # where each one moves to; free on this bus (the tilt sensor is 0x4A)
AGAIN = 1.0                                            # s switched off before the next try
EARLY = 0.002                                          # s before the end of its 20 ms when we begin to ask whether it is done
POLL = 0.002
LIMIT = 0.06                                           # s for one measurement: three times what it was told to take
TOGETHER = 0.15                                        # s from the near spot's start to the far one's end; longer: the computer stood still
LATE = "this computer was too slow to fetch its answers in time"
MISSED = 3                                             # measurements in a row that did not come: the sensor is dead
SAME = 5                                               # times the very same answer, light and noise included: it is stuck. A living one trembles in the last digits (a guess)
PROOF = 10                                             # rounds after each start that nobody gets: a stuck one is found out within SAME of them
RAISED, BLIND = 0.05, 1.0                              # m, m: ground that stays this much too high while the cart rolls so far is dirt on the sensor
SHAKY, ASKEW = 0.02, 0.08                              # m, and share: how much a measured flat floor may tremble, and its two side spots may differ
WALL, STEEPEST = 0.02, 0.35                            # m, as in curb_detector's core.tof_slope; fall per m that is an edge for sure (its limit is 0.12)
NEAR_FAR = (0.75, 1.35)                                # how far a flat floor may be from the drawing's distances
LOST, TREMBLE = 0.0025, 0.010                          # what one spot may lose, so 0.5 % of the pairs, and how much it may tremble: about one stop for nothing in a trip of ten minutes (test_tof.py)
TURNED = math.radians(4)                               # how far a bracket may look up or down from the drawing. More: that floor lay 4 cm or more too low or too high
BENT = 0.05                                            # share by which the middle of the view may miss a flat floor through the near and the far spot
Wait = Generator[float, None, None]


class Pair(NamedTuple):
    when: float                                        # s, when the near spot's measurement began: the older one
    near: float                                        # m, corrected; inf: nothing came back
    far: float


class Flat(NamedTuple):
    """What one sensor read on a flat floor: which part of the receiver looks at the near spot, and the two distances in m"""
    zone: str
    near: float
    far: float

    @classmethod
    def from_text(cls, text: str) -> Flat:
        zone, near, far = str(text).split()
        if zone not in ZONES:
            raise ValueError(f"{zone} is none of {', '.join(ZONES)}")
        return cls(zone, float(near), float(far))

    def __str__(self) -> str:
        return f"{self.zone} {self.near:.3f} {self.far:.3f}"


def expected(z: float, pitch: float, offset: float) -> tuple[float, float]:
    """m, near and far, on a flat floor, for a sensor z above it that looks down by pitch and sees two spots offset below and above that (rad)"""
    return z / math.sin(pitch + offset), z / math.sin(pitch - offset)


class Mount:
    """Turns the two distances into those that a sensor which sits as drawn would read over the same ground"""

    def __init__(self, flat: Flat, z: float, pitch: float, offset: float):
        """z, pitch, offset as in expected(). ValueError: no such sensor sits on this cart"""
        self.should = should = expected(z, pitch, offset)
        if any(not NEAR_FAR[0] < got / want < NEAR_FAR[1] for got, want in zip((flat.near, flat.far), should)) or flat.far - flat.near < .5 * (should[1] - should[0]):
            raise ValueError(f"the flat floor at {flat.near:.3f} and {flat.far:.3f} m does not fit the drawing ({should[0]:.3f} and {should[1]:.3f} m)")
        self.flat, self.z = flat, z
        self.true, self.drawn = [math.asin(z / flat.near), math.asin(z / flat.far)], [pitch + offset, pitch - offset]
        if abs(turned := fmean(self.true) - pitch) > TURNED:
            raise ValueError(f"the sensor would look {abs(math.degrees(turned)):.0f} degrees too far {'down' if turned > 0 else 'up'}: a bent bracket, or the floor lay {'higher' if turned > 0 else 'lower'} than the wheels")

    def as_drawn(self, near: float, far: float) -> tuple[float, float]:
        """Same height of the near spot, same slope between the two: these are the two things curb_detector works out"""
        out = near * self.should[0] / self.flat.near
        if not math.isfinite(out + far):
            return out, far
        points = [(r * math.cos(a), self.z - r * math.sin(a)) for r, a in zip((near, far), self.true)]
        ahead, fall = points[1][0] - points[0][0], points[0][1] - points[1][1]
        x, (sin, cos) = out * math.cos(self.drawn[0]), (math.sin(self.drawn[1]), math.cos(self.drawn[1]))
        if ahead < WALL:
            return out, x / cos                        # the far spot is no farther ahead than the near one: a wall
        if fall / ahead >= STEEPEST:
            return out, math.inf                       # an edge
        return out, (self.z - points[0][1] - fall / ahead * x) / (sin - fall / ahead * cos)


class Door:
    """The first address: only one sensor at a time may be there"""
    holder: str = ""


class Side:
    def __init__(self, name: str, bus, pins, door: Door, zones: tuple[str, ...], clock=time.monotonic):
        """zones: which parts of the receiver to ask, in this order. `rounds` fills with (when, [Echo per zone]); whoever takes them empties it"""
        self.name, self.bus, self.pins, self.door, self.clock = name, bus, pins, door, clock
        self.zones, self.chip = zones, Chip(bus, OWN[name])
        self.why, self.rounds = "starting", []
        self.missed, self.last, self.proof = 0, {}, PROOF

    def run(self) -> Wait:
        while True:
            self.missed, self.last, self.proof = 0, {}, PROOF
            try:
                yield from self._wake()
                while True:
                    yield from self._round()
            except OSError as e:
                self.why = f"it does not answer: {e}"
            except Fault as e:
                self.why = str(e)
            if not self.proof:                         # it was at work: "no ground" stops the cart at once, silence alone would take 0.4 s
                self.rounds += [(self.clock(), [Echo(None, b"")] * len(self.zones))] * 2
                self.proof = PROOF
            self._off()
            yield AGAIN

    def _off(self) -> None:
        try:
            self.pins.hold(self.name)
        except OSError as e:
            self.why = f"its reset pin does not work: {e}"

    def _wake(self) -> Wait:
        while self.door.holder not in ("", self.name):
            yield .01
        self.door.holder = self.name
        try:
            self.pins.hold(self.name)
            yield .005
            if any(self.chip.answers(a) for a in (FIRST, OWN[self.name])):
                raise Fault("somebody answers in its place while it is switched off: a reset wire is loose, or the other sensor has just started anew")
            self.pins.let_go(self.name)
            until = self.clock() + .1
            yield BOOT
            while not self.chip.booted():
                if self.clock() > until:
                    raise Fault("it does not answer")
                yield .005
            self.chip.move_in()
        finally:
            self.door.holder = ""
        self.chip.settle()
        until = self.clock() + 1.0
        while not self.chip.ready():
            if self.clock() > until:
                raise Fault("it answers but does not measure")
            yield .01
        self.chip.tune()

    def _round(self) -> Wait:
        """One look at each zone. A single failure is common on I2C and only costs this round; MISSED in a row are a dead sensor"""
        got, began, wrong = [], self.clock(), ""
        try:
            for name in self.zones:
                self.chip.start(ZONES[name])
                asked = self.clock()
                yield BUDGET_MS / 1000 - EARLY
                while not (ready := self.chip.ready()) and self.clock() - asked < LIMIT:
                    yield POLL
                echo = self.chip.take(ZONES[name])
                if self.clock() - asked >= LIMIT:
                    if ready:                          # it had measured, we came too late and what lies there is old: no fault of the sensor
                        self.why = LATE
                        yield POLL
                        return
                    wrong = "it answers but does not measure"
                    break
                got.append(self._living(name, echo))
        except OSError as e:
            wrong = f"it does not answer: {e}"
        if wrong:
            self.missed += 1
            if self.missed >= MISSED:
                raise Fault(wrong)
            yield POLL
            return
        self.missed, self.proof = 0, max(0, self.proof - 1)
        if self.clock() - began >= TOGETHER * len(self.zones) / 2:
            self.why = LATE
        elif not self.proof:
            self.rounds.append((began, got))

    def _living(self, name: str, echo: Echo) -> Echo:
        times, raw = self.last.get(name, (0, b""))
        times = times + 1 if echo.raw == raw else 1
        self.last[name] = times, echo.raw
        if times >= SAME and echo.distance is not None:
            raise Fault("the same numbers again and again")
        return echo


class Rules:
    """From one side's rounds to what may go out"""

    def __init__(self, mount: Mount):
        self.mount = mount
        self.since: list[float | None] = [None, None]  # m on the way when each spot began to look too high
        self.why = ""

    def pair(self, when: float, echoes: list[Echo], way: float) -> Pair | None:
        """way: m the cart has rolled forward since the start. None, and why, while the sensor looks dirty"""
        spots = [math.inf if e.distance is None else e.distance for e in echoes]
        self.why = ""
        for i, (spot, flat) in enumerate(zip(spots, self.mount.flat[1:])):
            if spot == math.inf:                       # no light: that does not say that the dirt is gone
                continue
            if self.mount.z * (1 - spot / flat) < RAISED:
                self.since[i] = None
                continue
            self.since[i] = began = way if (began := self.since[i]) is None else began
            if way - began > BLIND:
                self.why = f"the {'far' if i else 'near'} spot has looked too high for {BLIND:.0f} m: is there dirt on the sensor?"
        return None if self.why else Pair(when, *self.mount.as_drawn(*spots))


class Sight(NamedTuple):
    """How well one of the ZONES sees this ground in this light"""
    light: float                                       # million counts a second, the middle one
    lost: float                                        # share of the looks that brought nothing
    tremble: float                                     # m, one standard deviation

    @property
    def enough(self) -> bool:
        return self.lost <= LOST and self.tremble <= TREMBLE

    def __str__(self) -> str:
        return f"light {self.light:.1f}, {100 * self.lost:.2f} % lost, trembles {1000 * self.tremble:.0f} mm"


def sight(rounds: list[list[Echo]], zone: str) -> Sight:
    echoes = [r[list(ZONES).index(zone)] for r in rounds]
    good = [e.distance for e in echoes if e.distance is not None]
    return Sight(median(e.light for e in echoes), 1 - len(good) / len(echoes), pstdev(good) if good else math.inf)


def judge(rounds: list[list[Echo]], z: float, pitch: float, offset: float) -> Flat:
    """What a flat floor looked like, from rounds over all four ZONES in their order. ValueError with the reason in plain words"""
    spots = {}
    for i, zone in enumerate(ZONES):
        good = [r[i].distance for r in rounds if r[i].distance is not None]
        if len(good) < .8 * len(rounds) or len(good) < 10:
            raise ValueError(f"only {len(good)} of {len(rounds)} readings came back: floor too dark, sun too bright, or the film is still on the sensor")
        if pstdev(good) > SHAKY:
            raise ValueError("the readings jump about: did something move in front of it?")
        spots[zone] = fmean(good)
    near = min(spots, key=lambda zone: spots[zone])
    far = ACROSS[near]
    beside = [spots[z] for z in ZONES if z not in (near, far)]
    if spots[far] != max(spots.values()) or abs(beside[0] - beside[1]) > ASKEW * min(beside):
        raise ValueError(f"the board sits askew, or the floor is not flat: {', '.join(f'{z} {d:.3f}' for z, d in spots.items())} m")
    flat = Flat(near, spots[near], spots[far])
    middle = z / math.sin(fmean(Mount(flat, z, pitch, offset).true))
    if abs(fmean(beside) / middle - 1) > BENT:
        raise ValueError(f"the floor is not flat: its middle is {fmean(beside):.3f} m away and not {middle:.3f}")
    return flat
