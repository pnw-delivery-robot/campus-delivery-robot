"""Find doubtful ground in the painted surface map: paving islands on lawn, lawn islands in paving, ragged paving.
usage: doubt3.py ROOT SHARE OUT.json EXTRA.yaml"""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
ROOT, SHARE, OUT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
import yaml
EXTRA = yaml.safe_load(open(sys.argv[4]))
meta = json.loads((ROOT / "worlds_src/indiana/meta.json").read_text())
lat0, lon0 = meta["lat0"], meta["lon0"]; kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
tex = SHARE / "models/pnw_ground/materials/textures"
truth = json.loads((SHARE / "campus/truth.json").read_text())
graph = json.loads((SHARE / "campus/pnw_hammond.geojson").read_text())
rows = []
for key, name in (("route_img", "route"), ("img", "aerial")):
    s = np.asarray(Image.open(tex / f"{name}_surface.png")); H, W = s.shape
    ev = np.asarray(Image.open(tex / f"{name}_photo_concrete.png").resize((W, H), Image.NEAREST))
    e = meta[key]["ext"]; x0, x1, y0, y1 = (e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx, (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky
    mx, my = (x1 - x0) / W, (y1 - y0) / H; pa = mx * my
    to_px = lambda pts: [((x - x0) / mx, (y1 - y) / my) for x, y in pts]
    bm = Image.new("L", (W, H), 0); d = ImageDraw.Draw(bm)
    for b in truth["buildings"]: d.polygon(to_px(b["pts"]), fill=255)
    bld = np.asarray(bm) > 0
    lm = Image.new("L", (W, H), 0); d = ImageDraw.Draw(lm)
    for f in graph["features"]:
        if f["geometry"]["type"] == "MultiLineString":
            for ln in f["geometry"]["coordinates"]: d.line(to_px(ln), fill=255, width=max(1, int(round(3.0 / mx))))
    near_line = np.asarray(lm) > 0
    skip = np.zeros((H, W), bool)
    if key == "img":   # the route picture's area is read from the sharp map
        r = meta["route_img"]["ext"]; rx0, rx1, ry0, ry1 = (r["xmin"] - lon0) * kx, (r["xmax"] - lon0) * kx, (r["ymin"] - lat0) * ky, (r["ymax"] - lat0) * ky
        c0, c1 = int((rx0 - x0) / mx), int((rx1 - x0) / mx); r0, r1 = int((y1 - ry1) / my), int((y1 - ry0) / my)
        skip[max(0, r0):r1, max(0, c0):c1] = True
    pm = Image.new("L", (W, H), 0); d = ImageDraw.Draw(pm)
    for sp in EXTRA.get("site_patches", []): d.polygon(to_px(sp["pts"]), fill=255)
    patched = nd.binary_dilation(np.asarray(pm) > 0, iterations=max(1, int(round(0.5 / mx))))
    pave, lawn, car = s == 80, s == 0, (s == 160) | (s == 240)
    lawn &= ~bld
    def centre(sl, lab, i):
        yy, xx = np.nonzero(lab[sl] == i); cy, cx = yy.mean() + sl[0].start, xx.mean() + sl[1].start
        return [round(x0 + (cx + 0.5) * mx, 1), round(y1 - (cy + 0.5) * my, 1)]
    st = np.ones((3, 3))
    # A: paving islands on lawn
    lab, n = nd.label(pave, st); sls = nd.find_objects(lab)
    grow = lambda m, k: nd.binary_dilation(m, iterations=k)
    for i, sl in enumerate(sls, 1):
        comp = lab[sl] == i; area = comp.sum() * pa
        if area < 2 or area > 600: continue
        pad = tuple(slice(max(0, q.start - 8), q.stop + 8) for q in sl)
        c = np.zeros((pad[0].stop - pad[0].start, pad[1].stop - pad[1].start), bool)
        c[sl[0].start - pad[0].start: sl[0].stop - pad[0].start, sl[1].start - pad[1].start: sl[1].stop - pad[1].start] = comp
        c = c[: car[pad].shape[0], : car[pad].shape[1]]
        ring = grow(c, max(1, int(round(2.0 / mx)))) & ~c
        if (car[pad] & ring).any() or (bld[pad] & ring).any() or (near_line[pad] & c).any() or skip[pad][c].mean() > 0.5: continue
        seen = (ev[pad][c] == 255).mean()
        rows.append({"kind": "paving island on lawn", "map": name, "at": centre(sl, lab, i), "area_m2": round(area, 1), "photo_sure": round(float(seen), 2), "in_patch": bool(patched[pad][c].mean() > 0.5)})
    # B: lawn islands in paving
    lab, n = nd.label(lawn, st); sls = nd.find_objects(lab)
    for i, sl in enumerate(sls, 1):
        comp = lab[sl] == i; area = comp.sum() * pa
        if area < 1 or area > 250: continue
        pad = tuple(slice(max(0, q.start - 3), min(dim, q.stop + 3)) for q, dim in zip(sl, (H, W)))
        c = lab[pad] == i
        ring = grow(c, 2) & ~c
        if not ring.any() or skip[pad][c].mean() > 0.5: continue
        fp, fc, fb = (pave[pad] & ring).sum() / ring.sum(), (car[pad] & ring).sum() / ring.sum(), (bld[pad] & ring).sum() / ring.sum()
        if fp < 0.6: continue
        shadow = (ev[pad][c] == 128).mean()
        rows.append({"kind": "lawn patch in paving", "map": name, "at": centre(sl, lab, i), "area_m2": round(area, 1), "ring_paving": round(float(fp), 2), "ring_building": round(float(fb), 2), "photo_cannot_tell": round(float(shadow), 2), "by_patch": bool((patched[pad] & ring).any())})
    # C: ragged paving: what a 1 m opening and closing changes, in clusters
    k = max(1, int(round(1.0 / mx)))
    sm = nd.binary_closing(nd.binary_opening(pave, iterations=k), iterations=k)
    flip = (sm ^ pave) & ~skip & ~bld
    lab, n = nd.label(grow(flip, 2), st); sls = nd.find_objects(lab)
    nearcar = grow(car, max(1, int(round(0.75 / mx))))
    for i, sl in enumerate(sls, 1):
        f = (lab[sl] == i) & flip[sl]
        area = f.sum() * pa
        if area < 6: continue
        kerb, online = (f & nearcar[sl] & ~near_line[sl]).sum() * pa, (f & near_line[sl]).sum() * pa
        rows.append({"kind": "ragged paving edge", "map": name, "at": centre(sl, lab, i), "area_m2": round(area, 1),
                     "kerb_band_m2": round(kerb, 1), "on_walk_line_m2": round(online, 1), "elsewhere_m2": round(area - kerb - online, 1)})
    # C2: the same, without the kerb band the model draws along every car surface and without mapped walks
    other = flip & ~nearcar & ~near_line & ~patched
    lab, n = nd.label(grow(other, 2), st); sls = nd.find_objects(lab)
    for i, sl in enumerate(sls, 1):
        area = ((lab[sl] == i) & other[sl]).sum() * pa
        if area < 6: continue
        bb = [round(x0 + sl[1].start * mx, 1), round(y1 - sl[0].stop * my, 1), round(x0 + sl[1].stop * mx, 1), round(y1 - sl[0].start * my, 1)]
        rows.append({"kind": "ragged paving off walks and kerbs", "map": name, "at": centre(sl, lab, i), "area_m2": round(area, 1), "box": bb})
json.dump(rows, open(OUT, "w"), indent=0)
from collections import Counter
print(Counter((r["kind"], r["map"]) for r in rows))
for kind in ("paving island on lawn", "lawn patch in paving", "ragged paving edge", "ragged paving off walks and kerbs"):
    rr = sorted([r for r in rows if r["kind"] == kind], key=lambda r: -r["area_m2"])
    print(kind, len(rr), "total m2", round(sum(r["area_m2"] for r in rr)), "biggest:", [(r["at"], r["area_m2"]) for r in rr[:10]])

rr = [r for r in rows if r["kind"] == "ragged paving edge"]
print("ragged split m2: kerb band", round(sum(r["kerb_band_m2"] for r in rr)), "on walk lines", round(sum(r["on_walk_line_m2"] for r in rr)), "elsewhere", round(sum(r["elsewhere_m2"] for r in rr)))

sh = [r for r in rows if r["kind"] == "lawn patch in paving" and r["photo_cannot_tell"] >= 0.5]
print("lawn islands in shadow (photo cannot tell >= 0.5):", len(sh), round(sum(r["area_m2"] for r in sh)))
