"""Metres along the route from the Student Union to Calumet Hall, for a place in campus metres. The line is the exam's (exam/campus.npz)."""
from __future__ import annotations

import functools
import json
import sys
from pathlib import Path

import numpy as np
import small_log as sl

EXAM = Path(__file__).resolve().parents[2] / "exam"
sys.path.insert(0, str(EXAM))
from campus import MODEL, Line
from trip import RAMP_FEET, ROUTE

__all__ = ["EXAM", "ROUTE", "line", "on_a_ramp", "place"]
OFF = 5.0                                              # m beside the route: farther, and it was another route
RAMP = 3.0                                             # m from a ramp's foot within which the cart can stand on its slope


@functools.cache
def line() -> Line:
    with np.load(MODEL) as f:
        return Line(json.loads(str(f["things"]))["route"])


def place(log: dict, at: float) -> float | None:
    """Metres along the route at which the cart believed to be, `at` s into its drive"""
    row = next((q for q in reversed(log["rows"]) if q[sl.T] <= at and q[sl.X] is not None), None)
    if row is None:
        return None
    s, off = line().nearest(row[sl.X], row[sl.Y])
    return round(s, 1) if off < OFF else None


def on_a_ramp(s: float | None) -> bool:
    return s is not None and any(abs(s - foot) < RAMP for foot, _ in RAMP_FEET)
