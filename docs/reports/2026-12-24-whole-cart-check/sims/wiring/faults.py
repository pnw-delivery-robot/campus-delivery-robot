"""Every single fault (open, short or stuck) of the drafted stop circuit, by logic only: conducting paths, ideal diodes, no voltages, no currents.
The Pi's part is the real code: cart_base/heartbeat.py and CoilWatch in cart_base/brake_watch.py, 20 times a second.

For each fault: (1) it comes while driving: what happens by itself? (2) then each of four stops is given on a fresh cart: button, radio stop, the
Pi hangs, the battery trips while the cart rolls; (3) the cause goes away for a minute: does it stay stopped? (4) a cold start with the fault: does the
start test name it? "Held" = both brakes clamped and no motor on a powered RoboClaw. A fault that is not held somewhere, or that nobody notices, and
that the start test does not name, must stand in FOUND_BY with the test that finds it, or the script fails.
It says what the design misses, not that it is safe. Water, loose strands and wrong assembly are not in it.

    python faults.py > faults.txt        # about a minute
"""
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[5] / "cart_base"))
from cart_base.brake_watch import WITHOUT_DRIVERS, CoilWatch, Limits  # noqa: E402
from cart_base.heartbeat import Heartbeat, Seen  # noqa: E402

# element: (node a, node b, kind). w wire or fuse; r a resistor too large to hold a relay in; nc opens when its stop is given; no closed while its
# relay's coil is on; d diode a -> b
E = dict(F1=("BAT", "S", "w"), S1=("S", "BUS", "w"), F2=("BUS", "M", "w"), K1=("M", "RCB", "no"), D1=("RCB", "BUS", "d"),
         F6=("BUS", "L0", "w"), K6=("L0", "L1", "uv"), E1=("L1", "L2", "nc"), RAD=("L2", "L3", "nc"), K8=("L3", "OK", "no"), D6=("OK", "P", "d"), R1=("P", "RCB", "r"),
         GRN=("OK", "RUN", "btn"), K4=("OK", "RUN", "no"), D2=("RUN", "K2p", "d"), D3=("RUN", "K3p", "d"), E2=("RET", "GND", "nc"),
         K2b=("L0", "x", "no"), K3b=("x", "x2", "no"), K7=("x2", "K5p", "no"), K5w=("K5p", "K5c", "w"),
         F11=("RUN", "S5r", "w"), S5=("S5r", "CI", "rest"), F12=("BUS", "S5h", "w"), S5held=("S5h", "CI", "held"), CONV=("CI", "B24", "d"),
         INAL=("B24", "BL", "w"), INAR=("B24", "BR", "w"))
COIL = dict(K1=("RUN", "RET"), K4=("RUN", "RET"), K2=("K2p", "RET"), K3=("K3p", "RET"), K5=("K5c", "GND"), K7=("B24", "GND"), K8=("L0", "GND"),
            BRL=("BL", "GND"), BRR=("BR", "GND"))
ARM = {"K1": "K1", "K4": "K4", "K2b": "K2", "K3b": "K3", "K7": "K7", "K8": "K8"}
STEP, HOLD = 0.05, 0.45                                      # s: one turn of the Pi's loop; K8 lets go this long after the last pulse (heartbeat.txt)


class Cart:
    def __init__(self, drivers=False):
        self.f, self.drivers = {}, drivers                      # drivers: one DRV110 per brake, switched on by the Pi (option)
        self.on = dict.fromkeys(COIL, 0)
        self.bat = self.pi = 1
        self.rolling = self.pin = 0
        self.t, self.edge = 0.0, -9.0
        self.beat, self.coils, self.latched, self.want = Heartbeat(), CoilWatch(Limits() if drivers else WITHOUT_DRIVERS), "", 0
        self.o = {}

    def cond(self, n, given):
        kind, fl = E[n][2], self.f.get(n)
        if fl in ("open", "short"):
            return 0 if fl == "open" else 2
        if n in ARM:
            return 2 if self.on[ARM[n]] or self.f.get(ARM[n]) == "stuck" else 0
        return {"w": 2, "r": 3, "d": 1, "nc": 0 if n in given else 2, "btn": 2 if "green" in given else 0, "uv": 2 if self.bat else 0,
                "rest": 0 if "release" in given else 2, "held": 2 if "release" in given else 0}[kind]

    def reach(self, start, given, down, weak=False):
        seen, go = set(start), True
        while go:
            go = False
            for n, (a, b, _) in E.items():
                c = self.cond(n, given)
                if c == 0 or c == 3 and not weak:
                    continue
                for p, q in [(a, b)] + [(b, a)] * (c > 1):
                    p, q = (p, q) if down else (q, p)
                    if p in seen and q not in seen:
                        seen.add(q)
                        go = True
        return seen

    def bridge(self, k):
        return bool(self.on[k] or self.f.get(k) == "stuck")

    def settle(self, given):
        beating = self.t - self.edge < HOLD or self.f.get("Q2") == "short" or self.f.get("R22") == "open"
        for _ in range(12):
            src = (["BAT"] if self.bat else []) + (["RCB"] if self.rolling and (self.bridge("K2") or self.bridge("K3")) else [])
            hi, lo = self.reach(src, given, True), self.reach(["GND"], given, False)
            new = {k: int(a in hi and b in lo and self.f.get(k + " coil") != "open") for k, (a, b) in COIL.items()}
            new["K8"] = int(new["K8"] and beating and self.f.get("heartbeat board") != "dead")
            if self.drivers:
                for k in ("BRL", "BRR"):
                    told = self.pi and self.want                     # its 10k to 0 V switches it off when the Pi's pin floats
                    new[k] = int(new[k] and (told or self.f.get(k + " driver") == "short") and self.f.get(k + " driver") != "dead")
            if new == self.on:
                break
            self.on = new
        full = "RCB" in hi and "BUS" in hi and (self.cond("K1", ()) or self.f.get("D1") == "short")
        self.o = {"fed": bool(full), "motors": [self.bridge("K2"), self.bridge("K3")], "free": bool(self.on["K5"]), "clamped": 2 - self.on["BRL"] - self.on["BRR"],
                  "before": "L3" in hi, "ok": "OK" in hi, "bus": "BUS" in hi, "b": (13.0 if self.bat else 8.3) if full else 11.6 if "RCB" in self.reach(src, given, True, True) and not self.on["K5"] else 0.0}     # a motor's first 0.05 A pulls the pre-charge down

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
            pin = self.beat.update(self.t, not self.latched, Seen(o["before"], o["ok"], o["b"], not o["free"], amps))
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
    c = Cart(drivers)
    c.f = fault
    r["starts"], r["start says"] = c.start(), c.say()
    return r


FAULTS = [{n: x} for n in E for x in ("open", "short") if n not in ("K1", "K4", "K2b", "K3b", "K7", "K8", "S5", "S5held")] + [{k: "stuck"} for k in ("K1", "K2", "K3", "K4", "K7", "K8")] \
    + [{k + " coil": "open"} for k in COIL] + [{"K2b": "open"}, {"K3b": "open"}, {"S5": "open", "S5held": "short"}, {"S5": "open"}, {"Q2": "short"}, {"R22": "open"}, {"heartbeat board": "dead"}]
DRIVER_FAULTS = [{k + " driver": x} for k in ("BRL", "BRR") for x in ("short", "dead")]
NAME = {"F1 short": "F1 bridged", "K6 short": "K6 stuck closed", "E1 short": "button contact 1 stuck closed", "E2 short": "button contact 2 stuck closed", "RAD short": "radio relay stuck closed",
        "GRN short": "green button stuck in", "GRN open": "green button dead", "S5 open, S5held short": "S5 stuck in 'held'", "INAL open": "left coil's wire open", "INAR open": "right coil's wire open"}
DAILY, MONTHLY, LOOK = "daily", "monthly", "inspection"
FOUND_BY = {
    "RAD short": (DAILY, "press the radio stop"), "K2 stuck": (DAILY, "test 5, with S5 held"), "K3 stuck": (DAILY, "test 5, with S5 held"),
    "E1 short": (MONTHLY, "each contact alone"), "E2 short": (MONTHLY, "each contact alone"), "K7 stuck": (MONTHLY, "pull F11: the RoboClaw must report the stop"),
    "K6 short": (MONTHLY, "test 9, supply turned down"), "D1 open": (MONTHLY, "diode test"), "D6 short": (MONTHLY, "diode test"), "R1 short": (MONTHLY, "meter"),
    "S5 open, S5held short": (DAILY, "amber lamp stays on after a stop"),
    "F12 open": (DAILY, "S5 does not free the wheels; no danger"),
    "BRL driver short": ("start test of the brakes", "one brake told off keeps its current (StartTest in brake_watch.py)"),
    "BRR driver short": ("start test of the brakes", "as the left one"),
}
BRIDGED = ("F1", "S1", "F2", "F6", "F11", "F12", "K5w", "D2", "D3", "CONV", "INAL", "INAR")
STOPS = ("button", "radio", "Pi hangs", "battery trips")


def main():
    bad = []
    for drivers in (False, True):
        print(f"\n=== {'WITH a DRV110 per brake (option)' if drivers else 'as drawn'} ===")
        print("fault | comes while driving | " + " | ".join(STOPS) + " | moves again without green? | found by")
        for f in [{}] + FAULTS + (DRIVER_FAULTS if drivers else []):
            key = ", ".join(f"{k} {v}" for k, v in f.items())
            r = study(f, drivers)
            again = [k[:-6] for k in r if k.endswith("again") and r[k] and r[k[:-6]]]
            clean = r["now"] and all(r[s] for s in STOPS) and not again
            by = "-" if clean or not f else "start test: " + r["start says"] if not r["starts"] else ": ".join(FOUND_BY[key]) if key in FOUND_BY else \
                LOOK + ": works as before, but a wire or part is unprotected" if list(f.values()) == ["short"] and list(f)[0] in BRIDGED else "NOTHING"
            now = f"stops, held{' (' + r['why'] + ')' if r['why'] else ''}" if r["now"] else "drives on, hidden" if f else "drives"
            if by == "NOTHING":
                bad.append((drivers, key, r))
            print(f"{NAME.get(key, key) or 'none'} | {now} | " + " | ".join("held" if r[s] else "NOT HELD" for s in STOPS) + f" | {'yes, for a moment, after ' + ', '.join(again) if again else 'no'} | {by}")
    print("\nPairs after which the button does not hold the cart, though each alone does (as drawn, both there before the start):")
    single = {}
    for f in FAULTS:
        single[str(f)] = button(f)
    for a, b in itertools.combinations(FAULTS, 2):
        if not set(a) & set(b) and single[str(a)][0] and single[str(b)][0]:
            ok, starts, why = button({**a, **b})
            if not ok:
                print("  ", " + ".join(NAME.get(k, k) for k in (", ".join(f"{k} {v}" for k, v in x.items()) for x in (a, b))), "" if starts else f"  [but it does not start: {why}]")
    if bad:
        print("\nNOT COVERED:", *bad, sep="\n  ")
        sys.exit(1)
    print("\nEvery single fault ends stopped and held, or has a test in the last column.")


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
