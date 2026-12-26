# /// script
# dependencies = ["pyyaml"]
# ///
"""Do the flat parts fit the sheets the shopping list names? Every cut part as its bounding rectangle, GAP mm between parts and to the sheet's edge.

A rectangle is a safe size for a part (an L-shaped arm could be nested tighter by hand). Sizes are read from the same outlines as the DXF files.

    cd cad && cad run src/sheets.py
"""
import cut_files as cut
import make_files as mf

GAP = 3.0                 # between two parts and to the sheet's edge: room for the jet and for a clamp. Chosen
INCH = 25.4
# material -> the sheet to buy (x, y in mm), how many, and what to call it. check_all.py fails when the parts do not fit this many.
BUY = {"1/8 in 6061-T6": ((12 * INCH, 12 * INCH), 3, "1/8 x 12 x 12 in"), "1/4 in 6061-T6": ((12 * INCH, 24 * INCH), 1, "1/4 x 12 x 24 in"),
       "1/8 in HDPE": ((24 * INCH, 24 * INCH), 1, "1/8 x 24 x 24 in")}
EXTRA = [("cut_coupon", "1/4 in 6061-T6", 1)]       # the second test coupon


def sizes():
    """material -> [(name, w, h)] one entry per piece to cut."""
    out = {}
    for name, (material, n) in mf.CUTS.items():
        if material not in BUY:
            continue
        b = getattr(cut, name)().shape.bounding_box().size
        out.setdefault(material, []).extend([(name, b.X, b.Y)] * n)
    for name, material, n in EXTRA:
        b = getattr(cut, name)().shape.bounding_box().size
        out[material].extend([(name, b.X, b.Y)] * n)
    return out


def pack(rects, W, H):
    """Sheets needed for the rectangles: free-rectangle packing, each part where it leaves the least short side, either way up. Returns a list of sheets,
    each a list of (name, x, y, w, h)."""
    todo = sorted(rects, key=lambda r: -max(r[1], r[2]))
    bins = []
    for name, w, h in todo:
        w, h = w + GAP, h + GAP
        best = None
        for bi, free in enumerate(bins):
            for fi, (_, _, fw, fh) in enumerate(free["free"]):
                for a, b in ((w, h), (h, w)):
                    if a <= fw + 1e-6 and b <= fh + 1e-6:
                        score = (bi, min(fw - a, fh - b))
                        if best is None or score < best[0]:
                            best = (score, bi, fi, a, b)
            if best:
                break
        if best is None:
            bins.append({"free": [(GAP, GAP, W - GAP, H - GAP)], "put": []})
            fx, fy, fw, fh = bins[-1]["free"][0]
            a, b = (w, h) if w <= fw + 1e-6 and h <= fh + 1e-6 else (h, w)
            if a > fw + 1e-6 or b > fh + 1e-6:
                raise ValueError(f"{name} ({w - GAP:.0f} x {h - GAP:.0f}) is larger than the sheet {W:.0f} x {H:.0f}")
            best = (None, len(bins) - 1, 0, a, b)
        _, bi, fi, a, b = best
        fx, fy, fw, fh = bins[bi]["free"].pop(fi)
        bins[bi]["put"].append((name, fx, fy, a - GAP, b - GAP))
        if fw - a < fh - b:                                  # split the rest into two free rectangles, the larger one kept whole
            bins[bi]["free"] += [(fx + a, fy, fw - a, b), (fx, fy + b, fw, fh - b)]
        else:
            bins[bi]["free"] += [(fx, fy + b, a, fh - b), (fx + a, fy, fw - a, fh)]
    return [b["put"] for b in bins]


def plan():
    """material -> {"buy": text, "have": count, "need": count, "sheets": the packing, "used": share of the bought area}."""
    out = {}
    for material, rects in sizes().items():
        (W, H), have, text = BUY[material]
        packed = pack(rects, W, H)
        area = sum(w * h for _, w, h in rects)
        out[material] = {"buy": text, "have": have, "need": len(packed), "sheets": packed, "pieces": len(rects), "used": area / (W * H * have)}
    return out


def table(plan_):
    rows = ["| Material | Sheet to buy | Count | Pieces on it | Area used |", "| --- | --- | --- | --- | --- |"]
    for material, v in plan_.items():
        rows.append(f"| {material} | {v['buy']} | {v['have']} | {v['pieces']} | {100 * v['used']:.0f} % |")
    return "\n".join(rows)


if __name__ == "__main__":
    for material, rects in sizes().items():
        for label, W, H in (("12 x 12 in", 12 * INCH, 12 * INCH), ("12 x 24 in", 12 * INCH, 24 * INCH), ("24 x 24 in", 24 * INCH, 24 * INCH)):
            try:
                print(material, label, "sheets needed:", len(pack(rects, W, H)))
            except ValueError as e:  # noqa: PERF203 - nine tries in all, and each size must be tried after another one failed
                print(material, label, "no:", e)
    for material, v in plan().items():
        print(material, "buy", v["have"], "x", v["buy"], "needs", v["need"], f"{100 * v['used']:.0f} % used")
        for i, sheet in enumerate(v["sheets"]):
            print("  sheet", i + 1, [(n, round(x), round(y), round(w), round(h)) for n, x, y, w, h in sheet])
