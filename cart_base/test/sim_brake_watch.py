"""Many random carts, crude hand-made motor model (not MuJoCo). Spreads from docs/reports/2026-12-24-whole-cart-check/sims/imperfections.yaml; those marked (A) are guesses."""
import json, math, random, collections
from cart_base.brake_watch import DragWatch, StartTest
R, G = .096, 9.81
def tri(r, a, m, b): return r.triangular(a, b, m)
class Cart:
    def __init__(s, r, fault=None):
        s.r = r; s.kt = [tri(r, .85, 1.03, 1.10) for _ in 'lr']; s.ke = [tri(r, 1.21, 1.33, 1.47) for _ in 'lr']; s.ohm = [tri(r, 1.17, 1.3, 1.6) for _ in 'lr']
        s.drag = [tri(r, .2, .33, .7) + tri(r, .01, .03, .15) for _ in 'lr']; s.stick = [tri(r, 1.1, 1.5, 2.5) for _ in 'lr']
        s.tb = [2.0 * tri(r, .85, 1, 1.2) for _ in 'lr']                # brake torque spread (A)
        s.gain = [r.uniform(.9, 1.1) for _ in 'lr']; s.off = [r.uniform(-.1, .1) for _ in 'lr']   # current reading (A): the maker gives none here
        s.noise = r.uniform(.05, .2)                                       # A rms (A)
        s.play = [math.radians(tri(r, .5, 1.5, 4)) for _ in 'lr']; s.m = 21.1 + r.uniform(0, 5); s.crr = tri(r, .015, .025, .04)
        s.slope = r.uniform(-1, 1) / 12; s.ground = r.uniform(.1, 3.4)       # N.m each wheel resists at rest: casters askew (numbers.md)
        s.rub = [0., 0.]; s.coil_scale = [r.uniform(.95, 1.05) for _ in 'lr']; s.coil_open = [0, 0]; s.stuck_open = [0, 0]
        s.th, s.w, s.i, s.int = [0., 0.], [0., 0.], [0., 0.], [0., 0.]; s.b = [0., 0.]; s.preload = [0., 0.]
        k = r.randrange(2)
        if fault == "coil open": s.coil_open[k] = 1
        if fault == "rubs": s.rub[k] = r.uniform(.8, 2.0)
        if fault == "does not clamp": s.tb[k] = r.uniform(0, .3)
        if fault == "both do not clamp": s.tb = [r.uniform(0, .3), r.uniform(0, .3)]
        if fault == "weak": s.tb[k] = r.uniform(.3, 1.02)
        if fault == "coil stays on": s.stuck_open[k] = 1
    def coil(s, opened): return [0.0 if s.coil_open[i] else max(0, .24 * s.coil_scale[i] * (1 if (opened[i] or s.stuck_open[i]) else 0) + s.r.gauss(0, .004)) for i in (0, 1)]
    def step(s, cmd, dt, extra=(0., 0.), slope=None):
        mode, val, *opened = cmd; slope = s.slope if slope is None else slope; n = 10
        for _ in range(n):
            h = dt / n
            for i in (0, 1):
                if mode == "amps": s.i[i] += (val - s.i[i]) * min(1, h / .05); s.int[i] = 0
                else:
                    e = val / R - s.w[i]; s.int[i] = max(-6, min(6, s.int[i] + 12 * e * h)); want = max(-6, min(6, 2.0 * e + s.int[i])); s.i[i] += (want - s.i[i]) * min(1, h / .02)
                holds = not (opened[i] and not s.coil_open[i]) and not s.stuck_open[i]
                s.b[i] += ((s.tb[i] if holds else 0) - s.b[i]) * min(1, h / .04)      # clamps and frees in tens of ms
                load = s.m * G * (slope + 0) * R / 2 + extra[i]                              # N.m, against forward
                roll = s.m * G * s.crr * R / 2
                res = s.drag[i] + s.b[i] + s.rub[i] + roll
                if mode == "amps" and s.i[i] != 0: res += s.ground               # standing, casters askew
                tq = s.kt[i] * s.i[i] - load; J = .16
                if abs(s.w[i]) < 1e-3:
                    lim = res if mode != "amps" else res + s.drag[i] * (s.stick[i] - 1)
                    # the encoder sits on the motor: the play in the gears moves even when the wheel does not
                    if abs(tq) <= lim:
                        s.w[i] = 0; u = min(s.play[i], s.play[i] * abs(s.i[i]) / .35)
                        s.preload[i] = max(s.preload[i], u); continue
                    s.w[i] = math.copysign(1e-3, tq)
                dw = (tq - math.copysign(res, s.w[i])) / J * h
                s.w[i] = 0 if s.w[i] * (s.w[i] + dw) < 0 else s.w[i] + dw; s.th[i] += s.w[i] * h
    def amps(s): return [a * g + o + s.r.gauss(0, s.noise) for a, g, o in zip(s.i, s.gain, s.off)]
    def rad(s): return [a + b for a, b in zip(s.th, s.preload)]
def start(c, steps=None):
    T = StartTest(direction=-1 if c.slope > .02 else 1, steps=steps); cmd = ("amps", 0., 0, 0); t = 0
    while T.result is None:
        cmd = T.update(t, c.rad(), c.amps(), c.coil(cmd[2:])); c.step(cmd, .05); t += .05
    return T
def drive(c, usual, secs, rub_at=None):
    """20 Hz along a route: slopes, grass under one wheel, lips, casters swinging. Returns (time of alarm or None)."""
    D, r = DragWatch(usual), c.r; ev = [0., 0.]; until = 0; t = 0; slope = 0; i = [0., 0.]
    r.randrange(2)                                                     # nobody uses it; without it every later draw, and the numbers in the README, would differ
    while t < secs:
        if t >= until:
            ev = [0., 0.]; k = r.random(); until = t + r.uniform(1, 6)
            if k < .10: ev[r.randrange(2)] = c.m * G * .29 * r.uniform(.02, .075) * R      # one wheel on grass, seconds
            elif k < .20: ev[r.randrange(2)] = r.uniform(.5, 4); until = t + r.uniform(.1, .5)  # lip
            elif k < .30: x = r.uniform(.2, .77); ev = [x, -x]; until = t + r.uniform(.3, .8)      # casters come round after a turn
            slope = r.uniform(-1, 1) / 12 if r.random() < .2 else r.uniform(-.02, .02)
        rub = c.rub if rub_at is not None and t >= rub_at else (0, 0)
        for j in (0, 1): i[j] = (c.drag[j] + rub[j] + ev[j] + c.m * G * (c.crr + slope) * R / 2) / c.kt[j]
        a = [min(6, x) * g + o + r.gauss(0, c.noise) for x, g, o in zip(i, c.gain, c.off)]
        if D.update(t, a, (.5, .5), 0.): return t
        t += .05
    return None
if __name__ == "__main__":
    out = {}; N = 2000
    # one relay for both brakes (README): the push alone, then the push and the roll
    for label, steps in (("push only, wheels clamped", StartTest.STEPS[:3]), ("push and roll", StartTest.ONE_SWITCH)):
        for f in (None, "does not clamp", "both do not clamp", "weak"):
            found = 0; dist = 0
            for k in range(N): c = Cart(random.Random(f"one{f}{k}"), f); found += bool(start(c, steps).result); dist = max(dist, max(map(abs, c.th)) * R)
            print(f"ONE SWITCH, {label}: {f or 'healthy'}: stopped {100 * found / N:.1f}%, longest {dist:.2f} m"); out[f"one switch, {label}, {f}"] = found / N
    for f in (None, "coil open", "rubs", "does not clamp", "weak", "coil stays on"):
        n = collections.Counter(); dist = 0
        for k in range(N):
            c = Cart(random.Random(f"{f}{k}"), f); T = start(c); w = T.result or "passed"
            n[w.split(":")[0].split(",")[0].replace("left ", "").replace("right ", "").replace("only", "")] += 1; dist = max(dist, abs(c.th[0]) * R)
        out[f or "healthy"] = dict(n); print(f or "healthy", {k: f"{100*v/N:.1f}%" for k, v in n.most_common()}, f"longest {dist:.2f} m")
    al = 0; M = 400
    for k in range(M):
        c = Cart(random.Random(7 * 10**6 + k)); T = start(c); al += drive(c, T.usual, 428) is not None
    print("healthy trips of 428 s stopped by DragWatch:", al, "of", M); out["false_alarm_trips"] = [al, M]
    for lo, hi in ((.8, 1.2), (1.2, 1.6), (1.6, 2.0)):
        times = []
        for k in range(M):
            c = Cart(random.Random(9 * 10**6 + k)); T = start(c); u = T.usual; c.rub[k % 2] = c.r.uniform(lo, hi); a = drive(c, u, 80, 20); times.append(a if a is None else a - 20)
        g = sorted(x for x in times if x is not None and x >= 0); print(f"rub {lo}-{hi} N.m begins while driving: found in 60 s {len(g)/M:.1%}, median {g[len(g)//2] if g else None} s, 95% {g[int(.95*len(g))] if g else None}"); out[f"rub_{lo}_{hi}"] = [len(g) / M, g[len(g)//2] if g else None, g[int(.95*len(g))] if g else None]
    print(json.dumps(out, indent=1))
