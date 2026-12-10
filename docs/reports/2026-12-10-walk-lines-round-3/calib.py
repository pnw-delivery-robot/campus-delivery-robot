"""calib.py SHARE OUT.json : where both exports cover a walk, the light strip's centre read on the 50 cm export
against the 15 cm route picture, on the same line (campus_walk_fit.strip_centre on mean brightness profiles)."""
import sys, json, math
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import campus_walk_fit as wf
share = Path(sys.argv[1])
g = json.loads((share / "campus/pnw_hammond.geojson").read_text())
roofs = [b["pts"] for b in json.loads((share / "campus/truth.json").read_text())["buildings"]]
e50, e15 = wf.Evidence(share, True), wf.Evidence(share, False)
rows, seen = [], set()
for f in g["features"]:
    if f["geometry"]["type"] != "MultiLineString": continue
    for ln in f["geometry"]["coordinates"]:
        for P, Q in zip(ln, ln[1:]):
            P, Q = np.array(P[:2], float), np.array(Q[:2], float); L = float(np.linalg.norm(Q - P))
            key = tuple(sorted([tuple(np.round(P, 1)), tuple(np.round(Q, 1))]))
            if L < 12 or key in seen: continue
            seen.add(key)
            u = (Q - P) / L; n = np.array([-u[1], u[0]])
            pr = {"15": [], "50": []}
            for t in np.arange(0.15 * L, 0.85 * L, 0.5):
                c = P + u * t
                if not (e15.x0 + 6 < c[0] < e15.x1 - 6 and e15.y0 + 6 < c[1] < e15.y1 - 6): continue
                xs, ys = c[0] + n[0] * wf.PROFILE, c[1] + n[1] * wf.PROFILE
                if any(wf._inside(x, y, r) for x, y in zip(xs[::8], ys[::8]) for r in roofs): continue
                pr["15"].append(e15.brightness(xs, ys)); pr["50"].append(e50.brightness(xs, ys))
            if len(pr["15"]) < 12: continue
            s15, s50 = wf.strip_centre(np.mean(pr["15"], 0)), wf.strip_centre(np.mean(pr["50"], 0))
            if not s15 or not s50 or s15[1] < 1.0: continue
            rows.append({"from": [round(float(v), 1) for v in P], "to": [round(float(v), 1) for v in Q], "samples": len(pr["15"]),
                         "centre_15": round(s15[0], 2), "width_15": round(s15[1], 2), "centre_50": round(s50[0], 2), "width_50": round(s50[1], 2),
                         "diff": round(s50[0] - s15[0], 2)})
Path(sys.argv[2]).write_text(json.dumps(rows, indent=1))
d = np.array([abs(r["diff"]) for r in rows])
print(len(rows), "stretches; |50 cm - 15 cm| median", round(float(np.median(d)), 2), "90th pct", round(float(np.percentile(d, 90)), 2), "max", round(float(d.max()), 2))
for r in sorted(rows, key=lambda r: -r["samples"])[:14]: print(r)
