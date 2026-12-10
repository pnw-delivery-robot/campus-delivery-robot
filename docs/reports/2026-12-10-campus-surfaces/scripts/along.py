"""What the model's surface is along a line (share lawn / pavement / car). usage: along.py ROOT SHARE 'name|ax,ay|bx,by' ..."""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT, SHARE = Path(sys.argv[1]), Path(sys.argv[2])
meta = json.loads((ROOT / "worlds_src/indiana/meta.json").read_text())
lat0, lon0 = meta["lat0"], meta["lon0"]; kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
s = np.asarray(Image.open(SHARE / "models/pnw_ground/materials/textures/aerial_surface.png")); H, W = s.shape
e = meta["img"]["ext"]; x0, x1, y0, y1 = (e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx, (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky
names = {0: "lawn", 80: "pavement", 160: "car", 240: "pad"}
for spec in sys.argv[3:]:
    n, a, b = spec.split("|"); ax, ay = map(float, a.split(",")); bx, by = map(float, b.split(","))
    L = math.hypot(bx - ax, by - ay); t = np.linspace(0, 1, int(L / 0.25))
    xs, ys = ax + (bx - ax) * t, ay + (by - ay) * t
    v = s[np.clip(((y1 - ys) / (y1 - y0) * H).astype(int), 0, H - 1), np.clip(((xs - x0) / (x1 - x0) * W).astype(int), 0, W - 1)]
    print(f"{n}: {L:.0f} m  " + "  ".join(f"{names[k]} {np.mean(v == k) * 100:.0f}%" for k in names if np.any(v == k)))
