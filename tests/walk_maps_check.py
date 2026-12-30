#!/usr/bin/env python3
"""Does the route fit on the walk map that the cart carries? No ROS, no simulator; a few seconds.

    python tests/walk_maps_check.py [--json out.json]                                       # the committed file against the committed route graph
    python tests/walk_maps_check.py --truth <build_all.py --out> --from <its --work>        # and against the built campus as well

FAILS when the file is damaged or was made from another route graph than the committed one, when the cart with the planner's margin beside it
(params/cart.yaml, cart_navigation/settings.py MARGIN) does not fit somewhere along the route and the place is not in KNOWN, or when the wide map
is not the walk with its edge at most WIDER further out. With the built campus also when a walkway cell is not pavement, two neighbouring
ones lie on either side of a step the cart does not climb (measured on the simulator's collision mesh, not on the heights the map was made of),
something stands on one, or one is at road level away from the crossings the file lists.
LISTS how wide the walkway is at every metre, the narrowest places, how far that is from the even band the simulators drive on, and what a
wrong edge or line would do. Snow, building works and parked things are not in the map. Simulation inputs only: nobody has measured the walk.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "cart_navigation")]
import walk_map as wm  # noqa: E402 - the path is set above

from cart_navigation.settings import MARGIN  # noqa: E402 - the path is set above
from cart_navigation.route_graph import line_of  # noqa: E402 - the path is set above
from cart_navigation.walk_map_file import CELL, WIDER, WalkMaps, load  # noqa: E402 - the path is set above

# Metres along the route, from and to, of places where the cart does not fit and that people have to look at on site. Only ever fewer. None since campus round 7:
# the one there was, a corner of the paving before Calumet Hall at 305 m, went when that paving was drawn anew. It is a guess now as it was then.
KNOWN: list[tuple[float, float]] = []
STEP = 0.1                                             # m between two places of the cart along the route
BESIDE = 1.5                                           # m off the route's line within which a way for the cart is looked for
FARTHEST = 6.0                                         # m to either side that a width is looked for
EVEN = (2.4, 2.7, 3.0)                                 # m: the even band the simulators drive on (exam/guesses.yaml walk.width: low, typical, high)
ERRORS = (0.2, 0.3, 0.5, 1.0)                          # m: kerbs read off the photo; walk lines on the route; lines elsewhere; edges far from
                                                       # the route. From docs/campus-accuracy.md and tests/campus_walk_lines_check.py


class Map:
    """One of the two maps with its place in the campus."""

    def __init__(self, free: np.ndarray, info: dict):
        self.free, self.west, self.south = free, info["west_m"], info["south_m"]

    def at(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        r, c = np.floor((y - self.south) / CELL).astype(int), np.floor((x - self.west) / CELL).astype(int)
        on = (r >= 0) & (r < self.free.shape[0]) & (c >= 0) & (c < self.free.shape[1])
        out = np.zeros(np.shape(x), bool)
        out[on] = self.free[r[on], c[on]]
        return out


def poses(line: list) -> np.ndarray:
    """(n, 4): metres along, x, y, heading, every STEP m of every leg; a corner has the headings of both its legs."""
    out, s = [], 0.0
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        m = math.hypot(x1 - x0, y1 - y0)
        t = np.append(np.arange(0, m, STEP), m)
        out.append(np.c_[s + t, x0 + (x1 - x0) * t / m, y0 + (y1 - y0) * t / m, np.full(len(t), math.atan2(y1 - y0, x1 - x0))])
        s += m
    return np.vstack(out)


def covered(m: Map, p: np.ndarray, x: tuple[float, float], half: float, aside: float = 0.0) -> np.ndarray:
    """Which share of a cart-shaped rectangle is walkway, at every pose. x: its rear and front, half: its half width, aside: it stands that far to the left"""
    u, v = np.meshgrid(np.linspace(*x, 32), np.linspace(-half, half, 36) + aside)
    c, s = np.cos(p[:, 3])[:, None], np.sin(p[:, 3])[:, None]
    return m.at(p[:, 1, None] + c * u.ravel() - s * v.ravel(), p[:, 2, None] + s * u.ravel() + c * v.ravel()).mean(1)


def widths(m: Map, p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """m of walkway to the left and to the right of the line, square to it, at every pose"""
    t = np.arange(0, FARTHEST, CELL / 2)
    out = []
    for side in (1, -1):
        free = m.at(p[:, 1, None] - side * np.sin(p[:, 3])[:, None] * t, p[:, 2, None] + side * np.cos(p[:, 3])[:, None] * t)
        out.append(np.where(free.all(1), FARTHEST, (~free).argmax(1) * CELL / 2))
    return out[0], out[1]


def stretches(p: np.ndarray, bad: np.ndarray, gap: float = 1.0) -> list[list[float]]:
    """[from, to] in metres along the route where `bad`; stretches less than `gap` m apart are one"""
    out: list[list[float]] = []
    for s in p[bad, 0]:
        if out and s - out[-1][1] <= gap:
            out[-1][1] = round(float(s), 1)
        else:
            out.append([round(float(s), 1)] * 2)
    return out


def where(p: np.ndarray, s: float) -> list[float]:
    return p[np.abs(p[:, 0] - s).argmin(), 1:3].round(1).tolist()


def narrowest(p: np.ndarray, wide: np.ndarray, n: int = 8) -> list[dict]:
    """The n narrowest places, 5 m apart at least."""
    out: list[dict] = []
    for i in np.argsort(wide, kind="stable"):
        if len(out) == n:
            break
        if all(abs(p[i, 0] - q["at_m"]) >= 5 for q in out):
            out.append({"at_m": round(float(p[i, 0]), 1), "place": where(p, p[i, 0]), "width_m": round(float(wide[i]), 2)})
    return out


def along_the_route(maps: WalkMaps, graph: dict, cart: dict) -> dict:
    foot, m = cart["footprint"], Map(maps.walk, maps.info)
    p = poses(line_of(graph, wm.shortest(graph)))
    ends, half = (foot["x_min"], foot["x_max"]), foot["half_width"]
    fits = covered(m, p, ends, half + MARGIN)
    left, right = widths(m, p)
    wide = left + right
    bad = stretches(p, fits < 1)
    metre = [{"m": k, "left": round(float(left[i].min()), 2), "right": round(float(right[i].min()), 2)}
             for k in range(math.ceil(p[-1, 0])) for i in [np.flatnonzero((p[:, 0] >= k) & (p[:, 0] < k + 1))]]
    error = {}
    for e in ERRORS:                                       # the map or the line lies e m beside the real walk, to either side
        off = np.minimum(covered(m, p, ends, half, e), covered(m, p, ends, half, -e)) < 1
        error[str(e)] = {"m_of_route_where_the_bare_cart_leaves_the_walkway": round(float(off.mean() * p[-1, 0]), 1), "stretches": stretches(p, off)[:12]}
    inside = (p[:, 0] > 1) & (p[:, 0] < p[-1, 0] - 1)
    return {"route_m": round(float(p[-1, 0]), 1), "needs_m": round(2 * (half + MARGIN), 3),
            "does_not_fit": [{"from_m": a, "to_m": b, "place": where(p, (a + b) / 2), "share_of_the_outline_free": round(float(fits[(p[:, 0] >= a) & (p[:, 0] <= b)].min()), 3),
                              "known": any(a >= u and b <= v for u, v in KNOWN)} for a, b in bad],
            "a_way_within_reach_of_the_line_all_along": way_beside(m, line_of(graph, wm.shortest(graph)), half + MARGIN),
            "bare_cart_does_not_fit": stretches(p, covered(m, p, ends, half) < 1),
            "width_m": {q: round(float(np.percentile(wide[inside], k)), 2) for q, k in (("least", 0), ("5 %", 5), ("half", 50), ("95 %", 95))},
            "narrowest": narrowest(p, np.where(inside, wide, np.inf)), "every_metre": metre,
            "even_band": {f"{w} m": {"map_wider_m": round(float((np.minimum(left, right)[inside] > w / 2 + CELL).mean() * p[-1, 0]), 1),
                                     "map_narrower_m": round(float((np.minimum(left, right)[inside] < w / 2 - CELL).mean() * p[-1, 0]), 1)} for w in EVEN},
            "if_the_map_is_off_by_m": error}


def way_beside(m: Map, line: list, half: float) -> bool:
    """Can the cart get from one end of a line to the other on the walkway, no more than BESIDE m off the line? As a disc of radius half: it says nothing about turning."""
    g = wm.Grid(m.west, m.south, m.west + m.free.shape[1] * CELL, m.south + m.free.shape[0] * CELL)
    win = g.window([(x + a, y + b) for x, y in line for a in (-BESIDE, BESIDE) for b in (-BESIDE, BESIDE)])
    p = wm.sampled(line)
    on = wm.near(g.marked(*p.T)[win], BESIDE)
    part, _ = ndimage.label((ndimage.distance_transform_edt(m.free[win]) * CELL >= half) & on, np.ones((3, 3)))
    ends = [set(np.unique(part[wm.near(g.marked(*q[None].T)[win], 1.0)])) - {0} for q in (p[0], p[-1])]
    return bool(ends[0] & ends[1])


def detours(maps: WalkMaps, graph: dict, cart: dict) -> list[dict]:
    """The links that only a way round uses, on whose line the cart with the margin does not fit."""
    m, foot, out = Map(maps.walk, maps.info), cart["footprint"], []
    for link in wm.used_links(graph)[1]:
        line = wm.links_of(graph)[link]["line"]
        p = poses(line)
        bad = covered(m, p, (foot["x_min"], foot["x_max"]), foot["half_width"] + MARGIN) < 1
        if bad.any():
            out.append({"link": link, "m": round(float(p[-1, 0]), 1), "stretches": stretches(p, bad), "place": where(p, float(p[bad, 0].mean())),
                        "but_there_is_a_way_beside_the_line": way_beside(m, line, foot["half_width"] + MARGIN)})
    return out


def wide_is_the_walk_plus(maps: WalkMaps) -> bool:
    return bool(maps.wide[maps.walk].all() and wm.near(maps.walk, WIDER + CELL / 2)[maps.wide].all())


# ---------------------------------------------------------------------- against the built campus
def mesh_heights(g: wm.Grid, glb: wm.Glb) -> np.ndarray:
    """m: the top of the ground the simulator's wheels roll on, at the middle of every cell. Read from its triangles; the road is 0."""
    names = [n for n in glb.nodes if n == "collision_raised_ground" or n.startswith("collision_ground_")]
    t = np.concatenate([glb.triangles(n) for n in names])
    normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    t, normal = t[np.abs(normal[:, 2]) > 1e-9], normal[np.abs(normal[:, 2]) > 1e-9]
    z, X, Y = np.zeros(g.shape, np.float32), g.x(), g.y()
    for q, n in zip(t, normal):
        lo, hi = (q[:, :2].min(0) - (g.west, g.south)) / CELL - .5, (q[:, :2].max(0) - (g.west, g.south)) / CELL - .5
        c0, c1, r0, r1 = max(math.ceil(lo[0]), 0), min(math.floor(hi[0]) + 1, g.shape[1]), max(math.ceil(lo[1]), 0), min(math.floor(hi[1]) + 1, g.shape[0])
        if c0 >= c1 or r0 >= r1:
            continue
        x, y = np.meshgrid(X[c0:c1], Y[r0:r1])
        inside = np.ones(x.shape, bool)
        for a, b in ((0, 1), (1, 2), (2, 0)):
            inside &= ((q[b, 0] - q[a, 0]) * (y - q[a, 1]) - (q[b, 1] - q[a, 1]) * (x - q[a, 0])) * np.sign(n[2]) >= -1e-9
        up = q[0, 2] - (n[0] * (x - q[0, 0]) + n[1] * (y - q[0, 1])) / n[2]
        z[r0:r1, c0:c1] = np.where(inside, np.maximum(z[r0:r1, c0:c1], up), z[r0:r1, c0:c1])
    return z


def places(g: wm.Grid, bad: np.ndarray, n: int = 10) -> list[list[float]]:
    """[x, y, cells] of the largest patches."""
    lab, k = ndimage.label(bad, np.ones((3, 3)))
    size = np.bincount(lab.ravel(), minlength=k + 1)[1:]
    return [[round(float(g.west + (c + .5) * CELL), 1), round(float(g.south + (r + .5) * CELL), 1), int(size[i])]
            for i in np.argsort(-size)[:n] for r, c in [ndimage.center_of_mass(lab == i + 1)]]


def against_the_campus(maps: WalkMaps, built: Path, work: Path, cart: dict) -> dict:
    info = maps.info
    g = wm.Grid(info["west_m"], info["south_m"], info["west_m"] + info["columns"] * CELL, info["south_m"] + info["rows"] * CELL)
    truth = json.loads((work / "truth.json").read_text(encoding="utf-8"))
    kind, z = wm.surfaces(g, wm.campus_surface.Surface(work)), mesh_heights(g, wm.Glb(built / "campus.glb"))
    solid = wm.solids(g, truth, built, truth["ground"]["curb_height_m"], cart["envelope"]["height"])
    ends = [wm.sampled([c["from"], c["to"]]) for c in info["crossings"]]
    crossing = wm.near(g.marked(*np.vstack(ends).T), wm.CROSSING / 2 + wm.ONTO + CELL)
    road = ndimage.binary_erosion(z < 1e-3)                # by the height alone: the picture draws kerb ramps out onto the road. Not its outermost cell,
    #                                                        where the mesh and the heights the map was made of may differ by one
    out: dict = {"campus_commit": json.loads((built / "campus_manifest.json").read_text(encoding="utf-8"))["source_commit"]}
    for name, free in (("walk_map", maps.walk), ("walk_map_wide", maps.wide)):
        kerb = np.zeros(free.shape, bool)
        for a, b in wm.NEXT:
            kerb[a] |= free[a] & free[b] & (np.abs(z[a] - z[b]) > wm.CLIMBS)
        rules = {"over_a_step": kerb, "road_away_from_a_crossing": free & road & ~crossing, "something_stands_there": free & solid}
        if name == "walk_map":
            rules["lawn"] = free & (kind == 0)
        out[name] = {k: {"cells": int(v.sum()), "places": places(g, v)} for k, v in rules.items()}
    return out


def git(*what: str) -> str:
    return subprocess.run(["git", *what], cwd=ROOT, capture_output=True, text=True, check=False).stdout.strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--map", type=Path, default=wm.MAP)
    ap.add_argument("--graph", type=Path, default=wm.GRAPH)
    ap.add_argument("--truth", type=Path)
    ap.add_argument("--from", dest="work", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    if bool(a.truth) != bool(a.work):
        ap.error("--truth and --from go together")
    try:
        maps = load(a.map, a.graph)
    except ValueError as e:
        print(f"[FAIL] {e}\nMake it again and commit it:\n  {wm.AGAIN}", file=sys.stderr)
        return 1
    graph, cart = json.loads(a.graph.read_text(encoding="utf-8")), yaml.safe_load((ROOT / "params/cart.yaml").read_text(encoding="utf-8"))
    out = {"simulation_only": True, "map": {k: v for k, v in maps.info.items() if k != "crossings"}, "crossings": maps.info["crossings"],
           "route": along_the_route(maps, graph, cart), "detours_that_do_not_fit": detours(maps, graph, cart), "wide_is_the_walk_plus_a_little": wide_is_the_walk_plus(maps)}
    failed = [f"the cart does not fit from {q['from_m']} to {q['to_m']} m, at {q['place']}" for q in out["route"]["does_not_fit"] if not q["known"]]
    failed += [] if out["route"]["a_way_within_reach_of_the_line_all_along"] else ["there is no way for the cart along the route"]
    failed += [] if out["wide_is_the_walk_plus_a_little"] else ["/walk_map_wide is not the walk with its edge a little further out"]
    if a.truth:
        out["campus"] = against_the_campus(maps, a.truth, a.work, cart)
        failed += [f"{name}: {v['cells']} cells {rule.replace('_', ' ')}, at {v['places'][:3]}" for name in ("walk_map", "walk_map_wide")
                   for rule, v in out["campus"][name].items() if v["cells"]]
    out["passed"] = not failed
    if a.json:
        a.json.write_text(json.dumps(out, indent=1))
    show = {**out, "route": {k: v for k, v in out["route"].items() if k != "every_metre"}}
    print(json.dumps(show, indent=1))
    print("\n".join([f"[FAIL] {f}" for f in failed] or [f"[PASS] the cart and its margin fit on the walk map along the {out['route']['route_m']} m route; places in KNOWN where they do not: {len(KNOWN)}"]), file=sys.stderr)
    if git("rev-parse", "HEAD:worlds_src") != maps.info["campus_inputs"]:
        print(f"Note: worlds_src/ has changed since the map was made ({maps.info['campus_commit'][:7]}); the route graph has not. To be sure: {wm.AGAIN}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
