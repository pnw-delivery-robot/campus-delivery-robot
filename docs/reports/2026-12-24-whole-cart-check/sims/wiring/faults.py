"""Every single fault (open, short or stuck) of the drafted stop circuit, by logic only: conducting paths, ideal diodes, no voltages, no currents.
The Pi's part is the real code: cart_base/heartbeat.py and CoilWatch in cart_base/brake_watch.py, 20 times a second.

For each fault: (1) it comes while driving: what happens by itself? (2) then each of four stops is given on a fresh cart: button, radio stop, the
Pi hangs, the battery trips while the cart rolls; (3) the cause goes away for a minute: does it stay stopped? (4) a cold start with the fault: does the
start test name it? "Held" = both brakes clamped and no motor on a powered RoboClaw. A fault that is not held somewhere, or that nobody notices, and
that the start test does not name, must stand in FOUND_BY with the test that finds it, or the script fails.

Since the council's review (26 Dec) three more kinds of fault are in it, and for the first one being "found" is not enough:
  * one cause that takes two things at once: the button's head off its contact blocks, a relay stuck over with all its poles, a jammed S5;
  * two wires that touch (insulation rubbed through): each pair that lies in one bundle, as an element of kind "ins";
  * a wire or a board track thinner than the fuse in front of it allows (TRACKS and wire_list.py, at the end).
Every fault in MUST_HOLD has to end HELD when the stop button is pressed, whatever the start test says. With --round9 the script
checks the circuit as it was before the review: it must then FAIL (exit code 1); that is how we know the new checks bite.
It says what the design misses, not that it is safe. Water, loose strands and wrong assembly are not in it.

    python faults.py > faults.txt        # some minutes; add --no-pairs for the single faults only (half a minute); --round9 for the old circuit
"""
import itertools
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[5] / "cart_base"))
from cart_base.brake_watch import WITHOUT_DRIVERS, CoilWatch, Limits  # noqa: E402
from cart_base.heartbeat import Heartbeat, Seen  # noqa: E402

FIXED = "--round9" not in sys.argv                          # False: the circuit before the council's review, to show that the checks bite
# element: (node a, node b, kind). w wire or fuse; r a resistor too large to hold a relay in; nc opens when its stop is given; no closed while its
# relay's coil is on; d diode a -> b; mon the part of the E-stop's middle block that is closed only while the block sits on the button;
# held closed while S5 is held; ins two wires that normally do not touch
E = dict(F1=("BAT", "S", "w"), S1=("S", "BUS", "w"), F2=("BUS", "M", "w"), K1=("M", "RCB", "no"), D1=("RCB", "BUS", "d"),
         F6=("BUS", "L0", "w"), K6=("L0", "L1", "uv"), E1=("L1", "L1m", "nc"), MON=("L1m", "L2", "mon"), RAD=("L2", "L3", "nc"), K8a=("L3", "X8", "no"), K8b=("X8", "OK", "no"), D6=("OK", "P", "d"),
         R1=("P", "RCBb", "r"), F14=("RCBb", "RCB", "w"),
         GRN=("OK", "RUN", "btn"), K4a=("OK", "X4", "no"), K4b=("X4", "RUN", "no"), E2=("RET", "GND", "nc"),
         D13=("RUN", "K4p", "d"), D2=("RUN", "K2m", "d"), D24=("K2m", "K2p", "d"), D3=("RUN", "K3m", "d"), D25=("K3m", "K3p", "d"), D10=("RUN", "K9m", "d"), D11=("K9m", "K9p", "d"),
         K2b=("L0", "x", "no"), K3b=("x", "x2", "no"), K7=("x2", "K5i", "no"), D16=("K5i", "K5p", "d"),
         F11=("BUS", "B1", "w"), K9a=("B1", "B2", "no"), K9b=("B2", "CI", "no"), S5a=("L0", "K9p", "held"), S5b=("RET", "GND", "held"), CONV=("CI", "B24", "d"),
         K10a=("B24", "TL", "ncr"), K10b=("B24", "TR", "ncr"), INAL=("TL", "BL", "w"), INAR=("TR", "BR", "w"), D17=("RUN", "K10p", "d"),
         # the second brake relay K11: its contact joins the brakes' own minus (BM) to 0 V; its coil hangs on point OK, not on RUN
         K11a=("BM", "GND", "no"), D26=("OK", "K11p", "d"), S5c=("L0", "K11h", "held"), D27=("K11h", "K11p", "d"),
         # insulation between a relay's coil and its contact, or between two contacts: normally nothing there
         iK1=("M", "RUN", "ins"), iK2=("L0", "K2p", "ins"), iK4=("OK", "K4p", "ins"), iK9=("B1", "K9p", "ins"), iK10=("B24", "K10p", "ins"),
         # two wires that touch
         wBUS_CI=("BUS", "CI", "ins"), wBUS_B24=("BUS", "B24", "ins"), wBUS_BL=("BUS", "BL", "ins"), wL0_RUN=("L0", "RUN", "ins"), wL0_OK=("L0", "OK", "ins"), wL0_K9p=("L0", "K9p", "ins"),
         wL0_K11p=("L0", "K11p", "ins"), wRUN_K11p=("RUN", "K11p", "ins"), wBM_GND=("BM", "GND", "ins"), wE1=("L1", "L2", "ins"), wE2=("RET", "GND", "ins"), wCI_B24=("CI", "B24", "ins"))
COIL = dict(K1=("RUN", "RET"), K4=("K4p", "RET"), K2=("K2p", "RET"), K3=("K3p", "RET"), K5=("K5p", "GND"), K7=("B24", "BM"), K8=("L0", "GND"), K9=("K9p", "RET"), K10=("K10p", "GND"),
            K11=("K11p", "GND"), BRL=("BL", "BM"), BRR=("BR", "BM"))
ARM = {"K1": "K1", "K4a": "K4", "K4b": "K4", "K2b": "K2", "K3b": "K3", "K7": "K7", "K8a": "K8", "K8b": "K8", "K9a": "K9", "K9b": "K9", "K11a": "K11"}
if not FIXED:                                               # round 9: two plain blocks on the button, K9 alone in the brakes' feed, their minus straight on 0 V, B+ wire behind F2 only
    for k in ("MON", "F14", "K11a", "D26", "S5c", "D27", "wL0_K11p", "wRUN_K11p", "wBM_GND"):
        del E[k]
    E.update(E1=("L1", "L2", "nc"), R1=("P", "RCB", "r"))
    del COIL["K11"], ARM["K11a"]
    COIL.update(K7=("B24", "GND"), BRL=("BL", "GND"), BRR=("BR", "GND"))
# from each node, over which element the current can go on (DOWN) or come from (UP); True: only where the element conducts both ways
DOWN, UP = {}, {}
for name, (a, b, _) in E.items():
    for links, p, q, both in ((DOWN, a, b, False), (DOWN, b, a, True), (UP, b, a, False), (UP, a, b, True)):
        links.setdefault(p, []).append((name, q, both))
STEP, HOLD = 0.05, 0.45                                      # s: one turn of the Pi's loop; K8 lets go this long after the last pulse (heartbeat.txt)


class Cart:
    def __init__(self, drivers=False):
        self.f, self.drivers = {}, drivers                      # drivers: one DRV110 per brake, switched on by the Pi (option)
        self.on = dict.fromkeys(COIL, 0)
        self.bat = self.pi = 1
        self.rolling = self.pin = self.off = 0
        self.t, self.edge = 0.0, -9.0
        self.beat, self.coils, self.latched, self.want = Heartbeat(), CoilWatch(Limits() if drivers else WITHOUT_DRIVERS), "", 0
        self.o = {}

    def cond(self, n, given):
        kind, fl = E[n][2], self.f.get(n)
        if fl in ("open", "short"):
            return 0 if fl == "open" else 2
        if kind == "ins":
            return 0
        if kind == "mon":                                      # the block has come off the button, or the button's head has come off: it opens by itself
            return 0 if self.f.get("HEAD") == "off" else 2
        if kind == "ncr":                                      # K10, the brake test's relay: closed at rest
            return 0 if self.bridge("K10") else 2
        if n in ARM:
            return 2 if self.on[ARM[n]] or self.f.get(ARM[n]) == "stuck" else 0
        if kind == "nc":
            return 0 if n in given and self.f.get("HEAD") != "off" else 2
        if kind == "btn":
            return 2 if "green" in given else 0
        if kind == "held":
            return 2 if "release" in given else 0
        if kind == "uv":
            return 2 if self.bat else 0
        return {"w": 2, "r": 3, "d": 1}[kind]

    @staticmethod
    def reach(start, links, now, weak=False):
        """Every node with a path to one of `start`. now: what cond() says of each element at this moment; weak: through a large resistor too."""
        seen, todo = set(start), list(start)
        while todo:
            for n, q, both in links.get(todo.pop(), ()):
                c = now[n]
                if c > both and (c != 3 or weak) and q not in seen:      # 0 opens both ways, 1 conducts from a to b only
                    seen.add(q)
                    todo.append(q)
        return seen

    def bridge(self, k):
        return bool(self.on[k] or self.f.get(k) == "stuck")

    def back(self):
        """K11's second pole: it tells the Pi's "after" pin that K11 has not let go. Before the review there was no such contact."""
        m = self.f.get("K11m")
        return FIXED and m != "open" and (m == "short" or self.bridge("K11"))

    def settle(self, given):
        cut = self.off and self.f.get("Q3") != "open" or self.f.get("Q3") == "short"           # pin OFF, or its transistor
        beating = not cut and self.t - self.edge < HOLD or self.f.get("Q2") == "short" or self.f.get("R22") == "open"
        for _ in range(12):
            src = (["BAT"] if self.bat else []) + (["RCB"] if self.rolling and (self.bridge("K2") or self.bridge("K3")) else [])
            now = {n: self.cond(n, given) for n in E}            # every round again: the relays have moved
            hi, lo = self.reach(src, DOWN, now), self.reach(["GND"], UP, now)
            new = {k: int(a in hi and b in lo and self.f.get(k + " coil") != "open") for k, (a, b) in COIL.items()}
            new["K8"] = int(new["K8"] and beating and self.f.get("heartbeat board") != "dead" and self.f.get("TH1") != "open")
            new["K10"] = int(new["K10"] and self.f.get("Q4") == "short")        # the test itself is not in here
            if self.drivers:
                for k in ("BRL", "BRR"):
                    told = self.pi and self.want                     # its 10k to 0 V switches it off when the Pi's pin floats
                    new[k] = int(new[k] and (told or self.f.get(k + " driver") == "short") and self.f.get(k + " driver") != "dead")
            if new == self.on:
                break
            self.on = new
        else:
            raise RuntimeError(f"the relays do not come to rest with {self.f}")
        full = "RCB" in hi and "BUS" in hi and (self.cond("K1", ()) or self.f.get("D1") == "short")
        self.o = {"fed": bool(full), "motors": [self.bridge("K2"), self.bridge("K3")], "free": bool(self.on["K5"]), "clamped": 2 - self.on["BRL"] - self.on["BRR"],
                  "before": "L3" in hi, "ok": "OK" in hi, "after": "OK" in hi or "L3" in hi and self.back(), "bus": "BUS" in hi, "b": (13.0 if self.bat else 8.3) if full else 11.6 if "RCB" in self.reach(src, DOWN, now, weak=True) and not self.on["K5"] else 0.0}     # a motor's first 0.05 A pulls the pre-charge down

    def turn(self, given=()):
        """One turn of the Pi's loop, then the circuit."""
        self.settle(given)
        o = self.o
        if self.pi and o["bus"]:                                   # rolling motors may keep the Pi alive after the battery trips: 8.3 V at 0.60 m/s
            amps = tuple(0.0 if self.f.get("INA" + s) == "open" else (0.24 if self.drivers else 0.48) * self.on["BR" + s] for s in "LR")
            running = self.beat.state == "running"
            self.want = int(running)
            if running and o["ok"] and o["free"]:
                self.latched = self.latched or self.coils.update(self.t, (1, 1), amps) or ("no battery voltage at the RoboClaw" if o["b"] < 10 else "")
            pin = self.beat.update(self.t, not self.latched, Seen(o["before"], o["after"], o["b"], not o["free"], amps))
            self.off = self.beat.off
            if pin != self.pin:
                self.pin, self.edge = pin, self.t
        self.t += STEP

    def go(self, secs, given=()):
        drove = False
        for _ in range(round(secs / STEP)):
            self.turn(given)
            drove = drove or not self.held()
        return drove

    def held(self):
        return self.o["clamped"] == 2 and not (self.o["fed"] and any(self.o["motors"]))

    def start(self):
        """A person waits for the lamp, presses green once, and looks. True when it is ready to drive."""
        for _ in range(round(40 / STEP)):
            self.turn()
            if self.beat.state in ("press green", "fault"):
                break
        if self.beat.state != "press green":
            return False
        self.go(0.3, ("green",))
        self.go(1.5)
        return self.beat.state == "running"

    def say(self):
        return self.beat.reason or self.latched or ("the RoboClaw stays stopped" if not self.o["free"] else "")


def study(fault, drivers=False):
    r = {}
    for name in ("now", "button", "radio", "Pi hangs", "battery trips"):
        c = Cart(drivers)
        assert c.start(), c.say()
        c.f = fault
        if name == "now":
            c.go(4)
            r["now"], r["why"], r["clamped"], r["dead"] = c.held(), c.say(), c.o["clamped"], not c.o["fed"]
            continue
        if name == "Pi hangs":
            c.pi = 0
        if name == "battery trips":
            c.bat, c.rolling = 0, 1
        given = {"button": ("E1", "E2"), "radio": ("RAD",)}.get(name, ())
        c.go(4, given)
        r[name] = c.held()
        if name in ("button", "radio"):
            r[name + " again"] = c.go(60)                                 # let go; nobody presses green
    c = Cart(drivers)                                                         # S5 held at the white lamp: brakes open, but nothing may start
    assert c.start()
    c.go(4, ("E1", "E2"))
    c.go(0.05)
    for _ in range(800):
        c.turn()
        if c.beat.state == "press green":
            break
    c.f = fault
    c.go(2, ("release",))
    r["S5 starts it"] = bool(c.o["fed"] and any(c.o["motors"]))
    c.go(3)
    r["after S5"] = c.held()
    c = Cart(drivers)
    c.f = fault
    r["starts"], r["start says"] = c.start(), c.say()
    return r


ARMS = ("K1", "K2", "K3", "K4", "K7", "K8", "K9", "K10") + (("K11",) if FIXED else ())
S5_ALL = {k: "short" for k in ("S5a", "S5b", "S5c") if k in E}
FAULTS = [{n: x} for n in E for x in ("open", "short") if E[n][2] not in ("no", "ncr", "ins")] + [{n: "short"} for n in E if E[n][2] == "ins"] + [{k: "stuck"} for k in ARMS] \
    + [{n: x} for n in E if E[n][2] in ("no", "ncr") for x in ("open", "short") if n not in ARMS] + [{k + " coil": "open"} for k in COIL] \
    + [{"HEAD": "off"}, S5_ALL, {"Q2": "short"}, {"Q3": "short"}, {"Q3": "open"}, {"Q4": "short"}, {"Q4": "open"}, {"R22": "open"}, {"heartbeat board": "dead"}, {"TH1": "open"}, {"TH1": "short"}] \
    + ([{"S5a": "short", "S5b": "short"}, {"K11m": "open"}, {"K11m": "short"}] if FIXED else [])
DRIVER_FAULTS = [{k + " driver": x} for k in ("BRL", "BRR") for x in ("short", "dead")]
key_of = lambda f: ", ".join(f"{k} {v}" for k, v in f.items())
NAME = {"F1 short": "F1 bridged", "K6 short": "K6 stuck closed", "E1 short": "button contact 1 stuck closed", "E2 short": "button contact 2 stuck closed", "RAD short": "radio relay stuck closed",
        "GRN short": "green button stuck in", "GRN open": "green button dead", key_of(S5_ALL): "S5 jammed in, all its contacts", "S5a short, S5b short": "S5 contacts 1 and 2 stuck", "S5a short": "S5 contact 1 stuck", "S5b short": "S5 contact 2 stuck", "S5c short": "S5 contact 3 stuck",
        "iK1 short": "K1: coil touches its contact", "iK2 short": "K2: coil touches the interlock contact", "iK4 short": "K4: coil touches its contact", "iK9 short": "K9: coil touches its contact", "iK10 short": "K10: coil touches its contact",
        "K9 stuck": "K9 stuck over, both poles (or its test lever locked)", "K11 stuck": "K11 stuck over, both poles", "K2 stuck": "K2 stuck over (or its test lever locked)", "K3 stuck": "K3 stuck over (or its test lever locked)", "INAL open": "left coil's wire open", "INAR open": "right coil's wire open",
        "HEAD off": "BUTTON HEAD OFF its contact blocks: pressing moves nothing", "MON open": "E-stop middle block: its on-the-button contact open", "MON short": "E-stop middle block: its on-the-button contact stuck closed",
        "K11a open": "K11 contact open", "K11a short": "K11 contact welded, armature free", "K11m open": "K11's tell-back contact never closes", "K11m short": "K11's tell-back contact stuck closed",
        "TH1 open": "TH1 open: box over 50 C, or the switch broken", "TH1 short": "TH1 stuck closed", "F14 short": "F14 bridged",
        "wBUS_CI short": "WIRES TOUCH: a 12 V wire and the wire from K9 to the brakes' converter", "wBUS_B24 short": "WIRES TOUCH: a 12 V wire and the 24 V wire", "wBUS_BL short": "WIRES TOUCH: a 12 V wire and a brake coil's plus wire",
        "wL0_RUN short": "WIRES TOUCH: S5's feed and GREEN b (12 V onto RUN)", "wL0_OK short": "WIRES TOUCH: 12 V and GREEN a (round button, radio and K8)", "wL0_K9p short": "WIRES TOUCH: 12 V and K9's coil wire",
        "wL0_K11p short": "WIRES TOUCH: 12 V and K11's coil wire", "wRUN_K11p short": "WIRES TOUCH: K9's and K11's coil wires (RUN onto K11)", "wBM_GND short": "WIRES TOUCH: the brakes' minus and 0 V (round K11)",
        "wE1 short": "WIRES TOUCH: both cores of button contact 1 in the mast cable", "wE2 short": "WIRES TOUCH: both cores of button contact 2 in the mast cable", "wCI_B24 short": "WIRES TOUCH: the converter's 12 V and 24 V wires"}
DAILY, MONTHLY, LOOK = "daily", "monthly", "inspection"
EACH = (MONTHLY, "each contact alone")
FOUND_BY = {
    "RAD short": (DAILY, "press the radio stop"), "K2 stuck": (DAILY, "test 5, with S5 held"), "K3 stuck": (DAILY, "test 5, with S5 held"),
    "E1 short": EACH, "E2 short": EACH, "wE1 short": EACH, "wE2 short": EACH, "K7 stuck": (MONTHLY, "pull F11: the RoboClaw must report the stop"),
    "MON short": (MONTHLY, "unclip the middle block from the button, cart ready: the white lamp must go out"),
    "K6 short": (MONTHLY, "test 9, supply turned down"), "D1 open": (MONTHLY, "diode test"), "D6 short": (MONTHLY, "diode test"), "R1 short": (MONTHLY, "meter"),
    "S5a open": (DAILY, "S5 does not free the wheels; no danger"), "S5b open": (DAILY, "S5 does not free the wheels; no danger"), "S5c open": (DAILY, "S5 does not free the wheels; no danger"),
    "S5b short": (MONTHLY, "each contact alone: contact 2 no longer opens the coils' return"),
    "D26 short": (LOOK, "works as before; S5 held would then also light the white lamp"), "D27 open": (DAILY, "S5 does not free the wheels; no danger"), "D27 short": (LOOK, "works as before"),
    "iK2 short": (DAILY, "test 5, with the stop button pulled out again"), "iK10 short": (LOOK, "nothing changes: D17 keeps the 24 V off point RUN"),
    "K2b short": (MONTHLY, "pull K2 out of its socket: the RoboClaw must report the stop"), "K3b short": (MONTHLY, "pull K3 out of its socket: the RoboClaw must report the stop"),
    "K8a short": (LOOK, "the other pole still opens"), "K8b short": (LOOK, "the other pole still opens"), "K4a short": (LOOK, "the other pole still opens"), "K4b short": (LOOK, "the other pole still opens"),
    "K9a short": (MONTHLY, "meter across each pole of K9 at rest; the other pole and K11 still open"), "K9b short": (MONTHLY, "meter across each pole of K9 at rest; the other pole and K11 still open"),
    "K11a short": (MONTHLY, "cart off: meter from the brake board's terminal LEFT - to the 0 V bar must read open; K9 still opens"),
    "wBM_GND short": (MONTHLY, "cart off: meter from the brake board's terminal LEFT - to the 0 V bar must read open; K9 still opens"),
    "K11m open": (MONTHLY, "white lamp on, green not pressed: 12 V on terminal K11 BACK b; without it a stuck K11 would stay hidden"),
    "TH1 short": (MONTHLY, "warm TH1 with a hair dryer, cart ready: the white lamp must go out within a minute"),
    "wBUS_BL short": (LOOK, "a coil sensor is bridged; K9 and K11 still clamp the brakes"), "wCI_B24 short": (LOOK, "the converter is bridged: 12 V on the brakes, K7 keeps the RoboClaw stopped"),
    "F14 short": (LOOK, "works as before, but the thin B+ wire and track are unprotected"),
    "K10a short": ("start test of the brakes", "left coil keeps its current"), "K10b short": ("start test of the brakes", "right coil keeps its current"),
    "K10 coil open": ("start test of the brakes", "both coils keep their current"), "Q4 open": ("start test of the brakes", "both coils keep their current"), "D17 open": ("start test of the brakes", "both coils keep their current"),
    "BRL driver short": ("start test of the brakes", "one brake told off keeps its current (StartTest in brake_watch.py)"),
    "BRR driver short": ("start test of the brakes", "as the left one"),
}
# with the DRV110 option only: the drivers keep the coils off before the start, so the start test sees no coil current through a bridged K9
FOUND_BY.update(dict.fromkeys(("S5a short", "iK9 short", "K9 stuck", "S5a short, S5b short", "wL0_K9p short", "wBUS_CI short", "wBUS_B24 short"),
                              (MONTHLY, "with the DRV110 option only: test 7d by hand (bridge K9: the brake start test must refuse); K11 still opens")))
if not FIXED:                                                # round 9
    FOUND_BY.update(dict.fromkeys(("S5a short", "iK9 short", "K9 stuck", key_of(S5_ALL), "wL0_K9p short", "wBUS_CI short", "wBUS_B24 short"), (DAILY, "the amber lamp stays on after a stop")))
BRIDGED = ("F1", "S1", "F2", "F6", "F11", "D2", "D3", "D24", "D25", "D10", "D11", "D13", "D16", "D17", "CONV", "INAL", "INAR")
STOPS = ("button", "radio", "Pi hangs", "battery trips")
# One cause, two losses: for these the stop button must still hold the cart. A test that finds it later is not enough.
MUST_HOLD = ["HEAD off", "K9 stuck", "K11 stuck", "K1 stuck", "K4 stuck", "K8 stuck", "wBUS_CI short", "wBUS_B24 short", "wBUS_BL short", "wL0_RUN short", "wL0_OK short", "wL0_K9p short", "wL0_K11p short",
             "wRUN_K11p short", "wBM_GND short", "wCI_B24 short", "S5a short", "S5c short"]
# and these two must be named by the test before each start, each by itself
START_MUST_NAME = ["K9 stuck", "K11 stuck"]

# ---------------------------------------------------------------- a wire or a board track against the fuse in front of it
HERE = Path(__file__).resolve().parent
AMPS = {12: 41, 16: 22, 18: 16, 20: 11, 22: 7, 24: 3.5}      # a single wire in free air may carry this (usual table for chassis wiring; assumed)
LIMITED = "a resistor, the Pi's pin or a coil limits it"
# board: {net: fuse in front}. Nets not named are behind F6. A converter's own limit counts as a fuse.
BEHIND = {"control_board": {"RCB": ("F14", 1) if FIXED else ("F2", 20), **dict.fromkeys(("PULSE", "OFF", "SA", "SB", "B1", "B3", "C3", "GATE", "N1", "N2", "A", "S4", "SGND", "KB"), LIMITED)},
          "brake_board": {**dict.fromkeys(("B24", "BM", "CP", "TL", "TR", "BL", "BR", "KZ", "AMB", "ZERO"), ("24 V converter's limit", 3)), **dict.fromkeys(("SDA", "SCL", "V33", "TEST", "QB", "QC"), LIMITED)}}
F6 = ("F6", 3)


def track_amps(width_mm, rise=60.0):
    """IPC-2221 hand formula, outer layer, 35 um copper: the current that warms a track by `rise` kelvin."""
    return 0.048 * rise ** 0.44 * (width_mm / 0.0254 * 1.378) ** 0.725


def tracks():
    """[(board, net, narrowest track mm, fuse name, fuse A, track may carry A)] and the lines that fail."""
    rows, bad = [], []
    for board, behind in BEHIND.items():
        f = HERE / board / (board + ".kicad_pcb")
        if not f.exists():
            if FIXED:
                bad.append(f"{board}: no board file")
            continue
        width = {}
        for w, net in re.findall(r'\(segment\s+\(start [^)]*\)\s+\(end [^)]*\)\s+\(width ([\d.]+)\)\s+\(layer "[^"]*"\)\s+\(net (?:\d+ )?"([^"]*)"\)', f.read_text()):
            width[net] = min(float(w), width.get(net, 99))
        for net, w in sorted(width.items()):
            fuse = behind.get(net, F6)
            if fuse == LIMITED:
                continue
            ok = track_amps(w) >= fuse[1]
            rows.append((board, net, w, fuse[0], fuse[1], track_amps(w), ok))
            if not ok:
                bad.append(f"{board}, net {net}: a {w} mm track may carry {track_amps(w):.1f} A, but the fuse in front of it is {fuse[0]}, {fuse[1]} A")
    return rows, bad


def wires():
    """Every wire of wire_list.py against its fuse."""
    import wire_list
    bad, n = [], 0
    for i, w in enumerate(wire_list.W):
        g, m = w[5], re.match(r"F\d+ (\d+)", w[7])
        if g and m:
            n += 1
            if AMPS[g] < int(m.group(1)):
                bad.append(f"wire {i + 1} ({w[10]}): {g} AWG may carry {AMPS[g]} A, its fuse is {w[7]} A")
    return n, bad


def main():
    quick = "--no-pairs" in sys.argv
    bad = []
    print("The circuit after the council's review (26 Dec)." if FIXED else "THE CIRCUIT OF ROUND 9, before the council's review: this run must end with NOT COVERED.")
    for drivers in (False, True):
        print(f"\n=== {'WITH a DRV110 per brake (option)' if drivers else 'as drawn'} ===")
        print("fault | comes while driving | " + " | ".join(STOPS) + " | moves again without green? | S5 starts the motors? | found by")
        for f in [{}] + FAULTS + (DRIVER_FAULTS if drivers else []):
            key = key_of(f)
            r = study(f, drivers)
            again = [k[:-6] for k in r if k.endswith("again") and r[k] and r[k[:-6]]]
            clean = r["now"] and all(r[s] for s in STOPS) and not again and not r["S5 starts it"] and r["after S5"]
            by = "-" if clean or not f else "start test: " + r["start says"] if not r["starts"] else ": ".join(FOUND_BY[key]) if key in FOUND_BY else \
                LOOK + ": works as before, but a wire or part is unprotected" if list(f.values()) == ["short"] and list(f)[0] in BRIDGED else "NOTHING"
            now = f"stops, held{' (' + r['why'] + ')' if r['why'] else ''}" if r["now"] else "drives on, hidden" if f else "drives"
            if by == "NOTHING":
                bad.append(f"{'with DRV110, ' if drivers else ''}{NAME.get(key, key)}: no test finds it")
            if key in MUST_HOLD and not r["button"]:
                bad.append(f"{'with DRV110, ' if drivers else ''}{NAME.get(key, key)}: THE STOP BUTTON DOES NOT HOLD THE CART")
            if key in START_MUST_NAME and r["starts"] and not drivers:
                bad.append(f"{NAME.get(key, key)}: the test before the start does not find it")
            print(f"{NAME.get(key, key) or 'none'} | {now} | " + " | ".join("held" if r[s] else "NOT HELD" for s in STOPS) + f" | {'yes, for a moment, after ' + ', '.join(again) if again else 'no'} | {'YES' if r['S5 starts it'] else 'no'} | {by}")
    print("\nPairs after which the button does not hold the cart, though each alone does (as drawn, both there before the start):")
    single = {}
    for f in FAULTS:
        single[str(f)] = button(f)
    for a, b in ([] if quick else itertools.combinations(FAULTS, 2)):
        if not set(a) & set(b) and single[str(a)][0] and single[str(b)][0]:
            ok, starts, why = button({**a, **b})
            if not ok:
                print("  ", " + ".join(NAME.get(k, k) for k in (key_of(x) for x in (a, b))), "" if starts else f"  [but it does not start: {why or 'the loop does not close'}]")
    print("\nBoard tracks against the fuse in front of them (60 K warmer at the fuse's rating is the most we allow; hand formula):")
    rows, tbad = tracks()
    for board, net, w, fuse, fa, amps, ok in rows:
        if not ok or w < 1.0 or net in ("RCB", "B24", "BM"):
            print(f"   {board} | {net} | {w} mm | may carry {amps:.1f} A | {fuse} {fa} A | {'ok' if ok else 'TOO THIN'}")
    print(f"   {len(rows)} nets checked, {sum(not r[-1] for r in rows)} too thin; the 1.0 mm and wider ones that pass are not listed, except B+ (RCB) and the brakes' 24 V")
    n, wbad = wires()
    print(f"Wires against their fuses: {n} fused wires checked, {len(wbad)} too thin")
    bad += tbad + wbad
    if bad:
        print("\nNOT COVERED:", *bad, sep="\n  ")
        sys.exit(1)
    print("\nEvery single fault ends stopped and held, or has a test in the last column. Every fault with one cause and two losses is held by the stop button."
          "\nK9 and K11 are each found stuck by the test before the start. No wire or track is thinner than its fuse allows.")


def button(f):
    """(held after the button?, does the start test let it start?, what it says) with the fault there from the start test on."""
    c = Cart()
    assert c.start()
    c.f = f
    c.go(0.5)
    c.go(4, ("E1", "E2"))
    held = c.held()
    if held:
        return True, True, ""
    c = Cart()
    c.f = f
    return False, c.start(), c.say()


if __name__ == "__main__":
    main()
