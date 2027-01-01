"""The trips of exam version 3 with one more field, `attack`: what the exam does not have. SIMULATION ONLY. README.md describes the field."""
from __future__ import annotations

import trip_3
from trip_3 import *  # noqa: F403 - everything else is version 3's, under its old name

# what each entry of each list has to say, no more and no less
ATTACK = {
    "movers": {"kind", "s", "ahead_m", "from_side_m", "way", "speed"},
    "crowds": {"per_100_m", "look"},
    "faults": {"what", "at_m", "seconds", "from_deg", "to_deg"},
    "covers": {"from_m", "to_m", "thick_m", "lumps_m", "size_m", "share"},
    "puddles": {"s", "length_m", "side"},
    "lifts": {"at_m", "after_s", "seconds", "ahead_m", "left_m"},
    "bends": {"from_m", "to_m", "left_m"},
}
MOVERS = {"dog", "big dog", "crawling child", "child", "adult", "e-scooter"}
FAULTS = {"l2 stands", "l2 repeats", "c1 repeats", "c1 blind", "gyro stuck"}
trip_3.WORDS["kind"] |= {"lying person", "car"}


def draw(seed: int, q: dict | None = None) -> dict:
    return {**trip_3.draw(seed, q), "attack": {name: [] for name in ATTACK}}


def calm(seed: int) -> dict:
    return {**trip_3.calm(seed), "attack": {name: [] for name in ATTACK}}


def check(trip: dict) -> None:
    trip_3.check(trip)
    for name, entries in trip["attack"].items():
        for q in entries:
            if q.keys() != ATTACK[name]:
                raise KeyError(f"an entry of attack.{name} has {sorted(q)} and should have {sorted(ATTACK[name])}")
            word, words = (q.get("kind"), MOVERS) if name == "movers" else (q.get("what"), FAULTS) if name == "faults" else (None, {None})
            if word not in words:
                raise ValueError(f"attack.{name}: {word!r} should be one of {sorted(words)}")
