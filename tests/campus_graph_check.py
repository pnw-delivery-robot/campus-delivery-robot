#!/usr/bin/env python3
"""The route graph can be planned over: in one piece, no dead end in a street, every link wide enough for the cart.

    python tools/unity_look/build_all.py && python tests/campus_graph_check.py [--dir <its --out>] [--from <its --work>] [--json out.json]

Written after a council of three who built none of round 6 found the graph in 13 pieces, two links that ended in the middle
of Woodmar Avenue and one through a bollard, while every other check passed (25 Dec 2026). Indoor links are left out: the cart
never goes indoors. Findings:
  street   an end node with one link stands on a street: the walk it was drawn for goes no further;
  piece    a part of the graph no route reaches from the Student Union (listed, limit PIECES);
  post     a link's cart-wide lane (0.94 m, params/cart.yaml) runs into a solid thing or a building outside a door's reach;
  lawn     a link's middle line crosses lawn for over 1 m (the second look at round 6
           found 171st Street's walk cut by 2.8 m of lawn on the photo's unbroken concrete, with every other check passing);
  ledge    within 1 m of a curb ramp, one of the cart's wheel lines along a link meets a step over what the cart climbs, off the
           planned route; `route ledge`: on it (Unity, 27 Dec: the cart stuck at a ramp whose side cut across the walk it serves).
The limits only ever go down. Simulation only.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tools")]
import campus_paths_check as pc  # noqa: E402 - the path is set above
import campus_streets  # noqa: E402 - the path is set above
from campus_ramps_check import outline  # noqa: E402 - the path is set above

HOME = (-52.0, 150.0)            # near the Student Union, where the route starts
LIMIT = {"street": 0, "piece": 4, "post": 0, "lawn": 0, "ledge": 42, "route ledge": 0}   # 4 short walks whose only way on is car park asphalt, with no walk or crossing on the photo
DOOR = 2.5                       # m: a link's end this close to a door may touch the building
END = 0.8                        # m
HALF = 0.47                      # m: half the cart's width
WHEELS = (-0.24, 0.0, 0.24)      # m: the driven wheels' lines and the middle (params/cart.yaml, wheel.track_width 0.482)
STEP = 0.025                     # m between two samples along a wheel line; a step is what rises over four of them


def pieces(nodes, links):
    """[[node ids]] of the parts the links make, largest first."""
    ad = collections.defaultdict(set)
    for a, b in links:
        ad[a].add(b)
        ad[b].add(a)
    seen, out = set(), []
    for a in nodes:
        if a in seen or a not in ad:                         # a node with indoor links only
            continue
        part, todo = [], [a]
        seen.add(a)
        while todo:
            q = todo.pop()
            part.append(q)
            for b in ad[q] - seen:
                seen.add(b)
                todo.append(b)
        out.append(part)
    return sorted(out, key=len, reverse=True), ad


def ends_and_pieces(k, node, parts, ad):
    """Links that stop in a street, and parts of the graph that nothing joins to the Student Union's."""
    g = k.g
    x1, y0 = g.x0 + g.w * pc.M, g.y1 - g.h * pc.M
    street = campus_streets.streets()[0].buffer(-0.5)
    out = []

    def edge(p):                                             # the model ends there, the walk does not
        return min(p[0] - g.x0, x1 - p[0], p[1] - y0, g.y1 - p[1]) < 10

    for n, b in ad.items():
        if len(b) == 1 and not edge(node[n]) and street.contains(shapely.Point(node[n])):
            out.append(("street", *node[n], f"node {n}"))
    home = min(ad, key=lambda n: math.dist(node[n], HOME))
    main_part = next(q for q in parts if home in q)
    for part in parts:
        if part is not main_part and not any(edge(node[n]) for n in part):       # one that runs off the model goes on outside it
            c = min(part, key=lambda n: min(math.dist(node[n], node[m]) for m in main_part))
            out.append(("piece", *node[c], f"{len(part)} nodes: " + ", ".join(f"({node[n][0]:.0f}, {node[n][1]:.0f})" for n in part[:4])))
    return out


def along(pts, step):
    """(distances, x, y, unit directions) every `step` m along a line."""
    P = np.array(pts, float)
    seg = np.hypot(*np.diff(P, axis=0).T)
    s = np.r_[0, np.cumsum(seg)]
    t = np.arange(0, s[-1], step)
    j = np.clip(np.searchsorted(s, t, "right") - 1, 0, len(seg) - 1)
    return t, np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1]), np.diff(P, axis=0)[j] / np.maximum(seg[j], 1e-9)[:, None]


def ledge(k, link, ramps, climbs):
    """The highest step by a curb ramp that a wheel meets along a link (a list of one finding, or none)."""
    t, X, Y, u = along(link["pts"], STEP)
    worst = (climbs, 0.0, 0.0)
    if link["indoor"] or len(t) < 5:
        return []
    for o in WHEELS:
        x, y = X - u[:, 1] * o, Y + u[:, 0] * o
        h, paved = k.sample(k.H, x, y).astype(float), k.sample(k.cls, x, y) >= pc.ROAD
        up = np.abs(h[4:] - h[:-4]) * np.all([paved[i:len(t) - 4 + i] for i in range(5)], 0)
        up *= shapely.dwithin(ramps, shapely.points(x[2:-2], y[2:-2]), 1.0)
        i = int(up.argmax())
        worst = max(worst, (float(up[i]), float(x[i + 2]), float(y[i + 2])))
    if worst[0] <= climbs:
        return []
    kind = "route ledge" if link["route"] else "ledge"
    return [(kind, round(worst[1], 1), round(worst[2], 1), f"{1000 * worst[0]:.0f} mm across a wheel's way beside a ramp" + (f" ({link['name']})" if link["name"] else ""))]


def ledges(k, work):
    """(findings, does the check find 50 mm steps laid over the whole campus on the route?)"""
    ramps = shapely.union_all([outline(r) for r in json.loads((work / "truth.json").read_text())["ground"]["ramps"]])
    climbs = pc.cart_limits()["step_m"]
    found = [f for link in k.links for f in ledge(k, link, ramps, climbs)]
    flat, k.H = k.H, k.H + 0.05 * (np.indices(k.H.shape).sum(0) // 20 % 2)
    planted = any(ledge(k, link, ramps, climbs) for link in k.links if link["route"])
    k.H = flat
    return found, planted


def on_the_line(k, name, pts, doors):
    """Lawn on a link's line, and something solid in the cart's lane along it."""
    t, X, Y, u = along(pts, .1)
    if len(t) <= 5:
        return []
    end, out = float(np.hypot(*np.diff(np.array(pts, float), axis=0).T).sum()), []
    lawn = k.sample(k.cls, X, Y) == pc.LAWN
    run = np.diff(np.flatnonzero(np.diff(np.r_[0, lawn, 0])).reshape(-1, 2), axis=1)
    if len(run) and run.max() > 10:
        i = np.flatnonzero(lawn)[lawn.sum() // 2]
        out.append(("lawn", round(float(X[i]), 1), round(float(Y[i]), 1), f"link {name}: {run.max() * .1:.1f} m of lawn on its line"))
    hit = np.zeros(len(t), bool)
    for o in np.arange(-HALF, HALF + .01, HALF / 4):
        hit |= k.sample(k.S, X - u[:, 1] * o, Y + u[:, 0] * o) != 0
    hit &= (t > END) & (t < end - END)                       # a link that ends at a wall: the cart stops before it
    hit &= np.hypot(X[:, None] - doors[:, 0], Y[:, None] - doors[:, 1]).min(1) > DOOR
    if hit.sum() >= 2:
        i = np.flatnonzero(hit)[hit.sum() // 2]
        out.append(("post", round(float(X[i]), 1), round(float(Y[i]), 1), f"link {name}: something solid in the cart's lane over {hit.sum() * .1:.1f} m"))
    return out


def load(path):
    """({node id: (x, y)}, {(id, id): its line}) of the outdoor links."""
    F = json.loads(path.read_text())["features"]
    node = {f["properties"]["id"]: tuple(f["geometry"]["coordinates"]) for f in F if f["geometry"]["type"] == "Point"}
    links = {}
    for f in F:
        p = f["properties"]
        if f["geometry"]["type"] != "Point" and not p["metadata"].get("indoor"):
            links[tuple(sorted((p["startid"], p["endid"])))] = [q for part in f["geometry"]["coordinates"] for q in part]
    return node, links


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus")
    ap.add_argument("--from", dest="work", type=Path, default=ROOT / "build/campus")
    ap.add_argument("--graph", type=Path, help="default: the build's own (tests/campus_walk_lines_check.py holds the committed one to it)")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    node, links = load(a.graph or a.work / "g.geojson")
    parts, ad = pieces(node, links)
    k = pc.Campus(a.dir, a.work)
    doors = np.array([(d["e"], d["n"]) for d in k.doors])
    out = ends_and_pieces(k, node, parts, ad)
    for (n, m), pts in links.items():
        out += on_the_line(k, f"{n}-{m}", pts, doors)
    found, planted_step = ledges(k, a.work)
    out += found
    # the check finds what it is for: cut a link that holds the graph together
    n = next(n for n, b in ad.items() if len(b) == 1)
    planted = planted_step and len(pieces(node, [l for l in links if n not in l] + [(n, -1)])[0]) > len(parts)
    count = collections.Counter(o[0] for o in out)
    for o in sorted(out):
        print(f"  {o[0]:7s} {o[1]:7.1f}, {o[2]:7.1f}  {o[3]}")
    ok = planted and all(count[q] <= v for q, v in LIMIT.items())
    print(f"[{'PASS' if ok else 'FAIL'}] route graph, {len(links)} outdoor links: " + ", ".join(f"{count[q]} {q} (limit {v})" for q, v in LIMIT.items()))
    if a.json:
        a.json.write_text(json.dumps([dict(zip(("kind", "x", "y", "what"), o)) for o in out], indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
