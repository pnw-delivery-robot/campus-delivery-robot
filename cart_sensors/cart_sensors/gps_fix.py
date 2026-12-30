"""From what the GPS receiver says to a place on the campus map, and how far to believe it. ROS-free; tested in test/test_gps.py.
Not tested on hardware.

In:  the receiver's bytes, and when they came. Out: the antenna in campus metres, how old that is (s), and variances (m2) that hold the receiver's own
estimate AND what we don't know ourselves. cart_position takes a variance under 0.1 m2 for "knows it to centimetres" and leans on it, so a
fix gets there only when all of this is true: RTK fixed, a small estimate of its own, fresh corrections, no jump lately, and a person has
checked the map's offset on campus. A fix that is late, repeated or impossible is not passed on: the cart gets along without GPS for a
while, but not with a frozen or lying one.
"""
from __future__ import annotations

import math
from typing import NamedTuple

from cart_sensors.nmea import Gga, Lines, read_estimate, read_gga, sentence

# ---- the map. Its frame is a simple plane round the Student Union (tools/gen_campus.py); worlds_src/pnw_hammond_osm.json has the same origin.
ORIGIN = 41.5843428125, -87.47409410624999             # latitude and longitude of (0, 0)
PER_DEGREE = 111320 * math.cos(math.radians(ORIGIN[0])), 110574.0        # map metres in a degree east, north
# A degree here really is 83388 m east and 111065 m north, so the map is 0.15 % short to the east and 0.44 % to the north: 1.35 m between the route's two ends.
# The photo, the lidar and the walks came onto the map by this same formula, so the same latitude and longitude is the same spot on it. A
# "better" formula here would put the cart that far off. The map has the error, and only a new map can take it out.

# ---- the two ways to count latitude and longitude
# The photo and the lidar count in NAD83(2011), which moves along with North America. Without a base station a receiver counts in ITRF (WGS 84),
# which does not. Metres to add to an ITRF fix: tools/campus_building_fit.py, datum_shift() at the origin, 1 January 2027. 1.7 cm a year more.
TO_NAD83 = 0.995, -0.885                               # east, north
CORRECTIONS_IN = {"nad83": (0.0, 0.0), "itrf": TO_NAD83}
SATELLITE_STATIONS = "9001", "9002"                    # corrections by satellite (BeiDou B2b, Galileo HAS): ITRF, some 0.2 m, even if it says "float"
UNCHECKED = 0.9                                        # m on each axis: as much as we are off if one of the two is taken for the other
CHECKED = 0.12                                         # m: three corners, each read off the photo to 0.2 m
FARTHEST = 3.0                                         # m: an offset over this is a typing mistake. The datum trap (1.33 m) and what the photo moved (0.9 m) fit in

# ---- what may be believed
RATE = 5                                               # fixes sent per s: what cart_position was tested with
CENTIMETRES = 0.1                                      # m2: under this cart_position believes that a fix is good to centimetres
SMALL = 0.10                                           # m: the receiver's own estimate, for centimetres
FRESH = 20.0                                           # s: corrections older than this no longer hold centimetres. Guess; the receiver goes on for 120
FLOOR = {4: 0.5, 5: 0.5, 2: 1.0, 1: 1.5}               # m: no fix is better than this while it isn't believed. Guesses; the maker says 0.7 m for plain
NAMES = {4: "fixed", 5: "float", 2: "satellite-corrected", 1: "plain"}
FASTEST, SLACK = 2.0, 0.15                             # m/s and m: a fixed place that moves more has jumped
AGREE = 5.0                                            # s without a jump until centimetres are believed (again)
HOLE = 1.05                                            # s without a fixed place: whether it jumped meanwhile, nobody can tell. A second allows 2 m already
OFF_CAMPUS = 3000.0                                    # m from the origin
QUIET = 1.5                                            # s without a fix after which the state says "silent"

# ---- time
DAY = 86400.0
LATE = 0.5                                             # s behind the quickest fixes: the computer was busy. cart_position could not place it either
QUICKEST = 0.3                                         # s: most that a fix takes to get here; a computer clock that says otherwise is wrong
DELAY = 0.1                                            # s it takes, when the computer's clock can't tell. GUESS: to be measured
DRIFT = 1e-4                                           # s per s that two clocks may part, at most
BACKLOG = 10.0                                         # s: fixes that stay behind by more are no backlog, the receiver's clock was set (leap seconds: 18)

# ---- the receiver's settings. They are lost when it loses power, so they are sent again whenever its estimates are missing
ON, OFF = ("GGA,1", "GST,1", "PQTMEPE,1,2"), ("GSV,0", "GSA,0", "GLL,0", "VTG,0", "RMC,0")
SETTINGS = b"".join(sentence(f"PQTMCFGMSGRATE,W,{q}") for q in ON + OFF)
ASK_AGAIN = 5.0                                        # s


class Fix(NamedTuple):
    """One place that is passed on"""
    x: float                                           # m on the campus map, of the antenna
    y: float
    var: tuple[float, float]                           # m2, east and north, our doubt included
    age: float                                         # s since it was measured
    raw: Gga
    own: tuple[float, float] | None                    # m, east and north: what the receiver thinks of itself


def day_part(seconds: float) -> float:
    """The same time of day, between -12 and +12 hours"""
    return (seconds + DAY / 2) % DAY - DAY / 2


def on_map(lat: float, lon: float) -> tuple[float, float]:
    return (lon - ORIGIN[1]) * PER_DEGREE[0], (lat - ORIGIN[0]) * PER_DEGREE[1]


class Clock:
    """How old is a fix? The receiver writes down when it measured (UTC). The quickest of the last fixes shows how the receiver's clock and
    ours lie to each other; what comes later than that was held up on the way. No clock has to be right for this."""
    def __init__(self):
        self.last: float | None = None                 # UTC of the last fix
        self.ours = self.apart = 0.0                   # our clock then; ours minus the receiver's
        self.behind_since: float | None = None
        self.unsure = False                            # the fixes stay behind, and whether the way or the receiver's clock is to blame can't be told

    def age(self, utc: float, ours: float, computer: float) -> tuple[float, float, str]:
        """ours: s of a clock that never jumps; computer: s of the computer's clock, which may.
        -> age in s; s since the last fix; "" or what is wrong: "again", "late", "jumped" """
        first = self.last is None
        if self.last is None:
            self.last, self.ours, self.apart = utc, ours, ours - utc
        step, behind = day_part(utc - self.last), day_part(ours - utc - self.apart)
        wrong = ""
        if step == 0 and not first:
            return behind, 0.0, "again"
        if step < 0 or behind < -LATE or self._stays_behind(behind, ours):
            self.unsure = step > 0 and LATE < behind < BACKLOG             # a clock that runs back was set, that is no backlog
            wrong, self.apart, behind = "jumped", ours - utc, 0.0
        elif behind < 0:
            self.apart, behind = self.apart + behind, 0.0
        else:
            self.apart += min(behind, DRIFT * (ours - self.ours))
        self.last, self.ours = utc, ours
        quickest = day_part(computer - utc) - behind
        self.unsure = self.unsure and not 0 <= quickest <= QUICKEST                  # the computer's clock says that they are quick again
        age = behind + (quickest if 0 <= quickest <= QUICKEST else DELAY)
        return age, step, wrong or ("late" if behind > LATE else "")

    def _stays_behind(self, behind: float, ours: float) -> bool:
        """For 3 s: that is no hiccup. Either the receiver's clock was set back or something on the way holds every fix up"""
        if behind <= LATE:
            self.behind_since = None
        elif self.behind_since is None:
            self.behind_since = ours
        return self.behind_since is not None and ours - self.behind_since > 3


class Receiver:
    def __init__(self, corrections_in: str = "nad83", checked: bool = False, offset: tuple[float, float] = (0.0, 0.0)):
        """corrections_in: how the base stations count, "nad83" or "itrf"; checked: a person measured `offset` (m, east and north, to add to every fix) on campus"""
        if not math.hypot(*offset) <= FARTHEST:        # NaN too
            raise ValueError(f"the map's offset {offset} is no number or over {FARTHEST:.0f} m: a typing mistake?")
        self.shift, self.checked, self.offset = CORRECTIONS_IN[corrections_in], checked, offset
        self.lines, self.clock = Lines(), Clock()
        self.estimates: dict[str, tuple[tuple[float, float], int]] = {}              # (east, north) in m, and for how many more fixes it holds
        self.agreed, self.trusted_at = 0.0, None       # s without a jump; UTC, x, y of the last fixed place
        self.digits, self.repeats = ("", ""), 0
        self.why, self.word = "nothing comes from the receiver", ""
        self.bytes_at = self.heard_at = self.gga_at = self.estimate_at = self.sent_at = self.asked_at = -math.inf
        self.sent_clock = 0.0                          # UTC of the last fix that was passed on

    def restarted(self) -> None:
        """The port was opened (again): what it says now has to agree with itself first"""
        self.lines, self.estimates, self.agreed = Lines(), {}, 0.0
        self.asked_at = -math.inf

    # ---- what comes in
    def hear(self, data: bytes, ours: float, computer: float) -> list[Fix]:
        """data: what came from the port; ours, computer: when, by both clocks (see Clock)"""
        out, self.bytes_at = [], ours if data else self.bytes_at
        for f in self.lines.feed(data):
            self.heard_at = ours
            estimate = read_estimate(f)
            if estimate:
                self.estimates[f[0][-3:]], self.estimate_at = (estimate, 3), ours
            elif f[0][2:] == "GGA" and f[0][0] == "G":
                fix = self._gga(read_gga(f), ours, computer)
                if fix:
                    out.append(fix)
        return out

    def _gga(self, g: Gga | None, ours: float, computer: float) -> Fix | None:
        self.gga_at = ours
        own = self._own()
        if g is None or g.quality not in FLOOR:
            self.why = "no fix" if g is None else f"a fix of a kind that we don't use ({g.quality})"
            return None
        age, step, wrong = self.clock.age(g.clock, ours, computer)
        if wrong == "jumped":
            self.agreed = 0.0
        elif wrong == "again":
            self.why = "the receiver's clock stands still"
            return None
        x, y = on_map(g.lat, g.lon)
        if math.hypot(x, y) > OFF_CAMPUS:
            self.why = f"it says that it is {math.hypot(x, y) / 1000:.0f} km from campus"
            return None
        if g.digits == self.digits:                    # a real one wavers in its last digits, also when the cart stands
            self.why = "the receiver repeats itself"
            return None
        self.digits = g.digits
        based = g.quality in (4, 5) and g.station not in SATELLITE_STATIONS
        shift = self.shift if based else TO_NAD83
        x, y = x + shift[0] + self.offset[0], y + shift[1] + self.offset[1]
        jump = self._steady(g, x, y, step) if g.quality == 4 else 0.0
        if wrong == "late":                            # too old to use, but it shows that the place went on without a jump
            self.why = "the fixes come late, the computer is too busy"
            return None
        doubts = self._doubts(g, own, based)
        self._say(g, own, doubts, jump)
        if 0 <= day_part(g.clock - self.sent_clock) < .95 / RATE:
            return None                                # the receiver measures more often than anybody wants to know
        self.sent_at, self.sent_clock = ours, g.clock
        return Fix(x, y, self._variance(g, own, bool(doubts)), age, g, own)

    def _own(self) -> tuple[float, float] | None:
        """The receiver's estimate, the worse one where it gives two. One that stopped coming holds for three fixes."""
        now = [e for e, _ in self.estimates.values()]
        self.estimates = {k: (e, n - 1) for k, (e, n) in self.estimates.items() if n > 1}
        return (max(e[0] for e in now), max(e[1] for e in now)) if now else None

    def _steady(self, g: Gga, x: float, y: float, step: float) -> float:
        """Does this fixed place follow from the one before? -> m that it jumped, or 0"""
        before, self.trusted_at = self.trusted_at, (g.clock, x, y)
        since = abs(day_part(g.clock - before[0])) if before else 0.0
        if before is None or since > HOLE:
            self.agreed = 0.0
            return 0.0
        moved = math.hypot(x - before[1], y - before[2])
        if moved > SLACK + FASTEST * since:
            self.agreed = 0.0
            return moved
        self.agreed += min(max(step, 0.0), 1.0)
        return 0.0

    # ---- how far to believe it
    def _doubts(self, g: Gga, own: tuple[float, float] | None, based: bool) -> list[str]:
        """Why this fix does not hold centimetres; empty: it does, on the receiver's side"""
        says = [(g.quality != 4, NAMES[g.quality]), (not based and g.quality == 4, "corrected by satellite"),
                (own is None, "it gives no error of its own"), (own is not None and max(own) > SMALL, "its own error is too big"),
                (not g.corrections_age <= FRESH, "its corrections are old, or of unknown age"),
                (self.clock.unsure, "it comes late, and how late can't be told"),
                (round(self.agreed, 2) < AGREE, f"it started, was away or jumped less than {AGREE:.0f} s ago")]
        return [word for wrong, word in says if wrong]

    def _variance(self, g: Gga, own: tuple[float, float] | None, doubted: bool) -> tuple[float, float]:
        least, ours = FLOOR[g.quality] if doubted else 0.01, CHECKED if self.checked else UNCHECKED
        east, north = (max(e, least)**2 + ours**2 for e in own or (least, least))
        return east, north

    def _say(self, g: Gga, own: tuple[float, float] | None, doubts: list[str], jump: float) -> None:
        name = NAMES[g.quality] if g.quality in (4, 5) else "no corrections: " + NAMES[g.quality]
        error = f"{math.hypot(*own):.2f} m" if own else "error unknown"
        since = f", corrections {g.corrections_age:.1f} s old" if g.corrections_age >= 0 and g.quality in (4, 5) else ""
        self.word = f"{name} {error}, {g.satellites} satellites{since}"
        if g.quality == 4 and doubts:
            self.word += "; not believed: " + (f"it jumped {jump:.1f} m" if jump else doubts[0])
        elif not self.checked:
            self.word += "; the map's offset is not checked yet"

    # ---- what goes out besides the fixes
    def state(self, ours: float) -> str:
        """One line for /gps/state. The first word is for programs."""
        if ours - self.sent_at <= QUIET:
            return self.word
        if ours - self.bytes_at > 2:
            self.why = "nothing comes from the receiver"
        elif ours - self.heard_at > 2:
            self.why = "what comes is no text of a GPS receiver: wrong speed, another device, or a receiver set up as a base station"
        elif ours - self.gga_at > 2:
            self.why = "the receiver sends no GGA sentences"
        return f"silent: {self.why}"

    def wants(self, ours: float) -> bytes:
        """What to write to the receiver now. Nothing before it has spoken: another device may sit on that port."""
        complete = max(ours - self.gga_at, ours - self.estimate_at) < 3
        if complete or ours - self.heard_at > 1 or ours - self.asked_at < ASK_AGAIN:
            return b""
        self.asked_at = ours
        return SETTINGS
