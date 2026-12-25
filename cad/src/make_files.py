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
import drive_mount as dm
import frame
import hybrid_frame as hf
import sensor_mounts as sm
from cart import cart_open, place_links

CUTS = {"cut_coupon": ("1/8 in 6061-T6", 1), "cut_l2_cheek": ("1/8 in 6061-T6", 2), "cut_l2_plate": ("1/8 in 6061-T6", 1),
        "cut_camera_plate": ("1/8 in 6061-T6", 1), "cut_estop_plate": ("1/8 in 6061-T6", 1), "cut_gps_plate": ("1/8 in 6061-T6", 1), "cut_foot_tee": ("1/8 in 6061-T6", 3), "cut_motor_plate": ("1/8 in 6061-T6", 2), "cut_brake_plate": ("1/8 in 6061-T6", 2),
        "cut_outer_plate": ("1/8 in 6061-T6", 2), "cut_switch_panel": ("1/8 in 6061-T6", 1),
        "cut_drive_plate": ("1/4 in 6061-T6", 2), "cut_antitip_arm": ("1/4 in 6061-T6", 2), "cut_floor": ("3/16 in HDPE", 1), "cut_tray": ("1/8 in HDPE", 1)}
PRINTS = {"print_c1_stool": (sm, 1), "print_tof_block": (sm, 3), "print_brake_cover": (dm, 2)}
E = "Electrical decides: "
# (start of the part's name, what it is, where to get it); the first match counts. Screws not drawn are in UNDRAWN.
BOUGHT = [
    ("br_post_front", "corner bracket, tab on one side", "MISUMI HBLFSNK5"),
    (("br_", "foot_corner"), "corner bracket with 2 screws M5 x 10 and 2 nuts that go in afterwards", "MISUMI HBLFSN5-SEP"),
    ("foot_tube", "square tube 1-1/4 x 1/8 in, 400 mm", "Online Metals 1194"),
    ("angle_end", "angle 1-1/4 x 1/8 in, 20 mm slice", "any aluminium"), ("bucket_angle", "angle 3/4 x 3/4 x 1/8 in, 398 mm, upright leg cut away 19.5 mm at each end", "6061-T6, Online Metals 970"),
    ("collar", "thin clamp collar, 8 mm bore, 20 x 5.5 mm", "Ruland ENCL20-8MM-SS"), ("shim_collar", "shim ring 8 x 10 x 0.5 mm", "any"),
    ("ring_hub", "spacer, 8 mm hole, 10 mm outside: 3.5 mm in all, a 3 mm one and a 0.5 mm shim ring", "goBILDA 1522-0010-0030 for the 3 mm one"),
    ("brake_resistor", "R3, R4: resistor 1.5 ohm, 50 W", E + "Arcol HS50 1R5"), ("brake_cover", "", ""), ("brake_plate", "", ""),
    ("brake", "brake, clamps without power, 24 V, 2.0 N.m. BUY ONE AND MEASURE IT FIRST", "StepperOnline SWB-03"),
    ("relay_k5", "K5: signal relay 12 V", E + "Omron G5V-2-DC12"), ("relay_k6", "K6: low-voltage relay", E + "Broyce LBVR/A 12-24VDC"), (("relay_k4", "relay_k8"), "K4, K8: car relay 12 V, one closing contact, with socket", E + "TE V23074-H1005-A502"),
    ("relay_", "K2, K3: relay 12 V, two changeover contacts, with its socket", E + "Schneider RPM22JD and RPZF2"), ("board_brake", "small board for C1, R5, D7, Z1 and K7", E + "not chosen"), ("board_watch", "small board for the heartbeat circuit of K8 and the two coil sensors", E + "not chosen"),
    ("dcdc_l2", "12 V converter for the 3D LiDAR alone, 2 A", E + "Pololu S18V20F12 (2577)"),
    ("dcdc_24v", "12 to 24 V converter, 3 A, sealed", E + "elexp 78DCCON12V24V"), ("fuse_disconnect", "fuse block, 8 ways, with cover", E + "Blue Sea 5046"),
    ("estop_contactor", "K1: contactor 50 A, 12 V coil", E + "Altran ALEV50-BN"), ("main_switch_toggle", "", ""), ("main_switch", "S1: main switch, a 30 A breaker with a black toggle", E + "Blue Sea 7220"),
    ("panel_restart_body", "", ""), ("panel_release_body", "", ""), ("panel_restart", "S3: green push button, 1 NO", E + "Schneider XB5AA31"),
    ("panel_release", "S5: brake release button, springs back, guarded, one changeover (or 1 NO + 1 NC), 4 A at 12 V DC", E + "not chosen"), ("standoff_", "nylon stand-off M2.5, male-female, thread cut to 4 mm: four of 10, four of 5 mm, with 8 screws M2.5 x 5", "any"), ("bumper_bar", "", ""), ("bumper", "firm closed-cell foam strip 15 x 20 x 413 mm, sticky back, on the bar between the anti-tip arms", "any"),
    ("plate_antitip", "", ""), ("antitip_wheel", "anti-tip wheel 2 x 13/16 in, soft rubber, plain 5/16 in bore, 80 lb", "Alco AL-87501"),
    ("antitip_axle", "hex bolt 5/16-18 x 2 in, grade 5: the anti-tip wheel's axle", "any"), ("nut_antitip_jam", "thin (jam) nut 5/16-18", "any"), ("nut_antitip_lock", "nylon lock nut 5/16-18", "any"),
    ("washer_antitip_axle", "flat washer 5/16 in, 11/16 in across", "any"),
    ("battery_strap", "hook-and-loop strap 20 mm wide, about 500 mm", "any"), ("electronics_cover_fan", "fan 60 x 60 x 25 mm, 12 V, with a filter (draft)", "any"),
    (("washer_plate", "washer_antitip", "washer_bar", "washer_tie", "washer_tee", "washer_cheek", "washer_post", "washer_estop", "washer_switch"), "wedge-lock washer M5, a pair", "Nord-Lock NL5"),
    ("washer_stop", "wide washer M5", "any"), (("washer_c1_", "washer_tof"), "washer M5, 1 mm thick, 10 mm across", "any"),
    ("estop_box", "E-stop button in a box, twist to release, 2 NC", E + "Schneider XALK178F"),
    ("gearmotor", "motor", "goBILDA 5204-8002-0071"), ("pillow_block", "pillow block, 8 mm REX", "goBILDA 1603-0032-4008"),
    ("spacer_brake", "spacer 4 mm hole, 36 mm long", "goBILDA 1502-0006-0360"), ("spacer_block", "spacer 4 mm hole, 6 mm long", "goBILDA 1502-0006-0060"),
    ("wheel_hub", "wheel hub, 8 mm REX", "goBILDA 1313-1632-4008"), ("tyre", "drive wheel 192 x 72 mm", "goBILDA 3616-0014-0192"),
    ("caster_plate", "swivel caster 6 in", "Zoro 406P71"), ("sleeve_c1top", "metal sleeve 4.5 / 2.7 mm, 4 long", "cut from tube"),
    ("sleeve", "metal sleeve 7 / 5.2 mm, 12 long", "cut from tube"), ("insert", "brass insert M2, short", "Prusa"),
    (("nut_drive", "nut_blockout"), "M4 lock nut", "any"), ("nut_res", "M3 lock nut", "any"), ("screw_res", "M3 x 16 button", "any"), (("nut_light", "nut_bucket"), "M5 lock nut", "any"), ("screw_light", "M5 x 45", "any"), ("screw_bucket", "M5 x 14 button", "any"), ("screw_drive", "M4 x 65 socket head", "any"), (("screw_motor", "screw_brake"), "M4 x 10 flat head", "any"),
    ("screw_blockin", "M4 x 20 socket head", "any"), ("washer_blockin", "wedge-lock washer M4, a pair", "Nord-Lock NL4"), ("screw_blockout", "M4 x 16 flat head", "any"),
    ("screw_wheel", "M4 x 14 button", "any"), (("screw_plate", "screw_antitip"), "M5 x 14 button", "any"), ("screw_caster", "M5 x 12 button", "any"), ("screw_stop", "M5 x 10 button", "any"), ("screw_gps", "M5 x 16 flat head", "any"),
    ("screw_cam_", "M4 x 8", "any"), ("screw_l2_", "M3 x 8 flat head", "any"), ("screw_c1top", "M2.5 x 8", "any"), ("screw_tofm2", "M2 x 5", "any"),
    (("screw_tie", "screw_bar", "screw_c1", "screw_tof"), "M5 x 20", "any"), ("screw_post_axial", "M5 x 35", "any"), ("screw_end_top", "M5 x 45", "any"),
    (("screw_brfront", "screw_tee", "screw_cheek", "screw_estop", "screw_switch"), "M5 x 10 button", "any"), ("screw_", "M5 x 8 button", "any"),
]
UNDRAWN = [("M5 x 10 button", 10, "floor to the rails"), ("M5 x 14 button", 4, "tray, through the floor"), ("M3 screws and 6 mm nylon standoffs, set", 4, "RoboClaw"), ("M4 x 12 flat head and nut, from under the tray", 2, "fuse block; mark its holes with the block in hand"), ("M4 x 10 and nut", 2, "GPS antenna to its plate, chosen with the antenna in hand"),
           ("wide washer M5", 34, "floor, tray, bucket, two per caster screw"), ("adhesive hook-and-loop, 20 mm wide, 40 mm pieces", 4, "coil board and the LiDAR's converter"), ("hook-and-loop strap 10 mm wide, about 300 mm", 11, "Jetson, converters, contactor, relays, brake board"),
           ("M4 screws, nuts and washers for the E-stop's box, chosen with the box in hand", 4, "E-stop box to its plate"),
           ("M4 x 35 screw and nut", 4, "fan to the lid (draft)"), ("corrugated polypropylene sheet 4 mm, about 500 x 600 mm, for the lid (draft)", 1, "lid"), ("rubber grommet for a 22 mm hole", 2, "motor leads through the floor")]
# M5 screws that need no loose slot nut: they go into a tapped end or a tapped hole
NO_NUT = ("screw_bucket", "screw_tie", "screw_bar", "screw_brfront_tube", "screw_post_axial", "screw_end_top", "screw_light", "screw_gps")
SPARE_NUTS = 10
# On the wiring draft (docs/reports/2026-12-24-whole-cart-check/wiring.png), not in the model. Values are the draft's; the electrical team decides.
ELECTRICAL = [
    ("battery 12.8 V 20 Ah LiFePO4", 1, "Bioenno BLF-1220A (D-015)"), ("motor controller", 1, "BasicMicro RoboClaw 2x30A"), ("12 V regulated converter for the Jetson alone, 3 A or more", 1, "not chosen"),
    ("5 V 5 A converter: Raspberry Pi", 1, "not chosen"),
    ("C1: capacitor 22 mF (22000 uF) 35 V", 1, "any, 105 degrees C type"), ("R5: resistor 22 ohm 5 W, in series with C1, flameproof", 1, "any"),
    ("D7: Schottky diode 3 A 40 V, across R5", 1, "1N5822"), ("K7: signal relay 9 V, is the brakes' 24 V there", 1, "Omron G5V-2-DC9"), ("Z1: zener 15 V 3 W, in series with K7", 1, "1N5929B"),
    ("D8, D9: diode 1 A, across each brake", 2, "1N4007"), ("amber lamp 24 V, 8 mm hole, BRAKES OFF", 1, "not chosen"), ("red lamp 12 V, 8 mm hole, MOTOR POWER ON", 1, "not chosen"),
    ("current sensor board INA260, one per brake coil; the second one on address 0x41", 2, "Adafruit 4226"),
    ("Q1: transistor NPN", 1, "2N3904"), ("Q2: MOSFET, 55 V or more, gate threshold 1 to 2 V", 1, "IRLZ44N"), ("D20, D21: small diode", 2, "1N4148"), ("D22: diode 1 A across K8's coil", 1, "1N4007"),
    ("Z2: zener 12 V 0.5 W, gate of Q2", 1, "any"), ("C20, C21: capacitor 2.2 uF 50 V, not electrolytic", 2, "any, 10 %"), ("C22: capacitor 1 uF 50 V, not electrolytic", 1, "any, 10 %"),
    ("R20, R21: resistor 1k 0.5 W", 2, "any"), ("R22: resistor 130k", 1, "any, 1 %"), ("sense wires to the Pi: resistor 10k, resistor 2.7k and zener 3.3 V, a set for each of two", 2, "any"),
    ("white LED lamp 12 V, 8 mm hole, READY: PRESS GREEN", 1, "not chosen"),
    ("D1: diode 35 A 100 V, case is the cathode", 1, "Vishay VS-1N1184"), ("D2 to D6 and K5's own: diode 1 A", 6, "1N4007"), ("MOV1: varistor across K1's coil", 1, "not chosen"),
    ("R1: resistor 220 ohm 5 W", 1, "any"), ("R2: resistor 2.2k 1 W", 1, "any"),
    ("in-line blade fuse holder: F1, F9, F10, F11", 4, "Blue Sea 5064 for F1, any for the rest"), ("blade fuse 30 A: F1", 1, "any"), ("blade fuse 20 A: F2", 1, "any"), ("blade fuse 10 A: F9, F10", 2, "any"),
    ("blade fuse 5 A: F4, F5, F6", 3, "any"), ("blade fuse 4 A: F11 brakes, F12 brake release", 2, "any"), ("blade fuse 3 A: F7", 1, "any"), ("blade fuse 2 A: F13 lights", 1, "any"), ("blade fuse 1 A: F8", 1, "any"),
    ("S2: light switch", 1, "not chosen"), ("red rear light 12 V", 1, "not chosen"), ("radio stop with a relay, optional", 1, "not chosen"),
    ("minus bus bar, 10 screws", 1, "not chosen"), ("wire 12 AWG, metres", 4, "red and black"), ("wire 16 AWG, metres", 4, "motor leads"), ("wire 18 AWG, metres", 10, "branches, stop loop, brakes"), ("wire 20 AWG, metres", 5, "signals"),
    ("crimp terminals, heat shrink, cable ties, set", 1, "any"), ("Powerpole PP45 plug, pair, for the battery", 1, "Anderson PP45"),
]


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
    for what, n, where in ELECTRICAL:
        count[what, E + where] += n
    m5 = [k for k in parts if k.startswith("screw_") and not k.startswith(NO_NUT) and parts_d(parts[k]) == 5]
    undrawn = sum(n for what, n, _ in UNDRAWN if what.startswith("M5 x"))
    count["slot nut M5 for 6 mm slot, single ones", "MISUMI HNTA5-5"] = len(m5) + undrawn + SPARE_NUTS
    count["washer M5, 1 mm thick, 10 mm across", "any"] = (2 + 1) * 3 + 3 * 4    # stacked: two on each 2D LiDAR foot and one under it to level it, three on each curb block bolt
    rails = Counter(length for k, (_, length) in hf.rails().items() if k != "mast")
    rails[round(parts["tie_rail_0"].bounding_box().size.Y, 1)] += 2
    rails[hf.BATTERY_STOP[0]] += 4
    rails[round(parts["bumper_bar"].bounding_box().size.Y, 1)] += 1
    return sorted((w, s, n) for (w, s), n in count.items()), sorted(rails.items(), reverse=True)


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    model.export(cart_open(), folder / "whole_cart.step")
    for name in CUTS:
        model.export(getattr(cut, name)(), folder / f"{name}.dxf")
    for name, (where, _) in PRINTS.items():
        model.export(getattr(where, name)(), folder / f"{name}.stl")
    bought, rails = shopping()
    with (folder / "parts.csv").open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["how", "what", "count", "material or maker"])
        out.writerows(["water jet", f"{n}.dxf", c, mat] for n, (mat, c) in CUTS.items())
        out.writerow(["water jet", "cut_coupon.dxf, a second one", 1, "1/4 in 6061-T6"])
        out.writerows(["3D print", f"{n}.stl", c, "ASA"] for n, (_, c) in PRINTS.items())
        out.writerows(["saw", f"rail 20 x 20, {length:g} mm", c, "MISUMI HFS5-2020"] for length, c in rails)
        mast = hf.numbers()
        out.writerow(["saw", f"rail 20 x 40, {mast['mast_z'] - mast['z0']:g} mm", 1, "MISUMI HFS5-2040"])
        out.writerows([["saw", f"rail 20 x 40, {sm.POST_TOP - 385:g} mm", 1, "MISUMI HFS5-2040"], ["saw", "rail 20 x 40, 140 mm", 1, "MISUMI HFS5-2040"]])
        out.writerows(["buy", what, n, where] for what, where, n in bought)
    print("files:", folder.resolve())


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    main(Path(args[0]) if args else Path(__file__).resolve().parents[1] / "make")
