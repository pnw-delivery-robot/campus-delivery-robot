"""The wires of the cart: writes wire_list.csv and three top-view drawings (layout_1_power, layout_2_stop_loop, layout_3_signals, .svg), all from the table below.
Length = square path between the boxes (x, y and height) x 1.25 + 100 mm, up to the next 0.05 m. Measure with string before cutting. DRAFT, nothing built.
The places are those of the CAD of 30 Dec 2026 (params/components.yaml, layout), which has the last word. F14's holder lies between the fuse block and K1.
Since 30 Dec the list follows Electrical's newer drawing of that day (three real boards, relay K12, a second brake resistor on each side, the radio stop): the wire numbers
are the same on both. faults.py and heartbeat.py in this folder still check the circuit BEFORE K12 and the radio stop; the newer one is checked in Electrical's own files.
New wires go at the END of the table, so that the numbers written on the wires and in the texts stay.
    python wire_list.py [folder]        # open each svg in a browser for the png"""
import csv, heapq, math, sys
from pathlib import Path

# box: name on the drawing, centre x, y, z and size x, y (mm; x forward from the drive axle, y left, z up); (last) where it is drawn, if not there
B = {
    "BAT": ("BATTERY", -61.5, 0, 247, 137, 107), "F1": ("F1 holder", -62, -82, 221, 90, 25), "S1": ("S1\nmain", -128, -222, 259, 30, 44), "FB": ("FUSE BLOCK\nF2 F4 F5 F6\nF7 F8 F11 F13", -330, -111, 227, 164, 84),
    "BAR": ("0 V BAR, in the fuse block", -330, -146, 227, 120, 12), "K1": ("K1", -209, -133, 234, 46, 58), "D1": ("D1", -214, 13.5, 220, 29, 29), "RC": ("ROBOCLAW", -214, -43, 217, 52, 74),
    "K2": ("K2", -391, -12, 241, 28, 80), "K3": ("K3", -361, -12, 241, 28, 80), "K9": ("K9", -331, -12, 241, 28, 80), "K12": ("K12", -301, -12, 241, 28, 80), "K6": ("K6", -274.5, -8, 242, 18, 90), "CB": ("CONTROL\nBOARD", -240, 102, 222, 100, 100),
    "BB": ("BRAKE\nBOARD\nwith K11", -361, 103, 238, 100, 94), "CJ": ("12 V", -147, 131, 218, 23, 23), "JET": ("JETSON", -63, 117, 225, 91, 103), "C24": ("24 V\nCONVERTER", -34, -135, 219, 60, 66),
    "C5": ("5 V", 18, 110, 222, 36, 25.4), "PI": ("RASPBERRY\nPI", 80, 110, 229, 58, 88), "CL": ("12 V", -98, -121, 222, 43, 21), "FAN": ("FAN", -292, 186, 252, 60, 25),
    "F14": ("F14", -240, -133, 215, 14, 22), "PAD": ("GAMEPAD\nBluetooth, or\n3 m cable", 150, 230, 900, 70, 40),
    "ISO": ("isolator", -254, -20, 216, 12, 12),
    "F9": ("F9", -214, -92, 217, 0, 0), "F10": ("F10", -214, -92, 217, 0, 0),
    "LD": ("LEFT DRIVE\nmotor, R3, R44,\nbrake", 0, 190, 110, 76, 70), "RD": ("RIGHT DRIVE\nmotor, R4, R45,\nbrake", 0, -190, 110, 76, 70),
    "BTN": ("S3 green\nS5 brakes", -80, -222, 259, 40, 44), "LMP": ("lamps", -110, -290, 257, 60, 30), "S2": ("S2\nlights", -40, -262, 250, 32, 30),
    "ES": ("E-STOP\n(rear mast)", -463, 60, 670, 40, 60), "RAD": ("RADIO\nSTOP", 81, -96, 222, 90, 62), "REAR": ("rear\nlight", -440, -200, 380, 34, 30), "HL": ("headlights", 0, 0, 415, 0, 0),
    "HLL": ("light L", 60, 185, 415, 34, 28), "HLR": ("light R", 60, -185, 415, 34, 28), "L2": ("3D LIDAR\n(post)", 30, 0, 800, 44, 50), "CAM": ("CAMERA\n(front rail)", 30, 0, 445, 34, 50),
    "LID": ("2D\nLIDAR", 120, 0, 300, 40, 50), "GPS": ("GPS", 61, -156.5, 215, 50, 33), "IMU": ("IMU", 50, 0, 215, 26, 24), "TL": ("curb L", 152, 150, 250, 30, 26), "TR": ("curb R", 152, -150, 250, 30, 26), "TM": ("curb M", 156, 0, 250, 30, 26),
    "NL": ("RS485", 22, 142, 210, 42.8, 15.2), "NRL": ("near L", -434, 150, 352, 22, 47), "NRR": ("near R", -434, -150, 352, 22, 47),
}
DRAW = {"L2": (62, -45), "CAM": (62, 25), "LID": (125, 30), "IMU": (55, 76), "TL": (170, 150), "TR": (170, -150), "TM": (184, 4), "HLL": (63, 163), "HLR": (60, -160), "ES": (-458, 75),
        "LD": (0, 210), "RD": (0, -210), "PI": (108, 100), "C5": (15, 118), "FAN": (-325, 195), "BTN": (-78, -222), "S2": (-30, -290), "REAR": (-440, -220), "PAD": (150, 240), "NL": (22, 146), "NRL": (-466, 150), "NRR": (-466, -150)}
SIZE = {"LD": (90, 66), "RD": (90, 66), "BTN": (44, 44), "LMP": (60, 30), "TL": (36, 26), "TR": (36, 26), "TM": (36, 26), "CAM": (44, 40), "L2": (44, 44), "NL": (43, 20), "NRL": (36, 47), "NRR": (36, 47)}
F, R8, RM5, T63, BL, DP, WG, PIG = "ferrule", "ring #8", "ring M5", "push-on 6.3 mm", "3.5 mm bullet", "2.54 mm crimp socket", "5-way lever splice", "butt splice on the holder's lead"
# (sheet, from, terminal, to, terminal, gauge, colour, fuse, end at from, end at to, what)
P, L, S = 1, 2, 3
W = [
    (P, "BAT", "+", "F1", "in", 12, "red", "none: at most 180 mm", "Powerpole PP45", PIG, "battery plus"),
    (P, "F1", "out", "S1", "line", 12, "red", "F1 30", PIG, "ring #10", "to the main switch"),
    (P, "S1", "load", "FB", "stud", 12, "red", "F1 30", "ring #10", "ring for the block's stud", "BUS"),
    (P, "BAT", "-", "BAR", "stud 1", 12, "black", "-", "Powerpole PP45", "ring for the bar's stud", "battery minus"),
    (P, "FB", "F2", "K1", "contact 1", 12, "red", "F2 20", R8, RM5, "motor power"),
    (P, "K1", "contact 2", "RC", "B+", 12, "red", "F2 20", RM5, F, "motor power"),
    (P, "RC", "B-", "BAR", "a #8 screw of its own", 12, "black", "-", F, "ring #8 for 12 AWG", "RoboClaw minus: bolted, pull-tested. Never on the stud: that is the battery minus's"),
    (P, "K1", "contact 2", "D1", "both ~ tabs", 12, "red", "F2 20", RM5, "two " + T63, "return diode, anode"),
    (P, "D1", "+ tab", "FB", "stud", 12, "red", "F1 30", T63, "ring for the block's stud", "return diode, cathode"),
    (P, "RC", "M1A", "K2", "14, through F9", 16, "blue", "F9 10", F + ", F9 holder spliced in", F, "left motor, drive side"),
    (P, "RC", "M2A", "K3", "14, through F10", 16, "blue", "F10 10", F + ", F10 holder spliced in", F, "right motor, drive side"),
    (P, "K2", "11", "LD", "motor lead 1", 16, "blue", "F9 10", F, BL, "left motor"),
    (P, "K2", "12", "LD", "R3 tag 1", 16, "white", "-", F, "soldered, sleeve", "left brake resistor"),
    (P, "RC", "M1B", "K12", "14", 16, "blue/white", "F9 10", F, F, "left motor, other side: in a sleeve of its own, away from every red wire"),
    (P, "K3", "11", "RD", "motor lead 1", 16, "blue", "F10 10", F, BL, "right motor"),
    (P, "K3", "12", "RD", "R4 tag 1", 16, "white", "-", F, "soldered, sleeve", "right brake resistor"),
    (P, "RC", "M2B", "K12", "24", 16, "blue/white", "F10 10", F, F, "right motor, other side: in a sleeve of its own, away from every red wire"),
    (P, "FB", "F4", "CJ", "VIN", 18, "red", "F4 5", R8, F, "Jetson's converter"),
    (P, "CJ", "GND", "BAR", "screw 1", 18, "black", "-", F, R8, "its minus"),
    (P, "CJ", "VOUT, GND", "JET", "round plug, middle plus", 18, "red + black", "converter", F, "5.5 x 2.5 mm plug with leads", "12 V to the Jetson (borrowed: the cart drives and stops without it)"),
    (P, "FB", "F5", "C5", "VIN", 18, "red", "F5 5", R8, "soldered", "Pi's converter"),
    (P, "C5", "GND", "BAR", "screw 2", 18, "black", "-", "soldered", R8, "its minus"),
    (P, "C5", "VOUT, GND", "PI", "pins 2, 4 (5 V) and 6, 9 (0 V)", 22, "2 red + 2 black", "converter", "soldered", DP, "5 V to the Pi: four wires"),
    (P, "FB", "F7", "CL", "VIN", 18, "red", "F7 3", R8, "soldered", "3D LiDAR's converter"),
    (P, "CL", "GND", "BAR", "screw 3", 18, "black", "-", "soldered", R8, "its minus"),
    (P, "CL", "VOUT, GND", "L2", "power plug", 20, "red + black", "converter", "soldered", "the LiDAR's own plug", "12 V to the 3D LiDAR"),
    (P, "FB", "F8", "RC", "LB+", 20, "red", "F8 1", R8, F, "RoboClaw logic"),
    (P, "FB", "F13", "S2", "in", 20, "red", "F13 2", R8, T63, "LATER, no lights in the first build: feed"),
    (P, "S2", "out", "HLR", "+", 20, "yellow", "F13 2", T63, WG, "LATER: right headlight, splice for the left one"),
    (P, "HLR", "+, -", "HLL", "+, -", 20, "yellow + black", "F13 2", WG, "butt splice", "LATER: left headlight"),
    (P, "HLR", "-", "BAR", "screw 4", 20, "black", "-", WG, R8, "LATER: headlights' minus"),
    (P, "S2", "out", "REAR", "+", 20, "yellow", "F13 2", T63, "butt splice", "LATER: rear light"),
    (P, "REAR", "-", "BAR", "screw 4", 20, "black", "-", "butt splice", R8 + " (shared)", "LATER: rear light's minus"),
    (P, "FB", "F13", "FAN", "+, through two 1N4007 in line", 20, "red", "F13 2", R8 + " (shared)", "lever splice: the lid comes off", "fan, always on"),
    (P, "FAN", "-", "BAR", "screw 5", 20, "black", "-", "butt splice", R8, "fan's minus"),
    # stop loop and brakes
    (L, "FB", "F6", "K6", "supply + and contact in", 20, "green", "F6 3", R8, "ferrule, short link", "L0"),
    (L, "K6", "contact in", "CB", "12V in", 20, "green", "F6 3", F, F, "L0"),
    (L, "K6", "supply -", "BAR", "screw 1", 20, "black", "-", F, R8 + " (shared)", "K6 minus"),
    (L, "K6", "contact out (closed when good)", "ES", "first opening contact, a (M3 screw)", 20, "green", "F6 3", F, F, "loop: cable A up the mast, two cores of its own. Never in one cable with w42 and w43: one squeeze could join both halves"),
    (L, "ES", "first opening contact, b", "RAD", "3 LOOP IN", 20, "green", "F6 3", F, F, "loop, cable A: runs on to the front from the mast's foot"),
    (L, "RAD", "5 LOOP OUT", "CB", "from RADIO", 20, "green", "F6 3", F, F, "loop, from the radio stop"),
    (L, "CB", "stop return", "ES", "second opening contact, a", 20, "violet", "F6 3", F, F, "coil return: cable B up the mast, two cores of its own"),
    (L, "ES", "second opening contact, b", "CB", "0V stop, S5", 20, "black", "-", F, F, "coil return, cable B"),
    (L, "CB", "0V bar", "BAR", "screw 5", 18, "black", "-", F, R8 + " (shared)", "control board's minus"),
    (L, "CB", "GREEN 1, 2, 3", "BTN", "S3: 21, 22 linked to 13, 14", 20, "3 cores", "F6 3", F, F, "green button: its opening contact charges C23, its closing one starts"),
    (L, "CB", "S5 a, S5 b", "BTN", "S5 contact 1", 20, "brown, 2 cores", "F6 3", F, F, "brake release"),
    (L, "CB", "K9 minus, 0V stop", "BTN", "S5 contact 2", 20, "2 cores", "F6 3", F, F, "brake release"),
    (L, "CB", "red +, white +, lamps 0V", "LMP", "red and white lamp", 22, "red, white, black", "R9, R10", F, "butt splice", "lamps"),
    (L, "BB", "amber +, amber -", "LMP", "amber lamp", 22, "yellow, grey", "converter", F, "butt splice", "BRAKES OFF lamp. Its minus is the brakes' own: grey, labelled, NEVER on the 0 V bar, or relay K11 no longer holds the brakes shut"),
    (L, "CB", "B+ behind F14", "F14", "holder's lead", 20, "red", "F14 1", F, "butt splice", "pre-charge, red lamp: behind its own 1 A fuse"),
    (L, "CB", "K1, K1", "K1", "coil", 20, "green, green/black", "F6 3", F, "butt splice on the coil's own two white leads, 380 mm", "K1 coil"),
    (L, "CB", "K2 A1, K2 A2", "K12", "A1, A2", 20, "green, green/black", "F6 3", F, F, "coils of K12 and K2, K12 first"),
    (L, "CB", "K3 A1, K3 A2", "K3", "A1, A2", 20, "green, green/black", "F6 3", F, F, "K3 coil"),
    (L, "CB", "K9 A1, K9 A2", "K9", "A1, A2", 20, "green, green/black", "F6 3", F, F, "K9 coil"),
    (L, "CB", "chain out", "K2", "21", 20, "orange", "F6 3", F, F, "chain"),
    (L, "K2", "24", "K3", "21", 20, "orange", "F6 3", F, F, "chain"),
    (L, "K3", "24", "BB", "K7 a", 20, "orange", "F6 3", F, F, "chain"),
    (L, "BB", "K7 b", "CB", "chain in", 20, "orange", "F6 3", F, F, "chain"),
    (L, "CB", "S4, sig 0V", "RC", "S4 and the 0 V pin beside it", 24, "orange + black twisted", "-", F, DP, "RoboClaw stop input"),
    (L, "FB", "F11", "K9", "11", 18, "red", "F11 5", R8, F, "brakes"),
    (L, "K9", "14", "K9", "21", 18, "red", "F11 5", F, F, "link: both poles in series"),
    (L, "K9", "24", "C24", "+ in", 18, "red", "F11 5", F, "butt splice", "brakes' converter"),
    (L, "C24", "- in", "BAR", "screw 3", 18, "black", "-", "butt splice", R8 + " (shared)", "its minus"),
    (L, "C24", "+ out, - out", "BB", "24V in, 0V conv", 18, "pink, black", "converter", "butt splice", F, "24 V"),
    (L, "BB", "0V bar", "BAR", "screw 2", 18, "black", "-", F, R8 + " (shared)", "brake board's own minus"),
    (L, "CB", "to brakes", "BB", "RUN", 22, "green", "F6 3", F, F, "K10's coil"),
    (L, "BB", "LEFT +, LEFT -", "LD", "left brake", 20, "pink, grey", "converter", F, "butt splice, sleeve", "left brake coil"),
    (L, "BB", "RIGHT +, RIGHT -", "RD", "right brake", 20, "pink, grey", "converter", F, "butt splice, sleeve", "right brake coil"),
    # signals
    (S, "PI", "pins PULSE, OFF, before, after, return, 0 V", "CB", "Pi plug", 24, "6 cores", "-", DP, DP, "heartbeat and sense"),
    (S, "PI", "second I2C, 3.3 V, 0 V, pin TEST", "BB", "sensor plug", 24, "5 cores", "-", DP, DP, "two INA260 and K10"),
    (S, "PI", "serial pins 8 and 10; 3.3 V and 0 V from the I2C splitter's fifth port", "ISO", "the Pi's side", 24, "4 cores", "-", DP, DP, "motor commands: serial, through an isolator, so a loose RoboClaw minus cannot send motor current home through the Pi. USB only on the bench, for settings"),
    (S, "PI", "USB", "LID", "USB board", 0, "cable", "-", "USB A", "maker's plug", "2D LiDAR"),
    (S, "PI", "USB", "GPS", "USB-C", 0, "cable", "-", "USB A", "USB-C", "GPS"),
    (S, "PI", "USB", "JET", "USB-C", 0, "cable", "-", "USB A", "USB-C", "Pi to Jetson: this cable carries the network. Not tried on a Pi"),
    (S, "PI", "Ethernet", "L2", "Ethernet", 0, "cable", "-", "RJ45", "the LiDAR's own", "3D LiDAR"),
    (S, "PI", "Ethernet", "JET", "Ethernet", 0, "cable", "-", "RJ45", "RJ45", "NOT USED since 30 Dec 2026: the Pi's one network socket is the 3D LiDAR's"),
    (S, "JET", "USB 3", "CAM", "USB-C, right angle", 0, "cable", "-", "USB A", "USB-C", "LATER: camera"),
    (S, "PI", "from the I2C splitter beside it", "IMU", "plug", 24, "4 cores", "-", DP, "maker's plug", "IMU"),
    (S, "PI", "from the I2C splitter beside it; reset from a pin of the Pi", "TL", "header", 24, "5 cores", "-", DP, DP, "left curb sensor"),
    (S, "PI", "from the I2C splitter beside it; reset from a pin of the Pi", "TR", "header", 24, "5 cores", "-", DP, DP, "right curb sensor"),
    (S, "LD", "encoder", "RC", "EN1, +5 V, 0 V", 24, "4 cores, twisted", "-", "maker's 4-way plug", DP, "left encoder"),
    (S, "RD", "encoder", "RC", "EN2, +5 V, 0 V", 24, "4 cores, twisted", "-", "maker's 4-way plug", DP, "right encoder"),
    # added 26 Dec, after the council's review
    (L, "K1", "contact 2", "F14", "holder's other lead", 16, "red", "F2 20", RM5, "the holder's own 16 AWG lead, cut to 100 mm", "feed of F14: keep it SHORT, it is the only thin wire behind the 20 A fuse"),
    (L, "CB", "OK", "BB", "OK", 22, "green", "F6 3", "twin " + F, F, "K11's coil: on while the loop is good, also before green"),
    (L, "BTN", "S5 contact 1, the side that S5 a feeds", "BTN", "S5 contact 3", 22, "brown", "F6 3", "twin " + F, F, "link at the button, 100 mm"),
    (L, "BTN", "S5 contact 3", "BB", "S5 c", 22, "brown", "F6 3", F, F, "brake release: K11's coil"),
    (L, "BB", "K11 BACK a, K11 BACK b", "CB", "plug K11 back, a and b", 24, "white, 2 cores", "F6 3", F, DP, "tells the Pi that K11 has not let go"),
    (S, "PI", "Bluetooth: no wire. Option: USB, in the GPS's socket, for indoor tests", "PAD", "USB-C", 0, "cable, 3 m, clipped at the rail", "-", "USB A", "USB-C", "gamepad"),
    # added 30 Dec, from Electrical's newer drawing; its numbers 89 to 103
    (L, "CB", "OK (second wire), hold", "BTN", "S5 contact 4, the one that opens", 20, "brown/black, brown/yellow, 2 cores", "F6 3", "twin " + F, F, "with S5 held the cart cannot start"),
    (P, "CJ", "VIN, GND", "CJ", "C24: 100 uF 35 V", 18, "red + black", "F4 5", "soldered", "soldered", "right at the converter's input; only with the Jetson"),
    (L, "C24", "+ in, - in", "C24", "C25: 100 uF 35 V", 18, "red + black", "F11 5", "soldered", "soldered", "right at the converter's input"),
    (S, "PI", "3.3 V, 0 V, SDA, SCL", "PI", "I2C splitter beside it, five ports", 24, "4 cores", "-", DP, "maker's plug", "I2C for the IMU and both curb sensors"),
    (P, "K12", "11", "LD", "motor lead 2", 16, "blue/white", "F9 10", F, BL, "left motor, other side: in a sleeve of its own, away from every red wire"),
    (P, "K12", "12", "LD", "R3 tag 2", 16, "white/blue", "-", F, "soldered, sleeve", "left brake resistor, other side"),
    (P, "K12", "21", "RD", "motor lead 2", 16, "blue/white", "F10 10", F, BL, "right motor, other side: in a sleeve of its own, away from every red wire"),
    (P, "K12", "22", "RD", "R4 tag 2", 16, "white/blue", "-", F, "soldered, sleeve", "right brake resistor, other side"),
    (L, "K12", "A1, A2", "K2", "A1, A2", 20, "green, green/black", "F6 3", F, F, "on from K12's coil to K2's: a loose one drops both"),
    (P, "K2", "12 (a ferrule of its own)", "LD", "R44 tag 1", 16, "white", "-", F, "soldered, sleeve", "left brake resistor, the second one"),
    (P, "K12", "12 (a ferrule of its own)", "LD", "R44 tag 2", 16, "white/blue", "-", F, "soldered, sleeve", "left brake resistor, the second one, other side"),
    (P, "K3", "12 (a ferrule of its own)", "RD", "R45 tag 1", 16, "white", "-", F, "soldered, sleeve", "right brake resistor, the second one"),
    (P, "K12", "22 (a ferrule of its own)", "RD", "R45 tag 2", 16, "white/blue", "-", F, "soldered, sleeve", "right brake resistor, the second one, other side"),
    (L, "C5", "VOUT", "RAD", "1 +5V", 22, "red", "converter", F, F, "5 V for the radio stop"),
    (L, "RAD", "2 0V", "BAR", "screw 1", 22, "black", "-", F, R8 + " (shared)", "radio stop's minus"),
    (S, "ISO", "the RoboClaw's side", "RC", "S1, S2, 5 V, 0 V", 24, "4 cores", "-", DP, DP, "motor commands, isolated: the second half of wire 71. Two 1N4007 in series, sleeved, in the 5 V core: the RoboClaw answers with 3.3 V, and the isolator on a full 5 V wants 3.5"),
    # added 31 Dec: the two near sensors at the back (agreed between the tasks that picked, wired and drew them; not reviewed by Electrical)
    (S, "PI", "serial pins 32 and 33; 3.3 V, 0 V", "NL", "the 3.3 V side", 24, "4 cores", "-", DP, "soldered", "near sensors: to their RS485 converter. Pin 32 was the right curb sensor's reset, which moves to pin 12"),
    (S, "NL", "A, B", "NRL", "white A, yellow B", 22, "2 cores, twisted", "-", "soldered", "butt splice", "near sensors: both answer on these two wires, one at a time"),
    (S, "C5", "VOUT, GND", "NRL", "red, black", 22, "2 cores", "converter", "soldered", "butt splice", "5 V to the near sensors, 0.02 A; for an instant 0.15 A each. A resetting fuse of 0.17 A sits in it, at the converter"),
    (S, "NRL", "all four", "NRR", "all four", 24, "4 cores", "-", "butt splice", "butt splice", "on to the right near sensor: the two sensors' own leads, 0.32 m each, joined"),
    # PROPOSED 31 Dec by the CAD task, not yet looked at by the task that keeps the wiring: the third curb sensor, in the middle
    (S, "PI", "3.3 V, 0 V, SDA, SCL spliced into the right curb sensor's cable (the I2C splitter's five ports are full); reset from pin 35, GPIO19", "TM", "header", 24, "5 cores", "-", DP, DP, "middle curb sensor"),
]
LATER = ("LATER", "NOT USED")                                                          # wires whose text starts so are not in the first build (30 Dec 2026, 3,500 USD): no wire, no length, not drawn
BUILT = [w for w in W if not w[10].startswith(LATER)]
GRAMS = {12: 40, 16: 17, 18: 11, 20: 7.5, 22: 5.5, 24: 4, 0: 35}                      # per metre and core with insulation, typical (assumed)
# What may lie in one cable or sleeve. Electrical's list of 30 Dec has the same groups: two wires from different groups must never share one, because rubbing through between them
# lets the cart start by itself, or keeps it driving when the Pi hangs. Wires that are not named here: no rule beyond the sheets' own.
CABLE = {**{n: "mast cable A" for n in (39, 40)}, **{n: "mast cable B" for n in (42, 43)}, 45: "green button's cable", 46: "S5 cable 1", 47: "S5 cable 2", 89: "S5 cable 3, never with 46",
         48: "lamp cable", 49: "amber lamp's cable: its grey core is the brakes' own minus, NEVER on the 0 V bar", 57: "chain sleeve", 58: "chain sleeve", 66: "a sleeve of its own", 84: "a sleeve of its own",
         86: "a sleeve of its own", 87: "a sleeve of its own", 59: "twisted pair", 67: "left brake's cable", 68: "right brake's cable", 64: "24 V pair", 69: "Pi cable 1", 70: "Pi cable 2"}
CORES = lambda w: sum(int(x) for x in w[6].split() if x.isdigit()) or 1 + sum(w[6].count(c) for c in ("+", ","))


def length(a, b):
    if a == b or (a, b) in (("BAT", "F1"), ("K1", "F14")):                               # F1 sits at the battery's own plug lead, F14 at K1
        return .1
    if b == "PAD":
        return 3.0
    return math.ceil((sum(abs(B[a][i] - B[b][i]) for i in (1, 2, 3)) * 1.25 + 100) / 50) * .05


# ---------------------------------------------------------------- drawing
SC, X0, Y0 = 3.55, 500, 252                                                          # pixels per mm; picture left = x -500, top = y 252
CW, CH, HEAD = 2520, 2200, 130
COL = {"red": "#c0392b", "black": "#222", "blue": "#1f5fa8", "green": "#1e7d3c", "orange": "#b9770e", "yellow": "#a88a00", "grey": "#666", "white": "#7f8c8d", "brown": "#7b4a1e", "violet": "#7d3c98", "pink": "#c2458a", "cable": "#444"}
G = 4                                                                                # routing grid, mm


def place(k):
    x, y = DRAW.get(k, B[k][1:3]); w, h = SIZE.get(k, B[k][4:6])
    return x, y, w, h


def draw(sheet, title, note):
    ws = [(i + 1, w) for i, w in enumerate(W) if w[0] == sheet and w in BUILT]
    used = {k for _, w in ws for k in (w[1], w[3])}
    boxes = {k: place(k) for k in B if place(k)[2] and k not in ("HL", "HLL", "HLR", "REAR", "S2", "CAM")}
    if sheet != 1: boxes = {k: v for k, v in boxes.items() if k in used or k not in ("D1", "F1", "FAN", "CL", "C5", "CJ", "F14", "PAD")}
    if sheet != 3: boxes = {k: v for k, v in boxes.items() if k in used or k not in ("IMU", "TL", "TR", "GPS", "LID")}
    if sheet != 2: boxes = {k: v for k, v in boxes.items() if k in used or k not in ("RAD", "LMP")}
    solid = {}
    for k, (x, y, w, h) in boxes.items():
        for i in range(math.ceil((x - w / 2) / G), int((x + w / 2) // G) + 1):
            for j in range(math.ceil((y - h / 2) / G), int((y + h / 2) // G) + 1):
                solid[i, j] = k
    groups = {}
    for n, w in ws:
        if w[1] != w[3]: groups.setdefault((w[1], w[3]) if (w[3], w[1]) not in groups else (w[3], w[1]), []).append((n, w))
    taken, lines = {}, []
    lo, hi = (int(-492 // G), int(-330 // G)), (int(200 // G), int(330 // G))
    for (a, b), g in sorted(groups.items(), key=lambda t: sum(abs(place(t[0][0])[i] - place(t[0][1])[i]) for i in (0, 1))):
        xa, ya = (round(v / G) for v in place(a)[:2]); goal = tuple(round(v / G) for v in place(b)[:2])
        best, q, seen = None, [(0, 0, (xa, ya), None, None)], {}
        n = 0
        while q:
            f, c, p, d, prev = heapq.heappop(q)
            if (p, d) in seen: continue
            seen[p, d] = prev
            if p == goal: best = (p, d); break
            for e in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                m = (p[0] + e[0], p[1] + e[1])
                if not (lo[0] <= m[0] <= hi[0] and lo[1] <= m[1] <= hi[1]) or (m, e) in seen: continue
                s = solid.get(m)
                k = 1 + (0 if s in (None, a, b) else 40) + (4 if d and e != d else 0)
                if s in (None, a, b):
                    for mm, dd in taken.get(m, ()):
                        k += 14 if (dd[0] == 0) == (e[0] == 0) else 2.5
                    if s is None and any(solid.get((m[0] + u, m[1] + v)) not in (None, a, b) for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1))): k += .8
                n += 1
                heapq.heappush(q, (c + k + abs(m[0] - goal[0]) + abs(m[1] - goal[1]), c + k, m, e, (p, d)))
        path = []; cur = best
        while cur: path.append(cur); cur = seen[cur]
        path = path[::-1]
        for p, d in path:
            if d: taken.setdefault(p, []).append(((a, b), d)); 
        for (p, _), (r, d) in zip(path, path[1:]): taken.setdefault(p, []).append(((a, b), d))
        lines.append((g, [p for p, _ in path], a, b))
    o = []
    X, Y = lambda x: (x + X0) * SC, lambda y: (Y0 - y) * SC + HEAD
    def text(x, y, s, sz=15, c="#222", a="middle", b=0):
        ss = s.split("\n")
        for i, t in enumerate(ss):
            o.append(f'<text x="{x:.0f}" y="{y + (i - (len(ss) - 1) / 2) * sz * 1.18 + sz * .35:.0f}" font-size="{sz}" fill="{c}" text-anchor="{a}"' + (' font-weight="700"' if b else "") + ">" + t.replace("&", "&amp;").replace("<", "&lt;") + "</text>")
    o.append(f'<rect x="{X(-440):.0f}" y="{Y(200):.0f}" width="{600 * SC:.0f}" height="{400 * SC:.0f}" fill="#f6f7f8" stroke="#c9ced3" stroke-width="3"/>')
    o.append(f'<rect x="{X(-425):.0f}" y="{Y(170):.0f}" width="{260 * SC:.0f}" height="{340 * SC:.0f}" fill="#fffaf0" stroke="#d8c79a" stroke-width="2" stroke-dasharray="10 7"/>')
    text(X(-290), Y(177), "lidded box", 17, "#a08a4a")
    for k, (x, y, w, h) in boxes.items():
        on = k in used
        under = k in ("LD", "RD")
        o.append(f'<rect x="{X(x - w / 2):.0f}" y="{Y(y + h / 2):.0f}" width="{w * SC:.0f}" height="{h * SC:.0f}" rx="5" fill="{"#fdf3e7" if on else "#fff"}" stroke="{"#333" if on else "#bbb"}" stroke-width="2"' + (' stroke-dasharray="8 5"' if under else "") + "/>")
    tags, segs = [], []
    for g, path, a, b in lines:
        pts = [path[0]] + [q for p, q, r in zip(path, path[1:], path[2:]) if (q[0] - p[0], q[1] - p[1]) != (r[0] - q[0], r[1] - q[1])] + [path[-1]]
        # cut the ends back to the boxes' edges
        out = [p for p in path if solid.get(p) not in (a, b)]
        c = COL.get(g[0][1][6].split()[0].split("/")[0].strip(","), "#444")
        xy = [(X(p[0] * G), Y(p[1] * G)) for p in pts]
        thick = max(2.5, {12: 7, 16: 5, 18: 4}.get(g[0][1][5], 3))
        def edge(k, first):
            x, y, w, h = boxes[k]; x0, x1, y0, y1 = X(x - w / 2), X(x + w / 2), Y(y + h / 2), Y(y - h / 2)
            s = xy if first else xy[::-1]
            while len(s) > 2 and x0 <= s[1][0] <= x1 and y0 <= s[1][1] <= y1: s.pop(0)
            (px, py), (qx, qy) = s[0], s[1]
            s[0] = (min(max(qx, x0), x1), py) if py == qy else (px, min(max(qy, y0), y1))
            return s if first else s[::-1]
        xy = edge(a, True); xy = edge(b, False)
        o.append('<polyline points="' + " ".join(f"{x:.0f},{y:.0f}" for x, y in xy) + f'" fill="none" stroke="#fff" stroke-width="{thick + 4}"/>')
        o.append('<polyline points="' + " ".join(f"{x:.0f},{y:.0f}" for x, y in xy) + f'" fill="none" stroke="{c}" stroke-width="{thick}" stroke-linejoin="round"/>')
        for x, y in (xy[0], xy[-1]): o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{thick / 2 + 3}" fill="{c}"/>')
        for p, q in zip(xy, xy[1:]): segs.append((p, q, id(g)))
        nums = [n for n, _ in g]
        s = ", ".join(str(x) for x in nums) if len(nums) < 3 or nums[-1] - nums[0] != len(nums) - 1 else f"{nums[0]}-{nums[-1]}"
        tags.append((s, xy, c, id(g)))
    rects = [(X(x - w / 2), Y(y + h / 2), X(x + w / 2), Y(y - h / 2)) for x, y, w, h in boxes.values()]
    worst = 0
    for s, xy, c, me in sorted(tags, key=lambda t: sum(abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in zip(t[1], t[1][1:]))):
        w, h, best = len(s) * 9 + 10, 21, None
        for p, q in zip(xy, xy[1:]):
            L_ = abs(p[0] - q[0]) + abs(p[1] - q[1])
            for t in range(1, max(2, int(L_ // 10))):
                u = t / max(2, int(L_ // 10)); x, y = p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u
                r = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                hit = lambda z: max(0, min(r[2], z[2]) - max(r[0], z[0])) * max(0, min(r[3], z[3]) - max(r[1], z[1]))
                cost = 20 * sum(hit(z) for z in rects) + sum(60 for m, n_, i in segs if i != me and hit((min(m[0], n_[0]) - 3, min(m[1], n_[1]) - 3, max(m[0], n_[0]) + 3, max(m[1], n_[1]) + 3)))
                if best is None or cost < best[0]: best = (cost, x, y, r)
        cost, x, y, r = best; worst = max(worst, cost); rects.append(r)
        o.append(f'<rect x="{r[0]:.0f}" y="{r[1]:.0f}" width="{w}" height="{h}" rx="4" fill="#fff" stroke="{c}" stroke-width="1.5"/>'); text(x, y, s, 15, c, b=1)
    for k, (x, y, w, h) in boxes.items():
        wide = max(len(t) for t in B[k][0].split("\n"))
        sz = max(11, min(20, w * SC / wide * 1.45, h * SC / (B[k][0].count("\n") + 1) * .75))
        text(X(x), Y(y), B[k][0], round(sz), "#222" if k in used else "#aaa", b=1)
    text(30, 40, title, 28, "#c0392b", "start", 1); text(30, 78, note, 17, "#666", "start")
    text(30, 104, "Seen from above, front of the cart to the right, left side up. Grey boxes have no wire on this sheet. The numbers are the wires in wire_list.csv. Dashed boxes are under the floor; masts, posts and panel are drawn beside their place.", 17, "#666", "start")
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CW} {CH}" width="{CW}" height="{CH}" font-family="Arial, Helvetica, sans-serif"><rect width="{CW}" height="{CH}" fill="#fff"/>' + "".join(o) + "</svg>"
    return svg, worst


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    total, mass = {}, 0
    with open(out / "wire_list.csv", "w", newline="") as f:
        c = csv.writer(f)
        c.writerow(["wire", "sheet", "what", "from", "terminal", "end at from", "to", "terminal", "end at to", "cable or sleeve", "gauge AWG", "colour", "wires side by side", "length m (measure first)", "fuse A"])
        for i, w in enumerate(W):
            sh, a, ta, b, tb, g, col, fu, ea, eb, what = w
            m = length(a, b); n = CORES(w) if g else 1
            if w not in BUILT:
                c.writerow([i + 1, sh, what, *[""] * 12])
                continue
            total[g] = total.get(g, 0) + m * n; mass += GRAMS[g] * m * n * (b != "PAD")           # the gamepad's cable is not on the cart
            nm = lambda k: B[k][0].split("\n")[0] if k in ("FB", "LD", "RD") else B[k][0].replace("\n", " ") + (" converter" if k in ("CJ", "C5", "CL") else "")
            c.writerow([i + 1, sh, what, nm(a), ta, ea, nm(b), tb, eb, CABLE.get(i + 1, ""), g or "ready-made cable", col, n, f"{m:.2f}", fu])
    print(len(BUILT), "wires and cables;", ", ".join(f"{g or 'ready-made'}{' AWG' if g else ''} {m:.1f} m" for g, m in sorted(total.items())), f"; about {mass / 1000:.2f} kg (typical weights)")
    for i, name, t, note in ((1, "layout_1_power", "Wiring 1 of 3: battery, motors, converters. DRAFT for the electrical team, not certified", "Red = plus, black = minus, blue and blue/white = motor leads, white and white/blue = brake resistors. Thick = 12 AWG."),
                             (2, "layout_2_stop_loop", "Wiring 2 of 3: stop loop and brakes. DRAFT for the electrical team, not certified", "Green = stop loop, orange = the chain that frees the RoboClaw, pink = 24 V, grey = the brakes' own minus, brown / violet = brake release button. Keep pink and grey away from every red wire. A label with several numbers is NOT one bundle: 58, 66, 84, 87 and 89 each have a sleeve or cable of their own (column in the list)."),
                             (3, "layout_3_signals", "Wiring 3 of 3: signal cables. DRAFT for the electrical team, not certified", "Keep these away from the motor leads; cross them at a right angle.")):
        svg, worst = draw(i, t, note); (out / f"{name}.svg").write_text(svg); print(name, "worst label overlap", round(worst))
