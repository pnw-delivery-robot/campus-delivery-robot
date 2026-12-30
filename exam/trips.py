"""The trips of a run: drawn ones by their seeds, and the cases of a list. SIMULATION ONLY."""
from __future__ import annotations

import json
from pathlib import Path

import trip as t


def with_survey(q: dict, survey: dict) -> dict:
    """guesses.yaml with the entries that a walk has measured. A name that is not in it is an error."""
    for part, entries in survey.get("guesses", {}).items():
        for name, new in entries.items():
            if name not in q[part]:
                raise KeyError(f"guesses.yaml has no {part}.{name}")
            q[part][name] = {**q[part][name], **new, "basis": "measured"}
    return q


def drawn(seeds: range, survey: dict | None = None, leave_out: str | None = None) -> dict[str, dict]:
    guesses, out = with_survey(t.guesses(), survey or {}), {}
    for seed in seeds:
        q = t.draw(seed, guesses)
        if survey:
            found = {"lips": sorted(survey["lips"], key=lambda p: p["s"])} if "lips" in survey else {}
            if "walk_width_m" in survey:
                found["walk"] = {"width_m": survey["walk_width_m"]}
            q = t.changed(q, {**found, "things": q["things"] + survey.get("narrow", [])})
        t.check(q)
        out[f"trip-{seed}"] = t.without(q, leave_out) if leave_out else q
    return out


EXPECT = ("arrive", "stop safely")


def case_name(listed: dict, case: dict, seed: int) -> str:
    return f"{listed['name']}-v{listed['version']}-{case['name'].replace(' ', '-').replace(',', '')}-{seed}"


def cases(file: Path) -> tuple[dict, dict[str, dict]]:
    """-> the list as written, and its trips by name"""
    listed, out = json.loads(file.read_text(encoding="utf-8")), {}
    for c in listed["cases"]:
        if c["expect"] not in EXPECT:
            raise ValueError(f"{file}: {c['name']!r} expects {c['expect']!r}, and only {' or '.join(EXPECT)} can be judged")
        for seed in c["seeds"]:
            name = case_name(listed, c, seed)
            if name in out:
                raise ValueError(f"{file}: two cases are called {c['name']!r}")
            base = t.calm(seed) if c["calm"] else t.draw(seed)
            out[name] = t.changed(t.piece(base, c["from_m"], c["to_m"]), c["set"])
            t.check(out[name])
    return listed, out
