"""A measured strip (middle polyline, width) as site-patch polygons that stop `margin` short of every car surface.
usage: strip2.py ROOT LEVELS.npz SPEC.json OUT.json
SPEC: [{"name", "line": [[x, y], ...], "width", "material", "source", "margin"?: 0.4, "min_area"?: 2}]
Car surface = levels `raised` < 0.5 (0.5 m cells, as squares). Trees of worlds_src/pnw_hammond_trees.json inside a
piece are listed: a site patch drops every tree inside it."""
import json, sys
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box, Point
ROOT = Path(sys.argv[1]); lv = np.load(sys.argv[2]); raised = lv["raised"].astype(np.float32)
X0, Y1, RES = float(lv["x0"]), float(lv["y1"]), float(lv["res"]); H, W = raised.shape
trees = [(r[0], r[1]) for r in json.load(open(ROOT / "worlds_src/pnw_hammond_trees.json"))["trees"]]
out = []
for s in json.load(open(sys.argv[3])):
    m = s.get("margin", 0.4)
    ln = LineString(s["line"])
    if s.get("width"):
        g = ln.buffer(s["width"] / 2, cap_style="flat", join_style="mitre")
    else:
        g = Polygon(s["line"])
    x0, y0, x1, y1 = g.bounds
    c0, c1 = max(0, int((x0 - m - X0) / RES) - 1), min(W, int((x1 + m - X0) / RES) + 2)
    r0, r1 = max(0, int((Y1 - y1 - m) / RES) - 1), min(H, int((Y1 - y0 + m) / RES) + 2)
    cells = [box(X0 + c * RES, Y1 - (r + 1) * RES, X0 + (c + 1) * RES, Y1 - r * RES)
             for r in range(r0, r1) for c in range(c0, c1) if raised[r, c] < 0.5]
    if cells and m >= 0:
        car = shapely.union_all(cells).buffer(m, join_style="mitre")
        g = g.difference(car)
    if s.get("clip"):
        g = g.intersection(Polygon(s["clip"]))
    parts = [p for p in getattr(g, "geoms", [g]) if p.area >= s.get("min_area", 2.0)]
    parts.sort(key=lambda p: -p.centroid.y)
    for k, p in enumerate(parts):
        p = p.simplify(0.02)
        pts = [[round(x, 2), round(y, 2)] for x, y in p.exterior.coords]
        tr = [q for q in trees if p.contains(Point(q))]
        out.append({"name": s["name"] + (f", piece {k + 1} of {len(parts)}" if len(parts) > 1 else ""), "material": s.get("material", "concrete"),
                    "source": s["source"], "pts": pts, "area_m2": round(p.area, 1), "trees_inside": tr})
    print(f"{s['name']}: {len(parts)} pieces, {sum(p.area for p in parts):.1f} m2, trees inside {sum(len(o['trees_inside']) for o in out if o['name'].startswith(s['name']))}")
json.dump(out, open(sys.argv[4], "w"), indent=1)
