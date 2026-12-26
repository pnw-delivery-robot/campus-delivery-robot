"""One simulated day of people: who walks from where to where, and when (no paths yet).

Reads params/campus_day.yaml. Every guess is drawn once per day between its low and high value, so a hundred days show
how much the answer depends on what we do not know. Simulation only.
"""
from __future__ import annotations

import datetime
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
PARAMS = ROOT / "params/campus_day.yaml"
LOTS = "car park"                       # a trip end at any car park; the walk picks which


@dataclass
class Trip:
    depart: float                       # seconds after midnight, at the door
    origin: str                         # a building's name, or LOTS
    target: str
    speed: float                        # m/s when nobody is in the way
    who: str
    person: int                         # the same person keeps the same car park all day
    arrive_by: float | None = None      # classes: the person wants to be at the door then; depart is worked out later


def clock(text: str) -> float:
    h, m = text.split(":")
    return int(h) * 3600 + int(m) * 60


def draw(rng, node, middle=False):
    """A `known` value, or one between a guess's low and high (triangular, most likely the middle)."""
    if not isinstance(node, dict):
        return node
    if "known" in node:
        return node["known"]
    lo, mid, hi = node["guess"]
    return mid if middle or hi <= lo else float(rng.triangular(lo, mid, hi))


def pick(rng, weights: dict):
    keys = list(weights)
    w = np.array([weights[k] for k in keys], float)
    return keys[rng.choice(len(keys), p=w / w.sum())]


def day_type(date: datetime.date, p: dict) -> str:
    """MW, TT, F, Sa, Su, finals, break or closed, from PNW's published calendar."""
    def within(spans):
        return any(a <= date.isoformat() <= b for a, b in spans)
    y = p["year"]
    if within(y["closed"]):
        return "closed"
    if within(y["finals"]) and date.weekday() < 6:
        return "finals"
    if within(y["no_classes"]) or not within(y["terms"]):
        return "break"
    return ["MW", "TT", "MW", "TT", "F", "Sa", "Su"][date.weekday()]


def make_day(kind: str, seed: int, params: Path = PARAMS, what_if: dict | None = None, middle: bool = False):
    """-> (trips, the values drawn). `middle` takes every guess's middle value."""
    day = _Day(kind, np.random.default_rng(seed), yaml.safe_load(Path(params).read_text()), what_if or {}, middle)
    day.students()
    if kind not in ("closed", "Sa", "Su"):
        day.staff()
        if "fair" in day.what_if:
            day.fair(day.what_if["fair"])
    return day.trips, day.drawn


@dataclass
class Student:
    lives_here: bool
    home: str
    speed: float
    who: str
    at: str                             # where they are now
    free_from: float = 0.0
    eaten: bool = False


class _Day:
    """The day while it is made. The order of the random draws is part of the result: the same seed gives the same day."""

    def __init__(self, kind, rng, p, what_if, middle):
        self.kind, self.rng, self.p, self.what_if = kind, rng, p, what_if
        self.sd, self.places = p["student_day"], p["places"]
        self.drawn = self._draw_numbers(middle)
        lead_mid, lead_most = self.sd["first_class_lead_min"]["known"]
        self.lead = math.log(lead_mid), math.log(lead_most / lead_mid) / 1.2816     # 9 in 10 of a lognormal lie below lead_most
        teaching = kind in ("MW", "TT", "F", "Sa", "finals")
        share = 0.0
        if teaching:
            share = draw(rng, self.sd["has_class_today"][{"finals": "MW"}.get(kind, kind)], middle) * (0.6 if kind == "finals" else 1.0)
        self.drawn["has_class"] = share
        self.blocks = p["timetable"][kind] if teaching else []
        weights = p["class_buildings"]["guess_weights"]
        self.buildings = {b: v * (1.0 if middle else float(rng.lognormal(0, p["class_buildings"]["spread"]))) for b, v in weights.items()}
        self.union, self.gym = self.places["union"], self.places["fitness centre"]
        self.joined = {b: i for i, g in enumerate(p["joined_buildings"]) for b in g}
        self.lunch_time = clock("11:00"), clock("13:30")
        self.trips: list[Trip] = []
        self.me = 0                     # who is walking now

    def _draw_numbers(self, middle):
        p, sd, w = self.p, self.sd, self.what_if

        def d(node):
            return draw(self.rng, node, middle)
        return {"students": round(d(p["people"]["in_person_students"]) * d(p["people"]["hammond_share"]) * w.get("people", 1.0)),
                "beds": round(d(p["people"]["beds"]) + d(p["people"]["beds_second_village_hall"])),
                "staff": round(d(p["people"]["staff_on_campus"]) * w.get("people", 1.0)), "attends": d(sd["attends"]),
                "early": d(sd["early_min"]), "early_spread": d(sd["early_spread_min"]), "leave": d(sd["leave_after_min"]),
                "errands": d(sd["errands_an_hour"]),
                "off_pattern": d(p["timetable"]["off_pattern"]), "late": d(sd["late"]), "leaves_early": d(sd["leaves_early"]),
                "indoor": w.get("indoor", d(p["indoor_walk_share"])), "lunch": min(1.0, d(p["lunch"]) * w.get("lunch", 1.0)),
                "resident_trips": d(p["resident_trips"]), "speed": d(p["walking"]["speed_mean"]) * w.get("speed", 1.0)}

    def walk(self, t, a, b, v, who, arrive_by=None):
        if a == b or t < 0 or t > 24 * 3600:
            return
        if a in self.joined and self.joined.get(b) == self.joined[a] and self.rng.random() < self.drawn["indoor"]:
            return                      # stays inside: nobody on the campus walks sees them
        self.trips.append(Trip(t, a, b, v, who, self.me, arrive_by))

    def speed(self):
        return float(np.clip(self.rng.normal(self.drawn["speed"], self.p["walking"]["speed_sd"]), 0.7, 2.1))

    def students(self):
        attends = self.drawn["has_class"] * self.drawn["attends"] * self.what_if.get("come", 1.0)
        for i in range(self.drawn["students"]):
            self.me = i
            lives_here = i < self.drawn["beds"]
            home = pick(self.rng, self.places["halls"]) if lives_here else LOTS
            s = Student(lives_here, home, self.speed(), "resident" if lives_here else "commuter", home)
            if self.blocks and self.rng.random() < attends:
                self.class_day(s)
            if lives_here and self.kind != "closed":
                self.evening_out(s)

    def class_blocks(self):
        """The timetable blocks of one student's classes. Most people's classes sit near each other in the day: the first is
        drawn, the others lean towards it."""
        rng, n = self.rng, len(self.blocks)
        count = min(int(pick(rng, self.sd["classes_a_day"]["guess_weights"])) if self.kind != "finals" else 1, n)
        wts = np.array([b["weight"] for b in self.blocks], float)
        chosen = [int(rng.choice(n, p=wts / wts.sum()))]
        while len(chosen) < count:
            near = np.array([0 if k in chosen else wts[k] * math.exp(-min(abs(k - c) for c in chosen) / 1.5) for k in range(n)])
            chosen.append(int(rng.choice(n, p=near / near.sum())))
        return sorted(chosen)

    def class_time(self, block):
        """-> (start, seconds), sometimes off the main pattern."""
        start, length = clock(block["start"]), block["minutes"] * 60
        if self.kind in ("MW", "TT", "F") and self.rng.random() < self.drawn["off_pattern"]:
            latest = 14 if self.kind == "F" else 19.5
            start = min(latest * 3600, max(8 * 3600, start + 1800 * int(self.rng.integers(-2, 3))))
            length = 110 * 60
        return start, length

    def wants_lunch(self, s: Student):
        return self.lunch_time[0] <= s.free_from <= self.lunch_time[1] and not s.eaten and self.rng.random() < self.drawn["lunch"]

    def wait_for_class(self, s: Student, room):
        """A long gap: lunch, or somewhere to sit."""
        noon = self.wants_lunch(s)
        spot = "union" if noon else pick(self.rng, self.sd["long_gap_place"]["guess_weights"])
        s.eaten = s.eaten or noon
        place = {"union": self.union, "same building": s.at, "next building": room, "fitness centre": self.gym}[spot]
        self.walk(s.free_from, s.at, place, s.speed, s.who)
        s.at = place

    def class_day(self, s: Student):
        rng, drawn = self.rng, self.drawn
        last_end = 0.0
        for j, k in enumerate(self.class_blocks()):
            start, length = self.class_time(self.blocks[k])
            if start < last_end:
                continue                # would overlap the class before it
            last_end = start + length
            room = pick(rng, self.buildings)
            by = start - 60 * rng.normal(drawn["early"], drawn["early_spread"])
            if j and start - s.free_from > 25 * 60:
                self.wait_for_class(s, room)
            if self.kind != "finals" and rng.random() < drawn["late"]:
                by = start + 60 * float(rng.uniform(15, 30))
            elif j == 0 and not s.lives_here:
                by = start - 60 * float(rng.lognormal(*self.lead))
            self.walk(max(s.free_from, by - 900), s.at, room, s.speed, s.who, arrive_by=by)
            s.at = room
            if rng.random() < drawn["leaves_early"]:
                s.free_from = last_end - 60 * float(rng.uniform(15, 30))
            else:
                s.free_from = last_end + 60 * float(rng.lognormal(math.log(drawn["leave"]), 0.6))
        then = pick(rng, self.sd["after_last_class"]["guess_weights"])
        if self.wants_lunch(s):
            then = "union"
        if then != "home":
            place = self.union if then == "union" else self.gym
            self.walk(s.free_from, s.at, place, s.speed, s.who)
            s.at, s.free_from = place, s.free_from + 60 * float(rng.uniform(20, 90))
        self.walk(s.free_from, s.at, s.home, s.speed, s.who)

    def open_hours(self, place):
        hours = self.places["opening_hours"]["union" if place == self.union else "fitness centre"]
        day = self.kind if self.kind in ("Sa", "Su") else "weekday"
        return [clock(x) for x in hours.get(day) or hours["F" if self.kind == "F" else "MWTT"]]

    def evening_out(self, s: Student):
        """What people who live on campus do beside classes."""
        rng = self.rng
        for _ in range(rng.poisson(self.drawn["resident_trips"] * (0.25 if self.kind == "break" else 1.0))):
            place = self.union if rng.random() < 0.7 else self.gym
            lo, hi = self.open_hours(place)
            t = rng.normal(clock("17:45"), 1.6 * 3600) if rng.random() < 0.6 else rng.uniform(lo, hi)
            if lo <= t <= hi - 1800:
                self.walk(t, s.home, place, s.speed, s.who)
                self.walk(min(hi, t + 60 * float(rng.uniform(25, 90))), place, s.home, s.speed, s.who)

    def staff(self):
        rng = self.rng
        posts = {**self.buildings, self.union: 0.12, "C.H. Lawshe Hall": 0.18}
        for _ in range(round(self.drawn["staff"] * self.what_if.get("come", 1.0) * (0.5 if self.kind == "break" else 1.0))):
            self.me += 1
            post, v = pick(rng, posts), self.speed()
            t0, t1 = rng.normal(clock("08:15"), 2400), rng.normal(clock("16:45"), 3000)
            self.walk(t0, LOTS, post, v, "staff")
            if rng.random() < self.drawn["lunch"] * 0.6:
                t = rng.normal(clock("12:05"), 1500)
                self.walk(t, post, self.union, v, "staff")
                self.walk(t + 60 * rng.uniform(15, 45), self.union, post, v, "staff")
            self.walk(max(t1, t0 + 3600), post, LOTS, v, "staff")

    def fair(self, f):
        rng = self.rng
        for _ in range(rng.binomial(round(self.drawn["students"] * self.drawn["has_class"]), f["share"])):
            self.me += 1
            t, v, a = rng.uniform(clock(f["from"]), clock(f["to"])), self.speed(), pick(rng, self.buildings)
            self.walk(t, a, f["place"], v, "visitor")
            self.walk(t + 60 * rng.uniform(15, 50), f["place"], a, v, "visitor")
