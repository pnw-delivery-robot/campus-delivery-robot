# /// script
# dependencies = ["pyyaml"]
# ///
"""The numbers of the build guide, counted from the model, so the words cannot drift from the drawing.

Two kinds, both checked by check_all.py:
- blocks: whole tables between `<!-- cad:NAME -->` and `<!-- /cad:NAME -->` in build.md and make/README.md are written by this file;
- facts: single numbers inside a sentence (the mast's size, the screws of a foot plate, a test's forces), found by a pattern and compared.

    cd cad && cad run src/docs.py            # says what differs
    cd cad && cad run src/docs.py --write    # rewrites the tables; a wrong fact is corrected by hand, in the sentence
"""
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import build123d as bd

import hybrid_frame as hf
import make_files as mf
import sheets
import waterjet
from lib import params

REPO = Path(__file__).resolve().parents[2]
REPORT = REPO / "docs/reports/2026-12-24-cad-sensor-mounts"
FILES = {"build": REPORT / "build.md", "make": REPORT / "make/README.md", "jet": REPORT / "make/WATERJET.md", "tests": REPORT / "tests.md"}
NO_NUT = mf.NO_NUT
# what each group of drawn screws holds; the key is the second word of the screw's name (screw_KEY_...)
WHERE = {"plate": "drive plates to the lower side rails", "antitip": "anti-tip arms to the lower side rails", "tie": "drive plates into the ends of the two tie rails",
         "bar": "anti-tip arms into the ends of the bumper's rail", "caster": "casters, up into the rails", "floor": "floor to the rails", "stop": "battery stops, up through the floor",
         "tray": "electronics tray, through its tabs and the floor into the lower side rails", "switch": "switch panel",
         "estop": "stop button's shelf into its rail piece", "estoppost": "stop button's rail piece to the mast", "rearlight": "rear light's plate to the mast", "gps": "GPS plate into the mast's top end", "foot": "front post, straight through each rail into the two cross rails behind it",
         "mast": "rear mast, straight through into the two rear cross rails", "blockstop": "stops behind the foam block, through the box's side walls", "cheek": "3D LiDAR's two side plates", "l2plate": "3D LiDAR's plate to its two rail pieces",
         "angle": "the bucket's two angles to the top side rails",
         "light": "headlights to the front top cross rail", "bucket": "bucket's floor to its two angles", "c1": "2D LiDAR's printed stool to the rails", "tof": "curb-sensor blocks to the front cross rail",
         "atlug": "anti-tip arm's lug into its block", "atca": "anti-tip arm to its angle piece", "atcw": "angle piece to the web", "atweb": "webs into the front cross rail",
         "atwebend": "web into the lower side rail's tapped end", "drive": "the four long screws of each drive side", "blockin": "inner bearing block, from the motor's side",
         "blockout": "outer bearing block to the outer plate", "motor": "motor plate to the motor", "brake": "brake to its plate", "res": "brake resistors to the drive plates", "wheel": "hub to wheel",
         "l2": "3D LiDAR to its plate", "c1top": "2D LiDAR to its stool", "tofm2": "curb sensors to their blocks", "near": "near sensors' holders under the rear top cross rail", "nearear": "near sensors to their holders"}
RAIL_NAME = {"lower_rail_left": "left 600 rail", "lower_rail_right": "right 600 rail", "lower_cross_0": "rear cross rail (360)", "lower_cross_1": "cross rail at the drive axle (360)",
             "lower_cross_2": "front cross rail (360)", "lower_cross_3": "cross rail under the battery (360)", "caster_rail_left": "left 290 rail",
             "caster_rail_right": "right 290 rail", "top_rail_left": "left 450 rail", "top_rail_right": "right 450 rail", "top_cross_0": "rear top cross rail (360)", "top_cross_1": "front top cross rail (360)",
             "mast": "rear mast", "mast_estop": "60 piece under the stop button", "post_l": "front post, left rail", "post_r": "front post, right rail", "l2_head_rail_l": "left 140 piece behind the 3D LiDAR", "l2_head_rail_r": "right 140 piece behind the 3D LiDAR"}
RAIL_STEP = {"nuts_frame": ("lower_", "caster_rail"), "nuts_top": ("top_", "upright"), "nuts_posts": ("mast", "post", "l2_head_rail")}


def axis_of(screw):
    """(a point on the screw's shank, the unit direction from the thread towards the head), or None for a screw drawn without a head."""
    cyl = [f for f in screw.faces() if f.geom_type == bd.GeomType.CYLINDER]
    if not cyl:
        return None
    shank = min(cyl, key=lambda f: (round(f.radius, 2), -f.area))
    c, m = shank.bounding_box().center(), screw.center(bd.CenterOf.MASS)
    d = bd.Vector(m.X - c.X, m.Y - c.Y, m.Z - c.Z)
    if d.length < 0.05:
        return None
    return c, d.normalized()


def key_of(name):
    return name.split("_")[1]


def face_of(rail, d):
    b = rail.bounding_box()
    along = max("XYZ", key=lambda a: getattr(b.size, a))
    if abs(d.Z) > 0.9:
        return "top" if d.Z > 0 else "underside"
    if abs(d.Y) > 0.9:
        if along == "X" and abs(b.center().Y) > 50:
            return "outer side" if d.Y * b.center().Y > 0 else "inner side"
        return "left side" if d.Y > 0 else "right side"
    if abs(d.X) > 0.9:
        return "front side" if d.X > 0 else "rear side"
    return "sloping face"


def slot_nuts(parts, allowed):
    """{rail: {face: Counter(purpose)}} for every drawn M5 screw that needs a loose nut in a rail's slot."""
    out = defaultdict(lambda: defaultdict(Counter))
    for name, screw in parts.items():
        if not name.startswith("screw_") or name.startswith(NO_NUT) or mf.parts_d(screw) != 5:
            continue
        ax = axis_of(screw)
        for rail in allowed.get(name, ()):
            if rail in parts and not hf.only_passes(name, rail) and rail.startswith(("lower_", "top_", "upright", "caster_rail", "mast", "post", "l2_head_rail", "battery_stop")):
                from cad.build123d import overlap_volume
                if overlap_volume(screw, parts[rail]) > 1:
                    assert ax is not None, f"{name} is drawn without a head: which side of {rail} it comes from cannot be told"
                    out[rail][face_of(parts[rail], ax[1])][WHERE[key_of(name)]] += 1
    return out


def nut_tables(parts, allowed):
    nuts, blocks = slot_nuts(parts, allowed), {}
    for block, starts in RAIL_STEP.items():
        rows = ["| Rail | Slot | Nuts | For |", "| --- | --- | --- | --- |"]
        total = 0
        for rail in parts:
            if not rail.startswith(starts) or rail not in nuts:
                continue
            for face, why in sorted(nuts[rail].items()):
                n = sum(why.values())
                total += n
                rows.append(f"| {RAIL_NAME.get(rail, rail.replace('_', ' '))} | {face} | {n} | {', '.join(f'{k} {v}' for k, v in why.items())} |")
        rows.append(f"| **all** | | **{total}** | |")
        blocks[block] = "\n".join(rows)
    stops = sum(sum(c.values()) for r, f in nuts.items() if r.startswith("battery_stop") for c in f.values())
    return blocks, stops


def screw_table(parts):
    """One row per group of drawn screws: what, how many, where, and what goes with each (washer, nut), then the ones that are not drawn."""
    names = dict(parts)
    from cart import place_links
    for lbl, sh in place_links():
        if lbl.startswith("wheel_"):
            names.update({f"{s.label}_{lbl}": s for s in sh.children if s.label.startswith("screw_")})
    groups = defaultdict(Counter)
    for name in names:
        if name.startswith("screw_"):
            what = mf.what_of(name)
            stem = name[len("screw_"):]
            extra = sorted({mf.what_of(o) for o in parts if o.split("_", 1)[0] in ("washer", "nut") and o.split("_", 1)[1] == stem})
            groups[what, " + ".join(extra)][WHERE[key_of(name)]] += 1
    rows = ["| Screw | With each | Count | Where |", "| --- | --- | --- | --- |"]
    for (what, extra), why in sorted(groups.items(), key=lambda kv: (kv[0][0].split(" x ")[0], -sum(kv[1].values()))):
        rows.append(f"| {what} | {extra or '-'} | {sum(why.values())} | {', '.join(f'{k} {v}' for k, v in why.items())} |")
    for what, n, where in mf.UNDRAWN:
        if re.match(r"M\d", what):
            rows.append(f"| {what} | not drawn | {n} | {where} |")
    return "\n".join(rows)


def saw_table(parts):
    _, rails = mf.shopping(parts)
    rows = ["| Rail 20 x 20, sawn from ten 1 m bars | Length, mm | Count |", "| --- | --- | --- |"]
    use = {600: "lower side, **front end tapped M6**", 450: "top side", 360: "cross (4 low, 2 top)", 290: "beside the casters", 160: "upright", 76: "under the 2D LiDAR",
           36: "battery stops, offcuts will do", 20: "under the anti-tip arms' lugs, **one end tapped M6**", 640: "rear mast, **top end tapped M6**", 400: "between the anti-tip arms, carries the bumper, **both ends tapped M6**",
           568: "front post, two side by side", 80: "under the stop button, beside the rear mast, **one end tapped M6**", 140: "behind the 3D LiDAR", 347: "between the drive plates, **both ends tapped M6**"}
    rows += [f"| {use[round(length)]} | {length:g} | {n} |" for length, n in rails]
    return "\n".join(rows), sum(length * n for length, n in rails) / 1000


def bar_table(parts):
    """Which lengths come from which bar, longest first into the first bar with room (sheets.pack_bars)."""
    _, rails = mf.shopping(parts)
    bars = sheets.pack_bars([length for length, n in rails for _ in range(n)])
    rows = ["| Bar of 1,000 mm | Saw these | Left over, mm |", "| --- | --- | --- |"]
    rows += [f"| {i} | {' + '.join(f'{v:g}' for v in b)} | {hf.BAR_MM - sum(b) - sheets.KERF * len(b):.0f} |" for i, b in enumerate(bars, 1)]
    return "\n".join(rows)


def angle_mm(parts):
    """Length of 1-1/4 x 1/8 in angle the cart needs: the two cleats of the anti-tip arms."""
    cleats = [parts[k].bounding_box().size.Z for k in parts if k.startswith("antitip_cleat")]
    return round(sum(cleats))


def heights(parts):
    """name -> millimetres above the ground, for the dimensioned sheet and its table."""
    p = params.load()
    S = p["sensors"]
    b = {k: parts[k].bounding_box() for k in ("mast", "gnss_antenna", "estop", "post_l", "sensor_l2", "sensor_c1", "bucket", "floor_sheet", "plate_l2")}
    top = max(parts, key=lambda k: parts[k].bounding_box().max.Z)        # whatever it is, it must be named: the antenna is not it
    assert top.startswith(("rail_l2", "plate_l2", "l2_")), f"the highest part is {top}: change its words here"
    return {"rail and plate behind the 3D LiDAR (highest point)": parts[top].bounding_box().max.Z, "top of the GPS antenna": b["gnss_antenna"].max.Z, "top of the rear mast (cut the rail 640 mm)": b["mast"].max.Z, "middle of the E-stop button": b["estop"].center().Z,
            "top of the front post": b["post_l"].max.Z, "3D LiDAR, the middle of its window (tilted 15 degrees down)": params.mm(S["lidar3d"]["pose"][2]),
            "3D LiDAR, its highest point": b["sensor_l2"].max.Z, "bucket rim": b["bucket"].max.Z, "place kept for a camera, the middle of its lenses": params.mm(S["camera"]["pose"][2]),
            "2D LiDAR, its scanning plane": params.mm(S["lidar"]["pose"][2]), "2D LiDAR, its top": b["sensor_c1"].max.Z,
            "curb sensors": params.mm(S["tof"]["poses"][0][2]), "top of the floor": b["floor_sheet"].max.Z, "underside of the frame": params.mm(p["body"]["frame"]["z_min"])}


def heights_table(parts):
    rows = ["| What | mm above the ground |", "| --- | --- |"]
    rows += [f"| {k} | {v:.0f} |" for k, v in sorted(heights(parts).items(), key=lambda kv: -kv[1])]
    return "\n".join(rows)


def side_tip_n():
    """Sideways pull at the E-stop button's height that tips the EMPTY cart over a drive tyre and a caster turned inward. Rigid, nothing slides."""
    sys.path.insert(0, str(REPO / "tools"))
    import gen_model
    p = params.load()
    total, com = gen_model.mass_and_com(p)
    c, half = p["caster"], p["drivetrain"]["track_width"] / 2
    ax, ay = c["pin_x"], c["pin_y"] - c["trail"]              # caster turned in: its wheel under the pin's inner side
    L = math.hypot(ax, half - ay)
    ux, uy = ax / L, (ay - half) / L                          # along the line from the drive tyre to the caster
    d = abs((com[0] - 0) * uy - (0 - half) * ux)              # the centre of mass from that line
    h = params.mm(p["body"]["mast"]["z_max"]) / 1000 - 0.170  # the button
    return total * 9.81 * d / (h * abs(ux))


def blocks(parts, allowed):
    b, stops = nut_tables(parts, allowed)
    b["screws"] = screw_table(parts)
    b["saw"], metres = saw_table(parts)
    b["bars"] = bar_table(parts)
    b["heights"] = heights_table(parts)
    b["sheets"] = sheets.table(sheets.plan())
    b["waterjet"], b["waterjet_sizes"] = waterjet.table(), waterjet.sizes()
    return b, {"stop_nuts": stops, "rail_m": metres}


def facts(parts):
    """(file, pattern, what the groups must be, what it is)."""
    mast = parts["mast"].bounding_box().size
    gps = sum(1 for k in parts if k.startswith("screw_gps"))
    total, tip = angle_mm(parts), side_tip_n()
    count = {w: n for w, _, n in mf.shopping(parts)[0]}
    wedge = sum(n for w, n in count.items() if w.startswith("wedge-lock washer M5"))
    thin = sum(n for w, n in count.items() if w.startswith("washer M5, 1 mm"))
    nuts = sum(n for w, n in count.items() if w.startswith("slot nut M5"))
    floor = parts["floor_sheet"].bounding_box().size
    f = [
        ("build", r"The rear mast \((\d+ x \d+), (\d+) long\)", (f"{mast.X:.0f} x {mast.Y:.0f}", f"{mast.Z:.0f}"), "the rear mast's rail and length"),
        ("build", r"The front post has (\d+) M5 x 25", (str(sum(k.startswith("screw_foot_") for k in parts)),), "screws of the front post"),
        ("build", r"The mast has (\d+) M5 x 25, from behind", (str(sum(k.startswith("screw_mast_") for k in parts)),), "screws of the rear mast"),
        ("build", r"GPS plate on top with (\w+) flat-head M6 x 16", ({1: "one", 2: "two"}[gps],), "screws of the GPS plate"),
        ("make", r"\| `cut_gps_plate.dxf` \| 1 \| 1/8 in \| countersink its (\w+) hole", ({1: "one", 2: "two"}[gps],), "holes of the GPS plate"),
        ("make", r"- (\d+) mm of 1-1/4 x 1-1/4 x 1/8 in angle", (str(total),), "length of 1-1/4 in angle"),
        ("make", r"(\d+) wedge-lock washers M5 used, all drawn", (str(wedge),), "wedge-lock washers M5"),
        ("make", r"(\d+) thin M5 washers", (str(thin),), "thin M5 washers"),
        ("make", r"(\d+) slot nuts, spares included", (str(nuts),), "slot nuts"),
        ("build", r"one sheet of 4 mm corrugated plastic, (\d+) x (\d+) mm", (f"{floor.X:.0f}", f"{floor.Y:.0f}"), "the floor's size"),
        ("tests", r"about (\d+) N \((\d+\.\d) kg on the scale\) sideways at the button's height tips the empty cart", (f"{tip:.0f}", f"{tip / 9.81:.1f}"), "sideways pull that tips the empty cart"),
    ]
    sys.path.insert(0, str(REPO / "tools"))
    import gen_model
    push = gen_model.summarize(params.load())["forward_push_on_the_mast"]
    if push:
        e, w = push["empty"], push["with_2p5_kg_in_the_bucket"]
        f.append(("tests", r"casters lift at \*\*(\d+) N\*\* \((\d+\.\d) kg on the scale\) either way; with the front wheels it then takes \*\*(\d+) N\*\* \((\d+\.\d) kg\)",
                  (f"{e['lifts_the_casters_n']:.0f}", f"{e['lifts_the_casters_n'] / 9.81:.1f}", f"{e['tips_it_over_n']:.0f}", f"{e['tips_it_over_n'] / 9.81:.1f}"), "test 14, empty"))
        f.append(("tests", r"With 2\.5 kg: (\d+) N and (\d+) N", (f"{w['lifts_the_casters_n']:.0f}", f"{w['tips_it_over_n']:.0f}"), "test 14, with 2.5 kg"))
    return f


STALE = [   # words of an older drawing that must not come back
    ("build", r"rear mast \(20 x 40"), ("build", r"flat-head M5 x 16"), ("build", r"before the plate goes on"), ("build", r"F1 to F13"), ("build", r"square tube"), ("build", r"foot plate"),
    ("make", r"foot plate"), ("make", r"square tube"), ("make", r"HDPE"), ("make", r"[Ww]ater jet"), ("make", r"tapped M5"), ("make", r"MISUMI cuts"), ("make", r"1/2 in wrenches"), ("make", r"countersink both holes"),
    ("build", r"XALK178"), ("make", r"XALK178"), ("tests", r"[Ww]ater jet"), ("tests", r"coupon"), ("tests", r"SEP\b"),
]


def check(parts, allowed, write=False):
    """Returns the list of faults; with write, rewrites the generated tables first."""
    faults = []
    made, _ = blocks(parts, allowed)
    text = {k: p.read_text() for k, p in FILES.items()}
    seen = set()
    for key, path in FILES.items():
        t = text[key]
        for name in re.findall(r"<!-- cad:(\w+) -->", t):
            seen.add(name)
            if name not in made:
                faults.append(f"{path.name}: table '{name}' has no generator")
                continue
            pat = re.compile(rf"(<!-- cad:{name} -->\n).*?(\n<!-- /cad:{name} -->)", re.DOTALL)
            m = pat.search(t)
            if not m:
                faults.append(f"{path.name}: table '{name}' has no end mark")
            elif t[m.end(1):m.start(2)] != made[name]:
                if write:
                    t = t[:m.end(1)] + made[name] + t[m.start(2):]
                else:
                    faults.append(f"{path.name}: table '{name}' is not what the model gives (cad run src/docs.py --write)")
        if write and t != text[key]:
            path.write_text(t)
            text[key] = t
    faults += [f"table '{n}' is in no file" for n in made if n not in seen]
    for key, pat, want, what in facts(parts):
        m = re.search(pat, text[key])
        if not m:
            faults.append(f"{FILES[key].name}: the sentence with {what} is gone (pattern: {pat})")
        elif tuple(m.groups()) != tuple(want):
            faults.append(f"{FILES[key].name}: {what}: the text says {m.groups()}, the model says {tuple(want)}")
    for key, pat in STALE:
        if re.search(pat, text[key]):
            faults.append(f"{FILES[key].name}: old text is back: {pat}")
    return faults


if __name__ == "__main__":
    import frame
    parts, allowed = frame.build_parts()
    bad = check(parts, allowed, write="--write" in sys.argv)
    print("\n".join(bad) if bad else "docs: the tables and numbers are the model's")
    raise SystemExit(1 if bad else 0)
