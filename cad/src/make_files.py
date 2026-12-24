# /// script
# dependencies = ["pyyaml"]
# ///
"""One command after any change: every file the workshop and Onshape need, made again from the same model.

    cd cad && cad run src/checks.py && cad run src/make_files.py [folder]

Writes into the folder (default cad/make, git-ignored): whole_cart.step for Onshape, a DXF per cut plate, an STL per print, and
parts.csv, counted from the model, so the shopping list cannot disagree with the drawing.
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

import build123d as bd
from cad import model

import cut_files as cut
import frame
import hybrid_frame as hf
import sensor_mounts as sm
from cart import cart_open, place_links

CUTS = {"cut_coupon": ("1/8 in 6061-T6", 1), "cut_l2_cheek": ("1/8 in 6061-T6", 2), "cut_l2_plate": ("1/8 in 6061-T6", 1),
        "cut_camera_plate": ("1/8 in 6061-T6", 1), "cut_estop_plate": ("1/8 in 6061-T6", 1), "cut_gps_plate": ("1/8 in steel", 1), "cut_foot_tee": ("1/8 in 6061-T6", 3), "cut_motor_plate": ("1/8 in 6061-T6", 2),
        "cut_drive_plate": ("1/4 in 6061-T6", 2), "cut_floor": ("1/4 in HDPE", 1), "cut_tray": ("1/8 in HDPE", 1)}
PRINTS = {"print_c1_stool": 1, "print_tof_block": 3}
# (start of the part's name, what it is, where to get it); the first match counts. Screws not drawn are in UNDRAWN.
BOUGHT = [
    ("br_post_front", "corner bracket, tab on one side", "MISUMI HBLFSNK5"),
    (("br_", "foot_corner"), "corner bracket with 2 screws M5 x 10 and 2 nuts that go in afterwards", "MISUMI HBLFSN5-SEP"),
    ("foot_tube", "square tube 1-1/4 x 1/8 in, 400 mm", "Online Metals 1194"),
    ("angle_end", "angle 1-1/4 x 1/8 in, 20 mm slice", "any aluminium"),
    ("collar", "shaft collar, 8 mm REX, 20 x 9 mm", "goBILDA 2910-0920-4008"), ("bumper", "firm closed-cell foam strip 15 x 20 x 400 mm, sticky back", "any"),
    ("battery_strap", "hook-and-loop strap 20 mm wide, about 500 mm", "any"), ("electronics_cover_fan", "fan 60 x 60 x 25 mm, 12 V, with a filter (draft)", "any"),
    (("washer_plate", "washer_tie", "washer_tee", "washer_cheek", "washer_post", "washer_estop"), "wedge-lock washer M5, a pair", "Nord-Lock NL5"),
    ("washer_stop", "wide washer M5", "any"), (("washer_c1_", "washer_tof"), "washer M5, 1 mm thick, 10 mm across", "any"),
    ("estop_box", "E-stop button in a box, twist to release, 1 NC", "Schneider XALK178"),
    ("gearmotor", "motor", "goBILDA 5204-8002-0071"), ("pillow_block", "pillow block, 8 mm REX", "goBILDA 1603-0032-4008"),
    ("spacer_block", "spacer 4 mm hole, 36 mm long", "goBILDA 1502-0006-0360"), ("spacer_motor", "spacer 4 mm hole, 4 mm long", "goBILDA 1502-0006-0040"),
    ("wheel_hub", "wheel hub, 8 mm REX", "goBILDA 1313-1632-4008"), ("tyre", "drive wheel 192 x 72 mm", "goBILDA 3616-0014-0192"),
    ("caster_plate", "swivel caster 6 in", "Zoro 406P71"), ("sleeve_c1top", "metal sleeve 4.5 / 2.7 mm, 4 long", "cut from tube"),
    ("sleeve", "metal sleeve 7 / 5.2 mm, 12 long", "cut from tube"), ("insert", "brass insert M2, short", "Prusa"),
    ("nut_drive", "M4 lock nut", "any"), ("nut_light", "M5 lock nut", "any"), ("screw_light", "M5 x 45", "any"), ("screw_bucket", "M5 x 10 button", "any"), ("screw_drive", "M4 x 70 socket head", "any"), ("screw_motor", "M4 x 10 button", "any"),
    ("screw_wheel", "M4 x 14 button", "any"), ("screw_plate", "M5 x 14 button", "any"), (("screw_caster", "screw_stop"), "M5 x 12 button", "any"), ("screw_gps", "M5 x 16 flat head", "any"),
    ("screw_cam_", "M4 x 8", "any"), ("screw_l2_", "M3 x 8 flat head", "any"), ("screw_c1top", "M2.5 x 8", "any"), ("screw_tofm2", "M2 x 5", "any"),
    (("screw_tie", "screw_c1", "screw_tof"), "M5 x 20", "any"), ("screw_post_axial", "M5 x 35", "any"), ("screw_end_top", "M5 x 45", "any"),
    (("screw_brfront", "screw_tee", "screw_cheek", "screw_estop"), "M5 x 10 button", "any"), ("screw_", "M5 x 8 button", "any"),
]
UNDRAWN = [("M5 x 12 button", 10, "floor to the rails"), ("M5 x 16 button", 4, "tray, through the floor"), ("M3 screws and 6 mm nylon standoffs, set", 4, "RoboClaw"),
           ("wide washer M5", 34, "floor, tray, bucket, two per caster screw"), ("hook-and-loop strap 10 mm wide, about 300 mm", 7, "Pi, Jetson, converters, fuse, contactor"),
           ("M4 screws, nuts and washers for the E-stop's box, chosen with the box in hand", 4, "E-stop box to its plate"),
           ("M4 x 35 screw and nut", 4, "fan to the lid (draft)"), ("rubber grommet for a 22 mm hole", 2, "motor leads through the floor")]
# M5 screws that need no loose slot nut: they go into a tapped end or a tapped hole
NO_NUT = ("screw_tie", "screw_brfront_tube", "screw_post_axial", "screw_end_top", "screw_light", "screw_gps")
SPARE_NUTS = 10


def parts_d(screw):
    """Thread size of a drawn screw, from the thinnest cylinder it has."""
    return round(2 * min(f.radius for f in screw.faces() if f.geom_type == bd.GeomType.CYLINDER), 1)


def shopping():
    """(what, where to get it, count) for everything bought, and (length, count) of each rail."""
    parts, _ = frame.build_parts()
    names = list(parts) + [f"{s.label}" for lbl, sh in place_links() if lbl.startswith("wheel_") for s in sh.children]
    count = Counter()
    for name in names:
        for start, what, where in BOUGHT:
            if name.startswith(start):
                if what:
                    count[what, where] += 1
                break
    for what, n, _ in UNDRAWN:
        count[what, "any"] += n
    m5 = [k for k in parts if k.startswith("screw_") and not k.startswith(NO_NUT) and parts_d(parts[k]) == 5]
    undrawn = sum(n for what, n, _ in UNDRAWN if what.startswith("M5 x"))
    count["slot nut M5 for 6 mm slot, single ones", "MISUMI HNTA5-5"] = len(m5) + undrawn + SPARE_NUTS
    count["washer M5, 1 mm thick, 10 mm across", "any"] = (2 + 1) * 3 + 3 * 4    # stacked: two on each 2D LiDAR foot and one under it to level it, three on each curb block bolt
    rails = Counter(length for k, (_, length) in hf.rails().items() if k != "mast")
    rails[round(parts["tie_rail_0"].bounding_box().size.Y, 1)] += 2
    rails[hf.BATTERY_STOP[0]] += 4
    return sorted((w, s, n) for (w, s), n in count.items()), sorted(rails.items(), reverse=True)


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    model.export(cart_open(), folder / "whole_cart.step")
    for name in CUTS:
        model.export(getattr(cut, name)(), folder / f"{name}.dxf")
    for name in PRINTS:
        model.export(getattr(sm, name)(), folder / f"{name}.stl")
    bought, rails = shopping()
    with (folder / "parts.csv").open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["how", "what", "count", "material or maker"])
        out.writerows(["water jet", f"{n}.dxf", c, mat] for n, (mat, c) in CUTS.items())
        out.writerow(["water jet", "cut_coupon.dxf, a second one", 1, "1/4 in 6061-T6"])
        out.writerows(["3D print", f"{n}.stl", c, "ASA"] for n, c in PRINTS.items())
        out.writerows(["saw", f"rail 20 x 20, {length:g} mm", c, "MISUMI HFS5-2020"] for length, c in rails)
        mast = hf.numbers()
        out.writerow(["saw", f"rail 20 x 40, {mast['mast_z'] - mast['z0']:g} mm", 1, "MISUMI HFS5-2040"])
        out.writerows([["saw", f"rail 20 x 40, {sm.POST_TOP - 385:g} mm", 1, "MISUMI HFS5-2040"], ["saw", "rail 20 x 40, 140 mm", 1, "MISUMI HFS5-2040"]])
        out.writerows(["buy", what, n, where] for what, where, n in bought)
    print("files:", folder.resolve())


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    main(Path(args[0]) if args else Path(__file__).resolve().parents[1] / "make")
