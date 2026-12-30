"""Draws a trip: everything that will happen on it, as plain data that can be stored, read, changed and driven again. SIMULATION ONLY.

A trip says what the world does, never what the cart does. Things wait for the cart at metres along the route, not at seconds, so two
versions of the software meet the same trip. FORMAT.md describes every field; guesses.yaml holds every number that is a guess.
"""
from __future__ import annotations

import copy
import math
from pathlib import Path

import numpy as np
import yaml

ROUTE = 325.5                                          # m; campus.py's line is the same one, tests/test_world.py holds them together
RAMP_FEET = ((16.6, -1), (56.7, 1), (292.6, -1), (299.2, 1))      # where the route reaches (-1) and leaves (1) road level, by the campus model
GUESSES = Path(__file__).with_name("guesses.yaml")
CART = Path(__file__).parents[1] / "params" / "cart.yaml"
BLOCK = 120.0                                          # m of walk with one rate of lips
GAP_ROOM = 12.0                                        # m of good GPS at least between two gaps
QUIET_START, QUIET_END = 8.0, 6.0                      # m at both ends where nothing stands on the walk: the cart needs a place to start and to arrive


def guesses(path: Path = GUESSES) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def pull(g: np.random.Generator, entry: dict) -> float:
    """One value of an entry of guesses.yaml"""
    how = entry["draw"]
    if how == "chance":
        return float(g.random() < entry["value"])
    value = float(g.triangular(entry["low"], entry["typical"], entry["high"]))
    return value * g.choice([-1, 1]) if how == "signed" else value


def pick(g: np.random.Generator, shares: dict) -> str:
    p = np.array(list(shares.values()), float)
    return str(g.choice(list(shares), p=p / p.sum()))


def _lips(g: np.random.Generator, q: dict) -> list[dict]:
    out = []

    def lip(s: float, height: float, up: bool) -> dict:
        side = str(g.choice(["left", "right"])) if g.random() < q["one_sided"]["value"] else "all"
        return dict(s=round(s, 2), height_mm=round(height if up else -height, 1), skew_deg=round(pull(g, q["skew"]) * g.choice([-1, 1]), 1), side=side)

    for start in np.arange(0, ROUTE, BLOCK):
        shape, length = q["clean_blocks"]["value"], min(BLOCK, ROUTE - start)
        rate = g.gamma(shape, q["over_13_per_km"]["value"] / shape) * length / 1000
        out.extend(lip(start + g.uniform(0, length), 13 + g.exponential(q["tail"]["value"]), g.random() < q["up"]["value"]) for _ in range(g.poisson(rate)))
        small = g.poisson(rate * q["small_per_tall"]["value"])
        out.extend(lip(start + g.uniform(0, length), g.uniform(6, 13), g.random() < q["up"]["value"]) for _ in range(small))
    out = [q_ for q_ in out if all(abs(q_["s"] - s) > 2.5 for s, _ in RAMP_FEET)]
    for s, way in RAMP_FEET:                                # the kerb's own lip: driven down it is a step down, driven up a step up
        height = pull(g, q["ramp_foot"])
        if height > 2:
            out.append(dict(s=round(s, 2), height_mm=round(way * height, 1), skew_deg=0.0, side="all"))
    return sorted(out, key=lambda q_: q_["s"])


def _gps(g: np.random.Generator, q: dict, speed: float) -> dict:
    """Gaps are given in seconds; how far apart they start follows from the speed the cart should have"""
    seconds = list(g.permutation(q["gap_seconds"]["value"]))
    need = [float(n) * speed + GAP_ROOM for n in seconds]
    spare, s, gaps = np.sort(g.uniform(0, ROUTE - QUIET_START - sum(need), len(need))), QUIET_START, []
    for n, room, extra in zip(seconds, need, np.diff(np.r_[0, spare])):
        s += extra
        gaps.append(dict(at_m=round(float(s), 1), seconds=float(n)))
        s += room
    lies = []
    if pull(g, q["lie"]):
        growth = pull(g, q["lie_growth"]) if pull(g, q["lie_creeps"]) else 0.0
        lies.append(dict(at_m=round(float(g.uniform(QUIET_START, ROUTE - QUIET_END)), 1), seconds=round(growth + pull(g, q["lie_seconds"]), 1),
                         offset_m=round(pull(g, q["lie_offset"]), 2), bearing_deg=round(float(g.uniform(0, 360)), 0), growth_s=round(growth, 1)))
    return dict(wander_m=round(pull(g, q["wander"]), 3), refix_s=round(pull(g, q["refix"]), 1), sky_limit=q["sky_limit"]["value"], gaps=gaps, lies=lies)


def _shoves(g: np.random.Generator, q: dict) -> list[dict]:
    if not pull(g, q["in_exam"]):
        return []
    kind = pick(g, q["kinds"]["value"])
    seconds = {"bump": (.1, .3), "touch": (.2, 1.), "lean": (1., 10.), "hard": (.15, .35)}[kind]
    return [dict(kind=kind, at_m=round(float(g.uniform(QUIET_START, ROUTE - QUIET_END)), 1), force_n=round(pull(g, q[f"{kind}_n"]), 0),
                 seconds=round(float(g.uniform(*seconds)), 2), height_m=round(pull(g, q["height"]), 2), direction_deg=round(float(g.uniform(0, 360)), 0))]


def _things(g: np.random.Generator, q: dict, width: float) -> list[dict]:
    out: list[dict] = []
    for _ in range(round(pull(g, q["number"]))):
        kind = pick(g, q["kinds"]["value"])
        half = {"bicycle": .3, "scooter": .3}.get(kind, .28)       # they stand along the walk, more or less
        side = min(width / 2 - .1, pull(g, q["free"]) + half - width / 2)
        out.append(dict(kind=kind, s=round(float(g.uniform(QUIET_START, ROUTE - QUIET_END)), 1), side_m=round(float(side * g.choice([-1, 1])), 2),
                        turn_deg=round(pull(g, q["turned"]), 0)))
    out = [q_ for i, q_ in enumerate(out) if all(abs(q_["s"] - p["s"]) > 4 for p in out[:i])]
    return sorted(out, key=lambda q_: q_["s"])


def _people(g: np.random.Generator, q: dict, width: float) -> dict:
    edge = width / 2 - .3
    walkers = [dict(s=round(float(g.uniform(QUIET_START, ROUTE + 20)), 1), way=int(g.choice([-1, 1])), side_m=round(float(g.uniform(-edge, edge)), 2),
                    speed=round(pull(g, q["speed"]), 2), looks=not pull(g, q["not_looking"]))
               for _ in range(round(pull(g, q["walkers"]) * ROUTE / 100))]
    crossers = [dict(s=round(float(g.uniform(QUIET_START, ROUTE - QUIET_END)), 1), ahead_m=round(pull(g, q["crosses_at"]), 1), way=int(g.choice([-1, 1])),
                     speed=round(pull(g, q["speed"]), 2)) for _ in range(round(pull(g, q["crossers"])))]
    groups = [dict(s=round(float(g.uniform(QUIET_START + 4, ROUTE - QUIET_END - 4)), 1), number=int(g.integers(1, 4)), side_m=round(float(g.uniform(-edge, edge)), 2),
                   waits_s=round(pull(g, q["group_waits"]), 0)) for _ in range(round(pull(g, q["groups"])))]
    beside = dict(side=int(g.choice([-1, 1])), ahead_m=round(pull(g, q["beside_ahead"]), 2), room_m=round(pull(g, q["beside_room"]), 2))
    return dict(walkers=walkers, crossers=crossers, groups=groups, beside=beside)


def draw(seed: int, q: dict | None = None) -> dict:
    """The trip with this seed. Each part has its own random numbers, so that changing one guess leaves the other parts of the trip as they were."""
    q = q or guesses()
    names = ("cart", "sensors", "map", "walk", "lips", "gps", "shoves", "things", "people", "cars")
    g = {n: np.random.default_rng([seed, k]) for k, n in enumerate(names)}
    width = round(pull(g["walk"], q["walk"]["width"]), 2)
    bearing = g["map"].uniform(0, 2 * math.pi)
    off = pull(g["map"], q["map"]["start_off"])
    return {
        "seed": seed, "from_m": 0.0, "to_m": ROUTE,
        "cart": {k: round(pull(g["cart"], e), 3) for k, e in q["cart"].items()},
        "sensors": {**{k: round(pull(g["sensors"], e), 4) for k, e in q["sensors"].items() if k != "tilt"},
                    "tilt_pitch_deg": round(pull(g["sensors"], q["sensors"]["tilt"]), 2), "tilt_roll_deg": round(pull(g["sensors"], q["sensors"]["tilt"]), 2), "dead": []},
        "start": dict(x_m=round(off * math.cos(bearing), 2), y_m=round(off * math.sin(bearing), 2), turned_deg=round(pull(g["map"], q["map"]["start_turned"]), 1)),
        "walk": dict(width_m=width, map_off_m=round(pull(g["map"], q["map"]["error"]) * g["map"].choice([-1, 1]), 3)),
        "lips": _lips(g["lips"], q["lips"]),
        "gps": _gps(g["gps"], q["gps"], yaml.safe_load(CART.read_text(encoding="utf-8"))["drivetrain"]["service_speed"]),
        "shoves": _shoves(g["shoves"], q["shoves"]),
        "things": _things(g["things"], q["things"], width),
        "people": _people(g["people"], q["people"], width),
        "cars": dict(seed=seed, changed=round(pull(g["cars"], q["cars"]["changed"]), 2)),
    }


def changed(trip: dict, patch: dict) -> dict:
    """The trip with some fields set by hand. Dictionaries are merged, everything else is replaced; an unknown field is an error."""
    out = copy.deepcopy(trip)
    for k, v in patch.items():
        if k not in out:
            raise KeyError(f"a trip has no field {k!r}; it has {', '.join(out)}")
        out[k] = changed(out[k], v) if isinstance(v, dict) and isinstance(out[k], dict) else copy.deepcopy(v)
    return out


def calm(seed: int) -> dict:
    """A trip on which nothing happens: the cart's and sensors' own flaws of that seed, nobody about but the person who walks beside the cart.
    Forced cases are built on this, so that what they show is theirs."""
    t = draw(seed)
    return changed(t, {"lips": [], "shoves": [], "things": [], "gps": {"gaps": [], "lies": []}, "people": {"walkers": [], "crossers": [], "groups": []}})


FIELDS = {                                              # what each entry of a trip's lists has to say, no more and no less
    "lips": {"s", "height_mm", "skew_deg", "side"}, "shoves": {"kind", "at_m", "force_n", "seconds", "height_m", "direction_deg"},
    "things": {"kind", "s", "side_m", "turn_deg"}, "gaps": {"at_m", "seconds"}, "lies": {"at_m", "seconds", "offset_m", "bearing_deg", "growth_s"},
    "walkers": {"s", "way", "side_m", "speed", "looks"}, "crossers": {"s", "ahead_m", "way", "speed"}, "groups": {"s", "number", "side_m", "waits_s"},
    "dead": {"sensor", "at_m", "seconds"}}
WORDS = {"side": {"all", "left", "right"}, "sensor": {"l2", "c1", "curb left", "curb right", "odom", "imu", "gps"}, "way": {1, -1},
         "kind": {"bin", "bag", "scooter", "bicycle", "sign", "chair", "table", "low box", "barrier"}}


def check(trip: dict) -> None:
    """Refuses a trip with a misspelt or missing field or an unknown word: it would do nothing, and nobody would notice"""
    lists = {**{k: trip[k] for k in ("lips", "shoves", "things")}, **{k: trip["gps"][k] for k in ("gaps", "lies")},
             **{k: trip["people"][k] for k in ("walkers", "crossers", "groups")}, "dead": trip["sensors"]["dead"]}
    for name, entries in lists.items():
        for q in entries:
            if q.keys() != FIELDS[name]:
                raise KeyError(f"an entry of {name} has {sorted(q)} and should have {sorted(FIELDS[name])}")
            for k, words in WORDS.items():
                if k in q and q[k] not in words and not (name == "shoves" and k == "kind"):
                    raise ValueError(f"{name}: {k} is {q[k]!r} and should be one of {sorted(words, key=str)}")


def piece(trip: dict, from_m: float, to_m: float) -> dict:
    """A part of the trip. What would have started before it is left out, or it would all start at once."""
    later = {"shoves": [q for q in trip["shoves"] if q["at_m"] >= from_m], "sensors": {"dead": [q for q in trip["sensors"]["dead"] if q["at_m"] >= from_m]},
             "gps": {k: [q for q in trip["gps"][k] if q["at_m"] >= from_m] for k in ("gaps", "lies")},
             "people": {"crossers": [q for q in trip["people"]["crossers"] if q["s"] >= from_m + 2]}}
    return changed(trip, {**later, "from_m": float(from_m), "to_m": float(to_m)})


def without(trip: dict, what: str) -> dict:
    """The same trip with one kind of trouble taken out, to test a cause: did this trip fail because of it?"""
    out = {"lips": {"lips": []}, "shoves": {"shoves": []}, "gaps": {"gps": {"gaps": []}}, "lies": {"gps": {"lies": []}}, "things": {"things": []},
           "people": {"people": {"walkers": [], "crossers": [], "groups": []}}}
    return changed(trip, out[what])
