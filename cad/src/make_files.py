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

PP = "4 mm corrugated polypropylene, cut with a knife from the outline printed 1:1"
CUTS = {"cut_l2_cheek": ("1/8 in 6061-T6", 2), "cut_l2_plate": ("1/8 in 6061-T6", 1), "cut_estop_plate": ("1/8 in 6061-T6", 1), "cut_gps_plate": ("1/8 in 6061-T6", 1),
        "cut_motor_plate": ("1/8 in 6061-T6", 2), "cut_brake_plate": ("1/8 in 6061-T6", 2), "cut_outer_plate": ("1/8 in 6061-T6", 2),
        "cut_drive_plate": ("1/4 in 6061-T6", 2), "cut_antitip_arm": ("1/4 in 6061-T6", 2), "cut_antitip_web": ("1/8 in 6061-T6", 2), "cut_floor": (PP, 1), "cut_tray": (PP, 1)}
PRINTS = {"print_c1_stool": (sm, 1), "print_switch_panel": (frame, 1), "print_tof_block_left": (sm, 2), "print_tof_block_right": (sm, 1), "print_brake_cover": (dm, 2), "print_near_holder": (sm, 1)}
# which drawn parts each made file is: check_all.py holds the counts to the model. SPARE = pieces made beyond the cart's own (test pieces)
MADE = {"cut_l2_cheek": ("plate_l2_cheek_",), "cut_l2_plate": ("plate_l2$",), "cut_estop_plate": ("plate_estop",),
        "cut_gps_plate": ("gnss_ground_plate",), "cut_motor_plate": ("motor_plate_",), "cut_brake_plate": ("brake_plate_",),
        "cut_outer_plate": ("outer_plate_",), "cut_drive_plate": ("drive_plate_",), "cut_antitip_arm": ("plate_antitip_left", "plate_antitip_right"),
        "cut_antitip_web": ("plate_antitip_web_",), "cut_floor": ("floor_sheet",), "cut_tray": ("tray_sheet",),
        "print_c1_stool": ("asa_c1_stool",), "print_switch_panel": ("plate_switches",), "print_tof_block_left": ("asa_tof_block_0",), "print_tof_block_right": ("asa_tof_block_1",), "print_brake_cover": ("brake_cover_",), "print_near_holder": ("asa_near_holder_",)}
if frame.later_part("rear_light"):
    CUTS["cut_rear_light_plate"], MADE["cut_rear_light_plate"] = ("1/8 in 6061-T6", 1), ("plate_rear_light",)
PER_FILE = {"print_near_holder": 2}      # a left and a right one lie together in one file
SPARE = {"print_tof_block_left": 1}      # test 3 breaks one
RAIL = "VEVOR 2020 rail, 10 x 1000 mm"
SAWN = ("lower_", "top_", "upright", "caster_rail", "mast", "post", "l2_head_rail", "tie_rail", "battery_stop", "antitip_block", "bumper_bar")     # rail: the saw list
E = "Electrical decides: "
# (start of the part's name, what it is, where to get it); the first match counts. Screws not drawn are in UNDRAWN.
CASTER = params.load()["caster"]            # the option named on one line of params/cart.yaml
CASTER_WHAT = (f"swivel caster 150 mm, {'nylon wheel' if CASTER['option'] == 'nylon' else 'rubber tyre'}, plate about 92 x 64 mm, {CASTER['wheel_mass'] + CASTER['fork_mass']:.1f} kg drawn "
               "(rubber decided 26 Dec 2026, D-032; the nylon-wheel one fits the same holes: one line in params/cart.yaml; weigh the first one and measure its offset, 40 mm drawn)")
BOUGHT = [
    ("gnss_ground_plate", "", ""), ("jetson", "Jetson for the detector: hoped for as a loan from the lab, not arranged, 0 USD. The cart drives and stops without it", "NVIDIA Jetson Orin Nano"), ("pi5", "robot computer, 4 GB, board only", "Raspberry Pi 5"),
    ("sensor_c1", "2D LiDAR", "Slamtec RPLIDAR C1"), ("sensor_l2", "3D LiDAR (approved, D-017; not ordered)", "Unitree 4D LiDAR L2"),
    ("sensor_near", "near sensor at the back: ultrasonic, RS485, IP67. Buy the two after the curb sensors' sun test; try the first on a winter coat before the second goes on", "DFRobot SEN0591"), ("near_link", "serial to RS485 converter for the near sensors", E + "Waveshare TTL TO RS485 (C)"),
    ("sensor_tof", "curb sensor board", "Pololu VL53L1X time-of-flight carrier"), ("gnss_antenna", "GPS antenna with its lead: comes in the GPS kit; its plug and size are not published", "in the kit"), ("gnss", "GPS receiver with antenna, kit", "Waveshare LG290P kit"), 
    ("bno085", "IMU board", "Adafruit BNO085"),
    ("tyre_guard", "soft side of 20 mm adhesive hook-and-loop, 110 mm, on the lower rail beside the tyre: closes the gap to 3 mm, so no finger goes in", "any"),
    ("battery_strap", "hook-and-loop strap 20 mm wide, about 500 mm", "any"), ("battery_stop", "", ""), ("battery", "battery 12.8 V 15 Ah LiFePO4, picked by the project lead 29 Dec", E + "Bioenno BLF-1215A"),
    ("roboclaw", "motor controller", E + "BasicMicro RoboClaw 2x15A"), ("dcdc_5v", "5 V converter: Raspberry Pi", E + "Pololu 5571"),
    ("fuse_f1", "in-line blade fuse holder: F1 (drawn), F9, F10 (in the wires)", E + "OptiFuse LPR-01B-12R"),
    ("cover_", "", ""), ("clip_mast", "cable clip that snaps into a rail's slot, or a stick-on tie mount with a cable tie", "any"),
    ("electronics_cover_fan", "fan 60 x 60 x 25, 12 V, REQUIRED: the relays are rated to 55 C", E + "Sunon MF60251V1-1000U-A99"),
    ("electronics_cover", "corrugated polypropylene sheet 4 mm, 36 x 24 in, the second of two: the lid and the four splash covers (draft)", "any sign-board sheet"),
    ("br_", "corner bracket 20 x 28 x 28 mm with 2 screws M5 x 8 and 2 nuts", "VXB 1121-1099, packs of 20"),
    ("bucket_top_sheet", "", ""), ("bucket_block", "stiff foam board 1 in thick (pink or blue insulation), about 0.17 m2: the hollow block 125 x 256 x 215 mm, five pieces glued with a foam-safe glue and taped", "any"), ("bucket_angle", "angle 3/4 x 3/4 x 1/16 in, 398 mm, upright leg cut away 19.5 mm at each end", "6061-T6"), ("bucket", "stacking box 400 x 300 x 220 mm; four 5.5 mm holes drilled in its floor, four in its sides", "SSI Schaefer ELB4220.GY1"),
    ("collar", "thin clamp collar, 8 mm bore, 20 x 5.5 mm", "Ruland ENCL20-8MM-SS"), ("shim_collar", "shim ring 8 x 10 x 0.5 mm", "any"),
    ("ring_hub", "spacer, 8 mm hole, 10 mm outside: 3.5 mm in all, a 3 mm one and a 0.5 mm shim ring", "goBILDA 1522-0010-0030 for the 3 mm one"),
    ("brake_resistor", "R3, R4 and a second one beside each (R44, R45): resistor 3 ohm, 50 W", E + "Ohmite HS50 3R F"), ("brake_cover", "", ""), ("brake_plate", "", ""),
    ("brake", "brake, clamps without power, 24 V, 2.0 N.m, with its own three M4 x 8 screws. ORDER BOTH IN THE FIRST ORDER (2 left in US stock on 30 Dec), measure and test them before any drive plate is cut", "StepperOnline SWB-03"),
    ("relay_k6", "K6: low-voltage relay", E + "Broyce LBVR/A 12-24VDC"),
    ("relay_", "K2, K3, K9, K12: relay 12 V, two changeover contacts, with its socket", E + "AutomationDirect 782-2C-12D and 782-2C-SKT"), ("board_brake", "brake board, two layers, 100 x 94", E + "Electrical's own file; not reviewed, order none yet"),
    ("board_control", "control board 100 x 100, two layers", E + "Electrical's own file; not reviewed, order none yet"),
    ("d1", "D1: bridge rectifier 35 A used as one diode", E + "Comchip GBPC3510-G"),
    ("dcdc_l2", "12 V converter for the 3D LiDAR alone, 2 A", E + "Pololu S18V20F12 (2577)"),
    ("radio_stop", "radio stop board 90 x 62, two layers: opens the stop loop when the hand unit's signal is lost", E + "Electrical's own file; not reviewed, order none yet"),
    ("dcdc_24v", "12 to 24 V converter, 3 A, sealed", E + "elexp 78DCCON12V24V"), ("dcdc", "converter of the borrowed Jetson, 12 V up and down: only with the Jetson", E + "Pololu S13V25F12 (4984)"), ("fuse_disconnect", "fuse block, 12 ways, with its own minus bar and cover", E + "Blue Sea 5026"),
    ("estop_contactor", "K1: contactor 50 A, 12 V coil", E + "Altran ALEV50-BN"), ("main_switch_toggle", "", ""), ("main_switch", "S1: main switch, a 30 A breaker with a black toggle", E + "Blue Sea 7220"),
    ("panel_restart_body", "", ""), ("panel_release_body", "", ""), ("panel_restart", "S3: green push button, one closing and one opening contact", E + "AutomationDirect GCX1102 and one ECX1030"),
    ("panel_release", "S5: brake release, black push button, springs back, sits below its ring; three closing and one opening contact", E + "AutomationDirect GCX1120, ECX1040-2, ECX1030-2"), ("standoff_", "nylon stand-off M2.5, male-female, thread 6 mm: four of 10, four of 5 mm, with 8 screws M2.5 x 5", "any"), ("bumper_bar", "", ""), ("bumper", "firm closed-cell foam strip 15 x 20 x 413 mm, 150 to 200 kPa at 50 % (test 14), sticky back, on the bar between the anti-tip arms", "any"),
    ("plate_antitip", "", ""), ("nut_standoff", "nylon nut M2.5, under the floor", "any"), ("antitip_wheel", "anti-tip wheel: a disc 22 mm wide sawn from 2 in acetal rod, bored 8 mm (3 in of rod for both)", "Speedy Metals, 2 in natural acetal"),
    ("antitip_axle", "hex screw M8 x 50, threaded to the head (the thin nut sits 10 mm from the head), class 10.9: the anti-tip wheel's axle", "any"), ("nut_antitip_jam", "thin (jam) nut M8", "any"), ("nut_antitip_lock", "nylon lock nut M8", "any"),
    (("washer_antitip_axle_out", "washer_antitip_axle_in"), "large (fender) washer M8, 24 mm across, 2 mm thick", "any"), ("washer_antitip_axle", "flat washer M8, 16 mm across", "any"),
    ("antitip_cleat", "angle 1-1/4 x 1-1/4 x 1/8 in, 84 mm, four 5.5 mm holes", "6061-T6"), ("antitip_block", "", ""),
    (("nut_atca", "nut_atcw"), "M5 lock nut", "any"), ("washer_angle", "large washer M5, 20 mm across, 1.3 mm thick", "any, steel"),
    (("screw_atca", "screw_atcw"), "M5 x 16 button, class 8.8 or better", "any"),
    (("washer_plate", "washer_antitip"), "wedge-lock washer M5, a pair", "Nord-Lock NL5"),
    (("washer_stop", "washer_floor", "washer_tray", "washer_bucket", "washer_blockstop", "washer_foot", "washer_mast", "washer_estoppost", "washer_switch", "washer_near"), "wide washer M5, 15 mm across", "any"), ("washer_caster", "steel washer M5, 20 mm across, 1.3 mm thick", "any"),
    ("washer_tof", "washer M5, 1 mm thick, 10 mm across", "any"), ("washer_wheel", "flat washer M4, 9 mm across", "any"), ("shim_c1", "strip 96 x 18 x 1.6 mm under the 2D LiDAR's stool, sawn from what is left of the box's 1/16 in angle", "6061-T6"), ("washer_c1top", "washer M2.5, 0.5 mm thick", "any"),
    ("estop_box", "E-stop button in a box, twist to release, two opening contacts that also open when the block comes off the button", E + "IDEC XW1E-BV402M-R in box FB1W-111Y"), ("estop", "", ""),
    ("sleeve_tray", "metal sleeve 7.9 / 6.1 mm (5/16 in tube), 7 long, through tray and floor at each of the tray's screws", "cut from tube"), (("sleeve_floor", "sleeve_stop"), "metal sleeve 7.9 / 6.1 mm (5/16 in tube), 3 long, in the floor at each of its screws and of the battery stops'", "cut from tube"),
    (("screw_foot", "screw_mast", "screw_estoppost"), "M5 x 25 button", "any"), ("screw_nearear", "M2.5 x 8", "any"), (("screw_floor", "screw_stop", "screw_switch", "screw_near"), "M5 x 10 button", "any"), ("screw_tray", "M5 x 14 button", "any"),
    ("wheel_core", "", ""), ("wheel_shield", "", ""), ("gnss_ground_plate", "", ""), ("floor_sheet", "", ""), ("tray_sheet", "", ""), ("post_", "", ""), ("mast", "", ""), ("plate_", "", ""), ("asa_", "", ""), ("drive_plate", "", ""), ("motor_plate", "", ""), ("outer_plate", "", ""),
    ("axle_", "", ""), ("tie_rail", "", ""),
    ("gearmotor", "motor", "goBILDA 5204-8002-0071"), ("pillow_block", "pillow block, 8 mm REX", "goBILDA 1603-0032-4008"),
    ("spacer_brake", "spacer 4 mm hole, 36 mm long", "goBILDA 1502-0006-0360"), ("spacer_block", "spacer 4 mm hole, 6 mm long", "goBILDA 1502-0006-0060"),
    ("wheel_hub", "wheel hub, 8 mm REX", "goBILDA 1313-1632-4008"), ("tyre", "drive wheel 192 x 72 mm", "goBILDA 3616-0014-0192"),
    ("caster_plate", CASTER_WHAT, CASTER["part"]),
    ("sleeve", "metal sleeve 7.9 / 6.1 mm (5/16 in tube), 10 long (the 2D LiDAR's two filed 0.2 shorter)", "cut from tube"),
    (("nut_drive", "nut_blockout"), "M4 lock nut", "any"), ("nut_res", "M3 lock nut", "any"), ("screw_res", "M3 x 20 button", "any"), (("nut_blockstop", "nut_bucket"), "M5 lock nut", "any"), ("screw_blockstop", "M5 x 12 button", "any"), ("screw_bucket", "M5 x 16 button, class 8.8 or better", "any"), ("screw_drive", "M4 x 65 socket head", "any"), ("screw_motor", "M4 x 10 flat head", "any"), ("screw_brake", "M4 x 8 socket head, comes with the brake", "with the brake"),
    ("screw_blockin", "M4 x 20 socket head", "any"), ("washer_blockin", "wedge-lock washer M4, a pair", "Nord-Lock NL4"), ("screw_blockout", "M4 x 16 flat head", "any"),
    ("screw_wheel", "M4 x 16 button", "any"), (("screw_plate", "screw_antitip"), "M5 x 12 button", "any"), ("screw_caster", "M5 x 10 button", "any"), (("screw_gps", "screw_estop"), "M6 x 16 flat head", "any"),
    ("screw_l2_", "M3 x 8 flat head", "any"), ("screw_c1top", "M2.5 x 8", "any"), ("screw_tofm2", "M2 x 5, cuts its own thread in the print", "any"),
    (("screw_tie", "screw_atlug", "screw_atwebend", "screw_bar"), "M6 x 20 button, class 8.8 or better", "any"), (("screw_c1", "screw_tof"), "M5 x 16 button, class 8.8 or better", "any"), ("screw_", "M5 x 8 button", "any"),
]
if frame.later_part("headlights"):
    BOUGHT = [("headlight_bracket", "", ""), ("headlight", "headlight 12 V, about 3 W, with its own U bracket", "not chosen"), ("washer_light", "wide washer M5, 15 mm across", "any"),
              ("light_switch_toggle", "", ""), ("light_switch", "S2: light switch, 12 mm hole", E + "E-Switch ST141D00"), *BOUGHT]
if frame.later_part("rear_light"):
    BOUGHT = [("rear_light", "rear light, 19 mm hole with grommet", E + "Optronics MCL10RKB"), *BOUGHT]
UNDRAWN = [("M5 x 8, 10 and 12 steel screws with split washers, for relay K1's two contacts", 6, "K1 comes without them. Its threads are 5.6 mm deep: pick the length with the real rings stacked, 3 to 4 N.m"), ("M3 x 20 screw, plain nylon spacer 6 mm and lock nut, set", 16, "RoboClaw 4, control board 4 and brake board 4 from under the tray, radio board 4 from under the floor. x 16 until 31 Dec 2026: the lock nut's nylon ring got no thread"),
           ("M3 x 25 screw and nut", 2, "hold the four plates of a drive side together while they are drilled"),
           ("piece of 35 mm DIN rail, 40 mm, under relay K6", 1, "two M4 flat heads into the tray"), ("soft side of the hook-and-loop, 20 mm wide, about 0.8 m: folded over the edges of the lid's notches and of the floor's two 22 mm holes", 1, "so that no edge cuts a wire. The edge trim and the rubber rings listed until 31 Dec 2026 were made for thinner sheet"),
           ("M2 x 12 screw, 4 mm spacer and nut, set", 5, "the Pi's converter 3, the Jetson's converter 2, through the floor"),
           ("M4 x 12 flat head and nut, from under the tray", 2, "fuse block; mark its holes with the block in hand"), ("M4 x 10, from below into the antenna", 2, "GPS antenna to its plate, chosen with the antenna in hand"),
           ("active cooler for the robot computer (Raspberry Pi 5 Active Cooler)", 1, "on the Pi"), ("adhesive hook-and-loop, 20 mm wide, 40 mm pieces", 14, "the 3D LiDAR's converter and its cover, the cover over the GPS and the radio board"),
           ("hook-and-loop strap 10 mm wide, about 300 mm", 15, "Jetson 2, contactor, low-battery relay, relays 2, 24 V converter, fuse F1's holder, the Pi's cover, the lid 3 joined end to end, spares"),
           ("M4 screws, nuts and washers for the E-stop's box, chosen with the box in hand", 4, "E-stop box to its plate"),
           ("M4 x 40 screw and lock nut", 4, "fan and its finger guard to the lid. x 35 until 31 Dec 2026: the lock nut's ring got no thread"), ("finger guard 60 mm for the fan", 1, "on the fan's outer face"), ("M5 x 12 button, spare: for a caster with 1 or 2 mm of shims", 8, "any"), ("M5 x 14 button, spare: for a caster with 3 mm of shims", 4, "any"), ("cable gland M20 with nut, for the stop button's box", 2, "any: the maker supplies none"),
           ("cable clip that snaps into a rail's slot, or a stick-on tie mount with a cable tie", 14, "motor leads 30 mm from each motor 2, each plug of the Pi 6, Jetson 2, gamepad cable 1, fuse F14 1"),
           ("thread-locker, medium strength, small bottle", 1, "the screws marked in the tightening table"), ("heat paste, small tube", 1, "under the four brake resistors"), ("paint marker", 1, "a line over every tightened screw"),
           ("USB A to micro-B cable, 1.0 m: laptop to RoboClaw", 1, "for its settings on the bench; stays in the workshop"),
           ("USB cable for the 2D LiDAR's adapter, about 0.4 m", 1, "comes with the LiDAR: check"), ("USB A to C cable, 0.5 m: Pi to the GPS board", 1, "the run is 0.40 m; the antenna's own lead goes up the mast"),
           ("USB 3 A to C cable, 0.5 m: Pi to Jetson, only with the Jetson", 1, "it carries the network; not tried on a Pi"), ("Ethernet lead of the 3D LiDAR to the Pi, about 1.5 m", 1, "a patch cable if none comes with the LiDAR"),
           ("encoder extension, 4-pin JST XH, 300 mm", 4, "two per side in a row, then the 300 mm lead to the RoboClaw: 0.9 m for a run of 0.7 to 0.85"), ("encoder lead with loose sockets for the RoboClaw", 2, "one per side"), ("3.5 mm bullet plug, pair", 4, "two per side, crimped on the motor wires")]
# Runs and lengths: Electrical's wire_list.csv, last issue of 26 Dec. tools/check_cart.py holds every ready-made cable there to a line here
# M5 screws that need no loose slot nut: they go into a tapped end or a tapped hole
NO_NUT = ("screw_bucket", "screw_blockstop", "screw_tie", "screw_bar", "screw_gps", "screw_estop_", "screw_atlug", "screw_atwebend", "screw_atca", "screw_atcw")
SPARE_NUTS = 10
# On the wiring draft (docs/reports/2026-12-24-whole-cart-check/wiring.png), not in the model. Values are the draft's; the electrical team decides.
ELECTRICAL = [   # Electrical's list of the ninth round; reasons, prices and links: docs/reports/2026-12-24-whole-cart-check/details/wiring.md, section 8
    ("round plug (the male end) 5.5 x 2.5 mm with leads, 18 AWG: Jetson", 1, "any; NOT Jameco 2229714, that is the socket"),
    ("K11: second brake relay, 12 V, two changeover contacts, 5 A", 1, "Omron G2R-2 DC12"),
    ("TH1: temperature switch, opens at 50 C, closes again at 30 C", 1, "Sensata/Airpax 67L050"), ("F14: in-line blade fuse holder with 16 AWG leads", 1, "Littelfuse FHAC0001ZXJ"),
    ("battery charger 14.6 V 4 A for LiFePO4, round plug (stays in the workshop)", 1, "Bioenno BPC-1504DC"), ("gamepad with Bluetooth and a USB-C socket", 1, "not chosen"),
    ("USB-C to USB-A cable, 3 m, for the gamepad (option)", 1, "any, USB 2"),
    ("K4, K5, K8, K10: signal relay 12 V", 4, "Omron G5V-2-DC12"), ("F15: fuse 0.315 A slow, 5 x 20 mm, in a holder on the brake board", 1, "Littelfuse 218.315, Schurter 0031.8201"), ("K7: signal relay 9 V, is the brakes' 24 V there", 1, "Omron G5V-2-DC9"),
    ("C1: capacitor 22 mF 35 V 105 C, 35 x 52 mm", 1, "Nichicon LGU1V223MELC"), ("R5: resistor 22 ohm 5 W, in series with C1, flameproof", 1, "any"),
    ("D7: Schottky diode 3 A 40 V, across R5", 1, "1N5822"), ("Z1: zener 15 V 3 W, in series with K7", 1, "1N5929B"),
    ("current sensor board INA260, one per brake coil; the second one on address 0x41", 2, "Adafruit 4226"),
    ("red lamp 12 V, 8 mm hole, MOTOR POWER ON", 1, "Tayda A-8394"), ("white lamp 12 V, 8 mm hole, READY: PRESS GREEN", 1, "APEM QS83XXW12"), ("amber lamp 24 V, 8 mm hole, BRAKES OFF", 1, "APEM QS83XXY24"),
    ("MOV1: varistor across K1's coil", 1, "Littelfuse V22ZA3P"),
    ("diodes 1N4007: D2, D4 to D6, D8, D9, D12 to D18, D22, D23, D25 to D28, D35, D39, two for the fan, two for the isolator: 25 on the cart, and spares", 35, "any"), ("D3, D10, D24, D11, D34, D38, D54: Schottky diode 1 A 60 V", 8, "SB160: at D3, D10 and D24 they leave warm relays 0.5 V more to pull in with"), ("Q1, Q3, Q4: transistor NPN", 3, "2N3904"),
    ("Q2: MOSFET, 55 V or more, gate threshold 1 to 2 V", 1, "IRLZ44N"), ("D20, D21, D31 to D33, D36, D37: small diode, and spares", 10, "1N4148"),
    ("Z2: zener 12 V 0.5 W, gate of Q2", 1, "any"), ("C20, C21: capacitor 2.2 uF 50 V, not electrolytic", 2, "any, 10 %"), ("C22: capacitor 1 uF 50 V, not electrolytic", 1, "any, 10 %"), ("C23: capacitor 1000 uF 25 V", 1, "any"),
    ("R21, R28, R29, R43: resistor 1k 0.5 W", 4, "any"), ("R20, R27, R40: resistor 1k", 3, "any"), ("R22, R42: resistor 220k", 2, "any"), ("R31, R33: resistor 3k 1 %, sense wires to the Pi", 2, "any"), ("R32, R34: resistor 2.2k, sense wires to the Pi", 2, "any"),
    ("R36: resistor 3.3k 1 %", 1, "any"), ("R37: resistor 8.2k", 1, "any"), ("R38: resistor 5.6k", 1, "any"), ("R39: resistor 1.2k 0.5 W", 1, "any"), ("Z3, Z4, Z5: 3.0 V reference, sense wires to the Pi", 3, "LM4040C30ILPR"), ("R46: resistor 3.3 ohm 3 W, keeps a short circuit from welding the brake relays shut", 1, "Yageo PNP300JR-73-3R3"),
    ("R1: resistor 220 ohm 3 W", 1, "any"), ("R2: resistor 2.2k 0.5 W", 1, "any"), ("R9: resistor 1k 0.5 W", 1, "any"), ("R10: resistor 150 ohm 2 W", 1, "any"), ("R8: resistor 10 ohm 1 W, a fusible one", 1, "any"),
    ("R24, R26, R35, R41: resistor 4.7k", 4, "any"), ("R23, R30: resistor 10k", 2, "any"), ("R25: resistor 100 ohm", 1, "any"),
    ("in-line blade fuse holder: F1 (drawn), F9, F10 (in the wires)", 2, "OptiFuse LPR-01B-12R"), ("blade fuse 30 A: F1; and spares", 1, "any ATOF, 32 V DC"), ("blade fuse 20 A: F2", 1, "any ATOF, 32 V DC"), ("blade fuse 10 A: F9, F10", 2, "any ATOF, 32 V DC"),
    ("blade fuse 5 A: F4, F5, F11", 3, "any ATOF, 32 V DC"), ("blade fuse 3 A: F6, F7", 2, "any ATOF, 32 V DC"), ("blade fuse 2 A: F13", 1, "any ATOF, 32 V DC"), ("blade fuse 1 A: F8, F14", 2, "any ATOF, 32 V DC"),
    ("radio stop, the board's parts: A13 (ESP32-DevKitC-32E), K13 (Omron G5V-2-DC5), Q5, Q6, Z6, R50 to R55, C30 to C33, D50 to D53, one lot", 1, "Espressif, any"),
    ("radio stop, hand unit: ESP32-DevKitC-32E, box, holder for 4 AA cells with a switch, red push button closed at rest", 1, "Espressif, any"), ("plug lead 3.5 x 1.35 mm: 12 V to the 3D LiDAR", 1, "any"), ("memory card, 64 GB, for the Raspberry Pi", 1, "Kingston SDCS3/64GB"), ("memory card for the borrowed Jetson, 64 GB, only if it comes without a disk", 1, "any"),
    ("I2C splitter, 5-way, with STEMMA QT leads: IMU, two curb sensors (the third hangs on the right one's cable), the Pi, the isolator", 1, "Adafruit 5625"), ("beeper 5 V, 95 dB, with a transistor and a resistor", 1, "Same Sky CMI-1210-5-95T"), ("C24, C25, C34 and a spare: capacitor 100 uF 35 V", 4, "any"), ("isolator board, one line each way, in the serial link Pi to RoboClaw, and a spare", 2, "Pololu 5748"), ("coating for the three boards, one can", 1, "any"),
    ("resetting fuse 0.17 A for the near sensors' 5 V, soldered in behind the Pi's converter: without it a crushed cable of theirs carries 5 A", 1, "Bourns MF-R017"),
    ("wire 12 AWG, metres", 5, "from wire_list.csv, a third more"), ("wire 16 AWG, metres", 17, "from wire_list.csv, a third more"), ("wire 18 AWG, metres", 12, "from wire_list.csv, a third more"),
    ("wire 20 AWG, metres", 36, "from wire_list.csv, a third more"), ("wire 22 AWG, metres", 16, "from wire_list.csv, a third more"), ("wire 24 AWG, metres", 36, "from wire_list.csv, a third more"),
    ("ratchet crimper", 1, "any"),
    # small parts of Electrical's last issue (26 Dec): counts from the wire list, with spares. Their prices are guesses, so none is written here
    ("ferrules, insulated, assortment 0.25 to 1.5 mm2 and twin 2 x 0.5 (about 120 used)", 400, "any"), ("ring terminals: M5 for 12 AWG 10, #8 for 12 AWG 5, M5 for 16 AWG 4, #8 for 16 to 18 AWG 12, #8 for 20 AWG 12", 43, "any, insulated"),
    ("push-on tabs 6.3 mm, fully insulated: yellow (12 AWG) 5, blue 10, red 10", 25, "any"), ("butt splices with heat-shrink: yellow (12 AWG) 10, red 20, blue 10", 40, "any"), ("pin housing 2.54 mm, 1 x 5, pack of 10", 1, "Pololu 1904"), ("pin housing 2.54 mm, 1 x 6, pack", 1, "Pololu 1905"), ("lever splice, 2-way: fan 2, and 3 for tests", 5, "any"),
    ("socket strip 2.54 mm, 1 x 19: the radio board's ESP32 plugs into them and comes off before its USB is used", 2, "any"),
    ("pin housings 1 x 1, 1 x 2, 1 x 3 and 1 x 4, a pack each", 4, "Pololu 1900 to 1903"), ("wires with 2.54 mm sockets crimped on, 600 and 900 mm, packs of 5: long enough without a joint. The Pi's four 5 V wires are 22 AWG, soldered", 7, "Pololu 1870 and 2010"),
    ("screw terminals 5.00 mm for circuit boards: 2-way 20, 3-way 4, for three boards of 17, 13, 17 and 5 poles", 24, "any, DG126 type"), ("pin strip 2.54 mm, 1 x 40", 3, "any"), ("cable, 2 cores, 0.5 mm2, 3 m: E-stop, two separate runs down the mast", 1, "any"),
    ("heat-shrink assortment, cable ties 100 mm x 100, tie bases x 20, rubber boots M5 x 2, one lot", 1, "any"), ("braided sleeve 1/4 in, black, 25 ft roll: the wire list wants 16.6 to 18.5 m of it, two rolls are 15.2", 3, "Electriduct BS-025-25-BK, Zoro G9814093"), ("wire markers 0 to 9 or label tape, one lot", 1, "any"),
    ("Powerpole PP45 plug, pair, for the battery", 1, "Anderson PP45"),
]


# (link, price) by maker's name, only where the page was read on the date given; everything else is still to look up. No price means the page shows none.
READ = {
    "Blickle LKPA-POA 150G": ("blickle.co.uk/product/LKPA-POA-150G-294751, read 2026-12-25", "not on the page"),
    "Zoro Select 406P71": ("zoro.com G6593890, read 2026-12-29", "20.29 each"),
    "Blickle LKPA-VPA 150G": ("blickle.co.uk/product/LKPA-VPA-150G-286971, read 2026-12-25", "not on the page"),
    RAIL: ("vevor.com, 1000 mm 2020 T-slot, read 2026-12-29", "65.90 USD for ten bars"),
    "VXB 1121-1099, packs of 20": ("vxb.com, pack of 20, read 2026-12-29", "18.94 USD a pack"),
    "uxcell M5 roll-in spring nuts": ("walmart.com/ip/17395907195, read 2026-12-29", "14.89 USD for 100"),
    "SSI Schaefer ELB4220.GY1": ("zoro.com, G9173534, read 2026-12-29 (stored copy)", "29.15 USD"),
    "StepperOnline SWB-03": ("omc-stepperonline.com, SWB-03, read 2026-12-29", "32.67 USD each and 6.55 USD surcharge"),
    "Speedy Metals, 2 in natural acetal": ("speedymetals.com/p-6363, read 2026-12-29", "2.41 USD an inch"),
    "Waveshare LG290P kit": ("waveshare.com/lg290p-gnss-rtk-module.htm, read 2026-12-29", "89.99 USD"),
    "Bioenno BLF-1215A": ("bioennopower.com, BLF-1215A, read 2026-12-29", "149.99 USD"),
    "BasicMicro RoboClaw 2x15A": ("basicmicro.com/motor-controller2, IMC412, a copy without a date", "99.95 USD"),
    "Pololu 5571": ("pololu.com/product/5571, read by Electrical 2026-12-29", "47.95 USD"),
    "Pololu S13V25F12 (4984)": ("pololu.com/product/4984, read 2026-12-30", "18.95 USD"),
    "Blue Sea 5026": ("powerwerx.com, Blue Sea 5026, read by Electrical 2026-12-29", "46.79 USD"),
    "OptiFuse LPR-01B-12R": ("zoro.com, G913840127, read by Electrical 2026-12-29", "3.15 USD each, sold in threes"),
    "Blue Sea 7220": ("marineengineparts.com, Blue Sea 7220, read by Electrical 2026-12-29", "23.99 USD"),
    "IDEC XW1E-BV402M-R in box FB1W-111Y": ("octopart.com and thepartsdirect.com, read by Electrical 2026-12-29 (stored copies)", "66.24 USD for both"),
    "AutomationDirect 782-2C-12D and 782-2C-SKT": ("cdn.automationdirect.com, price list, read by Electrical 2026-12-29 (stored copy)", "12.50 USD a pair"),
    "goBILDA 5204-8002-0071": ("gobilda.com, 5204-8002-0071, read 2026-12-24", "56.99 USD each"),
    "goBILDA 1603-0032-4008": ("gobilda.com, 1603-0032-4008, read 2026-12-24", "7.99 USD each"),
    "goBILDA 1502-0006-0360": ("gobilda.com, 1502-0006-0360, read 2026-12-24", "4.09 USD for 4"),
    "goBILDA 3616-0014-0192": ("gobilda.com, 3616-0014-0192, read 2026-12-24", "39.99 USD each"),
    "goBILDA 1313-1632-4008": ("gobilda.com, 1313-1632-4008, read 2026-12-24", "12.99 USD each"),
    "Nord-Lock NL5": ("globalindustrial.com, wedge locking washer M5, pack of 20, read 2026-12-24", "25.95 USD a pack"),
    "elexp 78DCCON12V24V": ("elexp.com, 78DCCON12V24V, read 2026-12-24", "16.95 USD"),
    "Pololu S18V20F12 (2577)": ("pololu.com/product/2577, read 2026-12-24", "29.95 USD"),
    "Adafruit 4226": ("adafruit.com/product/4226, read 2026-12-24", "9.95 USD each"),
    # Electrical's last issue, 26 Dec
    "Bioenno BPC-1504DC": ("bioennopower.com, battery page BLF-1220A, read by Electrical 2026-12-26", "24.99 USD"),
    "Omron G2R-2 DC12": ("uk.rs-online.com, 369-2539, read by Electrical 2026-12-26", "4.81 GBP"),
    "Littelfuse FHAC0001ZXJ": ("digikey.com, FHAC0001ZXJ, read by Electrical 2026-12-26; lead gauge not confirmed", "7.37 USD"),
    "Pololu 1904": ("pololu.com/product/1904, read by Electrical 2026-12-26", "2.24 USD"),
    "Unitree 4D LiDAR L2": ("unitree.com, read 2026-12-02", "419.00 USD"),
}


def read(where):
    return list(READ.get(where.removeprefix(E), ("", "")))


def parts_d(screw):
    """Thread size of a drawn screw, from the thinnest cylinder it has."""
    return round(2 * min(f.radius for f in screw.faces() if f.geom_type == bd.GeomType.CYLINDER), 1)


def line_of(name):
    """(what, where) of a drawn part's line on the shopping list; ('', '') if it is made or belongs to another line; None if nothing knows it."""
    name = "washer_tof" if name.startswith("washer_") and name.endswith("_under") else name          # the same thin washer, under a sleeve
    return next(((what, where) for start, what, where in BOUGHT if name.startswith(start)), None)


def what_of(name):
    line = line_of(name)
    return line and line[0]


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
        if drawn + SPARE.get(file, 0) != counts[file] * PER_FILE.get(file, 1):
            faults.append(f"{file}: the list says {counts[file] * PER_FILE.get(file, 1)}, the drawing has {drawn} and {SPARE.get(file, 0)} spare")
    return faults + [f"a made file with no drawn part named for it: {f}" for f in counts if f not in MADE]


def shopping(parts=None):
    """(what, where to get it, count) for everything bought, and (length, count) of each rail."""
    parts = parts or frame.build_parts()[0]
    names = list(parts) + [f"{s.label}" for lbl, sh in place_links() if lbl.startswith("wheel_") for s in sh.children]
    count = Counter()
    for name in names:
        line = line_of(name)
        if line and line[0]:
            count[line] += 1
    for what, n, _ in UNDRAWN:
        count[what, next((w for s_, wh, w in BOUGHT if wh == what), "any")] += n
    for what, n, where in ELECTRICAL:
        count[what, E + where] += n
    m5 = [k for k in parts if k.startswith("screw_") and not k.startswith(NO_NUT) and parts_d(parts[k]) == 5]
    count["slot nut M5 for 6 mm slot, single ones", "uxcell M5 roll-in spring nuts"] = len(m5) + SPARE_NUTS
    rails = Counter(length for k, (_, length) in hf.rails().items())                # the mast is 20 x 20 since the ninth round
    rails[anti_tip.BLOCK] += 2
    rails[round(parts["tie_rail_0"].bounding_box().size.Y, 1)] += 2
    rails[hf.BATTERY_STOP[0]] += 2
    rails[round(parts["bumper_bar"].bounding_box().size.Y, 1)] += 1
    rails[round(parts["post_l"].bounding_box().size.Z, 1)] += 2
    rails[140.0] += 2                                                               # behind the 3D LiDAR (sensor_mounts.put_post)
    return sorted((w, s, n) for (w, s), n in count.items()), sorted(rails.items(), reverse=True)


def parts_rows(parts=None):
    """Every line of parts.csv, as text."""
    bought, rails = shopping(parts)
    rows = [["how", "what", "count", "material or maker", "link (only where the page was read)", "price"]]
    rows += [["cut", f"{n}.dxf", c, mat] for n, (mat, c) in CUTS.items()]
    rows += [["3D print", f"{n}.stl", c, "ASA"] for n, (_, c) in PRINTS.items()]
    rows += [["saw", f"rail 20 x 20, {length:g} mm", c, RAIL, *read(RAIL)] for length, c in rails]
    rows += [["buy", what, n, where, *read(where)] for what, where, n in bought]
    return [[str(c) for c in r] for r in rows]


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    model.export(cart_open(), folder / "whole_cart.step")
    for name in CUTS:
        model.export(getattr(cut, name)(), folder / f"{name}.dxf")
    import sheets                                            # it imports this file
    for name, material in (("layout_1_8_sheet.svg", "1/8 in 6061-T6"), ("layout_1_4_sheet.svg", "1/4 in 6061-T6")):
        (folder / name).write_text(sheets.layout_svg(material))
    import waterjet                                          # it imports this file too
    waterjet.write_all(folder)
    for i in range(len(sheets.plan()[PP]["sheets"])):
        (folder / f"layout_plastic_{i + 1}.svg").write_text(sheets.layout_svg(PP, i))
    (folder / "plates.html").write_text(sheets.plates_html())
    for name, solid in sheets.flats.boxes().items():
        sheets.flats.write_dxf(solid, folder / f"flat_{name}.dxf")
    for name, (where, _) in PRINTS.items():
        model.export(getattr(where, name)(), folder / f"{name}.stl")
    with (folder / "parts.csv").open("w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(parts_rows())
    print("files:", folder.resolve())


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    main(Path(args[0]) if args else Path(__file__).resolve().parents[1] / "make")
