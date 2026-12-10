"""Crops of the aerial (15 cm where it reaches, else 50 cm) beside the painted surface, for a list of places.
usage: look.py ROOT SHARE OUT.png cx,cy,w,h[,title] ...   (also draws site patches of EXTRA and walk lines)"""
import json, math, sys
from pathlib import Path
import numpy as np, yaml
from PIL import Image, ImageDraw
ROOT, SHARE, OUT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
meta = json.loads((ROOT / "worlds_src/indiana/meta.json").read_text())
lat0, lon0 = meta["lat0"], meta["lon0"]; kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
def ext(key):
    e = meta[key]["ext"]; return ((e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx, (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky)
P = {k: (ext(k), Image.open(ROOT / "worlds_src/indiana" / meta[k]["file"]).convert("RGB")) for k in ("route_img", "img")}
tex = SHARE / "models/pnw_ground/materials/textures"
def col(name):
    s = np.asarray(Image.open(tex / f"{name}_surface.png")); c = np.zeros(s.shape + (3,), np.uint8)
    c[s == 0] = (110, 150, 90); c[s == 80] = (215, 212, 200); c[s == 160] = (70, 70, 75); c[s == 240] = (170, 160, 140)
    return Image.fromarray(c)
S = {"route_img": (ext("route_img"), col("route")), "img": (ext("img"), col("aerial"))}
extra = yaml.safe_load(open(ROOT / "worlds_src/pnw_hammond_extra.yaml"))
graph = json.loads((SHARE / "campus/pnw_hammond.geojson").read_text())
truth = json.loads((SHARE / "campus/truth.json").read_text())
route = json.loads((SHARE / "campus/route_sulb_calumet.json").read_text())
rpts = route.get("waypoints") or route.get("points") or route
rows = []
for spec in sys.argv[4:]:
    f = spec.split(","); cx, cy, w, h = map(float, f[:4]); title = ",".join(f[4:])
    bx0, bx1, by0, by1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    (rx0, rx1, ry0, ry1), _ = P["route_img"]
    key = "route_img" if (bx0 >= rx0 and bx1 <= rx1 and by0 >= ry0 and by1 <= ry1) else "img"
    ppm = float(__import__("os").environ.get("PX", "420")) / max(w, h); W, H = int(w * ppm), int(h * ppm)
    def crop(e_img, rs):
        (x0, x1, y0, y1), img = e_img; mx, my = (x1 - x0) / img.width, (y1 - y0) / img.height
        return img.transform((W, H), Image.EXTENT, ((bx0 - x0) / mx, (y1 - by1) / my, (bx1 - x0) / mx, (y1 - by0) / my), rs)
    ims = [crop(P[key], Image.BICUBIC), crop(S[key], Image.NEAREST)]
    Pt = lambda x, y: ((x - bx0) * ppm, (by1 - y) * ppm)
    step = 5 if max(w, h) <= 60 else 10 if max(w, h) <= 150 else 20
    for k, im in enumerate(ims):
        d = ImageDraw.Draw(im)
        for gx in range(int(math.ceil(bx0 / step)) * step, int(bx1) + 1, step): d.line([Pt(gx, by0), Pt(gx, by1)], fill=(255, 255, 0)); d.text((Pt(gx, by1)[0] + 2, 2), str(gx), fill=(255, 255, 0))
        for gy in range(int(math.ceil(by0 / step)) * step, int(by1) + 1, step): d.line([Pt(bx0, gy), Pt(bx1, gy)], fill=(255, 255, 0)); d.text((2, Pt(bx0, gy)[1] + 2), str(gy), fill=(255, 255, 0))
        if k == 1:
            for b in truth["buildings"]: d.polygon([Pt(*p) for p in b["pts"]], outline=(255, 0, 0))
            for ft in graph["features"]:
                if ft["geometry"]["type"] == "MultiLineString":
                    for ln in ft["geometry"]["coordinates"]: d.line([Pt(*p) for p in ln], fill=(0, 0, 255), width=1)
            for sp in extra.get("site_patches", []): d.polygon([Pt(*p) for p in sp["pts"]], outline=(255, 0, 255))
            try: d.line([Pt(p[0], p[1]) for p in rpts], fill=(255, 128, 0), width=2)
            except Exception: pass
    row = Image.new("RGB", (2 * W + 8, H + 16), (255, 255, 255)); ImageDraw.Draw(row).text((4, 2), f"{title} ({key}) {cx},{cy} {w}x{h}", fill=(0, 0, 0))
    row.paste(ims[0], (0, 16)); row.paste(ims[1], (W + 8, 16)); rows.append(row)
Wt = max(r.width for r in rows); out = Image.new("RGB", (Wt, sum(r.height + 4 for r in rows)), (255, 255, 255)); y = 0
for r in rows: out.paste(r, (0, y)); y += r.height + 4
out.save(OUT); print(OUT, out.size)
