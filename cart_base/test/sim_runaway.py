"""How far does the cart go when one motor gets full voltage? Hand model in small steps, two wheels that do not slip, SIMULATION ONLY.

Four phases: until WheelWatch sees it, the other wheel drives on; until the loop is open, the other wheel is held at zero; then K2/K3 put
1.5 ohm across both motors; C1 later both springs clamp. Printed: metres the faulty wheel rolls, and in brackets the straight-line
bound (both motors at full voltage, which no single fault does).

    PYTHONPATH=. python test/sim_runaway.py
"""
import math
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import gen_model  # noqa: E402 - found through the path above

CART = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
M = gen_model.mass_and_com(CART)[0] + CART["mass_budget"]["payload_max"]        # loaded kg, from the params (26.9 typed in until 26 Dec)
YAW_I, T, R = 2.5, CART["drivetrain"]["track_width"], CART["wheel"]["radius"]    # kg m2 (assumed), track, wheel radius
OHM, KE, KT, FRICTION, ROTOR = 1.30, 1.33, 1.03, 0.33, 0.05    # motor at the shaft; rotor inertia seen at the wheel, kg m2 (1e-5 x 71.2^2)
ROLL, G = 0.025, 9.81


def run(v0, seen, k8, c1, slope=0.0, volts=12.8, both=False, brakes=(2.0, 2.0), dt=0.0005):
    """slope > 0 = downhill. Returns (m of the faulty wheel, m of the cart's middle, turned deg, top wheel speed, hardest braking m/s2)."""
    v, t, s, mid, yaw, top, hardest = [v0, v0], 0.0, 0.0, 0.0, 0.0, v0, 0.0
    while t < 20 and (t < seen + k8 + c1 or max(map(abs, v)) > 1e-3):
        open_, clamp = t >= seen + k8, t >= seen + k8 + c1
        tq, hold = [], []
        for i in (0, 1):
            w = v[i] / R
            if open_:
                tq.append(-KT * KE * w / (OHM + 1.5))
            elif i == 0 or both:
                tq.append(KT * (volts - KE * w) / OHM)
            else:                                    # the healthy wheel: speed control, 6 A at most
                want = v0 if t < seen else 0.0
                tq.append(KT * max(-6.0, min(6.0, 60 * (want - v[i]))))
            tq[i] += M * G * slope * R / 2
            hold.append(FRICTION + M * G * ROLL * R / 2 + (brakes[i] if clamp else 0.0))
        # friction: against the motion; at rest it only holds
        f = [(q - math.copysign(h, x)) / R if abs(x) > 1e-3 else math.copysign(max(0.0, abs(q) - h), q) / R for q, h, x in zip(tq, hold, v)]
        m, j = M + 2 * ROTOR / R ** 2, YAW_I + ROTOR / R ** 2 * T ** 2 / 2
        a, b = (f[0] + f[1]) / m, (f[1] - f[0]) * T / 2 / j
        new = [v[0] + (a - b * T / 2) * dt, v[1] + (a + b * T / 2) * dt]
        new = [0.0 if x * y < 0 and abs(q) <= h else y for x, y, q, h in zip(v, new, tq, hold)]
        if open_:
            hardest = max(hardest, -(sum(new) - sum(v)) / 2 / dt)
        v = new
        s, mid, yaw, t = s + abs(v[0]) * dt, mid + abs(v[0] + v[1]) / 2 * dt, yaw + (v[1] - v[0]) / T * dt, t + dt
        top = max(top, abs(v[0]))
    return s, mid, abs(math.degrees(yaw)), top, hardest


RELAYS = 0.03                                       # K1, then K2 and K3, after K8 (wiring.md, section 4)
#        what                                    seen, K8 lets go, C1's delay. 0.15 s is the usual catch, 0.35 a slow one
CASES = [("pin left low, as before", 0.15, 0.42, 0.58), ("  slowest parts", 0.35, 0.79, 0.95),
         ("pin left HIGH, as the program does now", 0.15, 0.20, 0.58), ("  slowest parts", 0.35, 0.35, 0.95),
         ("extra pin on K8's gate (proposal)", 0.15, 0.02, 0.58), ("  slowest parts", 0.35, 0.02, 0.95),
         ("pin HIGH, C1 10 instead of 22 mF", 0.15, 0.20, 0.26), ("  slowest parts", 0.35, 0.35, 0.43)]

if __name__ == "__main__":
    for slope, where in ((0.0, "flat"), (1 / 12, "down 1:12")):
        for v0 in (0.55, 0.0):
            print(f"\n{where}, from {v0} m/s. m of the faulty wheel | m of the middle | turned | top wheel speed | straight-line bound, m | hardest braking there, m/s2")
            for name, seen, k8, c1 in CASES:
                times = seen, k8 + RELAYS, c1
                a, b = run(v0, *times, slope=slope), run(v0, *times, slope=slope, both=True)
                print(f"  {name:38} | {a[0]:.2f} | {a[1]:.2f} | {a[2]:3.0f} deg | {a[3]:.2f} | {b[0]:.2f} | {b[4]:.1f}")
    print("\nthe brake of the faulty wheel is dead as well, pin HIGH: m of the faulty wheel, m of the middle, turned")
    for slope, where in ((0.0, "flat"), (1 / 12, "down 1:12, after 20 s")):
        a = run(0.55, 0.15, 0.20 + RELAYS, 0.58, slope=slope, brakes=(0.0, 2.0))
        print(f"  {where}: {a[0]:.2f} | {a[1]:.2f} | {a[2]:.0f} deg")
