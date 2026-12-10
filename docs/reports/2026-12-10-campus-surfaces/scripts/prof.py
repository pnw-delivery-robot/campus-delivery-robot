"""Brightness of the 2023 aerial across an edge, as numbers, on either picture (15 cm route picture where it
reaches, else the 50 cm campus picture). Same method as tools/campus_photo_profile.py: each value is the median
over a stretch of the other coordinate; an edge is where brightness passes half way across a jump.

usage: prof.py ROOT x|y A,B --over C,D [--pic 50|15|auto] [--step 0.1] [--jump 30]
"""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image


class Pic:
    def __init__(self, root, which="auto"):
        root = Path(root)
        meta = json.loads((root / "worlds_src/indiana/meta.json").read_text())
        lat0, lon0 = meta["lat0"], meta["lon0"]
        kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
        self.p = {}
        for key in ("route_img", "img"):
            e = meta[key]["ext"]
            ext = ((e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx, (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky)
            self.p[key] = (ext, None, root / "worlds_src/indiana" / meta[key]["file"])
        self.which = which

    def _get(self, key):
        ext, a, f = self.p[key]
        if a is None:
            a = np.asarray(Image.open(f).convert("RGB")).astype(np.float32)
            self.p[key] = (ext, a, f)
        return ext, a

    def key_for(self, xs, ys):
        if self.which == "50":
            return "img"
        if self.which == "15":
            return "route_img"
        (x0, x1, y0, y1), _, _ = self.p["route_img"]
        return "route_img" if (min(xs) >= x0 and max(xs) < x1 and min(ys) > y0 and max(ys) <= y1) else "img"

    def sample(self, xs, ys, key):
        (x0, x1, y0, y1), a = self._get(key)
        H, W, _ = a.shape
        u = (np.asarray(xs) - x0) / (x1 - x0) * W - 0.5
        v = (y1 - np.asarray(ys)) / (y1 - y0) * H - 0.5
        u0 = np.clip(np.floor(u).astype(int), 0, W - 2); v0 = np.clip(np.floor(v).astype(int), 0, H - 2)
        fu = np.clip(u - u0, 0, 1)[..., None]; fv = np.clip(v - v0, 0, 1)[..., None]
        return (a[v0, u0] * (1 - fu) * (1 - fv) + a[v0, u0 + 1] * fu * (1 - fv) + a[v0 + 1, u0] * (1 - fu) * fv
                + a[v0 + 1, u0 + 1] * fu * fv)


def profile(pic, along, a, b, over, step=0.1, key=None):
    lo, hi = sorted(over)
    cs = np.arange(a, b + (step if b > a else -step) / 2, step if b > a else -step)
    os_ = np.arange(lo, hi + 1e-6, 0.15)
    C, O = np.meshgrid(cs, os_, indexing="ij")
    xs, ys = (C, O) if along == "x" else (O, C)
    key = key or pic.key_for([xs.min(), xs.max()], [ys.min(), ys.max()])
    px = pic.sample(xs, ys, key)                       # (nc, no, 3)
    lum = 0.299 * px[..., 0] + 0.587 * px[..., 1] + 0.114 * px[..., 2]
    rb = px[..., 0] - px[..., 2]
    chroma = px.max(-1) - px.min(-1)
    return key, [(float(c), float(np.median(l)), float(np.median(r)), float(np.median(ch)))
                 for c, l, r, ch in zip(cs, lum, rb, chroma)]


def edges(prof, jump=30.0, span=0.6):
    c = np.array([p[0] for p in prof]); v = np.array([p[1] for p in prof])
    n = max(1, int(round(span / abs(c[1] - c[0]))))
    d = np.abs(v[n:] - v[:-n]); out, i = [], 0
    while i < len(d):
        if d[i] <= jump:
            i += 1; continue
        j = i
        while j + 1 < len(d) and d[j + 1] > jump:
            j += 1
        first, last = max(0, i - 1), min(len(v) - 1, j + n + 1)
        mid = (v[first] + v[last]) / 2
        cross = min(range(i, min(len(v) - 1, j + n) + 1), key=lambda q: abs(v[q] - mid))
        out.append((float(c[cross]), float(v[first]), float(v[last]), float(prof[first][2]), float(prof[last][2])))
        i = j + n + 1
    return out


if __name__ == "__main__":
    import argparse, re
    ap = argparse.ArgumentParser()
    ap.add_argument("root"); ap.add_argument("along"); ap.add_argument("ends")
    ap.add_argument("--over", required=True); ap.add_argument("--pic", default="auto")
    ap.add_argument("--step", type=float, default=0.1); ap.add_argument("--jump", type=float, default=30.0)
    ap.add_argument("--span", type=float, default=0.6); ap.add_argument("--every", type=float, default=0.5)
    a = ap.parse_args(['ab:' + q if re.fullmatch(r'-?\d+(\.\d+)?,-?\d+(\.\d+)?', q) else q for q in sys.argv[1:]])
    pic = Pic(a.root, a.pic)
    c0, c1 = map(float, a.ends.removeprefix('ab:').split(",")); o0, o1 = map(float, a.over.removeprefix('ab:').split(","))
    key, pr = profile(pic, a.along, c0, c1, (o0, o1), a.step)
    print(f"{key}: lum along {a.along} {c0}..{c1}, median over {o0}..{o1}")
    ev = max(1, int(round(a.every / a.step)))
    print(" ".join(f"{c:.1f}:{v:.0f}/{rb:+.0f}" for c, v, rb, ch in pr[::ev]))
    for c, b0, b1, r0, r1 in edges(pr, a.jump, a.span):
        print(f"  edge at {c:.2f}: {b0:.0f}({r0:+.0f}) -> {b1:.0f}({r1:+.0f})")
