#!/usr/bin/env python3
"""The cart's top and service speed live in params/cart.yaml. Does anything else that is in use say otherwise?

    python tests/cart_speed_check.py          # no simulator; exits 1 and lists the places

Two rules:
1. Code and configuration may not repeat them at all, even correctly: they read the file. `max_speed: 0.85` in a second
   place is right until the day somebody changes the first one.
2. Pages people read may name them, with the numbers of today.

Speeds that say how a test was driven (0.6 m/s at a kerb) are not copies and stay. Dated reports, spikes, the log and the
decisions keep the speed of their day; `goals/` asks questions about speeds the cart does not have. Skills written here are
read; the ones copied from elsewhere, which keep their licence beside them, talk about other robots.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "params/cart.yaml"
HISTORY = ("docs/reports/", "docs/spikes/", "log/", "tools/quality/", "goals/")
BUILT = "unity/com.pnw.campus-sim/Campus/"        # cart.json there is written from the params; unity_export_check.py compares
CODE = (".py", ".cs", ".yaml", ".yml", ".sh", ".json", ".xml")
NUMBER = r"(?P<value>\d\.\d+)(?!\s*(?:s|kg|N|rad|mm)\b)"
NAMED = re.compile(
    r"(?P<name>max_?speed|v_?max|service[_ ]speed|top[_ ]speed|tops? out at|scale_linear_turbo)\b"
    r"(?:[^\w,;]|\b(?:is|of|at|about|the|cart|s|x|float|default)\b){0,12}?" + NUMBER,
    re.IGNORECASE,
)
BEFORE = re.compile(NUMBER + r"\s*m/s(?:\W|\bthe\b|\bcart\b|\bs\b){0,6}(?P<name>top speed|service speed)", re.IGNORECASE)


def places(text: str) -> list[tuple[int, str, float]]:
    """(line, which speed, value) wherever a text names one of the two speeds next to a number."""
    found = {}
    for m in (*NAMED.finditer(text), *BEFORE.finditer(text)):
        which = "service_speed" if "service" in m["name"].lower() else "max_speed"
        found[m.start("value")] = (text.count("\n", 0, m.start("value")) + 1, which, float(m["value"]))
    return sorted(found.values())


def problems(file: str, text: str, speeds: dict[str, float]) -> list[str]:
    out = []
    for line, which, value in places(text):
        if file.endswith(CODE):
            out.append(f"{file}:{line}  writes drivetrain.{which} itself ({value}): read it from {SOURCE}")
        elif abs(value - speeds[which]) > 1e-6:
            out.append(f"{file}:{line}  says {which} is {value}; {SOURCE} says {speeds[which]}")
    return out


def main() -> int:
    drivetrain = yaml.safe_load((ROOT / SOURCE).read_text(encoding="utf-8"))["drivetrain"]
    speeds = {k: float(drivetrain[k]) for k in ("max_speed", "service_speed")}
    listed = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    copied_skills = tuple(f"{Path(f).parent}/" for f in listed if f.startswith(".claude/skills/") and Path(f).name.startswith("LICENSE"))
    skip = (*HISTORY, BUILT, *copied_skills)
    found = []
    for file in listed:
        if file.endswith((*CODE, ".md")) and file not in (SOURCE, "tests/cart_speed_check.py") and not file.startswith(skip):
            found += problems(file, (ROOT / file).read_text(encoding="utf-8"), speeds)
    print(*found, sep="\n")
    print(f"{len(found)} copies of the cart's speeds outside {SOURCE} ({speeds})")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
