"""People per walk and quarter hour, by the edge ids of cart_navigation/graphs/pnw_hammond.geojson: what the rerouting needs."""
from __future__ import annotations

import csv
import json
import math
import shutil
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from campus_crowds import cart, check, walk

ROOT = Path(__file__).resolve().parents[2]
GRAPH = ROOT / "cart_navigation/graphs/pnw_hammond.geojson"


def off_line(p, pts):
    best = math.inf
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = 0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
        best = min(best, math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy))
    return best


def route_edges(walks):
    """walk id -> the route graph's edge ids (both directions) it is part of. Door links are part of none."""
    out = {}
    lines = [(f["properties"]["id"], f["geometry"]["coordinates"][0]) for f in json.loads(GRAPH.read_text())["features"]
             if "startid" in f["properties"] and not f["properties"]["metadata"].get("indoor")]
    for i, (_, _, pts, _, kind) in enumerate(walks.edges):
        if kind == "door_link":
            continue
        k = len(pts) // 2
        probe = [pts[0], pts[-1], ((pts[k - 1][0] + pts[k][0]) / 2, (pts[k - 1][1] + pts[k][1]) / 2)]
        out[i] = [g for g, line in lines if all(off_line(q, line) < 0.15 for q in probe)]
    return out


def _one(job):
    walks, net, out, kind, seed, what_if = job
    out = Path(out) / f"v{seed}"
    routes, entries, _, drawn, _ = check.simulate(walks, net, out, kind, seed, what_if)
    c = walk.counts(entries, len(walks.edges))
    shutil.rmtree(out)
    return c, len(routes), drawn


def day(walks, net, out: Path, date, kind, name, what_if, versions, workers=3):
    jobs = [(walks, net, str(out), kind, 1000 * date.toordinal() % 1000003 + k, what_if) for k in range(versions)]
    with ProcessPoolExecutor(workers) as pool:
        got = list(pool.map(_one, jobs))
    c = np.stack([g[0] for g in got])                       # [version, walk, quarter hour]
    ids = route_edges(walks)
    per = {}                                                # a route edge cut by door links: its fullest piece
    for i, gs in ids.items():
        for g in gs:
            per[g] = np.maximum(per[g], c[:, i]) if g in per else c[:, i].copy()
    with open(out / "counts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "what_if", "edge_id", "from_time", "people_low", "people_middle", "people_high"])
        for g in sorted(per):
            for q in np.nonzero(per[g].max(0))[0]:
                v = per[g][:, q]
                w.writerow([date, name, g, f"{q // 4:02d}:{q % 4 * 15:02d}", int(v.min()), int(np.median(v)), int(v.max())])
    route = cart.route(walks)
    on_route = np.median(c[:, route].max(1), 0)             # the fullest walk of the cart's way, each quarter hour
    order = np.argsort(-on_route)
    quarter = lambda q: f"{q // 4:02d}:{q % 4 * 15:02d}"    # noqa: E731
    s = {"date": str(date), "day": kind, "what_if": name, "simulation_only": True, "versions": versions,
         "walks_on_campus": sorted(g[1] for g in got),
         "cart_way_busiest_quarters": [[quarter(q), int(on_route[q])] for q in order[:4] if on_route[q] > 0],
         "cart_way_quietest_quarters_9_to_17": [[quarter(q), int(on_route[q])] for q in
                                                sorted(range(36, 68), key=lambda q: on_route[q])[:4]],
         "route_edges_with_people": len(per)}
    (out / "summary.json").write_text(json.dumps(s, indent=1) + "\n")
    return s


KINDS = {"MW": "classes", "TT": "classes", "F": "classes", "Sa": "Saturday classes", "Su": "Sunday", "finals": "finals", "break": "no classes",
         "closed": "campus closed"}


def week(walks, net, out: Path, days, what_ifs, versions, workers=3):
    """days: [(date, kind, what-if)]. One folder of counts per open day, and one table a person can read."""
    rows = []
    for date, kind, name in days:
        label = KINDS[kind] + ("" if name == "normal" else f", {name}")
        if kind == "closed":
            rows.append(f"| {date:%a %d %b} | {label} | none | | |")
            continue
        folder = out / str(date)
        folder.mkdir(parents=True, exist_ok=True)
        s = day(walks, net, folder, date, kind, name, what_ifs[name], versions, workers)
        n = s["walks_on_campus"]
        times = lambda key: ", ".join(f"{q} ({k})" for q, k in s[key][:3])  # noqa: E731
        rows.append(f"| {date:%a %d %b} | {label} | {n[0]:,} to {n[-1]:,} | {times('cart_way_busiest_quarters')} | "
                    f"{times('cart_way_quietest_quarters_9_to_17')} |")
    text = "\n".join([
        f"# People on campus, week of {days[0][0]}", "",
        "**Simulation only. The people are invented** from a partly guessed timetable; nobody has counted real ones. Trust which times are "
        "busy more than how many people.", "",
        "| Day | Kind | Walks on campus | Busiest on the cart's way | Quietest, 9 to 17 |", "| --- | --- | --- | --- | --- |", *rows, "",
        "In brackets: people in that quarter hour on the fullest walk between the Student Union and Calumet Hall.", ""])
    (out / "week.md").write_text(text)
    return text
