# /// script
# dependencies = ["pyyaml"]
# ///
"""ONE command for every CAD check. Exits 1 when any fails, and says which.

    cd cad && cad run src/check_all.py            # about four minutes
    cd cad && cad run src/check_all.py --quick    # without the DXF files and the design checks of checks.py

What it runs:
- checks.py, all of it: envelope, caster sweep, drive axle, FIT (no part inside another: since round 10 the screws of the floor, the tray and the rear
  light are drawn with their washers, so they are in it), bracket legs, screw depth in a slot (3.5 to 5.5 mm), taking apart, anti-tip, clearance;
- cut files: every DXF is written and read back; it must have exactly the cut-outs the model means it to have (two that run together count as one,
  and fail), no open line, and at least WEB mm of material between any two cut-outs and to the edge;
- reach and order: a straight 100 mm driver must reach every drawn screw at the moment the build guide puts it in, past everything that is on the cart
  by then (build_steps.py: the step, and ORDER within a step);
- the DXFs and parts.csv in the build guide's make/ folder are the ones the model gives now;
- lists: every drawn part is in parts.csv or the saw list, every list line has a drawn part or is declared as not drawn, the counts of made files match;
- sheets: the flat parts fit the sheets the list says to buy, 3 mm apart (sheets.py);
- rail: every length fits on the bars the list buys, saw cuts counted;
- lifting: the cart lifted by the bucket's rim at 2 g does not bend the tabs of the bucket's angles or pull a screw through the bucket's floor;
- the Raspberry Pi's antenna corner has no metal within 20 mm above the floor;
- words: the tables and numbers in build.md, make/README.md and tests.md are the model's (docs.py).
"""
import csv
import json
import math
import sys
import tempfile
from pathlib import Path

import build123d as bd
from cad import model  # pyright: ignore[reportAttributeAccessIssue] - this is the installed cad tool; pyright takes it for this repo's cad/ folder
from cad.build123d import overlap_volume

import build_steps
import checks
import cut_files as cut
import docs
import frame
import hybrid_frame as hf
import make_files as mf
import sheets
from lib import params

sys.path.insert(0, str(docs.REPO / "tools"))
from truth_layer.geometry import seg_dist  # noqa: E402 - found through the path above

OUT = Path(__file__).resolve().parents[1] / "checks_all.json"
WEB = {"6061": 2.0, "polypropylene": 3.0}      # least material between two cut-outs, or a cut-out and the edge, mm: chosen
# cut-outs each plate is meant to have (inner closed lines). The floor's and the tray's are counted while they are built (hybrid_frame.EXPECT)
CUTOUTS = {"cut_antitip_arm": 9, "cut_antitip_web": 7, "cut_brake_plate": 11, "cut_drive_plate": 23, "cut_estop_plate": 2,
           "cut_gps_plate": 1, "cut_l2_cheek": 5, "cut_l2_plate": 8, "cut_motor_plate": 12, "cut_outer_plate": 8, "cut_switch_panel": 9 + frame.later_part("headlights"),
           "cut_rear_light_plate": 3}
KEY = (20.0, 48.0, 3.5)   # short arm, long arm and thickness over the corners of a 3 mm hex key; its long arm (63 mm) SAWN to 48 for the front post's low two screws
KEY_IN = 1.6              # how far a key goes into the socket of an M5 button head, mm
KEY_SWING = (-60, -30, 0, 30, 60)   # degrees from hanging straight down: a key must be free over more than one sixth of a turn
DRIVER = (100.0, 6.0)     # length and thickness of the straight tool that must reach a screw's head: a hex key's long leg or a driver's blade
LIFT_G = 2.0              # a jerk when two people lift the loaded cart by the bucket's rim
LIFT_NEED = 1.5
STEEL_WASHER_YIELD = 250.0     # MPa, plain steel washer: ASSUMED, the low end
PP_SHEAR = 15.0           # MPa, polypropylene box floor in shear: ASSUMED, handbook low end
BUCKET_FLOOR = 3.0        # mm, ASSUMED until the real box is measured


def dxf_loops(path):
    """Closed loops of a DXF as point lists, and the number of lines that close nowhere."""
    from ezdxf import path as ezpath
    from ezdxf.filemanagement import readfile
    loops, open_ = [], []
    for e in readfile(path).modelspace():
        pts = [(p.x, p.y) for p in ezpath.make_path(e).flattening(0.02)]
        (loops if math.dist(pts[0], pts[-1]) < 1e-3 else open_).append(pts)
    bad = 0
    while open_:
        c, go = open_.pop(0), True
        while go and math.dist(c[0], c[-1]) > 0.01:
            go = False
            for i, s in enumerate(open_):
                if math.dist(c[-1], s[0]) < 0.01:
                    c, go = c + s[1:], True
                elif math.dist(c[-1], s[-1]) < 0.01:
                    c, go = c + s[::-1][1:], True
                if go:
                    open_.pop(i)
                    break
        if math.dist(c[0], c[-1]) <= 0.01:
            loops.append(c)
        else:
            bad += 1
    return loops, bad


def loop_gap(A, B):
    """Least distance from every second point of the line A to the line B."""
    return min(min(seg_dist(B[k - 1], B[k], p)[0] for k in range(1, len(B))) for p in A[::2])


def cut_file_check(folder):
    """Writes every DXF and reads it back. Returns (results, faults)."""
    hf.floor(), hf.tray()                                    # fills hf.EXPECT
    want = {**CUTOUTS, **hf.EXPECT}
    res, faults = {}, []
    for name, (material, _) in mf.CUTS.items():
        f = folder / f"{name}.dxf"
        model.export(getattr(cut, name)(), f)
        saved = docs.REPORT / "make" / f.name
        if not saved.exists() or saved.read_bytes() != f.read_bytes():
            faults.append(f"{name}: the file in {docs.REPORT.name}/make/ is not the one the model gives now: run make_files.py and copy it there")
        loops, open_ = dxf_loops(f)

        def area(p):
            return abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) / 2

        def box(p):
            return min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)
        loops.sort(key=area, reverse=True)
        boxes = [box(p) for p in loops]
        web = (999.0, None)
        for i in range(len(loops)):
            for j in range(i + 1, len(loops)):
                a, b = boxes[i], boxes[j]
                if i and max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3]) > 8:
                    continue
                g = min(loop_gap(loops[j], loops[i]), loop_gap(loops[i], loops[j]) if i else 999)
                if g < web[0]:
                    web = (g, [round((b[0] + b[2]) / 2, 1), round((b[1] + b[3]) / 2, 1)])
        need = next(v for k, v in WEB.items() if k in material)
        res[name] = {"cut_outs": len(loops) - 1, "meant": want.get(name), "open_lines": open_, "least_web_mm": round(web[0], 2), "at": web[1], "need_mm": need}
        if name not in want:
            faults.append(f"{name}: no number of cut-outs is written down for it")
        elif len(loops) - 1 != want[name]:
            faults.append(f"{name}: {len(loops) - 1} cut-outs in the file, {want[name]} meant: two have run together, or one is missing")
        if open_:
            faults.append(f"{name}: {open_} line(s) that do not close")
        if web[0] < need:
            faults.append(f"{name}: only {web[0]:.2f} mm of material at {web[1]} (needs {need})")
    return res, faults


def reach_check(parts, earlier=()):
    """Every drawn screw with a head: is a straight driver's way to it free of what is already on the cart? Returns (results, faults).
    `earlier` names parts to pretend were put on first: main() uses it to see that this check can fail."""
    order = {k: (0.0 if k in earlier else build_steps.order_of(k)) for k in parts}
    boxes = {k: s.bounding_box() for k, s in parts.items()}
    faults, n, skipped = [], 0, []
    for name, screw in parts.items():
        if not name.startswith("screw_"):
            continue
        ax = docs.axis_of(screw)
        if ax is None:
            skipped.append(name)
            continue
        c, d = ax
        tip = max(bd.Vector(v.X - c.X, v.Y - c.Y, v.Z - c.Z).dot(d) for v in screw.vertices())
        start = bd.Vector(c.X, c.Y, c.Z) + d * (tip + 0.3)
        if name.startswith(build_steps.KEY_FROM_BELOW):
            out = KEY[0] - KEY_IN
            way = bd.Plane(origin=start, z_dir=d).location * bd.Cylinder(KEY[2] / 2, out + KEY[2] / 2, align=hf.ALIGN_MIN)
            for a in KEY_SWING:
                down = bd.Vector(0, 0, -1).rotate(bd.Axis((0, 0, 0), d), a)
                way += bd.Plane(origin=start + d * out, z_dir=down).location * bd.Cylinder(KEY[2] / 2, KEY[1], align=hf.ALIGN_MIN)
        else:
            way = bd.Plane(origin=start, z_dir=d).location * bd.Cylinder(DRIVER[1] / 2, DRIVER[0], align=hf.ALIGN_MIN)
        wb = way.bounding_box()
        packet = build_steps.packet_of(name)
        n += 1
        for other, shape in parts.items():
            if other == name or order[other] >= order[name] or (packet and build_steps.packet_of(other) != packet):
                continue
            b = boxes[other]
            if any(getattr(wb.min, a) > getattr(b.max, a) or getattr(b.min, a) > getattr(wb.max, a) for a in "XYZ"):
                continue
            if overlap_volume(way, shape) > 1.0:
                faults.append(f"{name} (step {order[name]:g}): {other} (step {order[other]:g}) is in the driver's way")
    return {"screws": n, "driver_mm": DRIVER, "no_head_drawn": skipped}, faults


def parts_csv_faults(parts):
    """The parts.csv people buy from must be the one the model gives now (until round 10 it could be older and nothing said so)."""
    with (docs.REPORT / "make/parts.csv").open(newline="") as f:
        have = {tuple(r) for r in csv.reader(f)}
    want = {tuple(r) for r in mf.parts_rows(parts)}
    return [f"parts.csv has an old line: {' | '.join(r[:4])}" for r in sorted(have - want)] + [f"parts.csv lacks a line: {' | '.join(r[:4])}" for r in sorted(want - have)]


def lift_check(parts):
    """The cart lifted by the bucket's rim: the four end tabs of the bucket's two angles, and the bucket's floor at its four screws."""
    p = params.load()
    load = (p["mass_budget"]["all_up_max"] + p["mass_budget"]["payload_max"]) * 9.81 * LIFT_G / 4     # N on each of the four tabs
    n = hf.numbers()
    leg, t = hf.BUCKET_ANGLE
    arm = (n["half"] - 10) - (n["half"] - hf.RAIL - 0.5)     # from the screw's middle to where the angle's upright leg begins: the tab between is flat sheet
    washer = parts["washer_angle_0_left"].bounding_box().size
    wd, wt = max(washer.X, washer.Y), washer.Z
    tab = 241.0 * (leg - 5.5) * t ** 2 / 6                   # N.mm at yield, the tab's section through the screw's hole
    wash = STEEL_WASHER_YIELD * (min(wd, leg) - 5.3) * wt ** 2 / 6      # the washer on it bends with it (not bonded: the two add)
    reaches = wd / 2 >= arm - 0.6                            # a washer that reaches the upright leg clamps the stiff part, and nothing bends
    f_tab = (tab + wash) / max(arm - (wd / 2 if reaches else 0), 0.5)
    floor = PP_SHEAR * math.pi * 15.0 * BUCKET_FLOOR         # a 15 mm washer punching through the box's floor
    res = {"load_per_tab_n": round(load, 1), "lift_g": LIFT_G, "tab_arm_mm": round(arm, 1), "washer_mm": [round(wd, 1), round(wt, 1)], "washer_reaches_the_upright_leg": reaches,
           "tab_factor": round(f_tab / load, 2), "bucket_floor_factor": round(floor / load, 2), "need": LIFT_NEED,
           "assumed": {"washer_yield_mpa": STEEL_WASHER_YIELD, "pp_shear_mpa": PP_SHEAR, "bucket_floor_mm": BUCKET_FLOOR},
           "note": "hand sum; the box's rim itself is not checked (no figure from its maker): lift by the two top side rails"}
    faults = [f"lifting by the bucket: {k} {res[k]} is under {LIFT_NEED}" for k in ("tab_factor", "bucket_floor_factor") if res[k] < LIFT_NEED]
    return res, faults


def antenna_check(parts):
    """No metal within frame.PI_ANTENNA_CLEAR of the Pi's antenna corner, above the floor (rails under the floor are allowed, Electrical)."""
    x, y, z = frame.pi_antenna_corner()
    ball = bd.Pos(x, y, z) * bd.Sphere(frame.PI_ANTENNA_CLEAR)
    floor = parts["floor_sheet"].bounding_box().max.Z
    plastic = ("floor", "tray", "pi5", "cover_", "asa_", "standoff_", "electronics_cover", "bucket", "battery", "dcdc", "sensor_", "bno", "clip_")
    near = sorted(k for k, s in parts.items() if not k.startswith(plastic) and s.bounding_box().max.Z > floor + 0.1 and overlap_volume(ball, s) > 0.5)
    return {"corner_xyz": [round(v, 1) for v in (x, y, z)], "clear_mm": frame.PI_ANTENNA_CLEAR, "metal_inside": near,
            "note": "which corner holds the antenna is from pictures of the board, not from the maker's drawing"}, [f"metal within {frame.PI_ANTENNA_CLEAR:g} mm of the Pi's antenna corner: {k}" for k in near]


THREAD = 0.8              # a threaded shank weighs about this share of a plain rod of its outer diameter (M5: 14.2 of 19.6 mm2), as the ninth round's sum


def hardware_kg(parts):
    """Weight and count of the drawn steel screws, washers, nuts and sleeves outside the anti-tip set (which tools/placement_search.py weighs with its arms)."""
    steel = ("screw_", "washer_", "nut_", "sleeve_", "shim_")
    mine = {k: s for k, s in parts.items() if k.startswith(steel) and not k.startswith(checks.FRONT_PARTS)}
    kg = sum(s.volume * 7.85e-6 * (THREAD if k.startswith("screw_") else 1.0) for k, s in mine.items())
    return round(kg, 3), len(mine)


def main():
    quick = "--quick" in sys.argv
    results, failed = {}, []
    if not quick:
        try:
            checks.main()
        except SystemExit as e:
            failed.append(str(e))
        results["checks_py"] = json.loads(checks.OUT.read_text())["failed"]
    parts, allowed = frame.build_parts()

    def run(name, got):
        res, faults = got
        results[name] = {"result": res, "faults": faults}
        if faults:
            failed.append(name)
            print(f"\n{name}: FAILED")
            for f in faults:
                print("  ", f)
        else:
            print(f"{name}: ok")
    if not quick:
        with tempfile.TemporaryDirectory() as tmp:
            run("cut_files", cut_file_check(Path(tmp)))
    run("reach_and_order", reach_check(parts))
    # this check must be able to fail: with the antenna on its plate first (the guide's order until round 10) the plate's screw cannot be reached
    assert any("screw_gps" in f for f in reach_check(parts, earlier=("gnss_antenna",))[1]), "the reach check no longer sees the antenna over its plate's screw"
    run("lists", ({"drawn_parts": len(parts)}, mf.coverage(parts) + parts_csv_faults(parts)))
    plan = sheets.plan()
    run("sheets", ({m: {k: v[k] for k in ("buy", "have", "need", "pieces")} | {"used": round(v["used"], 2)} for m, v in plan.items()},
                   [f"{m}: the parts need {v['need']} sheet(s) of {v['buy']} with {sheets.GAP:g} mm gaps, the list buys {v['have']}" for m, v in plan.items() if v["need"] > v["have"]]))
    bars = sheets.pack_bars([length for length, n in mf.shopping(parts)[1] for _ in range(n)])
    run("rail", ({"bars": bars}, [f"the rails need {len(bars)} bars of {hf.BAR_MM:g} mm, the pack has {hf.BARS}"] if len(bars) > hf.BARS else []))
    run("lifting", lift_check(parts))
    run("pi_antenna", antenna_check(parts))
    run("words", ({}, docs.check(parts, allowed)))
    kg, n = hardware_kg(parts)
    nuts = next(c for w, _, c in mf.shopping(parts)[0] if w.startswith("slot nut M5")) - mf.SPARE_NUTS
    results["hardware_outside_the_anti_tip_set"] = {"drawn_pieces": n, "kg": kg, "slot_nuts_for_drawn_screws": nuts, "slot_nuts_kg_at_2p3_g": round(nuts * 0.0023, 3)}
    print("slot nuts for drawn screws:", nuts)
    results["failed"] = failed
    OUT.write_text(json.dumps(results, indent=2, default=str) + "\n")
    print("drawn screws, nuts, washers outside the anti-tip set:", n, "pieces,", kg, "kg")
    if failed:
        raise SystemExit(f"CAD CHECK_ALL FAILED: {', '.join(failed)}")
    print("check_all: every check passed")


if __name__ == "__main__":
    main()
