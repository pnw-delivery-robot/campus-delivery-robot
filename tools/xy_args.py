"""Places given on the command line as `-72,-261.2`, which argparse would take for an option.

    args = parser.parse_args(protect(sys.argv[1:]))
    x, y = pair(args.place)
"""
from __future__ import annotations

import re

MARK = "xy:"


def protect(argv: list[str]) -> list[str]:
    """Mark every pair of numbers, so that argparse reads it as a value."""
    return [MARK + a if re.fullmatch(r"-?\d+(\.\d+)?,-?\d+(\.\d+)?", a) else a for a in argv]


def pair(text: str) -> tuple[float, float]:
    a, b = text.removeprefix(MARK).split(",")
    return float(a), float(b)
