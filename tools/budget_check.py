#!/usr/bin/env python3
"""Is the whole cart inside the money? Adds up docs/parts-list.csv and fails over the limit in params/cart.yaml (budget: all_in_max_usd).

    python tools/budget_check.py            # the total, by group, and what is still a guess
    python tools/budget_check.py --lines    # the same with every line

It also holds the list to the drawing, line by line: everything in make/parts.csv is bought by ONE line of the list (or named below as not bought), and every
line that names parts of the drawing still finds them there. `pieces` is how many of them the line was counted for: when the drawing needs more, this fails,
and someone looks at the line (its pack, its price) before raising the number. No tax, no shipping. A price marked "guess" is one ("guess for 6.00 of it": only that much of the line).
A line may cost 0 only where its price_basis starts with "lent".
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT / "docs/parts-list.csv"
DRAWN = ROOT / "docs/reports/2026-12-24-cad-sensor-mounts/make/parts.csv"
# drawn or wired, and on purpose not bought: the first words in parts.csv -> why
NOT_BOUGHT = {"Jetson for the detector": "a loan, not arranged yet; the cart drives and stops without it", "gamepad": "the project lead's own controller", "USB-C to USB-A cable, 3 m": "comes with a controller; an option"}


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def money(rows, limit):
    """Total, sum by group, sum of the lines whose price is a guess, and what is wrong with the prices."""
    faults, groups, guessed = [], defaultdict(float), 0.0
    for r in rows:
        try:
            usd = float(r["usd"])
        except ValueError:
            usd = 0.0
        if not usd > 0 and not (r["usd"] and r["price_basis"].startswith("lent")):
            faults.append(f"{r['id']} ({r['line']}) has no price: a line without one is not free")
        if not r["price_basis"].strip():
            faults.append(f"{r['id']} ({r['line']}) does not say where its price comes from")
        groups[r["group"]] += usd
        part = re.search(r"guess for ([\d.]+) of it", r["price_basis"])                 # a line of several things, one of them without a price read
        guessed += float(part[1]) if part else usd if "guess" in r["price_basis"].lower() else 0.0
    total = round(sum(groups.values()), 2)
    if total > limit:
        faults.insert(0, f"OVER THE BUDGET by {total - limit:.2f} USD: {total:.2f} of {limit:.0f}")
    return total, dict(groups), guessed, faults


def against_drawing(rows, drawn):
    """What the drawing needs and no line buys, what a line buys and the drawing no longer has, and where there are too few pieces."""
    faults, bought = [], {}
    for r in rows:
        if not r["buys_from_parts_csv"]:
            continue
        hits = [d for d in drawn if re.match(r["buys_from_parts_csv"], d["what"])]
        if not hits:
            faults.append(f"{r['id']} ({r['line']}) buys parts that the drawing does not have")
        for d in hits:
            if d["what"] in bought:
                faults.append(f"{r['id']} and {bought[d['what']]} both say that they buy: {d['what']}")
            bought[d["what"]] = r["id"]
        need = sum(int(d["count"]) for d in hits)
        if not r["pieces"].isdigit():
            faults.append(f"{r['id']} ({r['line']}) does not say how many pieces it was counted for")
        elif need > int(r["pieces"]):
            faults.append(f"{r['id']} ({r['line']}): the drawing needs {need}, the line was counted for {r['pieces']}")
    faults += [f"nothing on the list buys: {d['what']}" for d in drawn if d["what"] not in bought and not d["what"].startswith(tuple(NOT_BOUGHT))]
    return faults


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--lines", action="store_true")
    a = ap.parse_args()
    limit = float(yaml.safe_load((ROOT / "params/cart.yaml").read_text())["budget"]["all_in_max_usd"])
    rows, drawn = read(LIST), read(DRAWN)
    total, groups, guessed, faults = money(rows, limit)
    faults += against_drawing(rows, drawn)
    for r in rows if a.lines else ():
        print(f"  {r['id']:8} {float(r['usd'] or 0):8.2f}  {r['line']}: {r['part']} ({r['price_basis']})")
    for g, usd in sorted(groups.items()):
        print(f"  {usd:8.2f}  {g}")
    if faults:
        print("BUDGET CHECK FAILED:\n  - " + "\n  - ".join(faults))
        return 1
    print(f"budget: {total:.2f} USD of {limit:.0f}, {limit - total:.2f} left, about {guessed:.0f} of it guessed; {len(rows)} lines, every one of the drawing's {len(drawn)} is bought. No tax, no shipping")
    return 0


if __name__ == "__main__":
    sys.exit(main())
