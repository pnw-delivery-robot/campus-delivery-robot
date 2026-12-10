"""bright.py BEFORE_SHARE AFTER_SHARE OUT.json : brightness of the 2023 photo across every moved stretch of walk line,
before and after, read on lines parallel to it (campus_walk_fit.PROFILE offsets). Independent of the fit itself."""
import sys, json, math
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import campus_walk_fit as wf
B, A, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
gb = json.loads((B / "campus/pnw_hammond.geojson").read_text())
ga = json.loads((A / "campus/pnw_hammond.geojson").read_text())
truth = json.loads((A / "campus/truth.json").read_text())
roofs = [b["pts"] for b in truth["buildings"]]
ev50, ev15 = wf.Evidence(A, True), wf.Evidence(A, False)
def lines(g):
    for f in g["features"]:
        if f["geometry"]["type"] == "MultiLineString":
            for ln in f["geometry"]["coordinates"]:
                yield ln
        elif f["geometry"]["type"] == "LineString":
            yield f["geometry"]["coordinates"]
LB, LA = list(lines(gb)), list(lines(ga))
assert len(LB) == len(LA) and all(len(p) == len(q) for p, q in zip(LB, LA))
def profile(ev, P, Q):
    P, Q = np.array(P[:2], float), np.array(Q[:2], float)
    L = float(np.linalg.norm(Q - P)); u = (Q - P) / L; n = np.array([-u[1], u[0]])
    rows = []
    for t in np.arange(0.1 * L, 0.9 * L + 1e-6, 0.5):
        c = P + u * t
        if any(wf._inside(c[0], c[1], r) for r in roofs) or not (ev.x0 + 5 < c[0] < ev.x1 - 5 and ev.y0 + 5 < c[1] < ev.y1 - 5):
            continue
        xs, ys = c[0] + n[0] * wf.PROFILE, c[1] + n[1] * wf.PROFILE
        if any(wf._inside(x, y, r) for x, y in zip(xs[::10], ys[::10]) for r in roofs):
            continue
        rows.append(ev.brightness(xs, ys))
    return (np.mean(rows, axis=0), len(rows)) if rows else (None, 0)
res, seen = [], set()
for lb, la in zip(LB, LA):
    for i in range(len(lb) - 1):
        p0, p1, q0, q1 = lb[i], lb[i + 1], la[i], la[i + 1]
        m0, m1 = math.dist(p0[:2], q0[:2]), math.dist(p1[:2], q1[:2])
        if max(m0, m1) < 0.4 or math.dist(q0[:2], q1[:2]) < 3.0:
            continue
        key = tuple(sorted([tuple(round(v, 1) for v in q0[:2]), tuple(round(v, 1) for v in q1[:2])]))
        if key in seen: continue
        seen.add(key)
        r = {"before": [p0[:2], p1[:2]], "after": [q0[:2], q1[:2]], "moved_m": [round(m0, 2), round(m1, 2)]}
        for name, ev in (("50cm", ev50), ("15cm", ev15)):
            pb, nb = profile(ev, p0, p1); pa, na = profile(ev, q0, q1)
            if pb is None or pa is None or min(nb, na) < 4: continue
            sb, sa = wf.strip_centre(pb), wf.strip_centre(pa)
            r[name] = {"samples": min(nb, na), "before": [round(float(v), 1) for v in pb], "after": [round(float(v), 1) for v in pa],
                       "strip_before": [round(v, 2) for v in sb] if sb else None, "strip_after": [round(v, 2) for v in sa] if sa else None}
        if "50cm" in r or "15cm" in r:
            res.append(r)
out.write_text(json.dumps({"offsets_m": [float(v) for v in wf.PROFILE], "stretches": res}, indent=1))
for k in ("50cm", "15cm"):
    rs = [r[k] for r in res if k in r]
    both = [r for r in rs if r["strip_before"] and r["strip_after"]]
    if not rs: continue
    b = np.array([abs(r["strip_before"][0]) for r in both]); a = np.array([abs(r["strip_after"][0]) for r in both])
    print(f"{k}: {len(rs)} stretches read, strip found before and after on {len(both)}; |strip centre| median {np.median(b):.2f} -> {np.median(a):.2f} m,"
          f" mean {b.mean():.2f} -> {a.mean():.2f}, within 0.3 m: {(b<=0.3).sum()} -> {(a<=0.3).sum()}, worse by >0.2: {((a-b)>0.2).sum()}")
