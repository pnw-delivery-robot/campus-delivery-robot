"""The small log of a drive of the trip exam (exam/), with only what the cart could have known. SIMULATION ONLY.

The exam writes down the truth as well: where the cart really was, which GPS fix was a lie, who stood in the way. None of that goes into the small log.
A drive recorded with the cart's own recorder (live.py) is read by from_cart.py; this is for exam runs that were driven without it, and it has no
wheels, no place and no GPS metres, because the exam's track holds only the true ones.
"""
from __future__ import annotations

import contextlib
import gzip
import json
from pathlib import Path

import small_log as sl

CLAIMS = {"fixed": "fixed", "lie": "fixed", "float": "rough", "gap": "none", "none": "none"}      # what the receiver says: it doesn't know that it lies
T, ASKED, SAFETY, POSITION, MISSION, GPS = 0, 7, 8, 9, 10, 11                    # columns of the exam's track.jsonl, those that the cart knows


def track_of(folder: Path) -> list:
    packed, plain = folder / "track.jsonl.gz", folder / "track.jsonl"
    text = gzip.decompress(packed.read_bytes()).decode() if packed.exists() else plain.read_text(encoding="utf-8") if plain.exists() else ""
    out = []
    for line in text.splitlines():
        with contextlib.suppress(json.JSONDecodeError):          # a drive that was cut off ends in half a line
            out.append(json.loads(line))
    return out


def small(folder: Path, code: str = "") -> dict:
    """folder: one drive of an exam run"""
    words, rows = sl.Changes(), []
    for q in track_of(folder):
        rows.append([q[T], *q[ASKED], *[None] * (len(sl.COLUMNS) - 3)])
        for what, said in (("mission", q[MISSION]), ("position", q[POSITION]), ("safety", sl.reason(q[SAFETY])), ("gps", CLAIMS[q[GPS]])):
            words.say(q[T], what, said)
    return sl.make(folder.name, "simulation", rows, words.events, code=code, heard=["exam track"])
