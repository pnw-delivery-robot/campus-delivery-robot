# /// script
# dependencies = ["pyyaml"]
# ///
"""One command after any change: every file the workshop and Onshape need, made again from the same model.

    cd cad && cad run src/checks.py && cad run src/make_files.py [folder]

Writes into the folder (default cad/make, git-ignored): whole_cart.step for Onshape, a DXF per cut plate, an STL per print, and
parts.csv, counted from the model, so the shopping list cannot disagree with the drawing.
"""
import csv
import sys
from collections import Counter
from pathlib import Path

import build123d as bd
from cad import model  # pyright: ignore[reportAttributeAccessIssue] - this is the installed cad tool; pyright takes it for this repo's cad/ folder

import anti_tip
import cut_files as cut
import drive_mount as dm
import frame
import hybrid_frame as hf
import sensor_mounts as sm
from lib import params
from cart import cart_open, place_links

CUTS = {"cut_coupon": ("1/8 in 6061-T6", 1), "cut_l2_cheek": ("1/8 in 6061-T6", 2), "cut_l2_plate": ("1/8 in 6061-T6", 1),
        "cut_camera_plate": ("1/8 in 6061-T6", 1), "cut_estop_plate": ("1/8 in 6061-T6", 1), "cut_rear_light_plate": ("1/8 in 6061-T6", 1), "cut_gps_plate": ("1/8 in 6061-T6", 1), "cut_foot_tee": ("1/8 in 6061-T6", 3), "cut_motor_plate": ("1/8 in 6061-T6", 2), "cut_brake_plate": ("1/8 in 6061-T6", 2),
        "cut_outer_plate": ("1/8 in 6061-T6", 2), "cut_switch_panel": ("1/8 in 6061-T6", 1),
        "cut_drive_plate": ("1/4 in 6061-T6", 2), "cut_antitip_arm": ("1/4 in 6061-T6", 2), "cut_antitip_web": ("1/8 in 6061-T6", 2), "cut_floor": ("1/8 in HDPE", 1),
        "cut_tray": ("4 mm corrugated polypropylene: cut with a knife from the outline printed 1:1", 1)}
PRINTS = {"print_c1_stool": (sm, 1), "print_tof_block": (sm, 3), "print_brake_cover": (dm, 2)}
# which drawn parts each made file is: check_all.py holds the counts to the model. SPARE = pieces made beyond the cart's own (test pieces)
MADE = {"cut_l2_cheek": ("plate_l2_cheek_",), "cut_l2_plate": ("plate_l2$",), "cut_camera_plate": ("plate_camera",), "cut_estop_plate": ("plate_estop",), "cut_rear_light_plate": ("plate_rear_light",),
        "cut_gps_plate": ("gnss_ground_plate",), "cut_foot_tee": ("plate_foot_tee", "plate_mast_tee_"), "cut_motor_plate": ("motor_plate_",), "cut_brake_plate": ("brake_plate_",),
        "cut_outer_plate": ("outer_plate_",), "cut_switch_panel": ("plate_switches",), "cut_drive_plate": ("drive_plate_",), "cut_antitip_arm": ("plate_antitip_left", "plate_antitip_right"),
        "cut_antitip_web": ("plate_antitip_web_",), "cut_floor": ("floor_hdpe",), "cut_tray": ("tray_hdpe",), "cut_coupon": (),
        "print_c1_stool": ("asa_c1_stool",), "print_tof_block": ("asa_tof_block_",), "print_brake_cover": ("brake_cover_",)}
SPARE = {"cut_coupon": 1, "print_tof_block": 1}
SAWN = ("lower_", "top_", "upright", "lidar_rail", "caster_rail", "mast", "post", "l2_head_rail", "tie_rail", "battery_stop", "antitip_block", "bumper_bar")     # rail: the saw list
E = "Electrical decides: "
# (start of the part's name, what it is, where to get it); the first match counts. Screws not drawn are in UNDRAWN.
CASTER = params.load()["caster"]            # the option named on one line of params/cart.yaml
CASTER_WHAT = (f"swivel caster 150 mm, {'nylon wheel' if CASTER['option'] == 'nylon' else 'rubber tyre'}, plate 90 x 66 mm, {CASTER['wheel_mass'] + CASTER['fork_mass']:.1f} kg "
               "(rubber decided 26 Dec 2026, D-032; the nylon-wheel one fits the same holes: one line in params/cart.yaml)")
BOUGHT = [
    ("jetson", "Jetson computer for the camera and the 3D LiDAR", "NVIDIA Jetson Orin Nano Super Developer Kit"), ("pi5", "robot computer, 4 GB, with its active cooler", "Raspberry Pi 5"),
    ("sensor_c1", "2D LiDAR", "Slamtec RPLIDAR C1"), ("sensor_oak", "stereo camera", "Luxonis OAK-D Lite"), ("sensor_l2", "3D LiDAR (approved, D-017; not ordered)", "Unitree 4D LiDAR L2"),
    ("sensor_tof", "curb sensor board", "Pololu VL53L1X time-of-flight carrier"), ("gnss_antenna", "GPS antenna, two bands, with its lead", "u-blox ANN-MB-00 or the one sold with the receiver"),
    ("bno085", "IMU board", "Adafruit BNO085"), ("headlight_bracket", "", ""), ("headlight", "headlight 12 V, about 3 W, with its own U bracket", "not chosen"),
    ("battery_strap", "hook-and-loop strap 20 mm wide, about 500 mm", "any"), ("battery_stop", "", ""), ("battery_20ah", "battery 12.8 V 20 Ah LiFePO4", E + "Bioenno BLF-1220A (D-015)"),
    ("roboclaw", "motor controller", E + "BasicMicro RoboClaw 2x30A"), ("dcdc_5v", "5 V 5 A converter: Raspberry Pi", E + "Pololu D24V50F5 (2851)"),
    ("fuse_f1", "in-line blade fuse holder: F1 (drawn), F9, F10 (in the wires)", E + "Blue Sea 5064"), ("light_switch_toggle", "", ""), ("light_switch", "S2: light switch, 12 mm hole", E + "E-Switch ST141D00"),
    ("rear_light", "rear light, 19 mm hole with grommet", E + "Optronics MCL10RKB"), ("cover_", "", ""), ("clip_mast", "cable clip that snaps into a rail's slot, or a stick-on tie mount with a cable tie", "any"),
    ("electronics_cover_fan", "fan 60 x 60 x 25, 12 V, REQUIRED: the relays are rated to 55 C", E + "Sunon MF60251V1-1000U-A99"),
    ("electronics_cover", "corrugated polypropylene sheet 4 mm, about 500 x 600 mm: the lid and the two splash covers (draft)", "any sign-board sheet"),
    ("br_post_front", "corner bracket, tab on one side", "MISUMI HBLFSNK5"),
    (("br_", "foot_corner"), "corner bracket with 2 screws M5 x 10 and 2 nuts that go in afterwards", "MISUMI HBLFSN5-SEP"),
    ("foot_tube", "square tube 1-1/4 x 1/8 in, 400 mm", "Online Metals 1194"),
    ("angle_end", "angle 1-1/4 x 1/8 in, 20 mm slice", "any aluminium"), ("bucket_angle", "angle 3/4 x 3/4 x 1/16 in, 398 mm, upright leg cut away 19.5 mm at each end", "6061-T6"), ("bucket", "stacking box 400 x 300 x 220 mm, 0.81 kg; four 5.5 mm holes drilled in its floor", "Utz EUROWAVE 400 x 300 x 220, article 21296082"),
    ("collar", "thin clamp collar, 8 mm bore, 20 x 5.5 mm", "Ruland ENCL20-8MM-SS"), ("shim_collar", "shim ring 8 x 10 x 0.5 mm", "any"),
    ("ring_hub", "spacer, 8 mm hole, 10 mm outside: 3.5 mm in all, a 3 mm one and a 0.5 mm shim ring", "goBILDA 1522-0010-0030 for the 3 mm one"),
    ("brake_resistor", "R3, R4: resistor 1.5 ohm, 50 W", E + "Arcol HS50 1R5"), ("brake_cover", "", ""), ("brake_plate", "", ""),
    ("brake", "brake, clamps without power, 24 V, 2.0 N.m. BUY ONE AND MEASURE IT FIRST", "StepperOnline SWB-03"),
    ("relay_k6", "K6: low-voltage relay", E + "Broyce LBVR/A 12-24VDC"),
    ("relay_", "K2, K3, K9: relay 12 V, two changeover contacts, with its socket", E + "Schneider RPM22JD and RPZF2"), ("board_brake", "brake board, two layers, 56 x 112", E + "our file, docs/reports/2026-12-24-whole-cart-check/sims/wiring/brake_board/"),
    ("board_control", "control board 100 x 62, two layers", E + "our file, docs/reports/2026-12-24-whole-cart-check/sims/wiring/control_board/"),
    ("bus_minus", "minus bus bar, 5 screws and 2 studs", E + "Blue Sea 2304"), ("d1", "D1: bridge rectifier 35 A used as one diode", E + "Comchip GBPC3510-G"),
    ("dcdc_l2", "12 V converter for the 3D LiDAR alone, 2 A", E + "Pololu S18V20F12 (2577)"),
    ("dcdc_24v", "12 to 24 V converter, 3 A, sealed", E + "elexp 78DCCON12V24V"), ("dcdc", "15 V converter: Jetson", E + "Pololu U3V70F15 (2896)"), ("fuse_disconnect", "fuse block, 8 ways, with cover", E + "Blue Sea 5046"),
    ("estop_contactor", "K1: contactor 50 A, 12 V coil", E + "Altran ALEV50-BN"), ("main_switch_toggle", "", ""), ("main_switch", "S1: main switch, a 30 A breaker with a black toggle", E + "Blue Sea 7220"),
    ("panel_restart_body", "", ""), ("panel_release_body", "", ""), ("panel_restart", "S3: green push button, 1 NO", E + "Schneider XB5AA31"),
    ("panel_release", "S5: brake release, black push button, springs back, guard ring; three closing contacts with its two extra blocks", E + "Schneider XB5AA21"), ("standoff_", "nylon stand-off M2.5, male-female, thread cut to 4 mm: four of 10, four of 5 mm, with 8 screws M2.5 x 5", "any"), ("bumper_bar", "", ""), ("bumper", "firm closed-cell foam strip 15 x 20 x 413 mm, sticky back, on the bar between the anti-tip arms", "any"),
    ("plate_antitip", "", ""), ("antitip_wheel", "anti-tip wheel 50 x 18 mm, nylon 6, plain 8 mm bore, hub 22 mm, 190 kg standing", "Blickle PO 50/8G"),
    ("antitip_axle", "hex screw M8 x 50, threaded to the head (the thin nut sits 10 mm from the head), class 10.9: the anti-tip wheel's axle", "any"), ("nut_antitip_jam", "thin (jam) nut M8", "any"), ("nut_antitip_lock", "nylon lock nut M8", "any"),
    (("washer_antitip_axle_out", "washer_antitip_axle_in"), "large (fender) washer M8, 24 mm across, 2 mm thick", "any"), ("washer_antitip_axle", "flat washer M8, 16 mm across", "any"),
    ("antitip_cleat", "angle 1-1/4 x 1-1/4 x 1/8 in, 84 mm, four 5.5 mm holes", "6061-T6, the stock of the tube's end slices"), ("antitip_block", "", ""),
    (("nut_atca", "nut_atcw"), "M5 lock nut", "any"), ("washer_at", "wedge-lock washer M5, a pair", "Nord-Lock NL5"), ("washer_angle", "large washer M5, 20 mm across, 2 mm thick", "any, steel"),
    (("screw_atlug", "screw_atwebend", "screw_atca", "screw_atcw"), "M5 x 16 button, class 8.8 or better", "any"), ("screw_atweb", "M5 x 10 button", "any"),
    (("washer_plate", "washer_antitip", "washer_bar", "washer_tie", "washer_tee", "washer_cheek", "washer_post", "washer_estop", "washer_switch", "washer_rearlight"), "wedge-lock washer M5, a pair", "Nord-Lock NL5"),
    (("washer_stop", "washer_floor", "washer_tray", "washer_d1", "washer_caster", "washer_bucket"), "wide washer M5, 15 mm across", "any"),
    (("washer_c1_", "washer_tof", "shim_c1"), "washer M5, 1 mm thick, 10 mm across", "any"), ("washer_c1top", "washer M2.5, 0.5 mm thick", "any"), ("washer_cam", "washer M4, 0.8 mm thick", "any"),
    ("estop_box", "E-stop button in a box, twist to release, with the contact that also opens when it comes off the button", E + "Schneider XALK1786"), ("estop", "", ""),
    ("sleeve_tray", "metal sleeve 7 / 5.2 mm, 4 long, in the tray under each of its screws", "cut from tube"), ("sleeve_rc", "metal sleeve 5 / 3.2 mm, 4 long, in the tray under the RoboClaw's screws", "cut from tube"),
    (("screw_floor", "screw_stop"), "M5 x 8 button", "any"), ("screw_tray", "M5 x 12 button", "any"), ("screw_d1", "M5 x 25 button", "any"), ("screw_rearlight", "M5 x 10 button", "any"),
    ("wheel_core", "", ""), ("gnss_ground_plate", "", ""), ("floor_hdpe", "", ""), ("tray_hdpe", "", ""), ("plate_", "", ""), ("asa_", "", ""), ("drive_plate", "", ""), ("motor_plate", "", ""), ("outer_plate", "", ""),
    ("axle_", "", ""), ("tie_rail", "", ""),
    ("gearmotor", "motor", "goBILDA 5204-8002-0071"), ("pillow_block", "pillow block, 8 mm REX", "goBILDA 1603-0032-4008"),
    ("spacer_brake", "spacer 4 mm hole, 36 mm long", "goBILDA 1502-0006-0360"), ("spacer_block", "spacer 4 mm hole, 6 mm long", "goBILDA 1502-0006-0060"),
    ("wheel_hub", "wheel hub, 8 mm REX", "goBILDA 1313-1632-4008"), ("tyre", "drive wheel 192 x 72 mm", "goBILDA 3616-0014-0192"),
    ("caster_plate", CASTER_WHAT, CASTER["part"]), ("sleeve_c1top", "metal sleeve 4.5 / 2.7 mm, 4 long", "cut from tube"),
    ("sleeve", "metal sleeve 7 / 5.2 mm, 12 long", "cut from tube"), ("insert", "brass insert M2, short", "Prusa"),
    (("nut_drive", "nut_blockout"), "M4 lock nut", "any"), ("nut_res", "M3 lock nut", "any"), ("screw_res", "M3 x 16 button", "any"), (("nut_light", "nut_bucket"), "M5 lock nut", "any"), ("screw_light", "M5 x 45", "any"), ("screw_bucket", "M5 x 14 button", "any"), ("screw_drive", "M4 x 65 socket head", "any"), (("screw_motor", "screw_brake"), "M4 x 10 flat head", "any"),
    ("screw_blockin", "M4 x 20 socket head", "any"), ("washer_blockin", "wedge-lock washer M4, a pair", "Nord-Lock NL4"), ("screw_blockout", "M4 x 16 flat head", "any"),
    ("screw_wheel", "M4 x 14 button", "any"), (("screw_plate", "screw_antitip"), "M5 x 12 button", "any"), ("screw_caster", "M5 x 10 button", "any"), ("screw_gps", "M5 x 16 flat head", "any"),
    ("screw_cam_", "M4 x 8", "any"), ("screw_l2_", "M3 x 8 flat head", "any"), ("screw_c1top", "M2.5 x 8", "any"), ("screw_tofm2", "M2 x 5", "any"),
    (("screw_tie", "screw_bar", "screw_c1", "screw_tof"), "M5 x 20", "any"), ("screw_post_axial", "M5 x 35", "any"), ("screw_end_top", "M5 x 45", "any"),
    (("screw_brfront", "screw_tee", "screw_cheek", "screw_estop", "screw_switch"), "M5 x 10 button", "any"), ("screw_", "M5 x 8 button", "any"),
]
UNDRAWN = [("M3 x 12 screw, nylon standoff 6 mm and nut, set", 4, "RoboClaw, through the tray's sleeves"), ("M3 x 10 screw, 6 mm standoff and nut, set", 8, "control board 4, brake board 4, from under the tray"),
           ("M5 x 12 with nut", 2, "minus bar, from under the tray"), ("M2 x 10 screw, 4 mm spacer and nut, set", 2, "the Jetson's converter, on the tray"), ("M2 x 8 screw and 4 mm spacer, set", 2, "the Pi's converter, into the floor's two M2 taps"),
           ("M4 x 12 flat head and nut, from under the tray", 2, "fuse block; mark its holes with the block in hand"), ("M4 x 10, from below into the antenna", 2, "GPS antenna to its plate, chosen with the antenna in hand"),
           ("wide washer M5, 15 mm across", 1, "the second one under D1's screw"), ("adhesive hook-and-loop, 20 mm wide, 40 mm pieces", 4, "the 3D LiDAR's converter and its cover"),
           ("hook-and-loop strap 10 mm wide, about 300 mm", 13, "Jetson 2, contactor, low-battery relay, relays 2, 24 V converter, fuse F1's holder, the Pi's cover, spares"),
           ("M4 screws, nuts and washers for the E-stop's box, chosen with the box in hand", 4, "E-stop box to its plate"),
           ("M4 x 35 screw and nut", 4, "fan to the lid (draft)"), ("rubber grommet for a 22 mm hole", 2, "motor leads through the floor"),
           ("cable clip that snaps into a rail's slot, or a stick-on tie mount with a cable tie", 14, "motor leads 30 mm from each motor 2, each plug of the Pi 6, Jetson 3, camera 1, gamepad cable 1, fuse F14 1"),
           ("thread-locker, medium strength, small bottle", 1, "the screws marked in the tightening table"), ("heat paste, small tube", 1, "under the two brake resistors"), ("paint marker", 1, "a line over every tightened screw"),
           ("GPS receiver board, SparkFun GPS-RTK2 ZED-F9P (NOT PLACED in the drawing yet)", 1, "in the lidded box, place open"), ("USB 3 to Ethernet adapter for the 3D LiDAR (not placed in the drawing yet)", 1, "beside the Raspberry Pi"),
           ("USB-C cable, USB 3, right-angle C, 1.0 m: camera to Jetson", 1, "the run is 0.80 m"), ("USB A to micro-B cable, 1.0 m: Pi to RoboClaw", 1, "the run is 0.75 m"),
           ("USB cable for the 2D LiDAR's adapter, about 0.4 m", 1, "comes with the LiDAR: check"), ("USB A to C cable, 2.0 m: Pi to the GPS board", 1, "the run is 1.70 m if the board sits at the mast's top; its place is open"),
           ("Ethernet cable, soft, 1.0 m: Pi to Jetson", 1, "the run is 0.60 m"), ("Ethernet lead of the 3D LiDAR to its adapter", 1, "comes with the LiDAR: check"),
           ("encoder extension, 4-pin JST XH, 300 mm", 4, "two per side, the run is 0.85 m"), ("motor lead extension, 3.5 mm bullet, 300 mm", 4, "two per side")]
# Runs and lengths: Electrical's wire_list.csv, last issue of 26 Dec. tools/check_cart.py holds every ready-made cable there to a line here
# M5 screws that need no loose slot nut: they go into a tapped end or a tapped hole
NO_NUT = ("screw_bucket", "screw_tie", "screw_bar", "screw_brfront_tube", "screw_post_axial", "screw_end_top", "screw_light", "screw_gps",
          "screw_atlug", "screw_atwebend", "screw_atca", "screw_atcw")
SPARE_NUTS = 10
# On the wiring draft (docs/reports/2026-12-24-whole-cart-check/wiring.png), not in the model. Values are the draft's; the electrical team decides.
ELECTRICAL = [   # Electrical's list of the ninth round; reasons, prices and links: docs/reports/2026-12-24-whole-cart-check/details/wiring.md, section 8
    ("round plug 5.5 x 2.5 mm with leads, 18 AWG: Jetson", 1, "any"),
    ("E-stop: second, plain contact block (opens when pressed)", 1, "Schneider ZBE102"), ("K11: second brake relay, 12 V, two changeover contacts, 5 A", 1, "Omron G2R-2 DC12"),
    ("TH1: temperature switch, opens at 50 C, closes again at 30 C", 1, "Sensata/Airpax 67L050"), ("F14: in-line blade fuse holder with 16 AWG leads", 1, "Littelfuse FHAC0001ZXJ"),
    ("battery charger 14.6 V 4 A for LiFePO4, round plug (stays in the workshop)", 1, "Bioenno BPC-1504DC"), ("gamepad with Bluetooth and a USB-C socket", 1, "not chosen"),
    ("USB-C to USB-A cable, 3 m, for the gamepad (option)", 1, "any, USB 2"),
    ("K4, K5, K8, K10: signal relay 12 V", 4, "Omron G5V-2-DC12"), ("K7: signal relay 9 V, is the brakes' 24 V there", 1, "Omron G5V-2-DC9"),
    ("C1: capacitor 22 mF 35 V 105 C, 35 x 52 mm", 1, "Nichicon LGU1V223MELC"), ("R5: resistor 22 ohm 5 W, in series with C1, flameproof", 1, "any"),
    ("D7: Schottky diode 3 A 40 V, across R5", 1, "1N5822"), ("Z1: zener 15 V 3 W, in series with K7", 1, "1N5929B"),
    ("current sensor board INA260, one per brake coil; the second one on address 0x41", 2, "Adafruit 4226"),
    ("S5: two more contact blocks for the brake release button", 2, "Schneider ZBE101"),
    ("red lamp 12 V, 8 mm hole, MOTOR POWER ON", 1, "APEM QS83XXR12"), ("white lamp 12 V, 8 mm hole, READY: PRESS GREEN", 1, "APEM QS83XXW12"), ("amber lamp 24 V, 8 mm hole, BRAKES OFF", 1, "APEM QS83XXY24"),
    ("MOV1: varistor across K1's coil", 1, "Littelfuse V22ZA3P"),
    ("diodes 1N4007: D2 to D6, D8 to D18, D22 to D28, two for the fan: 25 on the cart, and spares", 35, "any"), ("Q1, Q3, Q4: transistor NPN", 3, "2N3904"),
    ("Q2: MOSFET, 55 V or more, gate threshold 1 to 2 V", 1, "IRLZ44N"), ("D20, D21: small diode, and spares", 5, "1N4148"),
    ("Z2: zener 12 V 0.5 W, gate of Q2", 1, "any"), ("C20, C21: capacitor 2.2 uF 50 V, not electrolytic", 2, "any, 10 %"), ("C22: capacitor 1 uF 50 V, not electrolytic", 1, "any, 10 %"),
    ("R20, R21: resistor 1k 0.5 W", 2, "any"), ("R22: resistor 130k", 1, "any, 1 %"), ("R30, R32: resistor 10k, sense wires to the Pi", 2, "any"), ("R31, R33: resistor 2.7k, sense wires to the Pi", 2, "any"), ("Z3, Z4: zener 3.3 V, sense wires to the Pi", 2, "any"),
    ("R1: resistor 220 ohm 3 W", 1, "any"), ("R2: resistor 2.2k 0.5 W", 1, "any"), ("R9: resistor 3.3k 0.5 W", 1, "any"), ("R10: resistor 150 ohm 0.5 W", 1, "any"), ("R8: resistor 10 ohm 1 W", 1, "any"),
    ("R24, R26 and the one at Q4's base (R40 or R41): resistor 4.7k", 3, "any"), ("R23, R34: resistor 10k", 2, "any"), ("R25: resistor 100 ohm", 1, "any"), ("R40, R41: Q4's resistor 1k; the 4.7k is counted with R24", 1, "any"),
    ("in-line blade fuse holder: F1 (drawn), F9, F10 (in the wires)", 2, "Blue Sea 5064"), ("blade fuse 30 A: F1; and spares", 1, "any ATOF, 32 V DC"), ("blade fuse 20 A: F2", 1, "any ATOF, 32 V DC"), ("blade fuse 10 A: F9, F10", 2, "any ATOF, 32 V DC"),
    ("blade fuse 5 A: F4, F5, F11", 3, "any ATOF, 32 V DC"), ("blade fuse 3 A: F6, F7", 2, "any ATOF, 32 V DC"), ("blade fuse 2 A: F13", 1, "any ATOF, 32 V DC"), ("blade fuse 1 A: F8, F14", 2, "any ATOF, 32 V DC"),
    ("lever splice, 5-way: radio link, headlights", 2, "Wago 221-415"), ("lever splice, 3-way: SL, SR", 2, "Wago 221-413"), ("radio stop with a relay, optional", 1, "not chosen"),
    ("wire 12 AWG, metres", 5, "from wire_list.csv, a third more"), ("wire 16 AWG, metres", 9, "from wire_list.csv, a third more"), ("wire 18 AWG, metres", 11, "from wire_list.csv, a third more"),
    ("wire 20 AWG, metres", 36, "from wire_list.csv, a third more"), ("wire 22 AWG, metres", 8, "from wire_list.csv, a third more"), ("wire 24 AWG, metres", 28, "from wire_list.csv, a third more"),
    ("ratchet crimper", 1, "Klein 3000CRKIT"),
    # small parts of Electrical's last issue (26 Dec): counts from the wire list, with spares. Their prices are guesses, so none is written here
    ("ferrules, insulated, assortment 0.25 to 1.5 mm2 and twin 2 x 0.5 (about 120 used)", 400, "any"), ("ring terminals: M5 for 12 AWG 10, M5 for 16 AWG 4, #8 for 16 to 18 AWG 12, #8 for 20 AWG 12", 38, "any, insulated"),
    ("push-on tabs 6.3 mm, fully insulated: blue 10, red 10", 20, "any"), ("butt splices with heat-shrink: red 10, blue 10", 20, "any"), ("pin housing 2.54 mm, 1 x 5, pack of 10", 1, "Pololu 1904"),
    ("pin housings 1 x 2, 1 x 3 and 1 x 4, a pack of 10 each", 3, "Pololu 1901, 1902, 1903"), ("wires with 2.54 mm sockets crimped on, 300 mm, pack of 10", 3, "Pololu 1800 family"),
    ("screw terminals 5.08 mm for circuit boards: 2-way 15, 3-way 6", 21, "any"), ("pin strip 2.54 mm, 1 x 40", 3, "any"), ("screened cable, 4 cores, 0.5 mm2, 2 m: E-stop, down the mast", 1, "any"),
    ("heat-shrink assortment, cable ties 100 mm x 100, tie bases x 20, braided sleeve 6 mm x 2 m, rubber boots M5 x 2, one lot", 1, "any"), ("wire markers 0 to 9 or label tape, one lot", 1, "any"),
    ("Powerpole PP45 plug, pair, for the battery", 1, "Anderson PP45"),
]


# (link, price) by maker's name, only where the page was read on the date given; everything else is still to look up. No price means the page shows none.
READ = {
    "Blickle PO 50/8G": ("blickle.us/en-us/product/PO-50-8G-387316, read 2026-12-25", "not on the page"),
    "Blickle LKPA-POA 150G": ("blickle.co.uk/product/LKPA-POA-150G-294751, read 2026-12-25", "not on the page"),
    "Blickle LKPA-VPA 150G": ("blickle.co.uk/product/LKPA-VPA-150G-286971, read 2026-12-25", "not on the page"),
    "StepperOnline SWB-03": ("omc-stepperonline.com, SWB-03, read 2026-12-25", "32.67 USD each"),
    "MISUMI HFS5-2020": ("us.misumi-ec.com, HFS5-2020 (0.5 kg/m), read 2026-12-25", ""),
    "MISUMI HFS5-2040": ("us.misumi-ec.com, HFS5-2040 (0.88 kg/m), read 2026-12-25", ""),
    "goBILDA 5204-8002-0071": ("gobilda.com, 5204-8002-0071, read 2026-12-24", "56.99 USD each"),
    "Utz EUROWAVE 400 x 300 x 220, article 21296082": ("utzgroup.ch, article 21296082, read 2026-12-25", "not on the page"),
    "Online Metals 1194": ("onlinemetals.com, pid 1194, read 2026-12-24", "28.11 USD for 24 in"),
    "goBILDA 1603-0032-4008": ("gobilda.com, 1603-0032-4008, read 2026-12-24", "7.99 USD each"),
    "goBILDA 1502-0006-0360": ("gobilda.com, 1502-0006-0360, read 2026-12-24", "4.09 USD for 4"),
    "goBILDA 3616-0014-0192": ("gobilda.com, 3616-0014-0192, read 2026-12-24", "39.99 USD each"),
    "goBILDA 1313-1632-4008": ("gobilda.com, 1313-1632-4008, read 2026-12-24", "12.99 USD each"),
    "Nord-Lock NL5": ("globalindustrial.com, wedge locking washer M5, pack of 20, read 2026-12-24", "25.95 USD a pack"),
    "Prusa": ("prusa3d.com, heat-set inserts M2 short, 100 pieces, read 2026-12-24", "11.99 USD"),
    "elexp 78DCCON12V24V": ("elexp.com, 78DCCON12V24V, read 2026-12-24", "16.95 USD"),
    "Pololu S18V20F12 (2577)": ("pololu.com/product/2577, read 2026-12-24", "29.95 USD"),
    "Adafruit 4226": ("adafruit.com/product/4226, read 2026-12-24", "9.95 USD each"),
    "Pololu U3V70F15 (2896)": ("pololu.com/product/2896, read by Electrical, round 9", "25.95 USD"),
    "Pololu D24V50F5 (2851)": ("pololu.com/product/2851, read by Electrical, round 9", "32.95 USD"),
    "Blue Sea 2304": ("boatid.com, Blue Sea 2304, read by Electrical, round 9", "22.86 USD"),
    "Optronics MCL10RKB": ("read by Electrical, round 9", "12.54 USD"),
    "Schneider XB5AA21": ("zoro.com, XB5AA21, read by Electrical, round 9", "25.85 USD without the extra blocks"),
    "Bioenno BLF-1220A (D-015)": ("bioennopower.com, BLF-1220A, read for D-015", "192.99 USD"),
    # Electrical's last issue, 26 Dec
    "Bioenno BPC-1504DC": ("bioennopower.com, battery page BLF-1220A, read by Electrical 2026-12-26", "24.99 USD"),
    "Omron G2R-2 DC12": ("uk.rs-online.com, 369-2539, read by Electrical 2026-12-26", "4.81 GBP"),
    "Schneider XALK1786": ("ie.rs-online.com sells it as XALK1786H7, back-ordered; what H7 changes is not confirmed; read by Electrical 2026-12-26", "76.86 EUR"),
    "Littelfuse FHAC0001ZXJ": ("digikey.com, FHAC0001ZXJ, read by Electrical 2026-12-26; lead gauge not confirmed", "7.37 USD"),
    "Pololu 1904": ("pololu.com/product/1904, read by Electrical 2026-12-26", "2.24 USD"),
    "Unitree 4D LiDAR L2": ("unitree.com, read 2026-12-02", "419.00 USD"),
}


def read(where):
    return list(READ.get(where.removeprefix(E), ("", "")))


def parts_d(screw):
    """Thread size of a drawn screw, from the thinnest cylinder it has."""
    return round(2 * min(f.radius for f in screw.faces() if f.geom_type == bd.GeomType.CYLINDER), 1)


def what_of(name):
    """The shopping-list words for a drawn part's name, '' if it is made or belongs to another line, None if nothing knows it."""
    for start, what, _ in BOUGHT:
        if name.startswith(start):
            return what
    return None


def coverage(parts):
    """Faults between the drawing and the lists: a drawn part no list knows, a list line with nothing drawn, a made file whose count is not the drawing's."""
    names = list(parts) + [s.label for lbl, sh in place_links() if lbl.startswith("wheel_") for s in sh.children]
    known = SAWN + tuple(p.rstrip("$") for v in MADE.values() for p in v)
    faults = [f"drawn but in no list: {name}" for name in names if what_of(name) is None and not name.startswith(known)]
    faults += [f"listed but not drawn: {what} (parts named {start})" for start, what, _ in BOUGHT if what and not any(n.startswith(start) for n in names)]
    return faults + made_file_faults(parts)


def made_file_faults(parts):
    """Every cut and printed file: as many pieces on the list as the drawing has parts named for it (MADE), and spares."""
    faults, counts = [], {k: v[1] for k, v in (CUTS | PRINTS).items()}
    for file, starts in MADE.items():
        drawn = sum(1 for n in parts if any(n == st[:-1] if st.endswith("$") else n.startswith(st) for st in starts))
        if drawn + SPARE.get(file, 0) != counts[file]:
            faults.append(f"{file}: the list says {counts[file]}, the drawing has {drawn} and {SPARE.get(file, 0)} spare")
    return faults + [f"a made file with no drawn part named for it: {f}" for f in counts if f not in MADE]


def shopping(parts=None):
    """(what, where to get it, count) for everything bought, and (length, count) of each rail."""
    parts = parts or frame.build_parts()[0]
    names = list(parts) + [f"{s.label}" for lbl, sh in place_links() if lbl.startswith("wheel_") for s in sh.children]
    count = Counter()
    for name in names:
        for start, what, where in BOUGHT:
            if name.startswith(start):
                if what:
                    count[what, where] += 1
                break
    for what, n, _ in UNDRAWN:
        count[what, next((w for s_, wh, w in BOUGHT if wh == what), "any")] += n
    for what, n, where in ELECTRICAL:
        count[what, E + where] += n
    m5 = [k for k in parts if k.startswith("screw_") and not k.startswith(NO_NUT) and parts_d(parts[k]) == 5]
    count["slot nut M5 for 6 mm slot, single ones", "MISUMI HNTA5-5"] = len(m5) + SPARE_NUTS
    count["washer M5, 1 mm thick, 10 mm across", "any"] = (2 + 1) * 3 + 3 * 4    # stacked: two on each 2D LiDAR foot and one under it to level it, three on each curb block bolt
    rails = Counter(length for k, (_, length) in hf.rails().items())                # the mast is 20 x 20 since the ninth round
    rails[anti_tip.BLOCK] += 2
    rails[round(parts["tie_rail_0"].bounding_box().size.Y, 1)] += 2
    rails[hf.BATTERY_STOP[0]] += 4
    rails[round(parts["bumper_bar"].bounding_box().size.Y, 1)] += 1
    return sorted((w, s, n) for (w, s), n in count.items()), sorted(rails.items(), reverse=True)


def parts_rows(parts=None):
    """Every line of parts.csv, as text."""
    bought, rails = shopping(parts)
    rows = [["how", "what", "count", "material or maker", "link (only where the page was read)", "price"]]
    rows += [["water jet", f"{n}.dxf", c, mat] for n, (mat, c) in CUTS.items()]
    rows.append(["water jet", "cut_coupon.dxf, a second one", 1, "1/4 in 6061-T6"])
    rows += [["3D print", f"{n}.stl", c, "ASA"] for n, (_, c) in PRINTS.items()]
    rows += [["saw", f"rail 20 x 20, {length:g} mm", c, "MISUMI HFS5-2020", *read("MISUMI HFS5-2020")] for length, c in rails]
    rows += [["saw", f"rail 20 x 40, {sm.POST_TOP - 385:g} mm", 1, "MISUMI HFS5-2040", *read("MISUMI HFS5-2040")], ["saw", "rail 20 x 40, 140 mm", 1, "MISUMI HFS5-2040", *read("MISUMI HFS5-2040")]]
    rows += [["buy", what, n, where, *read(where)] for what, where, n in bought]
    return [[str(c) for c in r] for r in rows]


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    model.export(cart_open(), folder / "whole_cart.step")
    for name in CUTS:
        model.export(getattr(cut, name)(), folder / f"{name}.dxf")
    for name, (where, _) in PRINTS.items():
        model.export(getattr(where, name)(), folder / f"{name}.stl")
    with (folder / "parts.csv").open("w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(parts_rows())
    print("files:", folder.resolve())


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    main(Path(args[0]) if args else Path(__file__).resolve().parents[1] / "make")
