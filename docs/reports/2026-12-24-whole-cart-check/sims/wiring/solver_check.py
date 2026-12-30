"""Does the quick circuit solver of faults.py give, after every step, what the slow one gave that it replaced on 30 Dec?

    python solver_check.py               # some of the faults, in three circuits side by side. check_all.py runs this one
    python solver_check.py --all         # every single fault: some minutes

The table that faults.py prints can't answer that: a wrong solver can print the same table. So both solvers work on the same cart, and all its relays and
everything it reports are compared after each step. Then wrong solvers are planted, and each of them has to be caught: otherwise this check has no teeth."""
import random
import subprocess
import sys
from pathlib import Path

import faults as F

CIRCUITS = {"as drawn": [], "with a DRV110 per brake": ["--drivers"], "round 9": ["--round9"]}
ALWAYS = ["", "HEAD off", "K9 stuck", "K2 stuck", "Q3 short", "D1 short", "R1 open"]               # "": nothing is broken
BY_LOT = 6                                                   # more faults, and as many pairs of faults, always the same ones


class Differs(Exception):
    pass


class Both(F.Cart):
    """A cart that lets both solvers settle from the same state, and stops at the first difference. What is called slow_ is the solver as it
    was until 30 Dec, which asks for every element's state again and again. It is the yardstick: leave it as it is."""
    compared = 0

    def slow_cond(self, n, given):
        kind, fl = F.E[n][2], self.f.get(n)
        if fl in ("open", "short"):
            return 0 if fl == "open" else 2
        if kind == "ins":
            return 0
        if kind == "mon":
            return 0 if self.f.get("HEAD") == "off" else 2
        if kind == "ncr":
            return 0 if self.bridge("K10") else 2
        if n in F.ARM:
            return 2 if self.on[F.ARM[n]] or self.f.get(F.ARM[n]) == "stuck" else 0
        return {"w": 2, "r": 3, "d": 1, "nc": 0 if n in given and self.f.get("HEAD") != "off" else 2, "btn": 2 if "green" in given else 0, "uv": 2 if self.bat else 0,
                "held": 2 if "release" in given else 0}[kind]

    def slow_reach(self, start, given, down, weak=False):
        seen, go = set(start), True
        while go:
            go = False
            for n, (a, b, _) in F.E.items():
                c = self.slow_cond(n, given)
                if c == 0 or c == 3 and not weak:
                    continue
                for p, q in [(a, b)] + [(b, a)] * (c > 1):
                    p, q = (p, q) if down else (q, p)
                    if p in seen and q not in seen:
                        seen.add(q)
                        go = True
        return seen

    def slow_settle(self, given):
        cut = self.off and self.f.get("Q3") != "open" or self.f.get("Q3") == "short"
        beating = not cut and self.t - self.edge < F.HOLD or self.f.get("Q2") == "short" or self.f.get("R22") == "open"
        for _ in range(12):
            src = (["BAT"] if self.bat else []) + (["RCB"] if self.rolling and (self.bridge("K2") or self.bridge("K3")) else [])
            hi, lo = self.slow_reach(src, given, True), self.slow_reach(["GND"], given, False)
            new = {k: int(a in hi and b in lo and self.f.get(k + " coil") != "open") for k, (a, b) in F.COIL.items()}
            new["K8"] = int(new["K8"] and beating and self.f.get("heartbeat board") != "dead" and self.f.get("TH1") != "open")
            new["K10"] = int(new["K10"] and self.f.get("Q4") == "short")
            if self.drivers:
                for k in ("BRL", "BRR"):
                    told = self.pi and self.want
                    new[k] = int(new[k] and (told or self.f.get(k + " driver") == "short") and self.f.get(k + " driver") != "dead")
            if new == self.on:
                break
            self.on = new
        full = "RCB" in hi and "BUS" in hi and (self.slow_cond("K1", ()) or self.f.get("D1") == "short")
        self.o = {"fed": bool(full), "motors": [self.bridge("K2"), self.bridge("K3")], "free": bool(self.on["K5"]), "clamped": 2 - self.on["BRL"] - self.on["BRR"],
                  "before": "L3" in hi, "ok": "OK" in hi, "after": "OK" in hi or "L3" in hi and self.back(), "bus": "BUS" in hi,
                  "b": (13.0 if self.bat else 8.3) if full else 11.6 if "RCB" in self.slow_reach(src, given, True, True) and not self.on["K5"] else 0.0}

    def settle(self, given):
        before = dict(self.on)
        self.slow_settle(given)
        slow, self.on = (self.on, self.o), before
        super().settle(given)
        Both.compared += 1
        if (self.on, self.o) != slow:
            raise Differs(f"with {self.f or 'no fault'} and {given or 'nothing'} pressed the quick solver says {self.on, self.o}, the slow one {slow}")


# ---------------------------------------------------------------- wrong solvers, each a mistake that is easy to make
class GivesUp(Both):
    """Stops after two rounds, whether the relays are at rest or not."""
    def cond(self, n, given):
        self.rounds = (self.t, self.rounds[1] + 1) if self.__dict__.get("rounds", (None, 0))[0] == self.t else (self.t, 1)
        if self.rounds[1] <= 2 * len(F.E):
            self.last = {**self.__dict__.get("last", {}), n: super().cond(n, given)}
        return self.last[n]


def keeps_states(*by):
    """Works out an element's state once and keeps it, by a key that leaves something out."""
    class Wrong(Both):
        def cond(self, n, given):
            now = {"relays": tuple(self.on.values()), "buttons": given, "battery": self.bat, "time": self.t}
            kept = self.__dict__.setdefault("kept", {})
            key = (n, str(self.f), *(now[k] for k in by))
            if key not in kept:
                kept[key] = super().cond(n, given)
            return kept[key]
    return Wrong


class SourceOnce(Both):
    """Asks only once per step where the current comes from: a rolling motor feeds in as soon as K2 or K3 closes."""
    def reach(self, start, links, now, weak=False):
        if links is F.DOWN:
            if self.__dict__.get("asked") != self.t:
                self.asked, self.source = self.t, start
            start = self.source
        return super().reach(start, links, now, weak)


class DiodesBothWays(Both):
    def reach(self, start, links, now, weak=False):
        return super().reach(start, links, {n: 2 if c == 1 else c for n, c in now.items()}, weak)


class NoResistor(Both):
    def reach(self, start, links, now, weak=False):
        return super().reach(start, links, now)


WRONG = {"states kept, the battery forgotten": keeps_states("relays", "buttons"), "states kept, the buttons forgotten": keeps_states("relays", "battery"),
         "states kept, the relays forgotten": keeps_states("buttons", "battery"), "states worked out once per step": keeps_states("time"), "gives up after two rounds": GivesUp,
         "the sources looked up once per step": SourceOnce, "diodes conduct both ways": DiodesBothWays, "the large resistor left out": NoResistor}


def drive(cart, faults, drivers):
    """Every situation of faults.py's study() with each of these faults: how many comparisons."""
    F.Cart, Both.compared = cart, 0                          # study() makes its carts from F.Cart
    for f in faults:
        F.study(f, drivers)
    return Both.compared


def one_circuit(everything, drivers):
    plain = [{}, *F.FAULTS, *(F.DRIVER_FAULTS if drivers else [])]
    some = [f for f in plain if F.key_of(f) in ALWAYS]
    rest = [f for f in plain if f not in some]
    lot = random.Random(30)
    faults = some + (rest if everything else lot.sample(rest, BY_LOT))
    pairs = [{**a, **b} for a, b in (lot.sample(F.FAULTS, 2) for _ in range(60 if everything else BY_LOT)) if not set(a) & set(b)]
    n = drive(Both, faults + pairs, drivers)
    through = []
    for name, wrong in WRONG.items():
        try:
            drive(wrong, some, drivers)
            through.append(name)
        except Differs:
            pass
    print(f"{len(faults)} faults and {len(pairs)} pairs, {n:,} steps the same; {len(WRONG) - len(through)} of {len(WRONG)} wrong solvers caught" + "".join(f"; NOT CAUGHT: {x}" for x in through))
    return not through


def main():
    if "--one" in sys.argv:
        try:
            sys.exit(0 if one_circuit("--all" in sys.argv, "--drivers" in sys.argv) else 1)
        except Differs as e:
            print("THE SOLVERS DIFFER", e)
            sys.exit(1)
    more = ["--all"] if "--all" in sys.argv else []
    runs = {k: subprocess.Popen([sys.executable, Path(__file__).name, "--one", *a, *more], cwd=Path(__file__).parent, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for k, a in CIRCUITS.items()}
    bad = 0
    for name, p in runs.items():
        print(f"{name}: {p.communicate()[0].strip()}")
        bad += p.returncode != 0
    print("QUICK AND SLOW SOLVER AGREE" if not bad else f"{bad} CIRCUIT(S) WITH A FAULT")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
