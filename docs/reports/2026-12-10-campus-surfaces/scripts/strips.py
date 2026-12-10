"""A measured sidewalk (middle line, width) as site-patch quads that stop short of every car surface.
usage: strips.py LEVELS.npz TRUTH.json SPEC.json OUT.json
SPEC: [{"name", "a": [x, y], "b": [x, y], "width", "source", "margin"?}]
Each strip is cut wherever the car surface (levels `raised` < 0.5) comes within `margin` (0.4 m) of it, so that
no patch changes a level; pieces under 2 m are dropped. Trees (truth.json `trees`, if present) inside a piece
are reported: a site patch drops every tree inside it."""
import json, math, sys
from pathlib import Path
import numpy as np

lv = np.load(sys.argv[1]); raised = lv["raised"].astype(np.float32); X0, Y1, RES = float(lv["x0"]), float(lv["y1"]), float(lv["res"])
H, W = raised.shape
truth = json.load(open(sys.argv[2]))
spec = json.load(open(sys.argv[3]))


def is_car(x, y):
    c, r = int((x - X0) / RES), int((Y1 - y) / RES)
    return 0 <= c < W and 0 <= r < H and raised[r, c] < 0.5


trees = [(r[0], r[1]) for r in json.load(open(Path(__file__).resolve().parents[4] / "worlds_src/pnw_hammond_trees.json"))["trees"]]   # every lidar tree, kept or not


def inside(p, poly):
    x, y = p; n = len(poly); c = False
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


out = []
for s in spec:
    (ax, ay), (bx, by), w = s["a"], s["b"], s["width"]
    m = s.get("margin", 0.4)
    L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L; nx, ny = -uy, ux
    ts = np.arange(0, L + 1e-6, 0.25)
    clear = []
    for t in ts:
        px, py = ax + ux * t, ay + uy * t
        ok = True
        for o in np.arange(-(w / 2 + m), w / 2 + m + 1e-6, 0.25):
            for dt in (-m, 0, m):
                if is_car(px + nx * o + ux * dt, py + ny * o + uy * dt):
                    ok = False; break
            if not ok: break
        clear.append(ok)
    runs, i = [], 0
    while i < len(ts):
        if not clear[i]: i += 1; continue
        j = i
        while j + 1 < len(ts) and clear[j + 1]: j += 1
        if ts[j] - ts[i] >= 2.0: runs.append((float(ts[i]), float(ts[j])))
        i = j + 1
    for k, (t0, t1) in enumerate(runs):
        p = lambda t, o: [round(ax + ux * t + nx * o, 2), round(ay + uy * t + ny * o, 2)]
        quad = [p(t0, -w / 2), p(t1, -w / 2), p(t1, w / 2), p(t0, w / 2)]
        quad.append(quad[0])
        tr = [q for q in trees if inside(q, quad[:-1])]
        out.append({"name": s["name"] + (f", piece {k + 1} of {len(runs)}" if len(runs) > 1 else ""), "material": "concrete",
                    "source": s["source"], "pts": quad, "length_m": round(t1 - t0, 1), "trees_inside": tr})
    print(f"{s['name']}: {L:.0f} m, {len(runs)} pieces, {sum(r[1] - r[0] for r in runs):.0f} m kept")
json.dump(out, open(sys.argv[4], "w"), indent=1)
print("trees inside:", sum(len(o["trees_inside"]) for o in out), "| trees known:", len(trees))
