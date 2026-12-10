"""Where is an unmapped street sidewalk? Brightness across it on the 2023 aerial, in stretches, as numbers.
For each stretch: the median profile across the street side; the sidewalk's middle = the centroid of the
brightness above the lawn on either side, its width = that excess / (concrete - lawn) (a strip narrower than
the picture's 50 cm pixels shows as a dimmer, wider bump with the same area).
usage: sidewalk.py ROOT x|y LO,HI ALONG0,ALONG1 [--stretch 5] [--concrete 185]
   x: the street runs north-south and LO,HI are x values across the side; y: east-west."""
import argparse, re, json, sys
import numpy as np
sys.path.insert(0, __import__("os").path.dirname(__file__))
from prof import Pic, profile

ap = argparse.ArgumentParser()
ap.add_argument("root"); ap.add_argument("across"); ap.add_argument("span"); ap.add_argument("along")
ap.add_argument("--stretch", type=float, default=5.0); ap.add_argument("--concrete", type=float, default=175.0)
ap.add_argument("--contrast", type=float, default=25.0); ap.add_argument("--window", default=None)
ap.add_argument("--pic", default="auto"); ap.add_argument("--json", default=None); ap.add_argument("--quiet", action="store_true")
a = ap.parse_args(['ab:' + q if re.fullmatch(r'-?\d+(\.\d+)?,-?\d+(\.\d+)?', q) else q for q in sys.argv[1:]])
lo, hi = map(float, a.span.removeprefix('ab:').split(",")); s0, s1 = sorted(map(float, a.along.removeprefix('ab:').split(",")))
pic = Pic(a.root, a.pic)
rows = []
for t in np.arange(s0, s1 - a.stretch / 2, a.stretch):
    key, pr = profile(pic, a.across, lo, hi, (t, t + a.stretch), 0.1)
    c = np.array([p[0] for p in pr]); v = np.array([p[1] for p in pr]); rb = np.array([p[2] for p in pr])
    i = int(np.argmax(v))
    # lawn on each side: the lowest median brightness within 2.5 m of the peak on that side
    L = v[max(0, i - 25): i + 1].min() if i > 0 else v[0]; Rr = v[i: i + 26].min()
    base = max(L, Rr)
    ex = np.clip(v - base, 0, None)
    # the bump: contiguous run round the peak where excess > 0
    j0, j1 = i, i
    while j0 > 0 and ex[j0 - 1] > 0: j0 -= 1
    while j1 < len(ex) - 1 and ex[j1 + 1] > 0: j1 += 1
    e = ex[j0: j1 + 1]; cc = c[j0: j1 + 1]
    if e.sum() == 0: continue
    mid = float((e * cc).sum() / e.sum()); width = float(e.sum() * 0.1 / max(1.0, a.concrete - base))
    rows.append({"from": round(float(t), 1), "to": round(float(t + a.stretch), 1), "peak": round(float(v[i])), "lawn": round(float(base)),
                 "middle": round(mid, 2), "width": round(width, 2), "peak_rb": round(float(rb[i]), 1)})
    if not a.quiet:
        print(f"{t:7.1f}..{t + a.stretch:7.1f}  peak {v[i]:4.0f} at {c[i]:7.2f}  lawn {base:4.0f}  middle {mid:7.2f}  width {width:4.2f}  r-b {rb[i]:+.0f}")
good = [r for r in rows if r["peak"] - r["lawn"] >= a.contrast and r["width"] >= 0.3]
fit = None
if len(good) >= 3:
    t = np.array([(r["from"] + r["to"]) / 2 for r in good]); m = np.array([r["middle"] for r in good]); w = np.array([r["width"] for r in good])
    keep = np.ones(len(t), bool)
    for _ in range(4):                       # a straight line, stretches more than 3 times the median miss left out
        b, c0 = np.polyfit(t[keep], m[keep], 1); res = m - (c0 + b * t)
        mad = np.median(np.abs(res[keep])) + 1e-3
        keep = np.abs(res) <= max(0.35, 3 * 1.4826 * mad)
    b, c0 = np.polyfit(t[keep], m[keep], 1); res = m - (c0 + b * t)
    ww = w[keep]
    fit = {"ends": [[round(float(c0 + b * s0), 2), s0], [round(float(c0 + b * s1), 2), s1]], "rms": round(float(np.sqrt(np.mean(res[keep] ** 2))), 2),
           "stretches": int(len(rows)), "used": int(keep.sum()), "width_median": round(float(np.median(ww)), 2),
           "width_quartiles": [round(float(np.percentile(ww, 25)), 2), round(float(np.percentile(ww, 75)), 2)], "concrete_ref": a.concrete}
    print(f"stretches {len(rows)}, used {keep.sum()} of {len(good)} clear: middle {fit['ends'][0][0]} at {s0} -> {fit['ends'][1][0]} at {s1}, rms {fit['rms']},"
          f" width median {fit['width_median']} (quartiles {fit['width_quartiles']})")
if a.json:
    json.dump({"rows": rows, "fit": fit}, open(a.json, "w"), indent=0)
