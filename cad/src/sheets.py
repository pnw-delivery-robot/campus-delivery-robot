# /// script
# dependencies = ["pyyaml", "ezdxf"]
# ///
"""Do the flat parts fit the sheets the shopping list names? Every cut part as its bounding rectangle, GAP mm between parts and to the sheet's edge.

A rectangle is a safe size for a part (an L-shaped arm could be nested tighter by hand). Sizes are read from the same outlines as the DXF files.

    cd cad && cad run src/sheets.py
"""
import math

import cut_files as cut
import flats
import hybrid_frame as hf
import make_files as mf

GAP = 3.0                 # between two parts and to the sheet's edge: room for a saw blade. Chosen
STACKED = ("cut_motor_plate", "cut_brake_plate", "cut_outer_plate")     # sawn too large, drilled as one stack, then filed to the line (make/README.md)
STACK_ROOM = 2.0          # mm left round each of those
INCH = 25.4
# material -> the sheet to buy (x, y in mm), how many, and what to call it. check_all.py fails when the parts do not fit this many.
BUY = {"1/8 in 6061-T6": ((12 * INCH, 24 * INCH), 1, "1/8 x 12 x 24 in"), "1/4 in 6061-T6": ((12 * INCH, 24 * INCH), 1, "1/4 x 12 x 24 in"),
       mf.PP: ((36 * INCH, 24 * INCH), 2, "4 mm corrugated, 36 x 24 in")}
FOAM_TOP = (256.0, hf.params.mm(hf.params.load()["body"]["bucket"]["block"]))  # the piece glued on the foam block's top (frame.cargo_block)
KERF = 3.0                # a hacksaw's cut and filing the end square, mm of rail a piece


def room_round(name):
    return STACK_ROOM if name in STACKED else 0.0


# The plastic sheet's flutes: the floor's run along the cart, the tray's across it. FLUTED says which way round each must lie when the flutes run along the sheet's
# SHORT side ("up" = its x along the sheet's short side). If the bought sheets have them along the long side, both turn a quarter: that fits two sheets too (__main__ tries it).
FLUTED = {"cut_floor": "up", "cut_tray": "across"}


def sizes(flutes="short"):
    """material -> [(name, w, h)] one entry per piece to cut."""
    out = {}
    for name, (material, n) in mf.CUTS.items():
        if material not in BUY:
            continue
        b = getattr(cut, name)().shape.bounding_box().size
        m = 2 * room_round(name)
        size = (b.X + m, b.Y + m)
        if name in FLUTED and (FLUTED[name] == "up") == (flutes == "short"):
            size = size[::-1]
        out.setdefault(material, []).extend([(name, *size)] * n)
    for name, s in flats.boxes().items():                    # folded boxes, open below: their flat size
        b = s.bounding_box().size
        out[mf.PP].append((name, b.X + 2 * b.Z, b.Y + 2 * b.Z))
    out[mf.PP].append(("foam_block_top", *FOAM_TOP))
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
                for a, b in ((w, h),) if name in FLUTED else ((w, h), (h, w)):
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


def _place(p, x, y, box, turned):
    """A point of a part's own flat drawing, where the packing puts the part."""
    px, py = p[0] - box[0], p[1] - box[1]
    return (x + (py if turned else px), y + (box[2] - px if turned else py))


def outline_of(name, x, y, w):
    """The part's own outline and holes where the packing puts it: (closed point lists, [(x, y, diameter, cut last?)], fold lines). Turned a quarter where the packing turned it."""
    folds = []
    if name in flats.boxes():
        face, folds = flats.flat(flats.boxes()[name])
    elif name == "foam_block_top":
        face = flats.bd.make_face(flats.bd.Rectangle(*FOAM_TOP).edges())
    else:
        face = getattr(cut, name)().shape
    face = face if hasattr(face, "outer_wire") else face.faces()[0]
    b = face.bounding_box()
    box = (b.min.X, b.min.Y, b.size.X)
    turned = abs(b.size.X - w) > 0.01
    last = hf.cut_last() if name == "cut_floor" else []
    lines, holes = [], []
    for wire in [face.outer_wire(), *face.inner_wires()]:
        edges = wire.edges()
        if len(edges) == 1:
            c = edges[0].arc_center
            wx, wy = c.X + hf.numbers()["x0"], c.Y - hf.numbers()["half"]                    # the floor's corner in the cart
            holes.append((*_place((c.X, c.Y), x, y, box, turned), 2 * edges[0].radius, any(abs(wx - u) < 0.6 and abs(wy - v) < 0.6 for u, v in last)))
    lines = [[_place(p, x, y, box, turned) for p in pts] for pts, wire in zip(flats.outline(face), [face.outer_wire(), *face.inner_wires()]) if len(wire.edges()) > 1]
    return lines, holes, [[_place(p, x, y, box, turned) for p in f] for f in folds], turned


# Which face the layout is glued on, for the plates of which there are a left and a right one: every one is drawn with the cart's front to the right (cut_files.py)
PAIRED = {"cut_motor_plate": ("LEFT side: sink the BACK face", "RIGHT side: sink THIS face"), "cut_outer_plate": ("LEFT side: sink THIS face", "RIGHT side: sink the BACK face"),
          "cut_brake_plate": ("LEFT side: this face to the motor", "RIGHT side: this face to the wheel"),
          "cut_drive_plate": ("LEFT side: this face to the middle", "RIGHT side: this face outward"), "cut_antitip_arm": ("LEFT side: this face to the middle", "RIGHT side: this face outward")}


FRONT_RIGHT = (*PAIRED, "cut_floor", "cut_tray", "cut_estop_plate", "cut_gps_plate", "cut_l2_cheek")      # their drawings have the cart's front to the right (cut_files.py)
NOTES = {"cut_estop_plate": ("TOP: sink this face, M6.", "Long end to the cart's REAR"), "cut_gps_plate": ("TOP: sink this face, M6.", "Long end to the cart's RIGHT"),
         "cut_l2_plate": ("The LiDAR's side.", "Sink the BACK, M3"), "cut_floor": ("TOP, this side up",), "cut_tray": ("TOP, this side up",)}


def piece(name, n, x, y, w, h, H):
    """One plate of a layout as SVG lines, its lower left corner at x, y on a sheet H high. n: which of the pieces with this name."""
    m, o = room_round(name), []
    lines, holes, folds, turned = outline_of(name, x + m, y + m, w - 2 * m)
    # a drawing's y runs up, a picture's runs down: turned over here, or the print would be a mirror image (it was until 30 Dec 2026)
    lines, folds = [[(a, H - b) for a, b in p] for p in lines], [[(a, H - b) for a, b in p] for p in folds]
    holes, y = [(a, H - b, d, last) for a, b, d, last in holes], H - y - h
    if m:
        o.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="none" stroke="#1f5fa8" stroke-width="0.4" stroke-dasharray="3 1.5"/>')
    o += ['<polygon points="' + " ".join(f"{a:.2f},{b:.2f}" for a, b in p) + '" fill="#fff" stroke="#000" stroke-width="0.25"/>' for p in lines]
    o += [f'<path d="M{a[0]:.2f} {a[1]:.2f}L{b[0]:.2f} {b[1]:.2f}" stroke="#c0392b" stroke-width="0.4" stroke-dasharray="4 2"/>' for a, b in folds]
    for a, b, d, last in holes:
        c = "#e08a00" if last else "#c0392b"
        o.append(f'<circle cx="{a:.2f}" cy="{b:.2f}" r="{d / 2:.2f}" fill="none" stroke="{c}" stroke-width="0.25"/><path d="M{a - 3:.2f} {b:.2f}h6M{a:.2f} {b - 3:.2f}v6" stroke="{c}" stroke-width="0.15"/>'
                 f'<text x="{a + 2:.2f}" y="{b - 2:.2f}" font-size="2.6" fill="{c}">{math.floor(10 * d + 0.01) / 10:g}</text>')
    o.append(f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + 7:.1f}" font-size="3.6" text-anchor="middle" fill="#1f5fa8">{name.removeprefix("cut_").replace("_", " ")}</text>')
    if name in PAIRED:
        o.append(f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + 12:.1f}" font-size="3.6" font-weight="bold" text-anchor="middle" fill="#1f5fa8">{PAIRED[name][n]}</text>')
    cx, cy = x + w / 2, y + h / 2
    for i, line in enumerate(NOTES.get(name, ())):
        o.append(f'<text x="{cx:.1f}" y="{cy + 12 + 5 * i:.1f}" font-size="3.6" font-weight="bold" text-anchor="middle" fill="#1f5fa8">{line}</text>')
    if name in FRONT_RIGHT:
        o.append(f'<g transform="translate({cx:.1f} {cy - 12:.1f}) rotate({90 if turned else 0})" fill="#1f5fa8" stroke="#1f5fa8"><path d="M-9 1.5h16m-3 -2l3 2l-3 2" fill="none" stroke-width="0.4"/>'
                 '<text x="-1" y="0" font-size="3" text-anchor="middle" stroke="none">FRONT</text></g>')
    if m:
        o.append(f'<text x="{cx:.1f}" y="{y + 5.5:.1f}" font-size="2.8" font-weight="bold" text-anchor="middle" fill="#1f5fa8">SAW ON THE DASHED LINE FIRST</text>')
    return o


def layout_svg(material, sheet=0):
    """The cut layout of one of the material's sheets, true size (print at 100 %, on several pages): saw along the outlines, drill at the crosses."""
    (W, H), _, text = BUY[material]
    plastic = material == mf.PP
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" height="{H + 12:.1f}mm" viewBox="0 -12 {W:.1f} {H + 12:.1f}" font-family="Arial, sans-serif">',
         f'<rect x="0" y="-12" width="{W:.1f}" height="{H + 12:.1f}" fill="#fff"/><text x="2" y="-4" font-size="5">{text}{f", sheet {sheet + 1}. Black: cut. Dashed red: score and fold. Orange holes: last, with the real parts in hand. The flutes run up and down" if plastic else ", " + material}. Print at 100 %: this bar is 100 mm</text><rect x="{W - 110:.0f}" y="-6" width="100" height="2"/>',
         f'<rect x="0" y="0" width="{W:.1f}" height="{H:.1f}" fill="#f4f6f8" stroke="#888" stroke-width="0.5"/>']
    seen = {}
    for name, x, y, w, h in plan()[material]["sheets"][sheet]:
        seen[name] = seen.get(name, 0) + 1
        o += piece(name, seen[name] - 1, x, y, w, h, H)
    return "\n".join([*o, "</svg>", ""])


PAGE = (196.0, 236.0)      # what a letter page shows of a drawing, mm: 10 mm margins, 22 mm for the title and the ruler
JOIN = 10.0                # two pages of one large piece overlap by this much


def plates_html():
    """Every piece of the two metal sheets, and the plastic floor and tray, true size on letter pages: open it in a browser and print at 100 %."""
    o = ['<!doctype html><html lang="en"><meta charset="utf-8"><title>Plates, true size</title><style>@page{size:letter portrait;margin:10mm}body{margin:0;font-family:Arial,sans-serif}'
         'svg{display:block;break-after:page;page-break-after:always}</style>']
    jobs, seen = [], {}
    for material, v in plan().items():
        for name, _, _, w, h in (r for sheet in v["sheets"] for r in sheet):
            if material != mf.PP or name in FLUTED:
                jobs.append((name, seen.get(name, 0), w, h, material))
                seen[name] = seen.get(name, 0) + 1
    for name, n, w, h, material in jobs:
        art = "".join(piece(name, n, 0, 0, w, h, h))
        across, up = (1 if a <= b else math.ceil((a - JOIN) / (b - JOIN)) for a, b in zip((w, h), PAGE))
        for i in range(across):
            for j in range(up):
                x0, y0 = i * (PAGE[0] - JOIN), j * (PAGE[1] - JOIN)
                where = f"page {i + 1} across, {j + 1} down, of {across} x {up}: lay the blue lines of two pages on each other, this side is the TOP" if across * up > 1 else "one page"
                joins = "".join(f'<path d="M{k * (PAGE[0] - JOIN) + JOIN / 2:.1f} {y0:.1f}v{PAGE[1]:.0f}" stroke="#1f5fa8" stroke-width="0.2"/>' for k in range(1, across)) + \
                    "".join(f'<path d="M{x0:.1f} {k * (PAGE[1] - JOIN) + JOIN / 2:.1f}h{PAGE[0]:.0f}" stroke="#1f5fa8" stroke-width="0.2"/>' for k in range(1, up))
                o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{PAGE[0]:.0f}mm" height="{PAGE[1] + 21:.0f}mm" viewBox="0 0 {PAGE[0]:.0f} {PAGE[1] + 21:.0f}">'
                         f'<text x="0" y="5" font-size="4.5" font-weight="bold">{name.removeprefix("cut_").replace("_", " ")} {n + 1}, {material.split(",")[0]}</text><text x="0" y="10" font-size="3">{where}. Black: cut. Red: hole, '
                         f'diameter in mm. Orange: last.</text><path d="M0 13v4M0 15h100M100 13v4" stroke="#000" stroke-width="0.3"/><text x="103" y="16.2" font-size="3">must measure 100 mm</text>'
                         f'<svg x="0" y="20" width="{PAGE[0]:.0f}" height="{PAGE[1]:.0f}" viewBox="{x0:.1f} {y0:.1f} {PAGE[0]:.0f} {PAGE[1]:.0f}">{art}{joins}</svg></svg>')
    return "\n".join([*o, "</html>", ""])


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
    other = len(pack(sizes("long")[mf.PP], *BUY[mf.PP][0]))
    print("plastic sheets with the flutes along the long side:", other)
    assert other <= BUY[mf.PP][1], "the plastic no longer fits when the flutes run the other way"
    for material, v in plan().items():
        print(material, "buy", v["have"], "x", v["buy"], "needs", v["need"], f"{100 * v['used']:.0f} % used")
        for i, sheet in enumerate(v["sheets"]):
            print("  sheet", i + 1, [(n, round(x), round(y), round(w), round(h)) for n, x, y, w, h in sheet])
