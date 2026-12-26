#!/usr/bin/env python3
"""The painted markings: on the car surface, in the sizes and colours of the rule book, where the photo shows paint.

    python tools/unity_look/build_all.py && python tests/campus_markings_check.py [--dir <its --out>] [--no-photo]

Holds worlds_src/pnw_hammond_markings.yaml against the built ground layer (campus_ground.glb) and against numbers of its
own from the MUTCD, 11th edition, part 3 (https://mutcd.fhwa.dot.gov/pdfs/11th_Edition/part3.pdf):
  1 every entry names a source of the file, a kind and a colour its kind may have (3A.03, 3B.27: a line between opposing
    directions that is double or a two-way turn lane's is yellow; stop lines, crosswalks, arrows and words are white);
  2 what is drawn: each entry lies on the car surface: the model has its paint, in its colour, and what a kerb cuts off is
    within 0.6 m of the pavement. Where the model's kerb is not where the photo's is, `model_differs` in the file names
    the entry and says what the photo shows; those are counted, not passed over in silence;
  3 drawn widths, measured across the paint in the model: lines 4 to 6 in, stop lines 12 to 24 in, crosswalks at least
    6 ft wide (or `as_is` gives the photo's own width) with lines 6 to 24 in and bars 12 to 24 in, 12 to 60 in apart and at most 2.5 bars; dashes no longer than
    their gap's three fold;
  4 both ends of a crosswalk are within 2.2 m of a walk, a curb ramp, a raised island or the next crosswalk, or its
    `ends` says what the photo shows there (a car park's aisle);
  5 no paint lies over a walk, ramp, plaza or curb, and none is there that no list has;
  6 the photo shows it: the entry is brighter than the asphalt round it, or it carries a `note` that says why not.
Then ten planted faults, each of which must be found. It cannot tell a marking missed in the survey. Simulation only.
"""
from __future__ import annotations

import argparse
import copy
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]
import campus_markings as cm  # noqa: E402
from unity_look_ground_check import Glb, to_campus  # noqa: E402

IN, FT = 0.0254, 0.3048
EPS = 0.015                                     # m: the model's paint is stored to about a centimetre
WHITE_ONLY = {"stop", "crosswalk", "arrow", "word"}
ON_CAR, TRIM, JOIN = 0.60, 0.6, 2.2                  # a ramp's foot can lie 2 m back from where the paint ends
SEEN = 4.5                                      # of 255 steps brighter than the asphalt beside it: the faintest entry without a
                                                # note reads 4.9; six bare streets read -1.7 to 3.3 (25 Dec 2026)
CAR = {"ground_roads", "ground_car_parks", "ground_pads"}
FOOT = {"ground_walks", "ground_plazas", "ground_ramps", "ground_curbs"}


class Ground:
    """The built ground layer's triangles from above, as areas."""

    def __init__(self, path: Path):
        g = Glb(path)
        parts = {}
        for n in g.g.nodes:
            if n.mesh is None or not (n.name in CAR | FOOT or n.name.startswith("ground_paint")):
                continue
            for P, _, _, mat in g.tris(n.mesh):
                T = to_campus(P)[..., :2]
                a = (T[:, 1] - T[:, 0]), (T[:, 2] - T[:, 0])
                T = T[np.abs(a[0][:, 0] * a[1][:, 1] - a[0][:, 1] * a[1][:, 0]) > 1e-8]
                key = n.name
                if n.name.startswith("ground_paint"):
                    key = next(c for c in cm.COLOURS if c in g.g.materials[mat].name)
                parts.setdefault(key, []).append(T)
        area = lambda T: shapely.polygons(np.concatenate([T, T[:, :1]], 1))
        self.tri = {k: area(np.concatenate(v)) for k, v in parts.items()}
        self.tree = {k: shapely.STRtree(v) for k, v in self.tri.items()}

    def near(self, key, geom, pad=0.0):
        """The part of a surface near geom, as one area."""
        if key not in self.tree:
            return Polygon()
        i = self.tree[key].query(geom.buffer(pad) if pad else geom, predicate="intersects")
        return shapely.union_all(self.tri[key][i], grid_size=1e-4) if len(i) else Polygon()

    def dist(self, keys, p):
        d = [shapely.distance(self.tri[k][self.tree[k].nearest(p)], p) for k in keys if k in self.tree]
        return min(d) if d else 1e9


def ruler(paint, pts, off=0.0, every=2.0):
    """Width of the paint across a line at places along it: the painted pieces of a 3 m chord nearest its middle."""
    ln = LineString(pts)
    if off:
        ln = ln.offset_curve(off, join_style="mitre")
    out = []
    for s in np.arange(0.4, ln.length - 0.3, every if ln.length > 3 * every else max(0.3, ln.length / 5)):
        p, q = (np.array(ln.interpolate(k).coords[0]) for k in (s, min(s + 0.05, ln.length)))
        u = (q - p) / max(math.dist(p, q), 1e-9)
        n = np.array([-u[1], u[0]])
        hit = [g for g in shapely.get_parts(shapely.intersection(LineString([p - n * 1.5, p + n * 1.5]), paint)) if g.length > 0.01]
        hit = [g for g in hit if g.distance(Point(*p)) < 0.03]
        if hit:
            out.append(sum(g.length for g in hit))
    return float(np.median(out)) if out else None


def rules(e, sources):
    """What the entry itself says against the rule book: a list of faults."""
    bad, k, c = [], e.get("kind"), e.get("colour")
    if e.get("source") not in sources:
        bad.append(f"source {e.get('source')!r} is not one of the file's")
    if c not in cm.COLOURS:
        bad.append(f"colour {c!r}")
    if k in WHITE_ONLY and c != "white":
        bad.append(f"a {k} is white, not {c}")
    if k == "line" and e.get("style") in ("double", "twltl") and c != "yellow":
        bad.append("a line between opposing directions is yellow")
    if c == "blue" and not (k == "hatch" or (k in ("line", "stalls") and "accessible" in e["name"])):
        bad.append("blue is for accessible bays and their aisles")
    if k == "line" and e.get("style") in ("broken", "dotted") and e["dash_m"] > 3 * e["gap_m"]:
        bad.append("dashes without gaps")
    if k == "crosswalk":
        if e["width_m"] < 6 * FT - EPS and not e.get("as_is"):
            bad.append(f"crosswalk {e['width_m']} m wide, under 6 ft")
        if "bar_m" in e:
            gap = e["pitch_m"] - e["bar_m"]
            if not (12 * IN - EPS <= gap <= 60 * IN + EPS) or (e["style"] == "bars" and gap > 2.5 * e["bar_m"] + 0.03):
                bad.append(f"bars {gap:.2f} m apart")
    return bad


def widths(e, g, paint):
    """The drawn paint measured across: a list of faults."""
    def hold(what, w, lo, hi):
        return [] if w is None or lo - EPS <= w <= hi + EPS else [f"{what} drawn {w:.2f} m wide, rule {lo:.2f} to {hi:.2f}"]
    k = e["kind"]
    if k == "line":
        offs = (-cm.DOUBLE / 2, cm.DOUBLE / 2) if e["style"] in ("double", "twltl") else (0.0,)
        return [b for o in offs for b in hold("line", ruler(paint, e["pts"], o, 0.7 if "dash_m" in e else 2.0), 4 * IN, 6 * IN)]
    if k == "stop":
        return hold("stop line", ruler(paint, e["pts"]), 12 * IN, 24 * IN)
    if k == "stalls":
        r = []
        for c, n in cm.stall_places(e)[:3]:
            L = e.get("left_m") or -e.get("right_m")
            r.append(ruler(paint, [(c[0] + n[0] * 0.5 * L, c[1] + n[1] * 0.5 * L), (c[0] + n[0] * 0.9 * L, c[1] + n[1] * 0.9 * L)]))
        r = [q for q in r if q]
        return hold("stall line", float(np.median(r)) if r else None, 4 * IN, 6 * IN)
    if k == "crosswalk":
        bad, W = [], e["width_m"]
        a, b = np.array(e["pts"][0]), np.array(e["pts"][1])
        u = (b - a) / math.dist(a, b)
        n = np.array([-u[1], u[0]])
        if e["style"] in ("transverse",):
            for s in (-1, 1):
                bad += hold("crosswalk line", ruler(paint, e["pts"], s * (W - cm.CROSS_LINE) / 2), 6 * IN, 24 * IN)
        else:
            m = [ruler(paint, [a + u * s - n * W * 0.3, a + u * s + n * W * 0.3]) for s in cm.bar_places(e)]
            m = [q for q in m if q]
            bad += hold("crosswalk bar", float(np.median(m)) if m else None, 12 * IN, 24 * IN)
        return bad
    return []


def seen(e, g, ph):
    """How much brighter than the asphalt 0.3 to 0.7 m beside it the entry's paint is on the photo."""
    rng = np.random.default_rng(0)

    def pts(a, n=1500):
        a = shapely.get_parts(a)
        t = shapely.constrained_delaunay_triangles(a) if hasattr(shapely, "constrained_delaunay_triangles") else a
        t = shapely.get_parts(t)
        ar = shapely.area(t)
        c = np.stack([shapely.get_coordinates(q)[:3] for q in t[ar > 1e-6]])
        i = rng.choice(len(c), n, p=ar[ar > 1e-6] / ar[ar > 1e-6].sum())
        r = rng.random((n, 2))
        r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
        return c[i, 0] + (c[i, 1] - c[i, 0]) * r[:, :1] + (c[i, 2] - c[i, 0]) * r[:, 1:]
    ring = shapely.difference(g.buffer(0.6), g.buffer(0.25))
    if ring.is_empty:
        return None
    return float(ph.at(pts(g), raw=True).mean() - ph.at(pts(ring), raw=True).mean())


def check(doc, ground, ph=None, only=None):
    """{name: [faults]} of the entries (`only`: indexes to look at)."""
    out = {}
    ends = [(i, Point(*p)) for i, e in enumerate(doc["markings"]) if e["kind"] == "crosswalk" for p in (e["pts"][0], e["pts"][-1])]
    for i, e in enumerate(doc["markings"]):
        if only is not None and i not in only:
            continue
        bad = rules(e, doc["sources"])
        g = cm.shape(e)
        paint = {c: ground.near(c, g, 0.3) for c in cm.COLOURS}
        own = paint.get(e.get("colour"), Polygon())
        # another marking may lie on this one (an arrow, a symbol, a hatch over a line): any paint counts as on the car surface
        on = shapely.intersection(g, shapely.union_all(list(paint.values()))).area / g.area
        mine = shapely.intersection(g, own).area / g.area
        off = 0.0
        if on < 0.98:                                           # cut off: by a kerb close by, or not on the pavement at all
            car = shapely.union_all([ground.near(k, g, 1.0) for k in CAR] + [ground.near(c, g, 1.0) for c in cm.COLOURS])
            off = shapely.difference(g, car.buffer(TRIM)).area / g.area
        if on < ON_CAR or off > 0.03:
            bad.append(f"{100 * (1 - on):.0f} % of it is off the car surface" + (f", {100 * off:.0f} % by over {TRIM} m" if off else ""))
        elif mine < 0.6 * on:
            bad.append(f"only {100 * mine:.0f} % of it is {e.get('colour')} in the model")
        if mine > 0.5 and not e.get("as_is"):
            bad += widths(e, g, own)
        if e["kind"] == "crosswalk":
            for p in (e["pts"][0], e["pts"][-1]):
                p = Point(*p)
                d = min([ground.dist(FOOT - {"ground_curbs"}, p)] + [p.distance(q) for j, q in ends if j != i])
                if d > JOIN and not e.get("ends"):
                    bad.append(f"its end at ({p.x:.1f}, {p.y:.1f}) is {d:.1f} m from any walk")
        if ph is not None and e["kind"] != "hatch" and not e.get("note"):
            d = seen(e, g, ph)
            if d is not None and d < SEEN:
                bad.append(f"not on the photo ({d:+.1f} steps against the asphalt)")
        if bad:
            out[e["name"]] = bad
    return out


def strays(doc, ground):
    """(m2 of paint over walks, ramps, plazas and curbs; m2 of paint far from every list; where)."""
    import json
    import yaml
    listed = [cm.shape(e).buffer(0.05) for e in doc["markings"]]
    extra = yaml.safe_load((ROOT / "worlds_src/pnw_hammond_extra.yaml").read_text())
    old = json.loads((ROOT / "worlds_src/indiana/paint_marks_2023.json").read_text())
    for h in old["hatches"] + [m for m in extra["markings"] if m.get("kind") == "hatch"]:
        listed.append(cm.shape_outline(h["pts"]).buffer(0.1))
    for m in old["symbols"] + old["arrows"]:
        listed.append(Point(*m["at"]).buffer(2.3))
    for m in extra["markings"]:
        if m.get("kind") == "ladder_lane":
            listed.append(LineString([m["from"], m["to"]]).buffer(m["width_m"] / 2 + 0.1))
        for a in (m.get("arrows") or []) + (m.get("bays") or []):
            listed.append(Point(*a[:2]).buffer(2.3))
    T = np.concatenate([ground.tri[c] for c in cm.COLOURS if c in ground.tri])
    c, ar = shapely.centroid(T), shapely.area(T)
    tree = shapely.STRtree(listed)
    ok = np.zeros(len(T), bool)
    ok[tree.query(c, predicate="intersects")[0]] = True
    over = 0.0
    for k in FOOT - {"ground_curbs"}:
        if k in ground.tree:
            i, j = ground.tree[k].query(T, predicate="intersects")
            over += float(shapely.area(shapely.intersection(T[i], ground.tri[k][j])).sum())
    w = shapely.get_coordinates(c[~ok])
    return over, float(ar[~ok].sum()), [tuple(np.round(q, 1)) for q in w[:3]], float(ar.sum())


def planted(doc):
    """[(what, words of the finding it must cause, changed document, index)]: one fault each."""
    ix = lambda f: next(i for i, e in enumerate(doc["markings"]) if f(e))
    walk = ix(lambda e: e["kind"] == "crosswalk" and e["style"] == "transverse")
    mid, stop = ix(lambda e: e.get("style") == "double"), ix(lambda e: e["kind"] == "stop")
    long_ = ix(lambda e: e["name"] == "169th Street at the campus drive, crossing")
    lane, stall = ix(lambda e: e.get("style") == "broken"), ix(lambda e: e["kind"] == "stalls" and e.get("spine"))

    def move(e, dx, dy):
        e["pts"] = [[x + dx, y + dy] for x, y in e["pts"]]

    def short(e):
        (ax, ay), (bx, by) = e["pts"]
        e["pts"] = [[ax, ay], [ax + (bx - ax) * 0.6, ay + (by - ay) * 0.6]]
    todo = [("a stop line moved 6 m along, off the pavement", "off the car surface", stop, lambda e: move(e, 0, 6)),
            ("a car park's row moved onto the lawn by 169th Street", "off the car surface", stall, lambda e: move(e, 15 - e["pts"][0][0], 415 - e["pts"][0][1])),
            ("a white double centre line", "is yellow", mid, lambda e: e.update(colour="white")),
            ("a yellow stop line", "is white", stop, lambda e: e.update(colour="yellow")),
            ("a stop line 1.0 m wide", "1.00 m wide", stop, lambda e: e.update(width_m=1.0)),
            ("a lane line 0.3 m wide", "0.30 m wide", lane, lambda e: e.update(width_m=0.3)),
            ("a crosswalk 1.2 m wide", "under 6 ft", walk, lambda e: e.update(width_m=1.2)),
            ("a crosswalk that ends in mid street", "from any walk", long_, short),
            ("an entry without its source", "source", lane, lambda e: e.pop("source"))]
    out = []
    for what, word, i, f in todo:
        d = dict(doc, markings=list(doc["markings"]))
        d["markings"][i] = copy.deepcopy(d["markings"][i])
        f(d["markings"][i])
        out.append((what, word, d, i))
    d = dict(doc, markings=doc["markings"] + [{"name": "planted: a centre line on Woodmar Avenue", "kind": "line", "colour": "yellow",
                                               "style": "double", "pts": [[-171.0, -330.0], [-171.0, -240.0]], "source": "aerial_2023"}])
    return out + [("a centre line on Woodmar Avenue, which has none", "not on the photo", d, len(d["markings"]) - 1)]


class WithPlanted(Ground):
    """The built ground with one changed entry drawn as the builder would: on the car surface, in its colour."""

    def __init__(self, base, e):
        self.b, self.e = base, e
        self.tri, self.tree = base.tri, base.tree

    def near(self, key, geom, pad=0.0):
        g = self.b.near(key, geom, pad)
        if key not in cm.COLOURS:
            return g
        s = cm.shape(self.e)
        if key != self.e["colour"]:
            return shapely.difference(g, s)
        car = shapely.union_all([self.b.near(k, geom, pad) for k in CAR | set(cm.COLOURS)])
        return shapely.union(g, shapely.intersection(s, car))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus", help="folder with campus_ground.glb")
    ap.add_argument("--no-photo", action="store_true", help="leave out what needs the aerial photo")
    a = ap.parse_args()
    doc, ground = cm.load(), Ground(a.dir / "campus_ground.glb")
    ph = None if a.no_photo else cm.Photo()
    fails = 0

    def say(ok, text):
        nonlocal fails
        fails += not ok
        print(f"[{'PASS' if ok else 'FAIL'}] {text}", flush=True)
    names = [e["name"] for e in doc["markings"]]
    say(len(set(names)) == len(names), f"names: {len(names)} entries, {len(names) - len(set(names))} named twice")
    bad = check(doc, ground, ph)
    known = doc.get("model_differs") or {}
    odd = {n: b for n, b in bad.items() if n in known}
    bad = {n: b for n, b in bad.items() if n not in known}
    say(not bad, f"entries on the car surface, in the rule book's colours and sizes, joining walks, on the photo: "
                 f"{len(names) - len(bad) - len(odd)} of {len(names)}")
    for n, b in bad.items():
        print(f"         {n}: {'; '.join(b)}")
    say(set(known) <= set(names), f"`model_differs` names entries of the file: {len(known)}")
    print(f"       listed, the model's pavement is not the photo's there: {len(odd)}")
    for n, b in odd.items():
        print(f"         {n}: {'; '.join(b)} -- {known[n]}")
    as_is = [e["name"] for e in doc["markings"] if e.get("as_is")]
    print(f"       listed, as painted rather than as the rule book has it: {len(as_is)}: {', '.join(as_is)}")
    over, stray, where, total = strays(doc, ground)
    say(over < 0.05, f"paint over walks, ramps or plazas: {over:.3f} m2 of {total:.0f} (0.05 allowed)")
    say(stray < 0.5, f"paint that no list has: {stray:.2f} m2 of {total:.0f} (0.5 allowed)" + (f", first at {where}" if stray >= 0.5 else ""))
    for what, word, d, i in planted(doc):
        if ph is None and "which has none" in what:
            print(f"[SKIP] planted fault needs the photo: {what}")
            continue
        e = d["markings"][i]
        before = set(bad.get(e["name"], odd.get(e["name"], [])))
        r = [q for q in check(d, WithPlanted(ground, e), ph, {i}).get(e["name"], []) if q not in before and word in q]
        say(bool(r), f"planted fault found: {what}" + (f" -> {r[0]}" if r else ""))
    print(f"campus_markings_check: {'FAILED' if fails else 'passed'} (simulation only)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
