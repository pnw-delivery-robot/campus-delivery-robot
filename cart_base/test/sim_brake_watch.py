"""Many random carts, crude hand-made motor model (not MuJoCo): does DragWatch see a brake that rubs? Whether a brake holds: braked_cart.py.
Spreads from docs/reports/2026-12-24-whole-cart-check/sims/imperfections.yaml; those marked (A) are guesses."""
import random

from cart_base.brake_watch import DragWatch
R, G = .096, 9.81
def tri(r, a, m, b): return r.triangular(a, b, m)
class Cart:
    def __init__(s, r):
        s.r = r; s.kt = [tri(r, .85, 1.03, 1.10) for _ in 'lr']
        s.drag = [tri(r, .2, .33, .7) + tri(r, .01, .03, .15) for _ in 'lr']; s.rub = [0., 0.]
        s.gain = [r.uniform(.9, 1.1) for _ in 'lr']; s.off = [r.uniform(-.1, .1) for _ in 'lr']   # current reading (A): the maker gives none here
        s.noise = r.uniform(.05, .2)                                       # A rms (A)
        s.m = 21.1 + r.uniform(0, 5); s.crr = tri(r, .015, .025, .04)
    def usual(s):
        """A between the motors on a flat, free way. Nobody measures it yet: a first drive has to"""
        a = [d / k * g + o for d, k, g, o in zip(s.drag, s.kt, s.gain, s.off)]
        return a[0] - a[1]
def drive(c, usual, secs, rub_at=None):
    """20 Hz along a route: slopes, grass under one wheel, lips, casters swinging. Returns (time of alarm or None)."""
    D, r = DragWatch(usual), c.r; ev = [0., 0.]; until = 0; t = 0; slope = 0; i = [0., 0.]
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
    al, M = 0, 400
    for k in range(M):
        c = Cart(random.Random(7 * 10**6 + k)); al += drive(c, c.usual(), 428) is not None
    print("healthy trips of 428 s stopped by DragWatch:", al, "of", M)
    for lo, hi in ((.8, 1.2), (1.2, 1.6), (1.6, 2.0)):
        times = []
        for k in range(M):
            c = Cart(random.Random(9 * 10**6 + k)); u = c.usual(); c.rub[k % 2] = c.r.uniform(lo, hi); a = drive(c, u, 80, 20); times.append(a if a is None else a - 20)
        g = sorted(x for x in times if x is not None and x >= 0)
        print(f"rub {lo}-{hi} N.m begins while driving: found in 60 s {len(g)/M:.1%}, median {g[len(g)//2] if g else None} s, 95% {g[int(.95*len(g))] if g else None}")
