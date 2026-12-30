"""The small logs of the drives in one recording of the cart (cart_bringup/scripts/cart_log.py, docs/cart-log.md). No ROS needed: pip install mcap-ros2-support

A recording runs from switching the cart on to switching it off and can hold several drives. A drive starts when route_feed says "driving to ...", or waits for
something else than a route and Start. It ends when route_feed says "arrived" or "needs a person", or waits for Start on the way, when a person takes the cart by
hand, or with the recording. 5 s more belong to it. How the cart gets on after a person helped is not written down: the trip is lost by then, and it would be that
person's walk. A recording that begins in the middle of a drive gives the rest of it (`resumed`).
"""
from __future__ import annotations

import math
import re
import sys
import zlib
from collections import deque
from collections.abc import Iterator
from pathlib import Path

import small_log as sl
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import read_log

NUMBERS = ("/cmd_vel", "/odom", "/position/pose", "/gps", "/imu")
WORDS = {"/mission/state": "mission", "/position/state": "position", "/perception/safety": "safety", "/drive/mode": "drives"}
TOPICS = {*NUMBERS, *WORDS, "/drive/auto_locked", "/drive/resume", "/drive/hold", "/rosout", "/diagnostics"}
FIXED = 0.1                                            # m2: position_node.py takes a fix with less variance for centimetres
GPS_SILENT = 1.0                                       # s without a fix, at 5 a second, that count as none
GONE = 0.6                                             # s after which a number is old and is written as null
ANTENNA_X = float(yaml.safe_load((ROOT / "params" / "cart.yaml").read_text(encoding="utf-8"))["sensors"]["gnss"]["antenna_pose"][0])    # m from the axle
AFTER = 5.0                                            # s after a drive that still belong to it
GOAL = r"driving to ([\d.]+) of ([\d.]+)"             # route_feed's words, as are the next two
OVER = ("arrived", "needs a person")
STILL_WAITING = "still waiting for"
PRESS_START, AT_THE_START, GOES_ON = "someone to press Start", "the cart to stand at the start", "needs a person: a sensor was silent and locked"     # GOES_ON: a call that ends no trip
LEAD = 150.0                                           # s kept from before a drive, for one that began before its recording did
FIRST_GOAL = 10.5                                      # m: route_feed's first goal is never farther (its FARTHEST)
HOLE = 10.0                                            # s: a longer time without any message counts as so much
SAME_FIXES = 5                                         # the very same metres so often: a live receiver trembles
SAME_PRESS = 1.0                                       # s: a button that is held or sent three times is one press
ERROR = 40                                             # rosout's level from which a program's words are kept


def yaw(q) -> float:
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def lean(q) -> float | None:
    """How far from level, in degrees, whatever the direction; None: no orientation at all, by the test of position_node.py"""
    size = q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w
    return math.degrees(math.acos(max(-1.0, min(1.0, 1 - 2 * (q.x * q.x + q.y * q.y) / size)))) if .9 < size < 1.1 else None


class Reader:
    """Messages in, in the order they were recorded; drives out"""

    def __init__(self, name: str, kind: str, code: str):
        self.name, self.kind, self.code = name, kind, code
        self.done: list[dict] = []
        self.number: dict[str, tuple[float, tuple]] = {}   # topic -> when, its numbers
        self.words = sl.Changes()                      # of the whole recording, so that a drive starts with what was true then
        self.rows: list[list] = []
        self.lead: deque[tuple[float, list]] = deque(maxlen=round(LEAD / sl.EVERY))        # before a drive began, or before we know that one did
        self.heard: set[str] = set()
        self.began: float | None = None                # s of the recording at which the drive began
        self.ended: float | None = None
        self.resumed = False                           # it began before this recording
        self.driven = False                            # it got as far as driving
        self.told = False                              # this recording has heard how the mission stands
        self.waited: float | None = None               # since when it has waited for Start and more
        self.rest = False                              # the drive is over for us, and route_feed may go on with its trip after Start
        self.goal = (0.0, 0.0)                         # m of the last goal, and of the route's end
        self.same_fix = 0                              # fixes in a row that are the very same number: the receiver, or its program, hangs
        self.next_row, self.pressed = 0.0, -math.inf

    # ---- one message
    def feed(self, topic: str, m, t: float) -> None:
        t = round(t, 2)
        if self.ended is not None and t - self.ended > AFTER:
            self.close()
        while t >= self.next_row:
            self._row(self.next_row)
            self.next_row += sl.EVERY
        self.heard.add(topic)
        if topic in WORDS:
            self._word(topic, m.data, t)
        elif topic in NUMBERS:
            self._number(topic, m, t)
        elif topic == "/drive/auto_locked":
            self.words.say(t, "locked", "yes" if m.data else "no")
        elif topic in ("/drive/resume", "/drive/hold") and t - self.pressed > SAME_PRESS:
            self.pressed = t
            self.words.events.append([t, "person", "pressed Start" if topic == "/drive/resume" else "pressed stop"])
        elif topic == "/rosout" and m.level >= ERROR:
            self.words.say(t, "fault", sl.fault(m.name, m.msg))
        elif topic == "/diagnostics":
            for s in m.status:
                if (s.level if isinstance(s.level, int) else int.from_bytes(s.level, "little")) >= 2:
                    self.words.say(t, "fault", sl.fault(s.name, s.message))

    def _word(self, topic: str, text: str, t: float) -> None:
        what = WORDS[topic]
        if what == "mission":
            self._mission(text, t)
        elif what == "drives" and self.driven and self.ended is None and not text.startswith(sl.BY_ITSELF) and self.words.now.get(what) != text.split(" ")[0]:
            self.ended, self.rest = t, True            # a person has it
        self.words.say(t, what, sl.reason(text) if what == "safety" else text.split(" ")[0] if what == "drives" else text)

    def _mission(self, text: str, t: float) -> None:
        """Does a drive begin or end with this?"""
        if text.startswith("resetting Nav2"):          # in the middle of waiting
            return
        drives = re.match(GOAL, text)
        if drives:
            self._drives(float(drives[1]), float(drives[2]), t)
        elif text.startswith("waiting for"):
            self._waits(text.removeprefix("waiting for ").split(", "), t)
        elif text.startswith(GOES_ON):
            if self.driven and self.ended is None:
                self.ended, self.rest = t, True
        else:
            self._other(text, t)
        self.told = True

    def _other(self, text: str, t: float) -> None:
        """It arrived, called a person, or stands not sure of its place"""
        over = text.startswith(OVER)
        if self.began is None and not self.rest:
            if not self.told and STILL_WAITING not in text:
                self._begin(-math.inf, t, resumed=True)            # the recording's first word of the mission: that drive was on already
            elif text.startswith("needs"):
                self._begin(self.waited or t, t)       # it never got away
        if over:
            self.rest = False                          # whatever comes now is a new trip
            if self.began is not None and self.ended is None:
                self.ended = t

    def _waits(self, missing: list[str], t: float) -> None:
        if self.rest and not any(m.startswith((AT_THE_START, "the route")) for m in missing):
            return
        if self.driven and self.ended is None:
            if PRESS_START in missing:
                self.ended, self.rest = t, True        # locked on the way
            return
        if self.ended is not None or self.rest:
            self.new_trip()                            # somebody gave a new route
        if PRESS_START in missing:                     # nobody has sent it off yet, and it may stand like that for hours
            self.rows, self.began, self.waited = [], None, t
        elif self.began is None and "the route" not in missing:
            self._begin(t, t)

    def _drives(self, goal: float, length: float, t: float) -> None:
        new = length != self.goal[1] or goal <= FIRST_GOAL < self.goal[0]
        self.goal = goal, length
        if self.rest and not new:
            return
        if self.ended is not None or self.rest or self.driven and new:
            self.new_trip()
        if self.began is None:
            self._begin(t, t)
        if not self.driven and goal > FIRST_GOAL:
            self.resumed = True                        # in the middle of the route already: a part of this trip came before
        self.driven = True

    def _begin(self, at: float, t: float, resumed: bool = False) -> None:
        """A drive begins now, or began at a time some s ago"""
        rows = [(when, row) for when, row in self.lead if when >= at]
        self.began = max(at, rows[0][0] - sl.EVERY if rows else t)
        if not rows:
            self.next_row = t
        self.resumed, self.driven = resumed, resumed
        self.rows = [[round(when - self.began, 2), *row] for when, row in rows]

    def _number(self, topic: str, m, t: float) -> None:
        if topic == "/cmd_vel":
            got = (m.linear.x, m.angular.z)
        elif topic == "/odom":
            got = (m.twist.twist.linear.x, m.twist.twist.angular.z)
        elif topic == "/imu":
            now, (before, (most,)) = lean(m.orientation), self.number.get(topic, (-math.inf, (0.0,)))
            if now is None:
                return
            got = (max(now, most if before >= self.next_row - sl.EVERY else 0.0),)      # the most since the last row: a push is over in less
        else:
            p, cov = m.pose.pose, m.pose.covariance
            if topic == "/gps":
                got = (p.position.x, p.position.y)
                self.same_fix = self.same_fix + 1 if self.number.get(topic, (0, ()))[1] == got else 0
                if self.same_fix > SAME_FIXES:
                    return                             # no fresh fix: after a second it counts as none
                self.words.say(t, "gps", "fixed" if cov[0] < FIXED else "rough")
            else:
                got = (p.position.x, p.position.y, yaw(p.orientation), math.sqrt(max(0.0, cov[0], cov[7])))
        self.number[topic] = (t, got)

    # ---- one drive
    def new_trip(self) -> None:
        self.close()
        self.rest = False

    def _get(self, topic: str, n: int, t: float) -> list:
        when, got = self.number.get(topic, (-math.inf, ()))
        return [round(v, 3) if math.isfinite(v) else None for v in got] if t - when < GONE else [None] * n

    def _row(self, t: float) -> None:
        if t - self.number.get("/gps", (-math.inf,))[0] > GPS_SILENT:
            self.words.say(t, "gps", "none")
        pose, gps = self._get("/position/pose", 4, t), self._get("/gps", 2, t)
        if gps[0] is not None and pose[2] is not None:     # from the antenna on the mast to the axle, so that turning on the spot moves neither
            gps = [round(gps[0] - ANTENNA_X * math.cos(pose[2]), 3), round(gps[1] - ANTENNA_X * math.sin(pose[2]), 3)]
        elif pose[2] is None:
            gps = [None, None]
        row = [*self._get("/cmd_vel", 2, t), *self._get("/odom", 2, t), *pose, *gps, *self._get("/imu", 1, t)]
        if self.began is None:
            self.lead.append((t, row))
        else:
            self.rows.append([round(t - self.began, 2), *row])

    def close(self, whole: bool = True) -> None:
        """The drive that is going on is over"""
        if self.began is None:
            return
        before: dict[str, list] = {}
        for t, what, words in self.words.events:
            if t < self.began and what not in ("mission", "person", "fault"):
                before[what] = [0.0, what, words]
        events = [*before.values(), *([round(t - self.began, 2), what, words] for t, what, words in self.words.events if t >= self.began)]
        if self.rows:
            self.done.append(sl.make(f"{self.name}-{len(self.done) + 1}", self.kind, self.rows, events, code=self.code, heard=sorted(self.heard), whole=whole, resumed=self.resumed))
        self.rows, self.began, self.ended, self.driven, self.resumed = [], None, None, False, False
        self.waited = None
        self.lead.clear()


class Messages:
    """What read_log reads of one file, and afterwards whether the file was whole"""

    def __init__(self, file: Path):
        self.file, self.whole = file, True

    def __iter__(self) -> Iterator[tuple]:
        self.whole = yield from read_log.messages(self.file, TOPICS)


def number_and_day(run: Path) -> str:
    """0003_2027-01-20 for 0003_2027-01-20_10-00-00. A folder that somebody named gets a number, since its name can say anything"""
    found = re.match(r"\d+_\d{4}-\d{2}-\d{2}(?=_|$)", run.name)
    return found[0] if found else f"recording_{zlib.crc32(run.name.encode()):08x}"


def small(path: Path, name: str = "", kind: str = "cart", code: str = "") -> list[dict]:
    """path: a numbered folder of cart_logs/. -> one small log for each drive in it, with the jumps of the cart's clock taken out"""
    reader, story, whole = Reader(name or number_and_day(path), kind, code), read_log.Story(), True      # Story knows how a clock that jumps looks
    cut = 0.0                                          # s taken out of holes: a clock that jumped without a note would else be hours of nothing
    notes = path / "notes.txt"
    if notes.exists():
        story.moves = [float(m[1]) for m in re.finditer(r"clock moved by ([-+][\d.]+) s", notes.read_text(encoding="utf-8", errors="replace"))]
    for file in read_log.log_files(path):
        got = Messages(file)
        for topic, m, stamp in got:
            before = story.t
            story.tick(stamp)
            cut += max(0.0, story.t - before - HOLE)
            reader.feed(topic, m, story.t - cut)
        whole = got.whole
    reader.close(whole)
    return reader.done
