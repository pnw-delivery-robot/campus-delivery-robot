"""Contact sheet: per place a photo crop and the painted surface, 2 places per row. usage: sheet.py ROOT SHARE OUT.png ragged.json idx,idx,..."""
import json, sys, os, subprocess
from PIL import Image
ROOT, SHARE, OUT, RJ, IDX = sys.argv[1:6]
rr = json.load(open(RJ)); idx = [int(i) for i in IDX.split(",")]
specs = []
for i in idx:
    r = rr[i]; b = r["box"]; cx = (b[0] + b[2]) / 2; cy = (b[1] + b[3]) / 2; s = max(b[2] - b[0] + 12, b[3] - b[1] + 12, 24)
    specs.append(f"{cx:.1f},{cy:.1f},{s:.0f},{s:.0f},#{i} {r['area_m2']}m2 d{r['d']:.0f}")
tmp = OUT + ".tmp.png"
env = dict(os.environ, PX="220")
subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "look.py"), ROOT, SHARE, tmp] + specs, check=True, env=env, capture_output=True)
im = Image.open(tmp); n = len(specs); h = im.height // n
rows = [im.crop((0, k * h, im.width, (k + 1) * h)) for k in range(n)]
W = im.width; out = Image.new("RGB", (2 * W + 10, ((n + 1) // 2) * h), (255, 255, 255))
for k, r in enumerate(rows): out.paste(r, ((k % 2) * (W + 10), (k // 2) * h))
out.save(OUT); os.remove(tmp); print(OUT, out.size)
