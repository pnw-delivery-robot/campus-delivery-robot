#!/usr/bin/env python3
"""What moves on the Unity campus, as data: streets cars drive, the walkway graph people walk, building doors.

    python tools/unity_life.py --truth unity/com.pnw.campus-sim/Campus --from build/campus \
        --out unity/com.pnw.campus-sim/Campus

Writes campus_life.json (docs/unity/life.md, "campus_life.json"). Unity reads it when PNW > Build Campus Scene
runs (Editor/CampusLifeBuilder.cs) and bakes it into the scene; without the file the scene has no traffic and
people walk the NavMesh at random, as before. Nothing here is a mesh and nothing changes a collider or a height.

  streets   centre lines from the OpenStreetMap extract (worlds_src/pnw_hammond_osm.json "roads"), joined by name.
            Cars drive Woodmar Avenue, 173rd Street and 169th Street. 169th is NOT in the extract (it runs 8 m
            beyond its north edge): its line is the straight line through the north ends of Woodmar and Wicker,
            marked approximate, as are the streets the model's edge cuts lengthwise (worlds_src/pnw_hammond_extra.yaml
            `ground.streets_past_the_edge`, `in_ground_layer` where the ground layer draws them already). Traffic streets are carried on past the extract in a straight line so that cars come and
            go out of sight. Speed limits are CHOSEN (25 mph, 30 mph on 173rd), not read off a sign.
  crossings where a walkway line of the route graph crosses one of those three centre lines.
  walk      the committed route graph (cart_navigation/graphs/pnw_hammond.geojson, or the built one in --from),
            undirected, without its indoor links.
  portals   every door people use: the landmarks layer's entrances and the buildings layer's doors it does not hide
            (else the truth layer's), not overhead doors, each joined to the nearest walkway line by a short link, so a
            person can walk from a door to a door; with the door's outward normal, so Unity can walk them through it.

Simulation only: nothing about real traffic or real timetables at PNW.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import subprocess
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
GEN = "tools/unity_life.py"
MPH = 0.44704
TRAFFIC = {                                   # name -> (speed m/s, why, lanes each way)
    "Woodmar Avenue": (25 * MPH, "chosen: 25 mph, a residential street beside a campus; not read off a sign"),
    "173rd Street": (30 * MPH, "chosen: 30 mph, Indiana's limit in an urban district when none is posted (IC 9-21-5-2)"),
    "169th Street": (25 * MPH, "chosen: 25 mph, a residential street beside a campus; not read off a sign"),
}
CARRY_ON = 420.0                              # metres a traffic street is carried on past the extract, straight
HALF_WIDTH = 4.5                              # kerb to centre, chosen (170th Street measured 9.3 m kerb to kerb)
LANE = 1.7                                    # a car's line, right of the centre line
DOOR_LINK_MAX = 30.0                          # a door further than this from every walkway line gets no portal
DOOR_OUT = 1.6                                # the portal point stands this far out of the wall


def chain(pieces):
    """Join polylines that share end points into as few lines as possible."""
    pieces = [list(map(tuple, p)) for p in pieces]
    out = []
    while pieces:
        line = pieces.pop(0)
        grew = True
        while grew:
            grew = False
            for i, p in enumerate(pieces):
                for cand in (p, p[::-1]):
                    if math.dist(line[-1], cand[0]) < 0.6:
                        line += cand[1:]
                    elif math.dist(line[0], cand[-1]) < 0.6:
                        line = cand[:-1] + line
                    else:
                        continue
                    pieces.pop(i)
                    grew = True
                    break
                if grew:
                    break
        out.append(line)
    return out


def carry_on(line, metres):
    """The line with both ends carried on straight."""
    def beyond(a, b):
        d = math.dist(a, b)
        return (b[0] + (b[0] - a[0]) / d * metres, b[1] + (b[1] - a[1]) / d * metres)
    return [beyond(line[1], line[0])] + line + [beyond(line[-2], line[-1])]


def clip_to_box(line, e0, e1, n0, n1):
    """The longest run of a polyline that lies inside a box (segments are cut at its sides)."""
    runs, run = [], []
    for a, b in zip(line, line[1:]):
        t0, t1 = 0.0, 1.0
        d = (b[0] - a[0], b[1] - a[1])
        ok = True
        for p, q in ((-d[0], a[0] - e0), (d[0], e1 - a[0]), (-d[1], a[1] - n0), (d[1], n1 - a[1])):
            if abs(p) < 1e-12:
                ok = ok and q >= 0
            elif p < 0:
                t0 = max(t0, q / p)
            else:
                t1 = min(t1, q / p)
        if not ok or t0 > t1:
            if run:
                runs.append(run)
            run = []
            continue
        c0, c1 = (a[0] + t0 * d[0], a[1] + t0 * d[1]), (a[0] + t1 * d[0], a[1] + t1 * d[1])
        if not run or math.dist(run[-1], c0) > 1e-6:
            if run:
                runs.append(run)
            run = [c0]
        run.append(c1)
        if t1 < 1.0:
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    return max(runs, key=lambda r: arc(r)[-1]) if runs else list(line)


def seg_cross(p, q, a, b):
    """Where segment pq crosses segment ab: (t along pq, u along ab) or None."""
    r = (q[0] - p[0], q[1] - p[1])
    s = (b[0] - a[0], b[1] - a[1])
    den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < 1e-12:
        return None
    t = ((a[0] - p[0]) * s[1] - (a[1] - p[1]) * s[0]) / den
    u = ((a[0] - p[0]) * r[1] - (a[1] - p[1]) * r[0]) / den
    return (t, u) if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0 else None


def arc(line):
    s = [0.0]
    for a, b in zip(line, line[1:]):
        s.append(s[-1] + math.dist(a, b))
    return s


def nearest_on(line, p):
    """(distance, segment index, t in the segment, point) of the point of a polyline nearest to p."""
    best = (1e18, 0, 0.0, line[0])
    for i, (a, b) in enumerate(zip(line, line[1:])):
        d = (b[0] - a[0], b[1] - a[1])
        L2 = d[0] ** 2 + d[1] ** 2
        t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / L2))
        q = (a[0] + t * d[0], a[1] + t * d[1])
        dist = math.dist(p, q)
        if dist < best[0]:
            best = (dist, i, t, q)
    return best


def read_graph(path):
    g = json.loads(Path(path).read_text())
    nodes, edges = {}, {}
    for f in g["features"]:
        pr = f["properties"]
        if f["geometry"]["type"] == "Point":
            nodes[pr["id"]] = tuple(f["geometry"]["coordinates"][:2])
    for f in g["features"]:
        pr = f["properties"]
        if f["geometry"]["type"] == "Point":
            continue
        md = pr.get("metadata") or {}
        if md.get("indoor"):
            continue                              # the cart never goes indoors, and neither do the people outdoors
        a, b = pr["startid"], pr["endid"]
        key = (min(a, b), max(a, b))
        pts = [tuple(p[:2]) for p in f["geometry"]["coordinates"][0]]
        if a > b:
            pts = pts[::-1]
        if key not in edges:
            edges[key] = dict(a=key[0], b=key[1], kind=md.get("kind") or "footway", pts=pts)
    return nodes, list(edges.values())


def edge_sides(ln, extent, z_mm):
    """(left, right) metres from the line to the kerbs where it enters the model, seen along the line; None where no car surface
    is read there. The streets beyond the edge are drawn as wide as they leave it (173rd Street: 17 m, not 2 x HALF_WIDTH)."""
    res = (extent["e1"] - extent["e0"]) / z_mm.shape[1]

    def road(p):
        c, r = int((p[0] - extent["e0"]) / res), int((extent["n1"] - p[1]) / res)
        return 0 <= r < z_mm.shape[0] and 0 <= c < z_mm.shape[1] and z_mm[r, c] < 30

    found = []
    for p, q in zip(ln, ln[1:]):
        L = math.dist(p, q)
        for k in range(int(L / 0.5) + 1 if L > 1e-6 else 0):
            ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            at = (p[0] + ux * 0.5 * k, p[1] + uy * 0.5 * k)
            if min(at[0] - extent["e0"], extent["e1"] - at[0], at[1] - extent["n0"], extent["n1"] - at[1]) < 2.0:
                continue                                        # the grid's outermost cells
            sides = []
            for side in (1, -1):
                d = 0.0
                while d < 15.0 and road((at[0] - uy * side * d, at[1] + ux * side * d)):
                    d += 0.1
                sides.append(d)
            found.append(sides)
            if len(found) == 24:                                # the least of 12 m: a side street or a driveway's mouth does not count
                left, right = (round(float(v), 2) for v in np.min(found, axis=0))
                return (left, right) if left > 0 and right > 0 and max(left, right) < 15.0 else None
    return None


def build(truth_dir: Path, work, out: Path, graph_path=None, osm_path=None) -> dict:
    osm = json.loads(Path(osm_path or ROOT / "worlds_src/pnw_hammond_osm.json").read_text())
    truth = json.loads((truth_dir / "campus_manifest.json").read_text())
    if graph_path is None:
        built = [Path(work) / "campus/pnw_hammond.geojson", Path(work) / "pnw_hammond.geojson"] if work else []
        graph_path = next((p for p in built if p.exists()), ROOT / "cart_navigation/graphs/pnw_hammond.geojson")
    nodes, edges = read_graph(graph_path)
    notes = []

    # -- the model's edge: the box round the truth layer's buildings and route, grown to the generator's grid when given
    lv = next((p for p in ([Path(work) / "levels.npz", Path(work) / "campus/levels.npz"] if work else []) if p.exists()), None)
    z_mm = None
    if lv is not None:
        z = np.load(lv)
        z_mm = z["z_mm"]
        x0, y1, res = float(z["x0"]), float(z["y1"]), float(z["res"])
        rows, cols = z["z_mm"].shape
        extent = dict(e0=x0, e1=x0 + cols * res, n0=y1 - rows * res, n1=y1, source="levels.npz of the generator's run")
    else:
        xs = [p["e"] for b in truth["buildings"] for p in b["footprint"]] + [x for x, _ in nodes.values()]
        ys = [p["n"] for b in truth["buildings"] for p in b["footprint"]] + [y for _, y in nodes.values()]
        extent = dict(e0=min(xs) - 40, e1=max(xs) + 40, n0=min(ys) - 40, n1=max(ys) + 40,
                      source="the box round the buildings and walkway lines plus 40 m (no levels.npz given)")

    # -- streets
    by_name = {}
    for r in osm["roads"]:
        by_name.setdefault(r["name"], []).append(r["pts"])
    lines = {name: max(chain(ps), key=lambda ln: arc(ln)[-1]) for name, ps in by_name.items()}
    wood, wick = lines["Woodmar Avenue"], lines["Wicker Avenue"]
    w_n = max(wood, key=lambda p: p[1])
    k_n = max(wick, key=lambda p: p[1])
    lines["169th Street"] = [w_n, k_n]
    notes.append("169th Street is not in the OpenStreetMap extract: its centre line is the straight line through the north "
                 f"ends of Woodmar Avenue ({w_n[0]:.1f}, {w_n[1]:.1f}) and Wicker Avenue ({k_n[0]:.1f}, {k_n[1]:.1f}); approximate")
    ground = yaml.safe_load((ROOT / "worlds_src/pnw_hammond_extra.yaml").read_text())["ground"]
    past = {f"{s['name']}, {k + 1}": ln for s in ground.get("streets_past_the_edge") or [] for k, ln in enumerate(s["goes_on"])}
    drawn = {f"{s['name']}, in the ground layer": s["middle"] for s in ground.get("streets_past_the_edge") or []}
    past |= drawn
    lines.update(past)
    streets, read = [], []
    for name in sorted(lines):
        ln = [tuple(map(float, p)) for p in lines[name]]
        traffic = name in TRAFFIC
        if traffic:
            ln = carry_on(ln, CARRY_ON)
            ln = clip_to_box(ln, extent["e0"] - CARRY_ON, extent["e1"] + CARRY_ON, extent["n0"] - CARRY_ON, extent["n1"] + CARRY_ON)
        sides = [edge_sides(ln, extent, z_mm), edge_sides(ln[::-1], extent, z_mm)] if traffic and z_mm is not None else [None, None]
        read += [name] * any(sides)
        (sl, sr), (er, el) = ((HALF_WIDTH, HALF_WIDTH) if v is None else v for v in sides)      # the line back sees left as right
        streets.append(dict(
            start_left_m=sl, start_right_m=sr, end_left_m=el, end_right_m=er, name=name, traffic=traffic, 
            approximate=name == "169th Street" or name in past, in_ground_layer=name in drawn,
            speed_mps=round(TRAFFIC[name][0], 3) if traffic else 0.0, speed_note=TRAFFIC[name][1] if traffic else "",
            half_width_m=HALF_WIDTH, lane_offset_m=LANE, length_m=round(arc(ln)[-1], 1),
            source="worlds_src/pnw_hammond_osm.json roads" + (f", carried on {CARRY_ON:.0f} m straight past both ends" if traffic else "")
            if name != "169th Street" and name not in past else "worlds_src/pnw_hammond_extra.yaml ground.streets_past_the_edge: a guess"
            if name in past else "the north ends of Woodmar and Wicker Avenues, carried on straight; not surveyed",
            points=[dict(e=round(x, 2), n=round(y, 2)) for x, y in ln]))
    notes.append(f"traffic streets are carried on {CARRY_ON:.0f} m straight past the extract so cars come and go out of sight; "
                 f"half width {HALF_WIDTH} m and lane offset {LANE} m are chosen; beyond the model's edge a street is as wide as "
                 f"the model has it there ({', '.join(read) or 'none read'})")

    # -- where the traffic streets cross each other
    junctions = []
    tr = [i for i, s in enumerate(streets) if s["traffic"]]
    for ai in range(len(tr)):
        for bi in range(ai + 1, len(tr)):
            A = [(p["e"], p["n"]) for p in streets[tr[ai]]["points"]]
            B = [(p["e"], p["n"]) for p in streets[tr[bi]]["points"]]
            sa, sb = arc(A), arc(B)
            for i, (p, q) in enumerate(zip(A, A[1:])):
                for j, (a, b) in enumerate(zip(B, B[1:])):
                    # the streets meet end to end in the extract: test with a metre to spare
                    hit = seg_cross(p, q, a, b) or (None if min(math.dist(x, y) for x in (p, q) for y in (a, b)) > 1.0 else "end")
                    if hit is None:
                        continue
                    if hit == "end":
                        x, y = min(((x, y) for x in (p, q) for y in (a, b)), key=lambda xy: math.dist(*xy))
                        at = ((x[0] + y[0]) / 2, (x[1] + y[1]) / 2)
                    else:
                        at = (p[0] + hit[0] * (q[0] - p[0]), p[1] + hit[0] * (q[1] - p[1]))
                    if any(math.dist(at, (jn["e"], jn["n"])) < 15.0 for jn in junctions):
                        continue
                    da, db = nearest_on(A, at), nearest_on(B, at)
                    junctions.append(dict(e=round(at[0], 2), n=round(at[1], 2), street_a=tr[ai], street_b=tr[bi],
                                          s_a_m=round(sa[da[1]] + da[2] * (sa[da[1] + 1] - sa[da[1]]), 2),
                                          s_b_m=round(sb[db[1]] + db[2] * (sb[db[1] + 1] - sb[db[1]]), 2),
                                          control="all-way stop (chosen; the real control is not in our notes)"))

    # -- crossings: walkway lines over a traffic street's centre line
    crossings = []
    for si in tr:
        S = [(p["e"], p["n"]) for p in streets[si]["points"]]
        ss = arc(S)
        found = []
        for ed in edges:
            for p, q in zip(ed["pts"], ed["pts"][1:]):
                for j, (a, b) in enumerate(zip(S, S[1:])):
                    hit = seg_cross(p, q, a, b)
                    if hit:
                        found.append((ss[j] + hit[1] * (ss[j + 1] - ss[j]), ed["kind"]))
        found.sort()
        merged = []
        for s, kind in found:
            if merged and s - merged[-1][0] < 6.0:
                merged[-1] = ((merged[-1][0] + s) / 2, merged[-1][1])
            else:
                merged.append((s, kind))
        for s, kind in merged:
            j = max(0, min(len(S) - 2, int(np.searchsorted(ss, s)) - 1))
            t = (s - ss[j]) / max(1e-9, ss[j + 1] - ss[j])
            crossings.append(dict(street=si, s_m=round(s, 2), e=round(S[j][0] + t * (S[j + 1][0] - S[j][0]), 2),
                                  n=round(S[j][1] + t * (S[j + 1][1] - S[j][1]), 2), walk_kind=kind))

    # -- portals: a door, a point just outside it, a link to the nearest walkway line
    doors = []
    bman = truth_dir / "campus_buildings_manifest.json"
    lman = truth_dir / "campus_landmarks_manifest.json"
    if bman.exists() or lman.exists():
        hidden = set()
        listed = []
        if lman.exists():                         # the landmarks layer stands in for whole buildings and their doors
            lm = json.loads(lman.read_text())
            hidden = set(lm.get("replaces_nodes") or [])
            listed += [("landmarks", d) for d in lm.get("doors") or []]
        if bman.exists():
            listed = [("buildings", d) for d in json.loads(bman.read_text())["doors"]] + listed
        dropped = 0
        for layer, d in listed:
            c = d.get("centre") or d["hinge_l"]
            if d.get("swing") == "up" or d.get("kind") == "overhead":
                continue                          # overhead doors are for vehicles
            if layer == "buildings" and d.get("leaf_nodes") and all(n in hidden for n in d["leaf_nodes"]):
                dropped += 1                      # hidden by a landmark part, which draws its own doors
                continue
            doors.append(dict(id=d["id"], building_id=d["building_id"], e=c["e"], n=c["n"], ne=d.get("normal_e", 0.0),
                              nn=d.get("normal_n", 0.0), kind=d.get("kind") or "", layer=layer))
        if dropped:
            notes.append(f"{dropped} door(s) of the buildings layer are hidden by the landmarks layer and have no portal; "
                         "the landmark parts' own doors stand in for them")
    else:
        for b in truth["buildings"]:
            for d in b.get("doors") or []:
                doors.append(dict(id=d["name"], building_id=b["id"], e=d["e"], n=d["n"], ne=d.get("normal_e", 0.0), nn=d.get("normal_n", 0.0),
                                  kind="", layer="truth"))
    next_id = max(nodes) + 1 if nodes else 0
    portals, far = [], 0
    for d in doors:
        out_pt = (d["e"] + DOOR_OUT * d["ne"], d["n"] + DOOR_OUT * d["nn"])
        best = None
        for k, ed in enumerate(edges):
            if ed["kind"] in ("door_link", "crossing"):
                continue
            hit = nearest_on(ed["pts"], out_pt)
            if best is None or hit[0] < best[1][0]:
                best = (k, hit)
        if best is None or best[1][0] > DOOR_LINK_MAX:
            far += 1
            continue
        k, (dist, i, t, q) = best
        ed = edges[k]
        if math.dist(q, ed["pts"][0]) < 0.5:
            join = ed["a"]
        elif math.dist(q, ed["pts"][-1]) < 0.5:
            join = ed["b"]
        else:                                     # split the walkway line where the door's link meets it
            join = next_id
            next_id += 1
            nodes[join] = q
            first = dict(a=ed["a"], b=join, kind=ed["kind"], pts=ed["pts"][:i + 1] + [q])
            second = dict(a=join, b=ed["b"], kind=ed["kind"], pts=[q] + ed["pts"][i + 1:])
            edges[k] = first
            edges.append(second)
        pid = next_id
        next_id += 1
        nodes[pid] = out_pt
        edges.append(dict(a=pid, b=join, kind="door_link", pts=[out_pt, nodes[join]]))
        portals.append(dict(door=d["id"], building_id=d["building_id"], node=pid, e=round(d["e"], 2), n=round(d["n"], 2),
                            link_m=round(dist, 2), normal_e=round(d["ne"], 4), normal_n=round(d["nn"], 4), kind=d["kind"],
                            layer=d["layer"]))
    if far:
        notes.append(f"{far} door(s) are more than {DOOR_LINK_MAX:.0f} m from every walkway line and have no portal")
    notes.append("a door's link to its walkway line is a straight line and may cross lawn or paving the graph does not have")

    # -- the graph, renumbered 0..n-1
    used = sorted({e["a"] for e in edges} | {e["b"] for e in edges})
    index = {old: i for i, old in enumerate(used)}
    walk_nodes = [dict(e=round(nodes[o][0], 2), n=round(nodes[o][1], 2)) for o in used]
    walk_edges = []
    for ed in edges:
        pts = [p for i, p in enumerate(ed["pts"]) if i == 0 or math.dist(p, ed["pts"][i - 1]) > 1e-3]
        if len(pts) < 2:
            continue
        # the crossing this walkway line goes over, and how far along the line the street's centre is
        zone, zone_s, sp = -1, 0.0, arc(pts)
        for si in tr:
            S = [(p["e"], p["n"]) for p in streets[si]["points"]]
            ss = arc(S)
            for i, (p, q) in enumerate(zip(pts, pts[1:])):
                for j, (a, b) in enumerate(zip(S, S[1:])):
                    hit = seg_cross(p, q, a, b)
                    if hit and zone < 0:
                        s_street = ss[j] + hit[1] * (ss[j + 1] - ss[j])
                        near = [k for k, c in enumerate(crossings) if c["street"] == si and abs(c["s_m"] - s_street) < 6.0]
                        if near:
                            zone, zone_s = near[0], sp[i] + hit[0] * (sp[i + 1] - sp[i])
        walk_edges.append(dict(a=index[ed["a"]], b=index[ed["b"]], kind=ed["kind"], length_m=round(sp[-1], 2),
                               crossing=zone, crossing_s_m=round(zone_s, 2),
                               points=[dict(e=round(x, 2), n=round(y, 2)) for x, y in pts]))
    for p in portals:
        p["node"] = index[p["node"]]

    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() or "unknown"
    try:
        graph_name = str(Path(graph_path).resolve().relative_to(ROOT))
    except ValueError:
        graph_name = "the generator's run: " + Path(graph_path).name
    life = {"schema": 1, "layer": "life", "units": "metres", "generator": GEN,
            "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source_commit": sha,
            "simulation_only": True, "frame": "campus: e east, n north, metres, the origin of campus.glb",
            "graph_source": graph_name, "extent": extent, "streets": streets, "junctions": junctions, "crossings": crossings,
            "walk_nodes": walk_nodes, "walk_edges": walk_edges, "portals": portals, "notes": notes,
            "attribution": ["© OpenStreetMap contributors, ODbL 1.0: street centre lines and walkway lines"]}
    out.mkdir(parents=True, exist_ok=True)
    (out / "campus_life.json").write_text(json.dumps(life, indent=1) + "\n")
    return {"streets": len(streets), "traffic_streets": [s["name"] for s in streets if s["traffic"]], "junctions": len(junctions),
            "crossings": len(crossings), "walk_nodes": len(walk_nodes), "walk_edges": len(walk_edges),
            "walk_km": round(sum(e["length_m"] for e in walk_edges) / 1000, 2), "portals": len(portals), "doors": len(doors)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--truth", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus")
    ap.add_argument("--from", dest="work", default=None, help="a run of tools/gen_campus.py (its route graph and levels.npz)")
    ap.add_argument("--graph", default=None, help="a route graph (default: the run's, else the committed one)")
    ap.add_argument("--out", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus")
    a = ap.parse_args()
    print(json.dumps(build(a.truth, a.work, a.out, a.graph), indent=1))


if __name__ == "__main__":
    main()
