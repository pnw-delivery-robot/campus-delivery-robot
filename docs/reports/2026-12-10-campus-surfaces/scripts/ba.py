"""Rows of: 2023 aerial | surface before | surface after. usage: ba.py ROOT BEFORE_SHARE AFTER_SHARE OUT row... where row = 'cx,cy|w,h|ppm|title'"""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ROOT, SB, SA, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
meta = json.loads((ROOT / "worlds_src/indiana/meta.json").read_text())
lat0, lon0 = meta["lat0"], meta["lon0"]; kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
e = meta["img"]["ext"]; ext = ((e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx, (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky)
photo = Image.open(ROOT / "worlds_src/indiana" / meta["img"]["file"]).convert("RGB")
def col(share):
    s = np.asarray(Image.open(share / "models/pnw_ground/materials/textures/aerial_surface.png"))
    c = np.zeros(s.shape + (3,), np.uint8); c[s == 0] = (110, 150, 90); c[s == 80] = (215, 212, 200); c[s == 160] = (70, 70, 75); c[s == 240] = (170, 160, 140)
    return Image.fromarray(c)
before, after = col(SB), col(SA)
rows = []
for spec in sys.argv[5:]:
    c, wh, ppm, title = spec.split("|"); cx, cy = map(float, c.split(",")); w, h = map(float, wh.split(",")); ppm = float(ppm)
    bx0, bx1, by0, by1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2; W, H = int(w * ppm), int(h * ppm)
    def crop(img, rs):
        x0, x1, y0, y1 = ext; mx, my = (x1 - x0) / img.width, (y1 - y0) / img.height
        return img.transform((W, H), Image.EXTENT, ((bx0 - x0) / mx, (y1 - by1) / my, (bx1 - x0) / mx, (y1 - by0) / my), rs)
    ims = [crop(photo, Image.BICUBIC), crop(before, Image.NEAREST), crop(after, Image.NEAREST)]
    for im in ims:
        d = ImageDraw.Draw(im); P = lambda x, y: ((x - bx0) * ppm, (by1 - y) * ppm)
        for gx in range(int(math.ceil(bx0 / 20)) * 20, int(bx1) + 1, 20): d.line([P(gx, by0), P(gx, by1)], fill=(255, 255, 0)); d.text((P(gx, by1)[0] + 2, 2), str(gx), fill=(255, 255, 0))
        for gy in range(int(math.ceil(by0 / 20)) * 20, int(by1) + 1, 20): d.line([P(bx0, gy), P(bx1, gy)], fill=(255, 255, 0)); d.text((2, P(bx0, gy)[1] + 2), str(gy), fill=(255, 255, 0))
    row = Image.new("RGB", (3 * W + 16, H + 20), (255, 255, 255)); ImageDraw.Draw(row).text((4, 4), title, fill=(0, 0, 0))
    for k, im in enumerate(ims): row.paste(im, (k * (W + 8), 20))
    rows.append(row)
Wt = max(r.width for r in rows); out = Image.new("RGB", (Wt, 22 + sum(r.height + 6 for r in rows)), (255, 255, 255))
ImageDraw.Draw(out).text((4, 4), "2023 IndianaMap aerial, 50 cm (CC0)   |   model's ground before   |   after      (lawn green, paving light, car surface dark; metres)", fill=(0, 0, 0))
y = 22
for r in rows: out.paste(r, (0, y)); y += r.height + 6
out.save(OUT, quality=86); print(out.size)
