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


def make_day(kind: str, seed: int, params: Path = PARAMS, what_if: dict | None = None, middle=False):
    """-> (trips, the values drawn). `middle` takes every guess's middle value."""
    p = yaml.safe_load(Path(params).read_text())
    rng = np.random.default_rng(seed)
    w = what_if or {}
    d = lambda n: draw(rng, n, middle)  # noqa: E731
    sd, places = p["student_day"], p["places"]
    drawn = {"students": round(d(p["people"]["in_person_students"]) * d(p["people"]["hammond_share"])
                               * w.get("people", 1.0)),
             "beds": round(d(p["people"]["beds"]) + d(p["people"]["beds_second_village_hall"])),
             "staff": round(d(p["people"]["staff_on_campus"]) * w.get("people", 1.0)), "attends": d(sd["attends"]),
             "early": d(sd["early_min"]), "early_spread": d(sd["early_spread_min"]), "leave": d(sd["leave_after_min"]),
             "errands": d(sd["errands_an_hour"]),
             "off_pattern": d(p["timetable"]["off_pattern"]), "late": d(sd["late"]), "leaves_early": d(sd["leaves_early"]),
             "indoor": w.get("indoor", d(p["indoor_walk_share"])), "lunch": min(1.0, d(p["lunch"]) * w.get("lunch", 1.0)),
             "resident_trips": d(p["resident_trips"]), "speed": d(p["walking"]["speed_mean"]) * w.get("speed", 1.0)}
    lead_mid, lead_most = sd["first_class_lead_min"]["known"]
    lead_sigma = math.log(lead_most / lead_mid) / 1.2816     # 9 in 10 of a lognormal lie below lead_most
    teaching = kind in ("MW", "TT", "F", "Sa", "finals")
    share = d(sd["has_class_today"][{"finals": "MW"}.get(kind, kind)]) * (0.6 if kind == "finals" else 1.0) if teaching else 0.0
    drawn["has_class"] = share
    blocks = p["timetable"][kind] if teaching else []
    bw = p["class_buildings"]["guess_weights"]
    jolt = {b: 1.0 if middle else float(rng.lognormal(0, p["class_buildings"]["spread"])) for b in bw}
    buildings = {b: v * jolt[b] for b, v in bw.items()}
    union, gym = places["union"], places["fitness centre"]
    joined = {b: i for i, g in enumerate(p["joined_buildings"]) for b in g}
    lunch_from, lunch_to = clock("11:00"), clock("13:30")
    trips: list[Trip] = []
    me = [0]                            # who is walking now

    def walk(t, a, b, v, who, arrive_by=None):
        if a == b or t < 0 or t > 24 * 3600:
            return
        if a in joined and joined.get(b) == joined[a] and rng.random() < drawn["indoor"]:
            return                      # stays inside: nobody on the campus walks sees them
        trips.append(Trip(t, a, b, v, who, me[0], arrive_by))

    def speed():
        return float(np.clip(rng.normal(drawn["speed"], p["walking"]["speed_sd"]), 0.7, 2.1))

    n = drawn["students"]
    residents = min(n, drawn["beds"])
    for i in range(n):
        me[0] = i
        lives_here = i < residents
        home = pick(rng, places["halls"]) if lives_here else LOTS
        v, at = speed(), home
        who = "resident" if lives_here else "commuter"
        if blocks and rng.random() < share * drawn["attends"] * w.get("come", 1.0):
            count = min(int(pick(rng, sd["classes_a_day"]["guess_weights"])) if kind != "finals" else 1, len(blocks))
            wts = np.array([b["weight"] for b in blocks], float)
            # most people's classes sit near each other in the day: the first is drawn, the others lean towards it
            chosen = [int(rng.choice(len(blocks), p=wts / wts.sum()))]
            while len(chosen) < count:
                near = np.array([0 if k in chosen else wts[k] * math.exp(-min(abs(k - c) for c in chosen) / 1.5)
                                 for k in range(len(blocks))])
                chosen.append(int(rng.choice(len(blocks), p=near / near.sum())))
            chosen.sort()
            free_from, eaten = 0.0, False
            last_end = 0.0
            for j, k in enumerate(chosen):
                start, length = clock(blocks[k]["start"]), blocks[k]["minutes"] * 60
                if kind in ("MW", "TT", "F") and rng.random() < drawn["off_pattern"]:
                    latest = 14 if kind == "F" else 19.5
                    start = min(latest * 3600, max(8 * 3600, start + 1800 * int(rng.integers(-2, 3))))
                    length = 110 * 60
                if start < last_end:
                    continue            # would overlap the class before it
                last_end = start + length
                room = pick(rng, buildings)
                by = start - 60 * rng.normal(drawn["early"], drawn["early_spread"])
                if j and start - free_from > 25 * 60:
                    noon = lunch_from <= free_from <= lunch_to and not eaten and rng.random() < drawn["lunch"]
                    spot = "union" if noon else pick(rng, sd["long_gap_place"]["guess_weights"])
                    eaten = eaten or noon
                    place = {"union": union, "same building": at, "next building": room, "fitness centre": gym}[spot]
                    walk(free_from, at, place, v, who)
                    at = place
                if kind != "finals" and rng.random() < drawn["late"]:
                    by = start + 60 * float(rng.uniform(15, 30))
                elif j == 0 and not lives_here:
                    by = start - 60 * float(rng.lognormal(math.log(lead_mid), lead_sigma))
                walk(max(free_from, by - 900), at, room, v, who, arrive_by=by)
                at = room
                end = start + length
                if rng.random() < drawn["leaves_early"]:
                    free_from = end - 60 * float(rng.uniform(15, 30))
                else:
                    free_from = end + 60 * float(rng.lognormal(math.log(drawn["leave"]), 0.6))
            nxt = pick(rng, sd["after_last_class"]["guess_weights"])
            if lunch_from <= free_from <= lunch_to and not eaten and rng.random() < drawn["lunch"]:
                nxt = "union"
            if nxt != "home":
                place = union if nxt == "union" else gym
                walk(free_from, at, place, v, who)
                at, free_from = place, free_from + 60 * float(rng.uniform(20, 90))
            walk(free_from, at, home, v, who)
        if lives_here and kind != "closed":
            here = 1.0 if kind not in ("break",) else 0.25
            for _ in range(rng.poisson(drawn["resident_trips"] * here)):
                place = union if rng.random() < 0.7 else gym
                day = "Sa" if kind == "Sa" else "Su" if kind == "Su" else "weekday"
                hours = places["opening_hours"]["union" if place == union else "fitness centre"]
                lo, hi = (clock(x) for x in hours.get(day) or hours["F" if kind == "F" else "MWTT"])
                t = rng.normal(clock("17:45"), 1.6 * 3600) if rng.random() < 0.6 else rng.uniform(lo, hi)
                if not lo <= t <= hi - 1800:
                    continue
                walk(t, home, place, v, who)
                walk(min(hi, t + 60 * float(rng.uniform(25, 90))), place, home, v, who)
    if kind not in ("closed", "Sa", "Su"):
        posts = dict(buildings)
        posts[union] = 0.12
        posts["C.H. Lawshe Hall"] = 0.18
        for _ in range(round(drawn["staff"] * w.get("come", 1.0) * (0.5 if kind == "break" else 1.0))):
            me[0] += 1
            post, v = pick(rng, posts), speed()
            t0, t1 = rng.normal(clock("08:15"), 2400), rng.normal(clock("16:45"), 3000)
            walk(t0, LOTS, post, v, "staff")
            if rng.random() < drawn["lunch"] * 0.6:
                t = rng.normal(clock("12:05"), 1500)
                walk(t, post, union, v, "staff")
                walk(t + 60 * rng.uniform(15, 45), union, post, v, "staff")
            walk(max(t1, t0 + 3600), post, LOTS, v, "staff")
    if "fair" in w and kind not in ("closed", "Sa", "Su"):
        f = w["fair"]
        for _ in range(rng.binomial(round(n * share), f["share"])):
            me[0] += 1
            t, v, a = rng.uniform(clock(f["from"]), clock(f["to"])), speed(), pick(rng, buildings)
            walk(t, a, f["place"], v, "visitor")
            walk(t + 60 * rng.uniform(15, 50), f["place"], a, v, "visitor")
    return trips, drawn
