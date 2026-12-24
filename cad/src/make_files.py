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

from cad import model

import cut_files as cut
import frame
import hybrid_frame as hf
import sensor_mounts as sm
from cart import cart_open, place_links

CUTS = {"cut_coupon": ("1/8 in 6061-T6", 1), "cut_l2_cheek": ("1/8 in 6061-T6", 2), "cut_l2_plate": ("1/8 in 6061-T6", 1),
        "cut_camera_plate": ("1/8 in 6061-T6", 1), "cut_estop_plate": ("1/8 in 6061-T6", 1), "cut_foot_tee": ("1/8 in 6061-T6", 1), "cut_motor_plate": ("1/8 in 6061-T6", 2),
        "cut_drive_plate": ("1/4 in 6061-T6", 2), "cut_floor": ("1/4 in HDPE", 1), "cut_tray": ("1/8 in HDPE", 1)}
PRINTS = {"print_c1_stool": 1, "print_tof_block": 2}
# (start of the part's name, what it is, where to get it); the first match counts. Screws not drawn are in UNDRAWN.
BOUGHT = [
    ("br_post_front", "corner bracket, tab on one side", "MISUMI HBLFSNK5"),
    (("br_", "foot_corner"), "corner bracket with 2 screws and 2 nuts", "MISUMI HBLFSN5 set"),
    ("foot_tube", "square tube 1-1/4 x 1/8 in, 400 mm", "Online Metals 1194"),
    ("angle_end", "angle 1-1/4 x 1/8 in, 20 mm slice", "any aluminium"),
    ("estop_box", "E-stop button in a box, twist to release, 1 NC", "Schneider XALK178"),
    ("gearmotor", "motor", "goBILDA 5204-8002-0071"), ("pillow_block", "pillow block, 8 mm REX", "goBILDA 1603-0032-4008"),
    ("spacer_block", "spacer 4 mm hole, 36 mm long", "goBILDA 1502-0006-0360"), ("spacer_motor", "spacer 4 mm hole, 4 mm long", "goBILDA 1502-0006-0040"),
    ("wheel_hub", "wheel hub, 8 mm REX", "goBILDA 1313-1632-4008"), ("tyre", "drive wheel 192 x 72 mm", "goBILDA 3616-0014-0192"),
    ("caster_plate", "swivel caster 6 in", "Zoro 406P71"), ("sleeve_c1top", "metal sleeve 4.5 / 2.7 mm, 4 long", "cut from tube"),
    ("sleeve", "metal sleeve 7 / 5.2 mm, 12 long", "cut from tube"), ("insert", "brass insert M2, short", "Prusa"),
    ("nut_drive", "M4 lock nut", "any"), ("nut_light", "M5 lock nut", "any"), ("screw_light", "M5 x 45", "any"), ("screw_bucket", "M5 x 10 button", "any"), ("screw_drive", "M4 x 70 button", "any"), ("screw_motor", "M4 x 10 button", "any"),
    ("screw_wheel", "M4 x 14 button", "any"), (("screw_plate", "screw_caster"), "M5 x 12 button", "any"),
    ("screw_cam_", "M4 x 8", "any"), ("screw_l2_", "M3 x 8 flat head", "any"), ("screw_c1top", "M2.5 x 8", "any"), ("screw_tofm2", "M2 x 5", "any"),
    (("screw_tie", "screw_c1", "screw_tof"), "M5 x 20", "any"), ("screw_post_axial", "M5 x 35", "any"), ("screw_end_top", "M5 x 45", "any"),
    ("screw_brfront", None, None), ("screw_", "M5 x 8 button", "any"),
]
UNDRAWN = [("M5 x 12 button", 10, "floor to the rails"), ("M5 x 16 button", 4, "tray, through the floor"), ("M3 screws and 6 mm nylon standoffs, set", 4, "RoboClaw"),
           ("wide washer M5", 34, "floor, tray, bucket, two per caster screw")]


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
    m5 = sum(n for (what, _), n in count.items() if re.match(r"M5 x (8|10|12|16|20)\b", what)) - 4        # not the four in the ties' ends
    count["slot nut M5 for 6 mm slot, single ones", "MISUMI HNTA5-5"] = m5 + 2 + 2                          # tube ends and front brackets
    rails = Counter(length for _, length in hf.rails().values())
    rails[round(parts["tie_rail_0"].bounding_box().size.Y, 1)] += 2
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
        out.writerows(["3D print", f"{n}.stl", c, "ASA"] for n, c in PRINTS.items())
        out.writerows(["saw", f"rail 20 x 20, {length:g} mm", c, "MISUMI HFS5-2020"] for length, c in rails)
        out.writerows([["saw", f"rail 20 x 40, {sm.POST_TOP - 385:g} mm", 1, "MISUMI HFS5-2040"], ["saw", "rail 20 x 40, 140 mm", 1, "MISUMI HFS5-2040"]])
        out.writerows(["buy", what, n, where] for what, where, n in bought)
    print("files:", folder.resolve())


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    main(Path(args[0]) if args else Path(__file__).resolve().parents[1] / "make")
