"""Thin strips of paving or lawn along building walls in the painted surface map (route picture where it reaches,
else the campus one). A sliver is a connected piece of one class within 2.5 m of a wall, thinner than 1.2 m
(an opening by 0.6 m removes it), at least 2 m2, whose other side is a different class.
usage: slivers.py ROOT SHARE OUT.json"""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
ROOT, SHARE, OUT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
meta = json.loads((ROOT / "worlds_src/indiana/meta.json").read_text())
lat0, lon0 = meta["lat0"], meta["lon0"]; kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
tex = SHARE / "models/pnw_ground/materials/textures"
truth = json.loads((SHARE / "campus/truth.json").read_text())
rows = []
for key, name in (("route_img", "route"), ("img", "aerial")):
    s = np.asarray(Image.open(tex / f"{name}_surface.png")); H, W = s.shape
    e = meta[key]["ext"]; x0, x1, y0, y1 = (e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx, (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky
    mx, my = (x1 - x0) / W, (y1 - y0) / H; pa = mx * my
    to_px = lambda pts: [((x - x0) / mx, (y1 - y) / my) for x, y in pts]
    bm = Image.new("L", (W, H), 0); d = ImageDraw.Draw(bm)
    for b in truth["buildings"]: d.polygon(to_px(b["pts"]), fill=255)
    bld = np.asarray(bm) > 0
    skip = np.zeros((H, W), bool)
    if key == "img":
        r = meta["route_img"]["ext"]; rx0, rx1, ry0, ry1 = (r["xmin"] - lon0) * kx, (r["xmax"] - lon0) * kx, (r["ymin"] - lat0) * ky, (r["ymax"] - lat0) * ky
        c0, c1 = int((rx0 - x0) / mx), int((rx1 - x0) / mx); r0, r1 = int((y1 - ry1) / my), int((y1 - ry0) / my)
        skip[max(0, r0):r1, max(0, c0):c1] = True
    near = nd.binary_dilation(bld, iterations=max(1, int(round(2.5 / mx)))) & ~bld
    k = max(1, int(round(0.6 / mx)))
    for cls, cname in ((80, "paving"), (0, "lawn")):
        m = (s == cls) & ~bld
        thin = m & ~nd.binary_opening(m, iterations=k)
        thin &= near & ~skip
        # a sliver touches the wall
        touch = nd.binary_dilation(bld, iterations=2)
        lab, n = nd.label(thin, np.ones((3, 3))); sls = nd.find_objects(lab)
        for i, sl in enumerate(sls, 1):
            c = lab[sl] == i; area = c.sum() * pa
            if area < 2 or not (touch[sl] & c).any(): continue
            yy, xx = np.nonzero(c)
            rows.append({"class": cname, "map": name, "at": [round(x0 + (xx.mean() + sl[1].start + .5) * mx, 1), round(y1 - (yy.mean() + sl[0].start + .5) * my, 1)],
                         "area_m2": round(area, 1), "len_m": round(max(c.shape[0] * my, c.shape[1] * mx), 1)})
json.dump(rows, open(OUT, "w"), indent=0)
for cname in ("paving", "lawn"):
    rr = sorted([r for r in rows if r["class"] == cname], key=lambda r: -r["area_m2"])
    print(cname, len(rr), "m2", round(sum(r["area_m2"] for r in rr)), [(r["at"], r["area_m2"], r["map"]) for r in rr[:25]])
