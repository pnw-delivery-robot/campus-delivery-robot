"""When did the cart, driving itself, stop, and what happened next? No ROS in here; stop_recorder.py feeds it. docs/stop-recorder.md

Watch follows one stop at a time: "began" once the cart has stood for `after` seconds (sooner when a person takes it), "over" once it
has driven itself CLEAR_OF metres again, or after `give_up` seconds. Only stops while it drives itself count: a person at the gamepad stops as they like.
Shelf keeps the stops on the disk. coarse() is the only way a picture gets out of the camera's memory.
"""
import json
import math
import os
import re
import shutil
import time
from pathlib import Path

from PIL import Image

from cart_perception import core

CLEAR_OF = 3.0                  # m the cart drives itself before a stop is over
BACK = 2.5                      # m before the stop: where the first picture is from
BY_HAND = 30.0                  # m driven by hand after which it is over too
DROVE_ON = "the cart drove on by itself"
FRESH = 0.5                     # s: older than this, a message counts as silence
NOT_A_REASON = ("clear", "slow", "resuming", "no-command", "")
BY_A_PERSON = ("hand", "hold:keyboard", "hold:asked", "hold:let-go-first", "hold:creep-not-needed", "hold:released")
PICTURE = (64, 36)              # dots
STOP = re.compile(r"^(\d{4,})_\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d$")


def coarse(width, height, step, data, order="RGB"):
    """The whole camera picture as 64 x 36 dots, and nothing finer is kept anywhere. With the camera's 69 degrees, 1 m of a thing
    1 m away is 47 dots and a face 7; 3 m away 16 and 2. The norm for security cameras (EN 62676-4) asks 125 a metre to recognise someone."""
    return Image.frombuffer("RGB", (width, height), bytes(data), "raw", order, step, 1).resize(PICTURE, Image.Resampling.BOX)


def in_the_way(points, front_x, lane):
    """The nearest thing in the lane (half width `lane`) in one 2D scan: how far, how wide, and the free width on either side of it, up to 3 m.
    A lawn counts as free: the LiDAR cannot tell. None when the lane is free."""
    things = [c for c in core.segment(points) if c.x > front_x and abs(c.y) - c.width / 2 < lane]
    if not things:
        return None
    t = min(things, key=lambda c: c.x)
    beside = [y - t.y for x, y, _ in points if t.x - 0.5 < x < t.x + 1.0]
    left = min((d for d in beside if d > t.width / 2 + 0.05), default=math.inf) - t.width / 2
    right = min((-d for d in beside if -d > t.width / 2 + 0.05), default=math.inf) - t.width / 2
    return {"ahead_m": round(t.x - front_x, 2), "wide_m": round(t.width, 2), "gap_left_m": round(min(left, 3.0), 2), "gap_right_m": round(min(right, 3.0), 2)}


class Watch:
    """Tell it what is said on the cart's topics, with the steady clock's time; call tick() about 10 times a second."""

    def __init__(self, after=3.0, give_up=600.0):
        self.after, self.give_up = after, give_up
        self.said = {}                          # name -> (value, when)
        self.at = (0.0, 0.0, 0.0)               # x, y, heading since switched on: from the wheels, or else added up from the commands
        self.travelled, self.odom, self.ticked = 0.0, None, None
        self.by_itself_at = -math.inf           # when it last moved by itself
        self.speed = 0.0                        # what it was told then
        self.stop = None                        # the stop now, a dict; "confirmed" once it is one
        self.wait_for_move = False              # a stop was given up: no new one before it has moved
        self.path, self.log, self.result = [], [], {}       # of the stop now, or the last one

    def hear(self, name, value, t):
        """name: safety, mode, mission (texts); asked, sent (v, w): what autonomy wants, and what the motors were told."""
        self.said[name] = (value, t)

    def now(self, name, t, default=None, fresh=FRESH):
        value, at = self.said.get(name, (default, -math.inf))
        return value if t - at <= fresh else default

    def wheels(self, x, y, heading, v, w, t):
        """/odom."""
        before, self.odom = self.odom, (x, y, heading, v, w, t)
        if before and t - before[5] <= FRESH and math.dist(before[:2], (x, y)) < 1.0:
            self._go(*core.to_base(x, y, before[:3]), heading - before[2])

    def _go(self, ahead, left, turn):
        x, y = core.to_fixed(ahead, left, self.at)
        self.at = (x, y, math.remainder(self.at[2] + turn, math.tau))
        self.travelled += math.hypot(ahead, left)

    def tick(self, t):
        """-> None, "began" or "over"."""
        mode, went = self.now("mode", t, ""), self.travelled
        moves = self._moves(t)
        self.ticked = t
        if moves and mode == "auto":
            self.by_itself_at, self.speed, self.wait_for_move = t, self.now("sent", t, (0.0, 0.0))[0], False
        if self.stop is None:
            if not moves and self._should_move(mode, t):
                self.stop = {"since": t, "why": None, "confirmed": False, "start": self.at, "log": [], "hand_m": 0.0, "own_m": 0.0, "left_auto": False}
                self.path = []
            return None
        s = self.stop
        s["why"] = s["why"] or self._why(t)
        s["left_auto"] = s["left_auto"] or mode not in ("auto", "")
        self._note(mode, t)
        if not s["confirmed"]:
            return self._confirm(moves, mode, t)
        s["own_m" if mode == "auto" else "hand_m"] += self.travelled - s.setdefault("went", went)
        s["went"] = self.travelled
        if mode != "auto" or not moves:
            s["own_m"] = 0.0
        if s["own_m"] >= CLEAR_OF:
            return self._over(DROVE_ON, t)
        if s["hand_m"] > BY_HAND or t - s["since"] > self.give_up:
            self.wait_for_move = True
            return self._over("a person drove it away" if s["hand_m"] > BY_HAND else f"it still stood after {self.give_up / 60:.0f} min", t)
        return None

    def end(self, why, t):
        """The program ends in the middle of a stop."""
        return self._over(why, t) if self.stop and self.stop["confirmed"] else None

    def _moves(self, t):
        v, w = self.now("sent", t, (0.0, 0.0))
        told = abs(v) > 1e-3 or abs(w) > 1e-3
        if self.odom and t - self.odom[5] <= FRESH:
            return told and (abs(self.odom[3]) > 0.02 or abs(self.odom[4]) > 0.05)      # told to go, wheels still: it hangs on something
        if told and self.ticked is not None:                                            # no wheel sensors yet
            dt = min(t - self.ticked, FRESH)
            self._go(v * dt, 0.0, w * dt)
        return told

    def _should_move(self, mode, t):
        if mode.startswith(BY_A_PERSON) or self.now("mission", t, "", math.inf).startswith(("arrived", "waiting")):
            self.by_itself_at = -math.inf
            return False
        v, w = self.now("asked", t, (0.0, 0.0))
        return t - self.by_itself_at <= FRESH or not self.wait_for_move and mode == "auto" and (abs(v) > 1e-3 or abs(w) > 1e-3)

    def _why(self, t):
        word = self.now("safety", t, "").split(" ")[0]
        if word not in NOT_A_REASON:
            return word
        v, w = self.now("sent", t, (0.0, 0.0))
        return "wheels-still" if abs(v) > 1e-3 or abs(w) > 1e-3 else None

    def _confirm(self, moves, mode, t):
        s = self.stop
        stood = t - s["since"]
        if moves and mode == "auto" or stood < 0.3 and mode.startswith(BY_A_PERSON):    # drove on, or a person had taken it already
            self.stop = None
        elif stood >= self.after or mode.startswith("hand"):
            s["confirmed"], s["why"] = True, s["why"] or "the planner stood still"
            return "began"
        return None

    def _note(self, mode, t):
        """Who drives, the safety monitor's word and the trip's state, each time one of them changes; and where the cart went."""
        s = self.stop
        line = {"driver": mode, "safety": self.now("safety", t, "").split(" ")[0], "trip": self.now("mission", t, "", math.inf)}
        if len(s["log"]) < 200 and (not s["log"] or any(s["log"][-1][k] != v for k, v in line.items())):
            s["log"].append({"s": round(t - s["since"], 1), **line})
        if not self.path or math.dist(self.path[-1][:2], self.at[:2]) > 0.1:
            self.path.append(self.at)

    def _over(self, how, t):
        s, self.stop = self.stop, None
        way = [core.to_base(x, y, s["start"]) for x, y, _ in [*self.path, self.at]]
        r = {"how": how, "after_s": round(t - s["since"], 1), "driven_by_hand_m": round(s["hand_m"], 1),
             "ahead_m": round(way[-1][0], 1), "left_m": round(way[-1][1], 1), "widest_aside_m": round(max(abs(left) for _, left in way), 1),
             "turned_deg": round(math.degrees(math.remainder(self.at[2] - s["start"][2], math.tau))), "left_auto": s["left_auto"]}
        self.result = {**r, "looks_like": looks_like(r)}
        self.log = s["log"]
        return "over"


def looks_like(r):
    """A guess at the choice that worked, from how the cart moved. A person says what was right: tools/look_at_stops.py."""
    if r["how"] != DROVE_ON:
        return None
    if abs(r["turned_deg"]) > 120 or r["ahead_m"] < -0.5:
        return "other_way"
    if r["ahead_m"] > 1.0 and r["widest_aside_m"] > 0.4:
        return "go_round"
    if r["driven_by_hand_m"] < 0.3:
        return "call" if r["left_auto"] else "wait"
    return None                                 # driven straight on by hand: the thing was moved, or was never there


class Shelf:
    """The stops on the disk: 0007_2027-01-20_14-03-05/ with stop.json, before.png and now.png. Only folders named like that are ever touched."""

    def __init__(self, folder, keep_photos_days, max_stops=2000, keep_free_mb=2000, free=None):
        self.folder, self.days, self.most = Path(folder), keep_photos_days, max_stops
        self.free = free or (lambda: shutil.disk_usage(self.folder).free)
        self.keep_free = keep_free_mb * 1_000_000

    def stops(self):
        found = [(int(m[1]), p) for p in self.folder.iterdir() if (m := STOP.match(p.name)) and p.is_dir() and not p.is_symlink()]
        return [p for _, p in sorted(found)]

    def tidy(self, now=None):
        """Photos older than the limit go, by the cart's clock; the measurements stay until there are too many stops."""
        now = time.time() if now is None else now
        left = self.stops()
        for old in left[:max(0, len(left) - self.most)]:
            shutil.rmtree(old)
        for p in left:
            if now - taken(p) > self.days * 86400:
                for photo in p.glob("*.png"):
                    photo.unlink()

    def save(self, stop, pictures):
        """-> the new folder. It appears complete or not at all."""
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.tidy()
        if self.free() < self.keep_free:
            raise OSError("the disk is almost full")
        last = max((int(p.name.split("_")[0]) for p in self.stops()), default=0)
        final = self.folder / f"{last + 1:04d}_{time.strftime('%Y-%m-%d_%H-%M-%S')}"
        half = self.folder / ".half"
        shutil.rmtree(half, ignore_errors=True)
        half.mkdir(mode=0o700)
        for name, picture in pictures.items():
            picture.save(half / f"{name}.png")
        write(half / "stop.json", stop)
        half.rename(final)
        return final


def taken(folder):
    return time.mktime(time.strptime(folder.name.split("_", 1)[1], "%Y-%m-%d_%H-%M-%S"))


def write(path, content):
    """All of it or nothing, also when the power goes."""
    part = path.with_suffix(".part")
    with open(part, "w", encoding="utf-8") as f:
        json.dump(content, f, indent=1)
        f.flush()
        os.fsync(f.fileno())
    part.replace(path)
