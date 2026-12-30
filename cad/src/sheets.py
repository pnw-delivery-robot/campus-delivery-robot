# /// script
# dependencies = ["pyyaml"]
# ///
"""Do the flat parts fit the sheets the shopping list names? Every cut part as its bounding rectangle, GAP mm between parts and to the sheet's edge.

A rectangle is a safe size for a part (an L-shaped arm could be nested tighter by hand). Sizes are read from the same outlines as the DXF files.

    cd cad && cad run src/sheets.py
"""
import cut_files as cut
import frame
import hybrid_frame as hf
import make_files as mf

GAP = 3.0                 # between two parts and to the sheet's edge: room for a saw blade. Chosen
STACKED = ("cut_motor_plate", "cut_brake_plate", "cut_outer_plate")     # sawn too large, drilled as one stack, then filed to the line (make/README.md)
STACK_ROOM = 2.0          # mm left round each of those
INCH = 25.4
# material -> the sheet to buy (x, y in mm), how many, and what to call it. check_all.py fails when the parts do not fit this many.
BUY = {"1/8 in 6061-T6": ((12 * INCH, 24 * INCH), 1, "1/8 x 12 x 24 in"), "1/4 in 6061-T6": ((12 * INCH, 24 * INCH), 1, "1/4 x 12 x 24 in"),
       mf.PP: ((36 * INCH, 24 * INCH), 2, "4 mm corrugated, 36 x 24 in")}
KERF = 3.0                # a hacksaw's cut and filing the end square, mm of rail a piece


def room_round(name):
    return STACK_ROOM if name in STACKED else 0.0


def sizes():
    """material -> [(name, w, h)] one entry per piece to cut."""
    out = {}
    for name, (material, n) in mf.CUTS.items():
        if material not in BUY:
            continue
        b = getattr(cut, name)().shape.bounding_box().size
        m = 2 * room_round(name)
        out.setdefault(material, []).extend([(name, b.X + m, b.Y + m)] * n)
    for name, s in {"electronics_cover": frame.cover(), **frame.splash_covers()}.items():       # folded boxes, open below: their flat size
        b = s.bounding_box().size
        out[mf.PP].append((name, b.X + 2 * b.Z, b.Y + 2 * b.Z))
    return out


def pack_bars(lengths):
    """The rail's lengths laid on bars of hf.BAR_MM, each into the fullest bar that still has room. Returns a list of bars, each a list of lengths."""
    bars = []
    for v in sorted(lengths, reverse=True):
        room = [b for b in bars if sum(b) + v + KERF * (len(b) + 1) <= hf.BAR_MM]
        if room:
            max(room, key=sum).append(v)
        else:
            bars.append([v])
    return bars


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


def outline_of(name, x, y, w):
    """The part's own outline and holes where the packing puts it: (list of closed point lists, list of (x, y, diameter)). Turned a quarter where the packing turned it."""
    face = getattr(cut, name)().shape
    face = face if hasattr(face, "outer_wire") else face.faces()[0]
    b = face.bounding_box()
    turned = abs(b.size.X - w) > 0.01

    def put(p):
        px, py = p.X - b.min.X, p.Y - b.min.Y
        return (x + (py if turned else px), y + (b.size.X - px if turned else py))
    lines, holes = [], []
    for wire in [face.outer_wire(), *face.inner_wires()]:
        edges = wire.edges()
        if len(edges) == 1:
            c = edges[0].arc_center
            holes.append((*put(c), 2 * edges[0].radius))
        else:
            lines.append([put(wire.position_at(i / 400)) for i in range(400)])
    return lines, holes


def layout_svg(material):
    """The cut layout of the material's first sheet, true size (print at 100 %, on several pages): saw along the outlines, drill at the crosses. Metal only."""
    (W, H), _, text = BUY[material]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" height="{H + 12:.1f}mm" viewBox="0 -12 {W:.1f} {H + 12:.1f}" font-family="Arial, sans-serif">',
         f'<rect x="0" y="-12" width="{W:.1f}" height="{H + 12:.1f}" fill="#fff"/><text x="2" y="-4" font-size="5">{text}, {material}. Print at 100 %: this bar is 100 mm</text><rect x="180" y="-6" width="100" height="2"/>',
         f'<rect x="0" y="0" width="{W:.1f}" height="{H:.1f}" fill="#f4f6f8" stroke="#888" stroke-width="0.5"/>']
    for name, x, y, w, h in plan()[material]["sheets"][0]:
        m = room_round(name)
        lines, holes = outline_of(name, x + m, y + m, w - 2 * m)
        if m:
            o.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="none" stroke="#1f5fa8" stroke-width="0.4" stroke-dasharray="3 1.5"/>'
                     f'<text x="{x + w / 2:.1f}" y="{y + h - 5:.1f}" font-size="2.8" text-anchor="middle" fill="#1f5fa8">SAW ON THE DASHED LINE, drill 3.3 as a stack, then open up</text>')
        o += ['<polygon points="' + " ".join(f"{a:.2f},{b:.2f}" for a, b in p) + '" fill="#fff" stroke="#000" stroke-width="0.25"/>' for p in lines]
        for a, b, d in holes:
            o.append(f'<circle cx="{a:.2f}" cy="{b:.2f}" r="{d / 2:.2f}" fill="none" stroke="#c0392b" stroke-width="0.25"/><path d="M{a - 3:.2f} {b:.2f}h6M{a:.2f} {b - 3:.2f}v6" stroke="#c0392b" stroke-width="0.15"/>'
                     f'<text x="{a + 2:.2f}" y="{b - 2:.2f}" font-size="2.6" fill="#c0392b">{d:.3g}</text>')
        o.append(f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + 7:.1f}" font-size="3.6" text-anchor="middle" fill="#1f5fa8">{name.removeprefix("cut_").replace("_", " ")}</text>')
    return "\n".join([*o, "</svg>", ""])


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
