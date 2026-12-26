"""The two boards of the stop circuit: parts, nets, places. Writes control_board.kicad_pcb and ../brake_board/brake_board.kicad_pcb,
routes them and runs KiCad's rule check on each.
DRAFT for the team's electrical people. The pins of the relays (G5V-2, G2R-2), of the INA260 boards and of the transistors are from
memory of the makers' patterns: meter one of each before soldering, and do not order a board before that.
    cad run boards.py [folder for the control board] [folder for the brake board]"""
import re, sys, uuid
from pathlib import Path
from cad import kicad_pcb
from cad.kicad import route

NS = uuid.UUID("7d9d6a1e-4f0b-4c56-9f0a-2f6c1b0b1f11")
uid = lambda s: str(uuid.uuid5(NS, s))

# footprints: pads (number, x, y, hole, pad), silk rectangles (x0, y0, x1, y1), first pad at 0, 0, mark at pad 1
def axial(p, w=2.6, hole=1.0, body=None):
    b = body or p - 3.4
    return [("1", 0, 0, hole, hole + .9), ("2", p, 0, hole, hole + .9)], [((p - b) / 2, -w / 2, (p + b) / 2, w / 2)]
FP = {
    "D": axial(10.16, 2.7, 1.1, 5.2), "Z": axial(7.62, 2, .8, 4), "R": axial(10.16, 2.5, .8, 6.3), "R3W": axial(20.32, 5.4, 1.1, 15),
    "C": ([("1", 0, 0, .8, 1.7), ("2", 5.08, 0, .8, 1.7)], [(-1.3, -2.2, 6.4, 2.2)]),
    "MOV": ([("1", 0, 0, 1.0, 1.9), ("2", 7.62, 0, 1.0, 1.9)], [(-3.2, -2.5, 10.8, 2.5)]),
    "TO92": ([("1", 0, 0, .8, 1.5), ("2", 2.54, 0, .8, 1.5), ("3", 5.08, 0, .8, 1.5)], [(-1, -2.1, 6.1, 2.1)]),
    "TO220": ([("1", 0, 0, 1.2, 1.9), ("2", 2.54, 0, 1.2, 1.9), ("3", 5.08, 0, 1.2, 1.9)], [(-2.7, -1.9, 7.8, 2.9)]),
    "TO220_2": ([("1", 0, 0, 1.2, 2.0), ("2", 5.08, 0, 1.2, 2.0)], [(-2.7, -1.9, 7.8, 2.9)]),
    "R5W": ([("1", 0, 0, 1.2, 2.4), ("2", 5.08, 0, 1.2, 2.4)], [(-1.8, -3.6, 6.9, 3.6)]),                      # stands on end, hairpin, 10 mm of air round it
    "D5822": axial(12.7, 5.4, 1.4, 9.5),
    "CAPL": ([("1", 0, 0, 1.6, 3.2), ("2", 0, 10, 1.6, 3.2)], [(4, -22, 40, 30), (4, -13, 40, -11), (4, 19, 40, 21)]),  # C1 lies down, 35 dia x 52; pad 1 is plus. Two cable ties go round can AND board at the two bands
    "INA": ([(str(i + 1), i * 2.54, 0, 1.0, 1.7) for i in range(8)], [(-2.6, -1.6, 20.4, 3.4)]),                # the sensor board stands on a right-angle header
    "G2R2": ([(str(n), x, y, 1.3, 2.3) for n, x, y in ((1, 0, 0), (2, 15, 0), (3, 20, 0), (4, 25, 0), (5, 25, 7.5), (6, 20, 7.5), (7, 15, 7.5), (8, 0, 7.5))], [(-2, -2.75, 27, 10.25)]),
    "G5V2": ([(str(n), x, y, 1.0, 1.8) for n, x, y in ((1, 0, 0), (4, 7.62, 0), (6, 12.7, 0), (8, 17.78, 0), (9, 17.78, 7.62), (11, 12.7, 7.62), (13, 7.62, 7.62), (16, 0, 7.62))], [(-1.5, -1.4, 19.3, 9.0)]),
}
def term(n): return [(str(i + 1), i * 5.08, 0, 1.3, 2.5) for i in range(n)], [(-2.54, -4.5, n * 5.08 - 2.54, 4.5)]
def head(n): return [(str(i + 1), i * 2.54, 0, 1.0, 1.7) for i in range(n)], [(-1.4, -3, n * 2.54 - 1.1, 2.9)]

T1 = ["L0", "GND", "L3", "OK", "RUN", "L0", "S5", "RET", "GND", "RUN", "RLAMP", "GND", "WLAMP"]
N1 = ["12V in", "0V", "from RADIO", "GREEN a", "GREEN b", "S5 a", "S5 b", "E2 a", "E2 b", "to brakes", "red +", "lamps 0V", "white +"]
T2 = ["RCB", "RUN", "RET", "K2P", "RET", "K3P", "RET", "K9P", "RET", "L0", "IL", "S4", "SGND"]
N2 = ["B+", "K1", "K1", "K2 A1", "K2 A2", "K3 A1", "K3 A2", "K9 A1", "K9 A2", "chain out", "chain in", "S4", "sig 0V"]
PI = ["PULSE", "OFF", "SB", "SA", "GND"]
PI_NAMES = ["PUL", "OFF", "BEF", "AFT", "0V"]               # were P, O, B, A, 0: the letter O and the figure 0 looked alike
# ref: (footprint, value, x, y, angle, {pad: net})
def two(a, b): return {"1": a, "2": b}
def dual(coil, back, a, b, no=True): # both poles in series, closing contacts: a - pole 1 - x - pole 2 - b
    return {"1": coil, "16": back, "4": a[0], "8": a[1], "13": b[0], "9": b[1]}

def col(x, y0, step, rows): return {r: (k, v, x, round(y0 + i * step, 2), 0, two(a, b)) for i, (r, k, v, a, b) in enumerate(rows)}   # pad 1 of a diode is its stripe (cathode)
CONTROL = dict(size=(100, 62), name="control_board", title="CONTROL BOARD  draft r9", parts={
    "J1": (term(13), "loop + panel", 19.52, 6, 0, {str(i + 1): n for i, n in enumerate(T1)}, N1),
    "J2": (term(13), "relays", 19.52, 56, 0, {str(i + 1): n for i, n in enumerate(T2)}, N2),
    "J3": (head(5), "Pi", 4.2, 26, 90, {str(i + 1): n for i, n in enumerate(PI)}, PI_NAMES),
    "J4": (head(2), "K11 back", 4.2, 36, 90, {"1": "L3", "2": "KB"}, ["a", "b"]),                                # from K11's second pole on the brake board
    "R34": ("R", "10k", 64, 47.4, 0, two("KB", "SA")),                                                          # K11 not at rest = the Pi's "after" pin reads 12 V
    "TH1": ("TO220_2", "67L050 opens 50C", 4.2, 52, 90, two("L0", "TH")),                                       # in the lead of K8's coil
    **col(10, 13.0, 3.3, [("R30", "R", "10k", "L3", "SB"), ("R31", "R", "2.7k", "SB", "GND"), ("Z3", "Z", "3.3V", "SB", "GND"), ("R32", "R", "10k", "OK", "SA"), ("R33", "R", "2.7k", "SA", "GND"),
        ("Z4", "Z", "3.3V", "SA", "GND"), ("R20", "R", "1k", "PULSE", "B1"), ("R26", "R", "4.7k", "B1", "GND"), ("R23", "R", "10k", "OFF", "B3"), ("R24", "R", "4.7k", "B3", "GND"), ("R25", "R", "100", "C3", "GATE"), ("R2", "R", "2.2k 0.5W", "GND", "RCB")]),
    **col(24, 13.0, 3.3, [("D23", "D", "1N4007", "K8A", "TH"), ("D22", "D", "1N4007", "K8A", "K8D"), ("D13", "D", "1N4007", "K4A", "RUN"), ("D14", "D", "1N4007", "K4A", "RET"), ("R21", "R", "1k 0.5W", "N1", "L0"),
        ("D20", "D", "1N4148", "A", "GND"), ("D21", "D", "1N4148", "GATE", "A"), ("R22", "R", "130k", "GATE", "GND"), ("Z2", "Z", "12V", "GATE", "GND"), ("R10", "R", "150", "OK", "WLAMP"), ("R9", "R", "3.3k", "RLAMP", "RCB"), ("D6", "D", "1N4007", "PC", "OK")]),
    "K8": ("G5V2", "G5V-2-DC12", 40, 14.2, 0, dual("K8A", "K8D", ("L3", "X8"), ("X8", "OK"))),
    "K4": ("G5V2", "G5V-2-DC12", 40, 25.2, 0, dual("K4A", "RET", ("OK", "X4"), ("X4", "RUN"))),
    "K5": ("G5V2", "G5V-2-DC12", 40, 36.2, 0, {"1": "K5A", "16": "GND", "4": "S4", "6": "SGND"}),
    "R1": ("R3W", "220 3W", 38.5, 48.3, 0, two("PC", "RCB")),
    "Q1": ("TO92", "2N3904", 65, 13.6, 0, {"1": "GND", "2": "B1", "3": "N1"}), "Q3": ("TO92", "2N3904", 75, 13.6, 0, {"1": "GND", "2": "B3", "3": "C3"}),
    "C20": ("C", "2.2uF film", 65, 20.2, 0, two("N1", "N2")), "C21": ("C", "2.2uF film", 75, 20.2, 0, two("N2", "A")), "C22": ("C", "1uF film", 65, 26, 0, two("GATE", "GND")),
    "Q2": ("TO220", "IRLZ44N", 75.5, 26, 0, {"1": "GATE", "2": "K8D", "3": "GND"}), "MOV1": ("MOV", "V22ZA3P", 66.5, 33, 0, two("RUN", "RET")),
    **col(85, 13.0, 3.3, [("D2", "D", "1N4007", "K2M", "RUN"), ("D24", "D", "1N4007", "K2P", "K2M"), ("D3", "D", "1N4007", "K3M", "RUN"), ("D25", "D", "1N4007", "K3P", "K3M"), ("D10", "D", "1N4007", "K9M", "RUN"), ("D11", "D", "1N4007", "K9P", "K9M"),
        ("D4", "D", "1N4007", "K2P", "RET"), ("D5", "D", "1N4007", "K3P", "RET"), ("D12", "D", "1N4007", "K9P", "RET"), ("R8", "R", "10 1W", "K9P", "S5"), ("D16", "D", "1N4007", "K5A", "IL"), ("D15", "D", "1N4007", "K5A", "GND")]),
}, wide={"L0", "L3", "X8", "OK", "X4", "RUN", "RET",   # RCB (B+) is behind its own 1 A fuse F14 now and carries 60 mA: 0.5 mm
      "K2P", "K3P", "K9P", "K2M", "K3M", "K9M", "S5", "GND", "TH"})

OKT, RUNT = "OKT", "RUNT"
BT = ["B24", "ZERO", "ZERO", "BL", "BM", "BR", "BM", "B24", "BM", RUNT, "K7A", "K7B", OKT, "S5C", "L3B", "KBB"]
BN = ["24V in", "0V conv", "0V bar", "LEFT +", "LEFT -", "RIGHT +", "RIGHT -", "amber +", "amber -", "RUN", "K7 a", "K7 b", "OK", "S5 c", "K11 BACK a", "K11 BACK b"]
def ina(plus, minus): return {"1": "V33", "2": "ZERO", "3": "SCL", "4": "SDA", "7": minus, "8": plus}   # Adafruit 4226 as we remember it: Vcc, GND, SCL, SDA, Alert, VBus, Vin-, Vin+. CHECK the board in hand
BRAKE = dict(size=(56, 112), name="brake_board", title="BRAKE BOARD  draft r10", title_at=(36, 110.2), parts={
    "J1": (term(16), "all wires", 5, 88.2, 90, {str(i + 1): n for i, n in enumerate(BT[::-1])}, BN[::-1]),
    "J2": (head(5), "Pi", 41, 100, 0, {"1": "V33", "2": "ZERO", "3": "SDA", "4": "SCL", "5": "TEST"}, ["3V3", "0V", "SDA", "SCL", "TEST"]),
    "C1": ("CAPL", "22mF 35V", 14, 26, 0, two("CP", "BM")),
    "K11": ("G2R2", "G2R-2 DC12", 20, 60.5, 0, {"1": "K11P", "8": "ZERO", "3": "BM", "4": "ZERO", "6": "L3B", "5": "KBB"}),
    "K7": ("G5V2", "G5V-2-DC9", 19.5, 74.5, 0, {"1": "KZ", "16": "BM", "4": "K7A", "8": "K7B"}),
    "K10": ("G5V2", "G5V-2-DC12", 19.5, 86.5, 0, {"1": "K10P", "16": "QC", "4": "B24", "6": "TL", "13": "B24", "11": "TR"}),
    "U1": ("INA", "INA260 0x40 LEFT", 19, 99.5, 0, ina("TL", "BL")), "U2": ("INA", "INA260 0x41 RIGHT", 19, 106.5, 0, ina("TR", "BR")),
    "R5": ("R5W", "22 5W on end", 5, 97, 0, two("B24", "CP")), "D7": ("D5822", "1N5822", 2.6, 103.2, 0, two("B24", "CP")),
    "Q4": ("TO92", "2N3904", 49.3, 62.5, 0, {"1": "ZERO", "2": "QB", "3": "QC"}),
    **col(43.5, 72.5, 3.3, [("Z1", "D", "1N5929B 15V", "B24", "KZ"), ("D8", "D", "1N4007", "BL", "BM"), ("D9", "D", "1N4007", "BR", "BM"), ("D17", "D", "1N4007", "K10P", RUNT), ("D18", "D", "1N4007", "K10P", "QC"),
        ("D26", "D", "1N4007", "K11P", OKT), ("D27", "D", "1N4007", "K11P", "S5C"), ("D28", "D", "1N4007", "K11P", "ZERO")]),
    "R40": ("R", "1k", 20, 55, 0, two("TEST", "QB")), "R41": ("R", "4.7k", 34, 55, 0, two("QB", "ZERO")),
}, wide={"B24", "BM", "CP", "ZERO"})


def text(t, x, y, size, layer="F.SilkS", ang=0, left=False): return f'(gr_text "{t}" (at {x:.2f} {y:.2f} {ang}) (layer "{layer}") (uuid "{uid(t + str(x) + str(y) + layer)}") (effects (font (size {size} {size}) (thickness {size * .15:.2f}))' + (" (justify left)" if left else "") + "))"

def board(d, folder):
    W, H = d["size"]; ox, oy = 50, 50
    nets = [""] + sorted({n for p in d["parts"].values() for n in p[5].values()} | {"NC"} - {"NC"})
    idx = {n: i for i, n in enumerate(nets)}
    o = ['(kicad_pcb (version 20240108) (generator "pcbnew") (general (thickness 1.6)) (paper "A4") (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (36 "B.SilkS" user) (37 "F.SilkS" user) (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (46 "B.CrtYd" user) (47 "F.CrtYd" user) (49 "F.Fab" user)) (setup (pad_to_mask_clearance 0))']
    o += [f'(net {i} "{n}")' for i, n in enumerate(nets)]
    import math
    for ref, p in d["parts"].items():
        shape, val, x, y, ang, pn = p[:6]
        pads, silk = FP[shape] if isinstance(shape, str) else shape
        name = shape if isinstance(shape, str) else "TERM" + str(len(pads))
        q = [f'(footprint "cart:{name}" (layer "F.Cu") (uuid "{uid(d["name"] + ref)}") (at {ox + x} {oy + y} {ang})']
        x0, y0, x1, y1 = silk[0]
        ty = y1 + .9 if name in ("TO92", "TO220") else y0 + 1.4 if name == "C" else (y0 + y1) / 2
        big = name in ("G5V2",)
        tx0 = (x0 + x1) / 2
        q.append(f'(property "Reference" "{ref}" (at {tx0:.2f} {ty - (1.1 if big else 0):.2f} {ang}) (layer "F.SilkS") (uuid "{uid(ref + "r")}") (effects (font (size 1 1) (thickness 0.15))' + (" hide" if name.startswith("TERM") else "") + '))')
        q.append(f'(property "Value" "{val}" (at {tx0:.2f} {ty + 1.2:.2f} {ang}) (layer "F.Fab") (uuid "{uid(ref + "v")}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        for r in silk: q.append(f'(fp_rect (start {r[0]:.2f} {r[1]:.2f}) (end {r[2]:.2f} {r[3]:.2f}) (stroke (width 0.15) (type solid)) (fill none) (layer "F.SilkS") (uuid "{uid(ref + str(r))}"))')
        if name == "TO92": q.append(f'(fp_line (start {x0:.2f} {y1:.2f}) (end {x1:.2f} {y1:.2f}) (stroke (width 0.6) (type solid)) (layer "F.SilkS") (uuid "{uid(ref + "flat")}"))')   # the thick line is the transistor's FLAT side
        if name in ("D", "Z", "D5822"): q.append(f'(fp_line (start {x0 + .8:.2f} {y0:.2f}) (end {x0 + .8:.2f} {y1:.2f}) (stroke (width 0.5) (type solid)) (layer "F.SilkS") (uuid "{uid(ref + "stripe")}"))')
        for n, px, py, hole, pad in pads:
            net = pn.get(n)
            q.append(f'(pad "{n}" thru_hole {"rect" if n == "1" else "circle"} (at {px:.2f} {py:.2f} {ang}) (size {pad} {pad}) (drill {hole}) (layers "*.Cu" "*.Mask")' + (f' (net {idx[net]} "{net}")' if net else "") + f' (uuid "{uid(d["name"] + ref + n)}"))')
        o.append(" ".join(q) + ")")
        if len(p) > 6:
            for k, t in enumerate(p[6]):
                if ang == 0: o.append(text(t, ox + x + pads[k][1], oy + y + (-2.3 - 1.2 * (k % 2) if y < H / 2 else 2.3 + 1.2 * (k % 2)), .8))
                elif name.startswith("TERM"): o.append(text(t, ox + x + 5.3, oy + y - pads[k][1], .8, left=True))      # beside the block, where it stays readable
                else: o.append(text(t, ox + x + 2.2, oy + y - pads[k][1], .8, left=True))
    for i, (x, y) in enumerate(((4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4))):
        o.append(f'(footprint "cart:M3" (layer "F.Cu") (uuid "{uid(d["name"] + "h" + str(i))}") (at {ox + x} {oy + y}) (property "Reference" "H{i + 1}" (at 0 0 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15)) hide)) (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask")))')
    o.append(f'(gr_rect (start {ox} {oy}) (end {ox + W} {oy + H}) (stroke (width 0.1) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "{uid("edge")}"))')
    tx_, ty_ = d.get("title_at", (72, 42.5))
    o.append(text(d["title"], ox + tx_, oy + ty_, 1))
    f = Path(folder) / (d["name"] + ".kicad_pcb"); f.write_text("\n".join(o) + ")\n")
    return f

SHEET = re.compile(r"(?<![0-9])60[0-9]{2}-[0-9]{2}(?![0-9])")     # the shape of a campus floor-plan sheet number: the repo's privacy check (tests/unity_export_check.py) refuses any file that holds one

def no_sheet_numbers(f):
    """The router gives its tracks random ids, and one in a few thousand happens to look like a floor-plan sheet number. Such an id is replaced by
    another (ids of tracks are named nowhere else), so the privacy check stays as strict as it is. Returns how many were replaced."""
    t, n = Path(f).read_text(), 0
    def new(m):
        nonlocal n
        u = m.group(1)
        while SHEET.search(u): u = uid(u)
        n += u != m.group(1)
        return f'(uuid "{u}")'
    Path(f).write_text(re.sub(r'\(uuid "([0-9a-f-]{36})"\)', new, t))
    assert not SHEET.search(Path(f).read_text()), f"{f}: still holds something shaped like a sheet number, outside an id"
    return n

def make(d, folder, order):
    """`order` is the order the nets are routed in: found by trying; another order may leave a connection open, and the script then says so."""
    Path(folder).mkdir(parents=True, exist_ok=True)
    f = board(d, folder)
    wide = d["wide"]; nets = sorted({n for p in d["parts"].values() for n in p[5].values()})
    assert sorted(order) == nets, (set(order) ^ set(nets))
    with kicad_pcb.edit(str(f)) as b:
        r = route(b, [{"net": n, "width": d.get("wide_mm", 1.0) if n in wide else d.get("thin_mm", .5), "clearance": .3} for n in order], layers={"F.Cu": 1, "B.Cu": 1.6}, via_cost=3)
    print("\n".join(x for x in r.human_lines() if "NOT" in x or x.startswith("OK")))
    no_sheet_numbers(f)
    lines = [x for x in kicad_pcb.drc(str(f)).human_lines() if "lib_footprint_issues" not in x]
    print("\n".join(x for x in lines if not x.startswith("warning")))
    return f


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    c = CONTROL; nets = sorted({n for p in c["parts"].values() for n in p[5].values()})
    first = ["X4", "X8", "K8D", "K4A", "K8A", "K2M", "K3M", "K9M", "K9P", "K2P", "K3P", "KB", "TH", "RCB", "PC"]
    last = ["GND", "RUN", "RET", "OK", "L0", "L3", "S5"]
    make(c, sys.argv[1] if len(sys.argv) > 1 else here, first + [n for n in nets if n not in c["wide"] and n not in first] + [n for n in nets if n in c["wide"] and n not in first and n not in last] + last)
    make(dict(BRAKE, wide_mm=1.2, thin_mm=.6), sys.argv[2] if len(sys.argv) > 2 else here.parent / "brake_board",
         ["CP", "ZERO", "BM", "B24", "V33", "QB", "KBB", "TR", "SDA", "KZ", OKT, "K11P", "BR", "K10P", RUNT, "SCL", "BL", "K7A", "QC", "S5C", "TL", "L3B", "K7B", "TEST"])
