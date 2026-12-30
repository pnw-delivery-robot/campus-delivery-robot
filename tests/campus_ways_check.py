#!/usr/bin/env python3
"""Every painted crossing, blue access aisle and curb ramp of the built campus leads somewhere: a wheelchair can roll on from it.

    python tools/unity_look/build_all.py && python tests/campus_ways_check.py [--dir <its --out> --from <its --work>] [--json out.json]

jih, 27 Dec 2026: "some paints are indications for people to walk on and for the disabled ... use logic". The other checks ask
whether a ramp lies right in its kerb; none asked what it is there for. This one rolls over the built ground (colliders and
surfaces of tests/campus_paths_check.py, 0.1 m cells) and fails when
  crossing  from a painted crosswalk's end no walk is reached;
  aisle     from an accessible stall's blue hatched aisle no walk is reached;
  ramp      a curb ramp has no walk above it, or no pavement at road level before its foot;
  door ramp from the top of a ramp that belongs to a building (the landmarks layer builds it) no walk or road is reached
            past its foot (since 30 Dec 2026: the Student Union's ended in the lawn, and this check looked at curb ramps only).
In a car park a mark may lead to the next one within REACH m: an aisle to a crosswalk or a hatched strip, a crosswalk to an
aisle or a strip. Off the public streets one end of a crosswalk may lie in the car park whose drivers it serves.
"Reached": rolling a CHAIR m wide way on pavement within REACH m, over no step above STEP m, onto ENOUGH m2 of walk that is not
the ramp itself. Not covered: a mark or a ramp the photo shows and the model lacks. Simulation only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
import shapely

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]
import campus_markings as cm  # noqa: E402 - the path is set above
import campus_paths_check as pc  # noqa: E402 - the path is set above
import campus_streets  # noqa: E402 - the path is set above
from campus_ramps_check import outline  # noqa: E402 - the path is set above

CHAIR = 0.8                 # m: ADA 403.5.1 asks 0.915 clear, 0.815 at a narrow place; the cells round it down
STEP = 0.04                 # m over 0.2 m: a 1:12 ramp rises 17 mm there, up to 30 across the cells' corners, a kerb 150; lower lips are campus_graph_check.py's
REACH = 5.0                 # m past the mark's or the ramp's own edge (chosen)
ENOUGH = 2.0                # m2 of walk (chosen: a landing alone, 1.5 x 1.2 m, is less)
# 3 aisles stand at a kerb where the photo shows neither a ramp nor a walk (log/BLOCKERS.md, to look at on campus): the limit
# may go down, never up
LIMIT = {"crossing": 0, "aisle": 2, "ramp": 0, "door ramp": 0}


class Ways:
    def __init__(self, k: pc.Campus, ramps, doors=()):
        self.g = k.g
        solid = k.S.copy()                                      # a ramp's own slope crosses the levels the solids are cut at
        for d in doors:
            solid[self.mask(d["outline"].buffer(-0.15).exterior.coords)] = 0
        square = np.ones((3, 3), np.uint8)
        flat = cv2.dilate(k.H, square) - cv2.erode(k.H, square) <= STEP
        free = ((k.cls != pc.LAWN) & flat & (solid == 0)).astype(np.uint8)
        n = round(CHAIR / pc.M)
        self.chair = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
        self.free = cv2.erode(free, self.chair)
        self.road = (k.cls != pc.LAWN) & (k.H < 0.03)            # paint has no class of its own
        self.walk = k.cls > pc.ROAD
        for r in ramps:
            on = self.mask(outline(r).exterior.coords)
            self.walk[on] = self.road[on] = False
        for d in doors:
            on = self.mask(d["outline"].buffer(0.3).exterior.coords)
            self.walk[on] = self.road[on] = False

    def mask(self, ring):
        img = np.zeros((self.g.h, self.g.w), np.uint8)
        cv2.fillPoly(img, [self.g.px(np.array(ring, float))], 1, shift=4)
        return img > 0

    def reached(self, ring, start=None):
        """(m2 of walk, m2 of road) a chair rolls onto from anywhere in the ring (or in `start`, a part of it)."""
        P = np.array(ring, float)
        (e0, n0), (e1, n1) = P.min(0) - REACH, P.max(0) + REACH
        r0, c0 = (int(v) for v in self.g.rc(np.array(e0), np.array(n1)))
        r1, c1 = (int(v) for v in self.g.rc(np.array(e1), np.array(n0)))
        win = np.s_[max(0, r0):r1 + 1, max(0, c0):c1 + 1]
        _, part = cv2.connectedComponents(self.free[win], connectivity=4)
        mine = np.setdiff1d(part[self.mask(start or ring)[win]], 0)
        on = cv2.dilate(np.isin(part, mine).astype(np.uint8), self.chair) > 0         # the ground under the chair, not its middle's way
        return (on & self.walk[win]).sum() * pc.M ** 2, (on & self.road[win]).sum() * pc.M ** 2


def box(p, q, half):
    """A box over the last and the next 0.6 m of a crossing that comes from p and ends at q."""
    L = math.dist(p, q)
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    return [(q[0] + dx * a - dy * s, q[1] + dy * a + dx * s) for a, s in ((-.6, -half), (.6, -half), (.6, half), (-.6, half))]


def door_ramps(manifest):
    """The ramps the landmarks build, their touching pieces as one: outline, the highest piece's outline, foot, building part."""
    pieces = []
    for r in manifest["ramps"]:
        a, b = np.array(r["top"]), np.array(r["foot"])
        pieces.append((shapely.LineString([a[:2], b[:2]]).buffer(r["width_m"] / 2, cap_style="flat"), a, b, r["part"]))
    out = []
    for whole in shapely.get_parts(shapely.union_all([p[0].buffer(0.25) for p in pieces])):
        mine = [p for p in pieces if whole.intersects(p[0].centroid)]
        top = max(mine, key=lambda p: p[1][2] + p[2][2])
        foot = min(mine, key=lambda p: p[2][2])[2]
        out.append({"outline": whole.buffer(-0.25, join_style="mitre"), "top": top[0], "foot": foot[:2], "part": top[3]})
    return out


def findings(ways, markings, ramps, doors=()):
    """[(kind, x, y, what)]"""
    crossings = [e for e in markings if e["kind"] == "crosswalk"]
    hatched = [(e["colour"], shapely.Polygon(e["pts"])) for e in markings if e["kind"] == "hatch"]
    aisles = [h for c, h in hatched if c == "blue"]
    strips = [h for c, h in hatched if c != "blue"]              # walking strips, islands, row ends without parking
    bars = [shapely.LineString(e["pts"]).buffer(e["width_m"] / 2, cap_style="flat") for e in crossings]

    def leads(ring, onto):
        zone = shapely.Polygon(ring)
        return ways.reached(ring)[0] >= ENOUGH or any(h.distance(zone) < REACH for h in onto)

    out = crossing_faults(crossings, lambda ring: leads(ring, aisles + strips))
    out += [("aisle", *np.mean(e["pts"][:-1], 0), f"no walk to roll onto from '{e['name']}'") for e in markings
            if e["kind"] == "hatch" and e["colour"] == "blue" and not leads(e["pts"], strips + bars)]
    for r in ramps:
        walk, road = ways.reached(outline(r).exterior.coords)
        if min(walk, road) < ENOUGH:
            out.append(("ramp", *r["bottom"], f"no {'walk above' if walk < ENOUGH else 'pavement before'} it ({r.get('name', r['kind'])})"))
    for d in doors:
        walk, road = ways.reached(d["outline"].exterior.coords, d["top"].exterior.coords)
        if walk + road < ENOUGH:
            out.append(("door ramp", *d["foot"], f"no walk to roll onto past its foot ({d['part']})"))
    return [(kind, round(float(x), 1), round(float(y), 1), what) for kind, x, y, what in out]


def crossing_faults(crossings, leads):
    """The crosswalk ends that lead nowhere, but for one where another crossing goes on and one out in a car park."""
    out, street = [], campus_streets.streets()[0]
    ends = [q for e in crossings for q in (e["pts"][0], e["pts"][-1])]
    for e in crossings:
        P = e["pts"]
        good = [leads(box(p, q, e["width_m"] / 2)) for p, q in ((P[1], P[0]), (P[-2], P[-1]))]
        for q, ok in zip((P[0], P[-1]), good):
            goes_on = sum(math.dist(q, t) < 1.5 for t in ends) > 1
            in_car_park = any(good) and street.distance(shapely.Point(q)) > 2.5
            if not (ok or goes_on or in_car_park):
                out.append(("crossing", *q, f"no walk to roll onto at this end of '{e['name']}'"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus")
    ap.add_argument("--from", dest="work", type=Path, default=ROOT / "build/campus")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    ramps = json.loads((a.work / "truth.json").read_text())["ground"]["ramps"]
    markings = cm.load()["markings"]
    k = pc.Campus(a.dir, a.work)
    doors = door_ramps(json.loads((a.dir / "campus_landmarks_manifest.json").read_text()))
    ways = Ways(k, ramps, doors)
    found = findings(ways, markings, ramps, doors)
    # the check finds what it is for: with a kerb's step along every walk's edge nothing leads anywhere
    k.H = k.H + 0.15 * ways.walk
    planted = findings(Ways(k, ramps, doors), markings, ramps, doors)
    count = {kind: sum(f[0] == kind for f in found) for kind in LIMIT}
    blind = [kind for kind in LIMIT if not any(f[0] == kind for f in planted)]
    for f in sorted(found):
        print(f"  {f[0]:9s} {f[1]:7.1f}, {f[2]:7.1f}  {f[3]}")
    ok = not blind and all(count[kind] <= LIMIT[kind] for kind in LIMIT)
    print(f"[{'PASS' if ok else 'FAIL'}] crossings, access aisles and ramps lead somewhere: "
          + ", ".join(f"{count[kind]} {kind} (limit {LIMIT[kind]})" for kind in LIMIT) + f"; {len(doors)} door ramps"
          + (f"; the planted fault was not found for {', '.join(blind)}" if blind else ""))
    if a.json:
        a.json.write_text(json.dumps([dict(zip(("kind", "x", "y", "what"), f)) for f in found], indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
