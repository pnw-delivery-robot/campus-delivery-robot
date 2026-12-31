# /// script
# dependencies = ["pyyaml", "cad[build123d]", "ezdxf"]
# ///
"""The two aluminium sheets for the lab's waterjet: every metal plate laid out true size, one DXF for each sheet, one for each plate, and a picture with the names.

The plates are the ones the band saw files have (cut_files.py). Two things differ: some holes are cut SMALL on purpose (PILOTS), because a real part, a drill or a tap
finishes them, two are left out (LEFT_OUT), and the pieces lie MARGIN from the sheet's edge, where the clamps go. The files hold cuts only: no text, no centre lines. They are the parts' own lines:
the operator's program moves the jet outwards by half its width, and adds where it starts and any tabs.

    cd cad && cad run src/waterjet.py [folder]
"""
import sys
from collections import Counter
from functools import cache
from pathlib import Path

import build123d as bd
import cut_files as cut
import drive_mount as dm
import make_files as mf
import sheets

SHEETS = {"1/8 in 6061-T6": "waterjet_1_8_sheet", "1/4 in 6061-T6": "waterjet_1_4_sheet"}
GAP = 3.0             # mm between two plates: about four widths of the jet (0.76 mm, OMAX's standard nozzle). Chosen
MARGIN = 15.0         # mm to the sheet's edge, for clamps. UC Berkeley's shop asks for 19; the 1/4 in sheet has room for 15
ZERO = ((7.5, 7.5), (297.3, 7.5), (7.5, 540.0))      # three small holes in the waste margin, cut first: the same marks bring the second visit back to the first one's zero. The sheet's own corner is worn off by then, or in a clamp
ZERO_HOLE = 3.0
SMALLEST = 1.5        # mm, the smallest hole the same shop cuts
UNDER = 0.5           # mm smaller than the finished hole at least, where a tap or a drill finishes it: the same shop
THREAD, BLOCK = 2.5, 3.8
# plate -> [(finished diameter, cut diameter, how to finish)]. The block's own holes are 4.0 mm and the brake's 4.2: no larger drill may ever go through them.
# In the outer plate only the four inner holes: the four at its corners have the same size and meet no bought part
PILOTS = {
    "cut_brake_plate": [(3.3, THREAD, "mark through the real block (4.0 mm) and the real brake (4.2 mm), then drill 3.3 mm and tap M4")],
    "cut_outer_plate": [(4.5, BLOCK, "the four inner ones: mark through the real block (4.0 mm), take it off, drill 4.5 mm, countersink")],
}
LEFT_OUT = {"cut_estop_plate": 36.5, "cut_gps_plate": 36.5}      # weight holes that wait for the button's box and the antenna, whose screws may need that metal: hole saw, later
ONE_SIDE = ("cut_drive_plate", "cut_motor_plate", "cut_brake_plate", "cut_outer_plate")      # one of each is cut on the first day: test 0 breaks one side before the second is cut
EXTRA = {"1/8 in 6061-T6": "cut_brake_plate", "1/4 in 6061-T6": "test_piece"}      # also on the first day: a spare brake plate to lay the real parts on and to practise the threads, and a test piece
TEST = (110.0, 50.0)
TEST_HOLES = [(25.0, 25.0, dm.MOTOR_HOLE), (55.0, 14.0, 5.3), (55.0, 36.0, 4.5), (70.0, 14.0, 3.4), (70.0, 36.0, 6.4), (85.0, 36.0, 8.2)]      # every size the 1/4 in plates have


def base(name):
    """The plate a piece on a sheet is: without first_ (cut on the first day) and extra_ (not a part of the cart)."""
    return name.removeprefix("first_").removeprefix("extra_")


def wire_path(wire):
    """A closed wire as polyline points with bulges, so arcs stay arcs: [(x, y, bulge)]."""
    edges = list(wire.order_edges())
    ends = [(e @ 0, e @ 0.5, e @ 1) for e in edges]
    a, b = ends[0], ends[1]
    if min((a[2] - b[0]).length, (a[2] - b[2]).length) > 1e-4:
        ends[0] = a[::-1]
    out, at = [], ends[0][0]
    for i, (p, q, r) in enumerate(ends):
        if (p - at).length > 1e-4:
            p, r = r, p
        assert (p - at).length < 1e-4, "the outline is not closed"
        chord = r - p
        off = q - (p + r) * 0.5
        sagitta = -(chord.X * off.Y - chord.Y * off.X) / chord.length
        out.append((p.X, p.Y, 0.0 if edges[i].geom_type == bd.GeomType.LINE else 2 * sagitta / chord.length))
        at = r
    assert (ends[0][0] - at).length < 1e-4, "the outline is not closed"
    return out


@cache
def plate(name):
    """(size, [closed paths], [(x, y, cut diameter, finished diameter)]) of a plate as the jet cuts it, its corner at 0, 0."""
    if name == "test_piece":
        w, h = TEST
        return TEST, [[(0, 0, 0), (w, 0, 0), (w, h, 0), (0, h, 0)]], [(x, y, d, d) for x, y, d in TEST_HOLES]
    face = getattr(cut, name)().shape
    face = face if hasattr(face, "outer_wire") else face.faces()[0]
    size = face.bounding_box().size
    holes, todo, half = [], Counter(), dm.numbers()["half"]
    rounds = [(w.edges()[0].arc_center, 2 * w.edges()[0].radius) for w in face.inner_wires() if len(w.edges()) == 1]
    shaft = None
    if name == "cut_outer_plate":
        big = max((e for e in face.edges() if e.geom_type == bd.GeomType.CIRCLE), key=lambda e: e.radius)
        assert abs(2 * big.radius - dm.COLLAR_HOLE) < 0.01
        shaft = big.arc_center
    for c, d in rounds:
        if abs(d - LEFT_OUT.get(name, 0)) < 0.01:
            todo["left out"] += 1
            continue
        made = d
        for i, (finished, small, _) in enumerate(PILOTS.get(name, ())):
            at = shaft is None or max(abs(abs(c.X - shaft.X) - half), abs(abs(c.Y - shaft.Y) - half)) < 0.05
            if abs(d - finished) < 0.01 and at:
                made = small
                todo[i] += 1
        holes.append((c.X, c.Y, made, d))
    assert set(todo) == {*range(len(PILOTS.get(name, ()))), *(["left out"] if name in LEFT_OUT else [])}, (name, todo)
    paths = [wire_path(w) for w in [face.outer_wire(), *face.inner_wires()] if len(w.edges()) > 1]
    return (size.X, size.Y), paths, holes


def plan():
    """material -> [(name, x, y, w, h, turned)] on its one sheet."""
    out = {}
    for material in SHEETS:
        rects = [("first_" * (n in ONE_SIDE and not i) + n, *plate(n)[0]) for n, (m, count) in mf.CUTS.items() if m == material for i in range(count)]
        rects.append(("first_extra_" + EXTRA[material], *plate(EXTRA[material])[0]))
        (W, H), have, _ = sheets.BUY[material]
        inset = MARGIN - sheets.GAP
        packed = sheets.pack(rects, W - 2 * inset, H - 2 * inset)
        assert len(packed) <= have, f"{material}: the waterjet layout needs {len(packed)} sheets, the list buys {have}"
        out[material] = [(n, x + inset, y + inset, w, h, abs(w - plate(base(n))[0][0]) > 0.01) for n, x, y, w, h in packed[0]]
    return out


def write(doc_path, pieces, marks=()):
    """One DXF: closed outlines and circles in millimetres, layer CUT (CUT_FIRST for the first day, ZERO for the three marks of a whole sheet), nothing else. pieces: [(name, x, y, turned)]."""
    import ezdxf
    doc = ezdxf.new("R2000", units=4)
    doc.layers.add("CUT", color=7)
    doc.layers.add("CUT_FIRST", color=1)
    space = doc.modelspace()
    if marks:
        doc.layers.add("ZERO", color=3)
    for at in marks:
        space.add_circle(at, ZERO_HOLE / 2, dxfattribs={"layer": "ZERO"})
    for name, x, y, turned in pieces:
        layer = {"layer": "CUT_FIRST" if name.startswith("first_") else "CUT"}
        size, paths, holes = plate(base(name))
        def put(p, q, x=x, y=y, turned=turned, size=size):
            return (x + q, y + size[0] - p) if turned else (x + p, y + q)
        for u, v, d, _ in holes:
            space.add_circle(put(u, v), d / 2, dxfattribs=layer)
        for path in reversed(paths):                                    # cut-outs before the outline: a plate that is loose must have nothing left to cut
            space.add_lwpolyline([(*put(u, v), 0, 0, k) for u, v, k in path], format="xyseb", close=True, dxfattribs=layer)
    doc.saveas(doc_path)


def picture(material, laid):
    """The same sheet as a picture, with names: to tell the plates apart, not to cut from."""
    (W, H), _, text = sheets.BUY[material]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}mm" height="{H + 12:.1f}mm" viewBox="0 -12 {W:.1f} {H + 12:.1f}" font-family="Arial, sans-serif">',
         f'<rect x="0" y="-12" width="{W:.1f}" height="{H + 12:.1f}" fill="#fff"/><text x="2" y="-4" font-size="5">{text}. Waterjet: which plate is which. Red: cut on the first day. Blue: hole cut small, finished by hand. Green: the zero marks</text>',
         f'<rect x="0" y="0" width="{W:.1f}" height="{H:.1f}" fill="#f4f6f8" stroke="#888" stroke-width="0.5"/>',
         f'<rect x="{MARGIN}" y="{MARGIN}" width="{W - 2 * MARGIN:.1f}" height="{H - 2 * MARGIN:.1f}" fill="none" stroke="#bbb" stroke-width="0.3" stroke-dasharray="3 2"/>']
    o += [f'<circle cx="{x:.2f}" cy="{H - y:.2f}" r="{ZERO_HOLE / 2}" fill="#fff" stroke="#1e8449" stroke-width="0.7"/><text x="{x + 3:.1f}" y="{H - y + 1.4:.1f}" font-size="4" fill="#1e8449">zero {i + 1}</text>' for i, (x, y) in enumerate(ZERO)]
    for name, x, y, w, _, turned in laid:
        size, paths, holes = plate(base(name))
        def put(p, q, x=x, y=y, turned=turned, size=size):
            a, b = (x + q, y + size[0] - p) if turned else (x + p, y + q)
            return a, H - b
        for path in paths:
            d = "M{:.2f} {:.2f}".format(*put(*path[0][:2]))
            for (u, v, k), (u2, v2, _) in zip(path, [*path[1:], path[0]]):
                chord = ((u2 - u) ** 2 + (v2 - v) ** 2) ** 0.5
                r = chord * (1 + k * k) / (4 * abs(k)) if k else 0
                x2, y2 = put(u2, v2)
                d += f"A{r:.2f} {r:.2f} 0 {int(abs(k) > 1)} {int(k < 0)} {x2:.2f} {y2:.2f}" if k else f"L{x2:.2f} {y2:.2f}"
            line = "#c0392b" if name.startswith("first_") else "#000"
            o.append(f'<path d="{d}Z" fill="{"#fff" if path is paths[0] else "#f4f6f8"}" stroke="{line}" stroke-width="0.4"/>')
        for u, v, d, full in holes:
            a, b = put(u, v)
            o.append(f'<circle cx="{a:.2f}" cy="{b:.2f}" r="{d / 2:.2f}" fill="#f4f6f8" stroke="{"#1f5fa8" if d < full else "#000"}" stroke-width="{0.7 if d < full else 0.3}"/>')
        label = ("spare " if "extra_cut" in name else "") + base(name).removeprefix("cut_").replace("_", " ")
        o.append(f'<text x="{x + w / 2:.1f}" y="{H - y - 3:.1f}" font-size="4" text-anchor="middle" fill="#c0392b">{"FIRST: " if name.startswith("first_") else ""}{label}</text>')
    return "\n".join([*o, "</svg>", ""])


def table():
    """The holes the jet leaves small, for make/README.md."""
    rows = ["| Plate | Holes, each plate | The jet cuts | Finished size | Finish with |", "| --- | --- | --- | --- | --- |"]
    for name, todo in PILOTS.items():
        holes = plate(name)[2]
        for finished, small, how in todo:
            n = sum(abs(d - small) < 0.01 and abs(f - finished) < 0.01 for _, _, d, f in holes)
            rows.append(f"| {name.removeprefix('cut_').replace('_', ' ')} | {n} | {small:g} mm | {finished:g} mm | {how} |")
    return "\n".join(rows)


def sizes():
    """What the machine's screen must show, for make/WATERJET.md: the box round everything on the layers of each visit."""
    rows = ["| File | Visit | Layers | Pieces | Size of its cuts on the screen |", "| --- | --- | --- | --- | --- |"]
    for material, laid in plan().items():
        for visit, layers in ((1, "ZERO, then CUT_FIRST"), (2, "CUT")):
            on = [(x, y, x + w, y + h) for n, x, y, w, h, _ in laid if n.startswith("first_") == (visit == 1)]
            box = on + [(x - ZERO_HOLE / 2, y - ZERO_HOLE / 2, x + ZERO_HOLE / 2, y + ZERO_HOLE / 2) for x, y in ZERO if visit == 1]
            w, h = (max(b[i + 2] for b in box) - min(b[i] for b in box) for i in (0, 1))
            rows.append(f"| [`{SHEETS[material]}.dxf`]({SHEETS[material]}.dxf) | {visit} | {layers} | {len(on)} | {w:.1f} x {h:.1f} mm |")
    return "\n".join(rows)


def zero_marks_in_a_plate(W, H, laid):
    """The zero marks that are not in the waste."""
    return [(x, y) for x, y in ZERO
            if min(x, y, W - x, H - y) < 2 * ZERO_HOLE or any(a - ZERO_HOLE < x < a + w + ZERO_HOLE and b - ZERO_HOLE < y < b + h + ZERO_HOLE for _, a, b, w, h, _ in laid)]


def faults():
    """What would spoil a sheet: a plate missing, two too close, a plate in the clamps' margin, a hole too small to cut or left with too little to finish."""
    bad = []
    for material, laid in plan().items():
        W, H = sheets.BUY[material][0]
        bad += [f"{material}: the zero mark at {x}, {y} is not in the waste" for x, y in zero_marks_in_a_plate(W, H, laid)]
        have = Counter(base(n) for n, *_ in laid if "extra_" not in n)
        want = {n: c for n, (m, c) in mf.CUTS.items() if m == material}
        if have != want:
            bad.append(f"{material}: {dict(have)} laid out, {want} needed")
        for i, (n, x, y, w, h, _) in enumerate(laid):
            if min(x, y, W - x - w, H - y - h) < MARGIN - 0.01:
                bad.append(f"{n} lies closer than {MARGIN} mm to the edge")
            bad += [f"{n} and {o[0]} lie closer than {GAP} mm" for o in laid[i + 1:]
                    if max(x - o[1] - o[3], o[1] - x - w, y - o[2] - o[4], o[2] - y - h) < GAP - 0.01]
    for name in {n for n, (m, _) in mf.CUTS.items() if m in SHEETS}:
        bad += [f"{name}: a hole of {d} mm" for _, _, d, full in plate(name)[2] if d < SMALLEST or full - UNDER < d < full]
    return bad


def write_all(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for material, laid in plan().items():
        write(folder / f"{SHEETS[material]}.dxf", [(n, x, y, t) for n, x, y, _, _, t in laid], ZERO)
        (folder / f"{SHEETS[material]}.svg").write_text(picture(material, laid))
    single = folder / "waterjet_single_plates"
    single.mkdir(exist_ok=True)
    for name in [n for n, (m, _) in mf.CUTS.items() if m in SHEETS] + ["test_piece"]:
        write(single / f"{name.removeprefix('cut_')}.dxf", [(name, 0, 0, False)])


def main(folder):
    write_all(folder)
    print(table())
    for m, laid in plan().items():
        print(m, [(n, *(round(v) for v in r)) for n, *r in laid])
    print("faults:", faults() or "none")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    main(Path(args[0]) if args else Path(__file__).resolve().parents[1] / "make")
