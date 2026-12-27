"""The heartbeat circuit of wiring.md section 12, in small time steps. A hand model with simple diodes, NOT a bench test.

Does relay K8 stay in while the Pi pulses, how soon does it drop when the Pi stops, and what does each broken part do?

    Pi pin - R20 1k - Q1 (2N3904, emitter 0 V); R21 1k from 12 V to its collector; C20 + C21 (2.2 uF each, in series) to node A;
    D20 0 V -> A;  D21 A -> gate;  C22 1 uF and R22 130k from the gate to 0 V;  Q2 (gate threshold 1 to 2 V) switches K8's coil.

    python heartbeat.py > heartbeat.txt        # half a minute
"""
import random


def run(volts=12.8, c_pump=1.1e-6, c_hold=1e-6, r_gate=130e3, threshold=1.5, half=0.05, late=0.0, stays=0, fault="", start=1.5, stop=3.0, end=5.0):
    """The pin changes every `half` second (plus up to `late`) from `start` to `stop`, then stays at `stays`."""
    if fault == "R22 open":
        r_gate = 20e6                                   # only leakage is left
    if fault == "C22 open":
        c_hold = 5e-8                                   # the gate's own, rounded up to keep the steps stable
    if fault == "one of C20, C21 short":
        c_pump *= 2
    rng, dt = random.Random(1), 1e-5
    pump = gate = t = 0.0                               # volts on C20+C21, volts on the gate
    pin, nxt, beats, on, lowest, dropped, last = 0, start, 0, 0, 99.0, None, False
    while t < end:
        if start <= t < stop and t >= nxt:
            pin, nxt = 1 - pin, nxt + half + rng.uniform(0, late)
        if t >= stop:
            pin = stays
        src, ohm = (0.1, 100.0) if pin else (volts, 1000.0)
        if fault == "Q1 short":
            src, ohm = 0.1, 100.0
        if fault in ("Q1 open", "R20 open"):
            src, ohm = volts, 1000.0
        if fault == "R21 open" and not pin:
            src, ohm = 0.0, 1e9
        drop = 0.0 if fault == "D21 short" else 0.6
        a, i, to_gate = src - pump, 0.0, 0.0            # node A if no current flows
        if fault == "C20 or C21 open":
            pass
        elif fault == "both C20 and C21 short":
            to_gate = max(0.0, src - drop - gate) / ohm
        elif fault == "D20 short":
            i = a / ohm
        elif a > gate + drop and fault != "D21 open":
            i = to_gate = (a - gate - drop) / ohm
        elif a < -0.6 and fault != "D20 open":
            i = (a + 0.6) / ohm
        elif fault == "D21 short" and a < gate:
            i = to_gate = (a - gate) / ohm
        pump += i / c_pump * dt
        gate = min(12.0, max(-0.7, gate + (to_gate - gate / r_gate) / c_hold * dt))
        closed = (0.0 if fault == "C22 or gate short" else gate) > threshold
        closed = closed and fault not in ("Q2 open", "K8 coil open") or fault in ("Q2 short", "K8 contact stuck")
        if start + 0.8 < t < stop:
            beats, on, lowest = beats + 1, on + closed, min(lowest, gate)
        if t >= stop and not closed and dropped is None:
            dropped = t - stop
        last, t = closed, t + dt
    return {"closed while beating": on / beats, "lowest gate V": round(lowest, 1), "opens after s": None if dropped is None else round(dropped, 2), "closed at the end": last}


if __name__ == "__main__":
    print("normal", run())
    for volts in (10.5, 14.6):
        for threshold in (1.0, 2.0):
            print(f"battery {volts} V, gate threshold {threshold} V", run(volts=volts, threshold=threshold))
    print("quickest: small capacitors, 10.5 V, 2 V", run(volts=10.5, c_pump=0.88e-6, c_hold=0.8e-6, r_gate=123.5e3, threshold=2.0))
    print("slowest:  large capacitors, 14.6 V, 1 V", run(volts=14.6, c_pump=1.32e-6, c_hold=1.2e-6, r_gate=136.5e3, threshold=1.0))
    print("the Pi up to 0.08 s late each time", run(late=0.08))
    print("the Pi far too slow, 0.3 s each", run(half=0.3))
    print("\nbroken part | closed while beating | Pi stops, pin low: opens after, end | Pi stops, pin high: opens after, end")
    for f in ("", "Q1 short", "Q1 open", "R20 open", "R21 open", "C20 or C21 open", "one of C20, C21 short", "both C20 and C21 short", "D20 short", "D20 open", "D21 short", "D21 open",
              "C22 open", "C22 or gate short", "R22 open", "Q2 short", "Q2 open", "K8 contact stuck", "K8 coil open"):
        a, b = run(fault=f, stays=0), run(fault=f, stays=1)
        say = lambda r: f"{r['opens after s']} s, {'STILL CLOSED' if r['closed at the end'] else 'open'}"  # noqa: E731
        print(f"{f or 'none':23} | {a['closed while beating']:.0%} | {say(a)} | {say(b)}")
