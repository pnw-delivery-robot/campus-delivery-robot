#!/usr/bin/env python3
"""What is walkway, as one small file for the cart: out of the built campus, on a laptop.

    python tools/unity_look/build_all.py --skip-checks      # the campus (minutes; see its own help)
    python tools/walk_map.py [--truth unity/com.pnw.campus-sim/Campus] [--from build/campus] [--look DIR]
    python tests/walk_maps_check.py                         # does the route fit on it?

Writes cart_navigation/maps/pnw_hammond_walk.npz (cart_navigation/walk_map_file.py says how it is laid out); the cart's program walk_maps
sends it as /walk_map and /walk_map_wide. Do it again whenever the campus or the route graph changes.

A cell is walkway when all of this is true:
  * the campus' own surface map (tools/campus_paint.py, read as tools/campus_surface.py does) calls it pavement; or it is road, and a link of
    the route graph that a trip may use crosses the road there: then a strip CROSSING wide along the link's line, and no more;
  * no step over CLIMBS lies on it, and none that goes down lies within EDGE of it (heights: the ground's levels with its kerb ramps);
  * nothing stands on it: buildings, walls, columns, trunks, lamps, signs, benches, bins, bollards. Parked cars are left out, they move;
  * the cart fits there, and gets there from the route without leaving the walkway.
Which links: the shortest way from the Student Union to Calumet Hall, and the shortest way round each single link of it that has one.

NOT in it: snow, puddles, building works, people, parked cars and bicycles, anything newer than the 2023 photo. Not measured on site.
Simulation inputs only; never driven on.
"""
from __future__ import annotations

import argparse
import heapq
import json
import math
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "cart_navigation")]
import campus_ground  # noqa: E402 - the path is set above
import campus_surface  # noqa: E402 - the path is set above

from cart_navigation.walk_map_file import CELL, WIDER, WalkMaps, fingerprint, save  # noqa: E402 - the path is set above

GRAPH = ROOT / "cart_navigation/graphs/pnw_hammond.geojson"
MAP = ROOT / "cart_navigation/maps/pnw_hammond_walk.npz"
AGAIN = "python tools/unity_look/build_all.py --skip-checks && python tools/walk_map.py"
START, GOAL = "SULB", "Calumet Hall"
PAVEMENT, ROAD, FLUSH = 80, 160, 240                   # grey values of the surface maps (tools/campus_paint.py SURFACE)
AROUND = 15.0                                          # m of map beyond the links: Nav2's costmap reaches 12 m from the cart
CROSSING = 2.0                                         # m: how wide a road is opened. The walks' own width in the campus generator (WALK_WIDTH), and
                                                       # about that of the yellow walking lane on the drive west of the Student Union (2.1 m)
ONTO = 1.0                                             # m: so far a strip runs on past the road's edge, for kerbs that lie askew
CLIMBS = 0.02                                          # m: the highest step the cart crosses, at 0.6 m/s (CLAUDE.md section 6, simulation)
FLAT = 0.003                                           # m: ground lower than this is the road
EDGE = 0.20                                            # m kept from a step down: the kerbs were read off the photo to about 0.2 m (docs/campus-accuracy.md)
ALL, FROM_1, TO_1 = slice(None), slice(1, None), slice(None, -1)
NEXT = (((FROM_1, ALL), (TO_1, ALL)), ((ALL, FROM_1), (ALL, TO_1)), ((FROM_1, FROM_1), (TO_1, TO_1)), ((FROM_1, TO_1), (TO_1, FROM_1)))   # neighbours, corners too
LOW, SLICES = 0.07, 8                                  # m over the walk: from here to the cart's top the things that stand about are cut level


# ---------------------------------------------------------------------- the route graph
def links_of(graph: dict) -> dict[tuple[int, int], dict]:
    """(from node, to node) -> the outdoor links: "m" metres, "line" [(x, y), ...], "kind" """
    out = {}
    for f in graph["features"]:
        p = f["properties"]
        if f["geometry"]["type"] != "Point" and not p["metadata"].get("indoor"):
            line = [tuple(q) for part in f["geometry"]["coordinates"] for q in part]
            out[p["startid"], p["endid"]] = {"m": p["metadata"]["length_m"], "line": line, "kind": p["metadata"]["kind"]}
    return out


def shortest(graph: dict, without: tuple[int, int] | None = None) -> list[tuple[int, int]]:
    """The links of the shortest outdoor way from START to GOAL, in order; none when there is no way. without: a link that is shut, both ways"""
    ends = {f["properties"]["metadata"]["name"]: f["properties"]["id"] for f in graph["features"] if "name" in f["properties"].get("metadata", {})
            and f["geometry"]["type"] == "Point"}
    ways: dict[int, list] = {}
    for (a, b), link in links_of(graph).items():
        if without not in ((a, b), (b, a)):
            ways.setdefault(a, []).append((b, link["m"]))
    queue, done = [(0.0, ends[START], [])], set()
    while queue:
        metres, node, way = heapq.heappop(queue)
        if node == ends[GOAL]:
            return way
        if node not in done:
            done.add(node)
            for to, m in ways.get(node, []):
                heapq.heappush(queue, (metres + m, to, [*way, (node, to)]))
    return []


def line_of(graph: dict, way: list[tuple[int, int]]) -> list[tuple[float, float]]:
    """The links of a way as one line."""
    links, out = links_of(graph), []
    for link in way:
        out += [q for q in links[link]["line"] if not out or math.dist(q, out[-1]) > .01]
    return out


def used_links(graph: dict) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """(the links of the route, the links only a way round uses)"""
    direct = shortest(graph)
    known = {q for a, b in direct for q in ((a, b), (b, a))}
    detours = {(min(q), max(q)) for shut in direct for q in shortest(graph, shut) if q not in known}
    return direct, sorted(detours)


# ---------------------------------------------------------------------- the ground
class Grid:
    """Square cells of CELL m; row 0 is the southernmost."""

    def __init__(self, west: float, south: float, east: float, north: float):
        self.west, self.south = math.floor(west), math.floor(south)
        self.shape = round((math.ceil(north) - self.south) / CELL), round((math.ceil(east) - self.west) / CELL)

    def x(self) -> np.ndarray: return self.west + (np.arange(self.shape[1]) + .5) * CELL
    def y(self) -> np.ndarray: return self.south + (np.arange(self.shape[0]) + .5) * CELL

    def fill(self, outline, img: Image.Image | None = None) -> Image.Image:
        """The cells inside an outline [(x, y), ...], drawn onto img."""
        img = img or Image.new("1", self.shape[::-1], 0)
        ImageDraw.Draw(img).polygon([((x - self.west) / CELL - .5, (y - self.south) / CELL - .5) for x, y in outline], fill=1)
        return img

    def window(self, outline) -> tuple[slice, slice]:
        """The rows and columns round an outline."""
        q = (np.asarray(outline, float) - (self.west, self.south)) / CELL
        lo, hi = np.clip(q.min(0).astype(int) - 1, 0, self.shape[::-1]), np.clip(q.max(0).astype(int) + 2, 0, self.shape[::-1])
        return slice(lo[1], hi[1]), slice(lo[0], hi[0])

    def marked(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """The cells that hold these points."""
        r, c = np.floor((np.asarray(y) - self.south) / CELL).astype(int), np.floor((np.asarray(x) - self.west) / CELL).astype(int)
        on, img = (r >= 0) & (r < self.shape[0]) & (c >= 0) & (c < self.shape[1]), np.zeros(self.shape, bool)
        img[r[on], c[on]] = True
        return img


def surfaces(g: Grid, surface: campus_surface.Surface) -> np.ndarray:
    """What the ground is at every cell, from the sharpest picture that shows it (grey values, 0 lawn)."""
    out, seen = np.zeros(g.shape, np.uint8), np.zeros(g.shape, bool)
    for a, x0, x1, y0, y1 in surface.maps:
        r = np.floor((y1 - g.y()) / (y1 - y0) * a.shape[0]).astype(int)
        c = np.floor((g.x() - x0) / (x1 - x0) * a.shape[1]).astype(int)
        rows, cols = np.flatnonzero((r >= 0) & (r < a.shape[0])), np.flatnonzero((c >= 0) & (c < a.shape[1]))
        here = np.ix_(rows, cols)
        out[here] = np.where(seen[here], out[here], a[np.ix_(r[rows], c[cols])])
        seen[here] = True
    return out


def heights(g: Grid, levels, ground: dict) -> np.ndarray:
    """m: road 0, kerb and walk one kerb higher, kerb ramps in between. The edge lies where tools/campus_ground.py cuts its meshes."""
    res, curb = float(levels["res"]), ground["curb_height_m"]
    rows = (float(levels["y1"]) - g.y()) / res - .5
    cols = (g.x() - float(levels["x0"])) / res - .5
    raised = ndimage.map_coordinates(levels["raised"].astype(np.float32), np.meshgrid(rows, cols, indexing="ij"), order=1, mode="nearest")
    z = np.where(raised >= .5, curb, 0.0).astype(np.float32)
    X, Y = g.x(), g.y()
    for ramp in ground["ramps"] + ground["flares"] + ground["grades"]:
        for k, outline in enumerate(campus_ground.slope_quads(ramp)):       # the slope, then its level top
            win = g.window(outline)
            x, y = np.meshgrid(X[win[1]], Y[win[0]])
            (bx, by), (ux, uy) = ramp["bottom"], ramp["uphill"]
            up = np.full(x.shape, curb) if k else np.clip(((x - bx) * ux + (y - by) * uy) / ramp["length_m"], 0, 1) * curb
            z[win] = np.where(np.asarray(g.fill(outline))[win], np.maximum(z[win], up), z[win]) if x.size else z[win]
    return z


def as_the_ground_lies(kind: np.ndarray, z: np.ndarray) -> np.ndarray:
    """The surfaces, put right where the heights know better. The picture draws a kerb ramp up to 0.6 m out onto the road, where cars drive, and it calls
    a seam at the top of some ramps, a pixel wide, road."""
    out = np.where(np.isin(kind, (ROAD, FLUSH)) & (z > CLIMBS), np.uint8(PAVEMENT), kind)
    return np.where((out == PAVEMENT) & (z < FLAT), np.uint8(ROAD), out)


# ---------------------------------------------------------------------- what stands on it
class Glb:
    """The triangles of named nodes, in campus metres (e, n, up). Only what our own exporters write."""

    def __init__(self, path: Path):
        raw = path.read_bytes()
        n = struct.unpack("<I", raw[12:16])[0]
        self.j, self.blob = json.loads(raw[20:20 + n]), raw[28 + n:]
        self.nodes = {q["name"]: q for q in self.j["nodes"] if "mesh" in q}

    def _numbers(self, i: int, across: int) -> np.ndarray:
        a = self.j["accessors"][i]
        v, kind = self.j["bufferViews"][a["bufferView"]], np.dtype({5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a["componentType"]])
        start, step = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride", kind.itemsize * across)
        return np.ndarray((a["count"], across), kind, self.blob, start, (step, kind.itemsize))

    def triangles(self, name: str) -> np.ndarray:
        q, out = self.nodes[name], []
        if "scale" in q or "matrix" in q:
            raise SystemExit(f"{name} is scaled: tools/walk_map.py does not read that")
        turned = Rotation.from_quat(q.get("rotation", [0, 0, 0, 1]))
        for p in self.j["meshes"][q["mesh"]]["primitives"]:
            v = turned.apply(self._numbers(p["attributes"]["POSITION"], 3)) + q.get("translation", [0, 0, 0])
            out.append(v[self._numbers(p["indices"], 1).ravel()].reshape(-1, 3, 3))
        t = np.concatenate(out)
        return np.stack([-t[..., 0], t[..., 2], t[..., 1]], -1)


def cut_level(t: np.ndarray, z: float) -> tuple[np.ndarray, np.ndarray]:
    """Points no more than half a cell apart where triangles pass through the height z."""
    above = t[..., 2] >= z
    t, above = t[above.any(1) & ~above.all(1)], above[above.any(1) & ~above.all(1)]
    ends = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        share = (z - t[:, a, 2]) / np.where(above[:, a] == above[:, b], 1.0, t[:, b, 2] - t[:, a, 2])
        ends.append(np.where((above[:, a] != above[:, b])[:, None], t[:, a, :2] + share[:, None] * (t[:, b, :2] - t[:, a, :2]), np.nan))
    e = np.stack(ends, 1)
    e = np.take_along_axis(e, np.argsort(np.isnan(e[..., 0]), axis=1, kind="stable")[..., None], 1)
    if not len(e):
        return np.zeros(0), np.zeros(0)
    n = np.ceil(np.hypot(*(e[:, 1] - e[:, 0]).T) / (CELL / 2)).astype(int) + 1
    which = np.repeat(np.arange(len(e)), n)
    along = (np.arange(len(which)) - np.repeat(np.cumsum(n) - n, n)) / np.maximum(np.repeat(n, n) - 1, 1)
    p = e[which, 0] + along[:, None] * (e[which, 1] - e[which, 0])
    return p[:, 0], p[:, 1]


def colliders(built: Path) -> list[np.ndarray]:
    """Triangles of the walls, columns, doors, lamps, planters and so on that the simulator's cart would bump into. Not the ground, not the furniture."""
    man = {k: json.loads((built / f"campus{k}_manifest.json").read_text(encoding="utf-8")) for k in ("", "_buildings", "_landmarks")}
    gone = set(man["_landmarks"]["replaces_nodes"])
    out = []
    for k, m in man.items():
        glb = Glb(built / f"campus{k}.glb")
        names = [q["name"] for q in m["nodes"] if q["collider"] != "none" and q["name"] in glb.nodes and q["name"] not in gone
                 and q.get("group") not in ("Collision", "Furniture", "Buildings")]           # the ground; and what the other layers draw anew
        out += [glb.triangles(n) for n in names]
    return out


def solids(g: Grid, truth: dict, built: Path, curb: float, top: float) -> np.ndarray:
    """Cells on which something stands. curb: height of the walks, top: of the cart, m"""
    img = Image.new("1", g.shape[::-1], 0)
    for b in truth["buildings"]:
        g.fill(b["pts"], img)
    d = ImageDraw.Draw(img)
    for r in truth["roofed_areas"] + truth["courtyards"]:                   # open to walk through
        d.polygon([((x - g.west) / CELL - .5, (y - g.south) / CELL - .5) for x, y in r["pts"]], fill=0)
    for c in truth["clutter"]:
        if "yaw" not in c:                                                  # trunks and columns; the rest is in the props
            a = np.arange(24) * math.pi / 12
            g.fill(np.c_[c["x"] + c["radius"] * np.cos(a), c["y"] + c["radius"] * np.sin(a)], img)
    for q in json.loads((built / "campus_props_manifest.json").read_text(encoding="utf-8"))["nodes"]:
        if q["category"] != "vehicle_car":
            t, a, b = math.radians(q["yaw_deg"]), q["size_x_m"] / 2, q["size_y_m"] / 2
            g.fill([(q["e"] + u * math.cos(t) - v * math.sin(t), q["n"] + u * math.sin(t) + v * math.cos(t))
                    for u, v in ((a, b), (-a, b), (-a, -b), (a, -b))], img)
    out = np.asarray(img).copy()
    for t in colliders(built):
        for z in np.linspace(curb + LOW, curb + top, SLICES):
            out |= g.marked(*cut_level(t, float(z)))
    return out


# ---------------------------------------------------------------------- walkway
def near(mask: np.ndarray, m: float) -> np.ndarray:
    """The cells within m metres of the mask."""
    return ndimage.distance_transform_edt(~mask) * CELL <= m + 1e-6 if mask.any() else mask


def steps(z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(cells on either side of a step the cart does not climb, those of them on the upper side)"""
    both, upper = np.zeros(z.shape, bool), np.zeros(z.shape, bool)
    for a, b in NEXT:
        up = z[a] - z[b]
        both[a] |= abs(up) > CLIMBS
        both[b] |= abs(up) > CLIMBS
        upper[a] |= up > CLIMBS
        upper[b] |= up < -CLIMBS
    return both, upper


def by_a_drop(z: np.ndarray, upper: np.ndarray) -> np.ndarray:
    """The cells within EDGE of a step that goes down from them."""
    if not upper.any():
        return upper
    far, (r, c) = ndimage.distance_transform_edt(~upper, return_indices=True)
    return (far * CELL <= EDGE + 1e-6) & (z >= z[r, c] - CLIMBS)


def sampled(line: list, step: float = CELL) -> np.ndarray:
    """(n, 2) points along a line."""
    p = np.asarray(line, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    t = np.arange(0, s[-1] + step / 2, step)
    return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]


def crossings(g: Grid, kind: np.ndarray, graph: dict, chosen: dict[tuple[int, int], str]) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    """The strips of road that the links cross (cells), the road that stays shut on the wide map too, and a list of the crossings.
    chosen: link -> "route" or "detour" """
    links, points, rows = links_of(graph), [], []
    road = np.isin(kind, (ROAD, FLUSH))
    for link, why in chosen.items():
        p = sampled(links[link]["line"])
        r, c = np.floor((p[:, 1] - g.south) / CELL).astype(int), np.floor((p[:, 0] - g.west) / CELL).astype(int)
        edges = np.flatnonzero(np.diff(np.r_[0, road[r, c], 0]))
        for i, j in zip(edges[::2], edges[1::2]):
            points.append(p[max(0, i - round(ONTO / CELL)):j + round(ONTO / CELL)])
            rows.append({"for": why, "kind": links[link]["kind"], "from": p[i].round(1).tolist(), "to": p[j - 1].round(1).tolist(), "m": round((j - i) * CELL, 1)})
    line = g.marked(*np.vstack(points).T) if points else np.zeros(g.shape, bool)
    return road & near(line, CROSSING / 2), road & ~near(line, CROSSING / 2 + WIDER), rows


def where_the_cart_fits(free: np.ndarray, half: float, lines: list[np.ndarray], g: Grid) -> np.ndarray:
    """free without what is narrower than the cart (half: m) and without what cannot be reached from the lines. Corners are cut a little."""
    k = math.ceil(half / CELL)
    middle = ndimage.distance_transform_edt(free) >= k
    part, _ = ndimage.label(middle, np.ones((3, 3)))
    reached = np.unique(part[near(g.marked(*np.vstack(lines).T), CELL)])
    keep = np.isin(part, reached[reached > 0])
    return near(keep, (k - 1) * CELL)


def widened(walk: np.ndarray, shut: np.ndarray) -> np.ndarray:
    """The walkway with its edge WIDER further out, over lawn or a kerb's top, never onto what is shut (things, both sides of a step, road)."""
    return walk | ndimage.binary_dilation(walk, ndimage.generate_binary_structure(2, 1), iterations=round(WIDER / CELL), mask=~shut)


def make(built: Path, work: Path, graph: dict, cart: dict) -> tuple[WalkMaps, dict]:
    """-> the two maps, and the pictures they were made of (for --look)"""
    truth, levels = json.loads((work / "truth.json").read_text(encoding="utf-8")), np.load(work / "levels.npz")
    direct, detours = used_links(graph)
    chosen = {**dict.fromkeys(direct, "route"), **dict.fromkeys(detours, "detour")}
    lines = [sampled(links_of(graph)[q]["line"]) for q in chosen]
    p = np.vstack(lines)
    g = Grid(p[:, 0].min() - AROUND, p[:, 1].min() - AROUND, p[:, 0].max() + AROUND, p[:, 1].max() + AROUND)
    kind, z = surfaces(g, campus_surface.Surface(work)), heights(g, levels, truth["ground"])
    kind = as_the_ground_lies(kind, z)
    strips, shut, opened = crossings(g, kind, graph, chosen)
    solid = solids(g, truth, built, truth["ground"]["curb_height_m"], cart["envelope"]["height"])
    step, upper = steps(z)
    free = ((kind == PAVEMENT) | strips) & ~solid & ~step & ~by_a_drop(z, upper)
    walk = where_the_cart_fits(free, cart["footprint"]["half_width"], lines, g)
    info = {"west_m": g.west, "south_m": g.south, "crossings": opened, "route_m": round(sum(links_of(graph)[q]["m"] for q in direct), 1), "detour_links": len(detours)}
    return WalkMaps(walk, widened(walk, solid | step | shut), info), {"kind": kind, "z": z, "solid": solid, "lines": lines, "grid": g}


def picture(maps: WalkMaps, made: dict, out: Path) -> None:
    """The map over the surfaces, a pixel a cell, north up, in pieces of 60 m."""
    kind, colours = made["kind"], {0: (90, 125, 70), PAVEMENT: (200, 198, 190), ROAD: (70, 70, 76), FLUSH: (150, 140, 130)}
    im = np.zeros((*kind.shape, 3), np.uint8)
    for v, colour in colours.items():
        im[kind == v] = colour
    im[maps.wide] = im[maps.wide] // 2 + np.array((120, 100, 0), np.uint8)
    im[maps.walk] = im[maps.walk] // 2 + np.array((20, 70, 127), np.uint8)
    im[made["solid"]] = (200, 30, 30)
    im[made["grid"].marked(*np.vstack(made["lines"]).T)] = (255, 255, 255)
    out.mkdir(parents=True, exist_ok=True)
    n = round(60 / CELL)
    for r in range(0, kind.shape[0], n):
        south = made["grid"].south + r * CELL
        Image.fromarray(im[r:r + n][::-1]).save(out / f"walk_map_y{south:+04.0f}.png")


def git(*what: str) -> str:
    return subprocess.run(["git", *what], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def main() -> int:
    ap = argparse.ArgumentParser(description="What is walkway, as one small file for the cart")
    ap.add_argument("--truth", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus", help="build_all.py's --out: the campus' things")
    ap.add_argument("--from", dest="work", type=Path, default=campus_surface.DEFAULT_SHARE, help="build_all.py's --work: the ground")
    ap.add_argument("--out", type=Path, default=MAP)
    ap.add_argument("--look", type=Path, help="also write pictures of it here")
    a = ap.parse_args()
    graph = json.loads(GRAPH.read_text(encoding="utf-8"))
    if json.loads((a.work / "g.geojson").read_text(encoding="utf-8")) != graph:
        raise SystemExit(f"{a.work} was built from another route graph than the committed one: run build_all.py again, or gen_campus.py and commit its graph")
    commit = json.loads((a.truth / "campus_manifest.json").read_text(encoding="utf-8"))["source_commit"]
    maps, made = make(a.truth, a.work, graph, yaml.safe_load((ROOT / "params/cart.yaml").read_text(encoding="utf-8")))
    maps.info.update(campus_commit=commit, campus_inputs=git("rev-parse", f"{commit}:worlds_src"), graph_sha256=fingerprint(GRAPH),
                     made_by="tools/walk_map.py", sources="OpenStreetMap (ODbL), IndianaMap aerial 2023 (CC0), USGS lidar 2018. Simulation inputs, not measured on site")
    save(a.out, maps)
    if a.look:
        picture(maps, made, a.look)
    rows, columns = maps.walk.shape
    print(json.dumps({"file": str(a.out), "kB": round(a.out.stat().st_size / 1000), "cells": rows * columns, "m": [columns * CELL, rows * CELL],
                      "walkway_m2": round(float(maps.walk.sum()) * CELL ** 2), "wide_m2": round(float(maps.wide.sum()) * CELL ** 2), **maps.info}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
