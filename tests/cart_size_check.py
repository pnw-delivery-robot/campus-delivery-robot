#!/usr/bin/env python3
"""The pages that describe today's cart must give its size, empty weight, weight limit and drive wheels.

    python tests/cart_size_check.py

Size: the drawing's own outline (`cad/checks.json`) or the limits in params/cart.yaml. Weight and wheel: the params.
Reads the live pages (README, CLAUDE.md, cad/README.md, docs/, .claude/skills/, goals/). Dated records keep the number of
their day and are not read; neither are words in "quotes" or a bracket that says "until", which tell what a page used to say.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gen_model  # noqa: E402 - needs tools/ on the path first

LIVE = ("README.md", "CLAUDE.md", "cad/README.md", "docs/", ".claude/skills/", "goals/")
DATED = ("docs/reports/", "docs/spikes/", "docs/unity/research/", "docs/budget-plan-2026-12.md")

PAST = re.compile(r'"[^"|\n]*"|\([^()|]*\buntil\b[^()|]*\)')
NUMBER = r"(\d+(?:\.\d+)?)"
SIZE = re.compile(rf"(?<![\d.]){NUMBER}\s*(?:mm|m)?\s*[x×]\s*{NUMBER}\s*(?:mm|m)?\s*[x×]\s*{NUMBER}")
CART_MM = ((600, 900), (500, 600), (500, 1000))          # three numbers in these ranges are taken for the cart's size
WEIGHTS = re.compile(rf"(?<![\d.])(?<!limit ){NUMBER}\s*kg,?\s+empty|\bempty(?:\s+cart)?\s*(?:\bis\b|\bweighs\b|\|)\s*(?:about\s+)?{NUMBER}\s*kg", re.IGNORECASE)
LIMITS = re.compile(rf"\blimit(?:\s+is|\s+of)?\s+{NUMBER}\s*kg", re.IGNORECASE)
WHEEL = re.compile(rf"\bdriven? wheels?\b[^.\d]{{0,30}}{NUMBER}\s*mm|{NUMBER}\s*mm(?:\s+goBILDA)?\s+driven?\s+wheel", re.IGNORECASE)


def rounded(written: str, real: float) -> bool:
    """22.5 and 23 are both right for 22.51: within one unit of the last digit written."""
    return abs(float(written) - real) < 10.0 ** -len(written.partition(".")[2])


def problems(text: str, sizes: list[list[float]], weight: float, limit: float, wheel: float) -> list[tuple[int, str]]:
    """(line, what is wrong) for every number in the text that is not today's cart's."""
    text = PAST.sub(lambda m: re.sub(r"\S", " ", m[0]), text)
    found = []
    for m in SIZE.finditer(text):
        mm = [float(n) * (1000 if float(n) < 10 else 1) for n in m.groups()]
        if all(low <= n <= high for n, (low, high) in zip(mm, CART_MM)) and not any(
                all(abs(a - b) <= 1 for a, b in zip(mm, size)) for size in sizes):
            found.append((m.start(), f"a cart of {m[0]}; it is {' x '.join(f'{n:.0f}' for n in sizes[0])} mm"))
    for pattern, real, what in ((LIMITS, limit, "a weight limit of {} kg"), (WEIGHTS, weight, "an empty cart of {} kg"), (WHEEL, wheel, "drive wheels of {} mm")):
        for m in pattern.finditer(text):
            written = next(g for g in m.groups() if g)
            if not rounded(written, real):
                found.append((m.start(), f"{what.format(written)}; it is {real:g}"))
    return [(text.count("\n", 0, at) + 1, what) for at, what in sorted(found)]


def main() -> int:
    cart = yaml.safe_load((ROOT / "params/cart.yaml").read_text(encoding="utf-8"))
    drawn = json.loads((ROOT / "cad/checks.json").read_text(encoding="utf-8"))["envelope_mm"]["size_LxWxH"]
    today = ([drawn, [cart["envelope"][k] * 1000 for k in ("length", "width", "height")]], round(gen_model.mass_and_com(cart)[0], 2),
             cart["mass_budget"]["all_up_max"], cart["wheel"]["radius"] * 2000)
    listed = subprocess.run(["git", "ls-files", "*.md", "goals/*.yaml", ".claude/skills/*/LICENSE*"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    copied_skills = tuple(f"{Path(f).parent}/" for f in listed if Path(f).name.startswith("LICENSE"))      # they talk about other robots
    pages = [p for p in listed if p.endswith((".md", ".yaml")) and p.startswith(LIVE) and not p.startswith((*DATED, *copied_skills))]
    wrong = [f"{p}:{line}  {what}" for p in pages for line, what in problems((ROOT / p).read_text(encoding="utf-8"), *today)]
    print(*wrong, sep="\n")
    print(f"cart {today[1]} kg, limit {today[2]}, wheels {today[3]:.0f} mm: {len(wrong)} wrong numbers in {len(pages)} pages")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
