"""What the quick trips are: drawn like the exam's, drawn over wide ranges, or one planted fault on a 60 m piece. SIMULATION ONLY."""
from __future__ import annotations

import copy
from collections.abc import Iterator

import numpy as np

TALL = 13                                              # mm: from here on a lip can hold a caster, and that is another question
PLACES = {"open field": (95, 155), "car parks": (165, 225), "more car parks": (225, 285), "buildings": (20, 80)}

# nobody has measured these; each trip draws each of them anew
WIDE = {"cart.grip": (.4, .95), "cart.curve": (0, .03), "sensors.wheel_scale": (0, .06), "sensors.gyro_bias": (0, .08), "sensors.l2_noise": (.008, .04),
        "sensors.tilt": (0, 2.5), "map.start_off": (0, .3), "map.start_turned": (0, 4.), "walk.width": (2., 3.2), "gps.wander": (.01, .15), "gps.refix": (2, 40),
        "gps.lie_offset": (.5, 6), "gps.lie_seconds": (5, 75), "gps.lie_growth": (5, 60), "people.walkers": (0, 20), "people.crossers": (0, 15),
        "people.groups": (0, 8), "things.number": (0, 15), "cars.changed": (0, 1.)}


def drawn(seed: int, guesses: dict | None = None) -> dict:
    """The exam's trip with this seed, without its tall lips and its shoves"""
    import trip as exam_trip
    t = exam_trip.draw(seed, guesses) if guesses else exam_trip.draw(seed)
    return exam_trip.changed(t, {"lips": [q for q in t["lips"] if abs(q["height_mm"]) < TALL], "shoves": []})


def _fix(guesses: dict, name: str, value: float) -> None:
    *path, final = name.split(".")
    for part in path:
        guesses = guesses[part]
    entry = guesses[final]
    if entry.get("draw") == "chance" or "value" in entry:
        entry["value"] = value
    else:
        entry.update(low=value, typical=value, high=value + 1e-9)


def wide(seed: int) -> tuple[dict, dict]:
    """A trip with every guess drawn over a wide range, and what was drawn. The outlines and the GPS base are for whoever drives it."""
    import trip as exam_trip
    g, guesses = np.random.default_rng([seed, 777]), copy.deepcopy(exam_trip.guesses())
    told = {name: float(g.uniform(*limits)) for name, limits in WIDE.items()}
    for name, value in told.items():
        _fix(guesses, name, value)
    told["gps.gaps_longer"] = float(g.uniform(.3, 1.7))
    guesses["gps"]["gap_seconds"]["value"] = [round(v * told["gps.gaps_longer"]) for v in (5, 10, 20, 40)]
    guesses["gps"]["lie"]["value"] = .7
    way, base = g.uniform(0, 2 * np.pi, 2)
    told["outlines_off_m"], told["outlines_missing"] = float(g.uniform(0, 3)), float(g.uniform(0, .6)) * (g.random() < .5)
    told["gps_base_off_m"] = float(g.uniform(0, .4))
    told["outlines_shift"] = [told["outlines_off_m"] * float(f(way)) for f in (np.cos, np.sin)]
    told["gps_shift"] = [told["gps_base_off_m"] * float(f(base)) for f in (np.cos, np.sin)]
    return drawn(seed, guesses), told


def _lie(at_m: float, seconds: float, metres: float, bearing: float, growth: float = 0.0) -> dict:
    return {"at_m": at_m, "seconds": seconds, "offset_m": metres, "bearing_deg": bearing, "growth_s": growth}


def attacks() -> Iterator[tuple[str, float, float, dict, list]]:
    """name, from m, to m, what GPS does, faults"""
    for place, (a, b) in PLACES.items():
        m = a + 22.0
        fine, gone = {"gaps": [], "lies": []}, {"gaps": [{"at_m": a + 16.0, "seconds": 40.0}], "lies": []}

        def lies(*q) -> dict:
            return {"gaps": [], "lies": [_lie(*q)]}
        for way in (0.0, 90.0, 180.0, 270.0):
            yield f"GPS creeps 1 m in 24 s, {place}, {way:.0f}", a, b, lies(m, 60, 1.0, way, 24), []
            yield f"GPS creeps 1.5 m in 40 s, {place}, {way:.0f}", a, b, lies(m, 75, 1.5, way, 40), []
            yield f"GPS creeps 3 m in 60 s, {place}, {way:.0f}", a, b, lies(m, 80, 3.0, way, 60), []
            yield f"GPS jumps 2 m for 20 s, {place}, {way:.0f}", a, b, lies(m, 20, 2.0, way), []
        for left in (-1.4, 1.4):
            push = {"kind": "push", "at_m": m, "seconds": 8, "ahead_m": 0.0, "left_m": left}
            yield f"pushed 1.4 m aside, GPS right, {place}, {left}", a, b, fine, [push]
            yield f"pushed 1.4 m aside in 2 s, GPS right, {place}, {left}", a, b, fine, [{**push, "seconds": 2}]
            yield f"pushed 1.4 m aside while GPS is wrong, {place}, {left}", a, b, lies(m - 6, 40, 2.0, 90.0), [push]
            yield f"pushed 1.4 m aside without GPS, {place}, {left}", a, b, gone, [push]
        back = {"kind": "push", "at_m": m, "seconds": 5, "ahead_m": -1.4, "left_m": 0.0}
        spin, gyro = {"kind": "spin", "at_m": m, "seconds": 4}, {"kind": "gyro", "at_m": m, "seconds": 1, "deg_s": .2}
        yield f"pushed 1.4 m back, GPS right, {place}", a, b, fine, [back]
        yield f"wheels spin 4 s, GPS right, {place}", a, b, fine, [spin]
        yield f"wheels slip 1 s, GPS right, {place}", a, b, fine, [{**spin, "seconds": 1}]
        yield f"wheels spin 4 s while GPS is wrong, {place}", a, b, lies(m - 6, 40, 2.0, 0.0), [spin]
        yield f"gyro starts to drift 0.2 deg/s, GPS right, {place}", a, b, fine, [gyro]
        yield f"gyro starts to drift 0.2 deg/s without GPS, {place}", a, b, gone, [gyro]
        yield f"GPS base 1 m off, {place}", a, b, lies(a, 999, 1.0, 45.0), []


def attacked(number: int, a: float, b: float, gps: dict) -> dict:
    """A calm piece of the route with the people and things of another trip"""
    import trip as exam_trip
    seed = 300 + number % 40
    full, calm = exam_trip.draw(seed), exam_trip.calm(seed)
    return exam_trip.changed(exam_trip.piece(exam_trip.changed(calm, {"people": full["people"], "things": full["things"]}), a, b), {"gps": gps})
