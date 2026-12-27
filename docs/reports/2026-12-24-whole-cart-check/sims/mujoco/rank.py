"""Ranking of the kinds of imperfection: one at a time at 3x (oat), fitted (rnd), and leave-one-out on failed runs (loo)."""
from ld import *
import numpy as np, json
from scipy.optimize import minimize
from imp import KINDS
NAME = {"motor_weak": "motors unequal / weak", "backlash": "gearbox backlash", "friction": "gear, bearing, rolling friction", "delay": "command delay and jitter", "drops": "dropped messages, comms gaps",
        "battery": "low / cold battery, sag", "radius": "wheel size unequal, out of round", "toe": "wheels out of line", "caster_stick": "caster swivel sticks",
        "caster_wobble": "caster start angle, tilt, height", "caster_trail": "caster trail differs", "flex": "frame twist, out of square", "loose": "loose wheel (play)",
        "mass_com": "mass / centre of mass off", "cargo_shift": "cargo off centre, sliding", "encoder": "encoder noise, missed counts", "imu": "gyro drift, scale",
        "gps": "GPS drift, late, not fixed", "mount": "sensor mounts turned", "grip": "grip low / uneven", "bumps": "bumps under one wheel", "side_slope": "side slope, slope off",
        "wind": "wind and gusts", "nudge": "person nudges cart", "none": "(perfect cart)"}
res = {}
o = load("data/oat_?.csv")
if o:
    print("ONE AT A TIME at 3x, others perfect. n per cell:", len([r for r in o if r["tag"] == "none" and r["cart"] == "fixed"]))
    res["oat"] = {}
    for k in ["none"] + KINDS:
        row = {}
        for c in ("drawn", "fixed"):
            rows = [r for r in o if r["tag"] == k and r["cart"] == c]; f = sum(r["result"] != "ok" for r in rows); row[c] = (f, len(rows)); row[c + "_types"] = dict(collections.Counter(r["result"] for r in rows if r["result"] != "ok"))
        res["oat"][k] = row
    for k, row in sorted(res["oat"].items(), key=lambda kv: -kv[1]["fixed"][0]):
        print(f"  {NAME[k]:34s} fixed {row['fixed'][0]:2d}/{row['fixed'][1]} {row['fixed_types']}   drawn {row['drawn'][0]:2d}/{row['drawn'][1]}")
def fit(X, y, lam=1.0):
    Xb = np.c_[np.ones(len(X)), X]
    def nll(w):
        z = Xb @ w; return np.sum(np.logaddexp(0, z) - y * z) + lam * np.sum(w[1:] ** 2)
    def gr(w):
        z = Xb @ w; p = 1 / (1 + np.exp(-z)); g = Xb.T @ (p - y); g[1:] += 2 * lam * w[1:]; return g
    return minimize(nll, np.zeros(Xb.shape[1]), jac=gr, method="L-BFGS-B").x
def auc(s, y):
    o_ = np.argsort(s); r = np.empty(len(s)); r[o_] = np.arange(1, len(s) + 1); n1 = y.sum(); n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else float("nan")
r = load("data/rnd_?.csv")
if r:
    res["fit"] = {}
    for c in ("drawn", "fixed"):
        rows = [x for x in r if x["cart"] == c]; X = np.array([[x["s_" + k] for k in KINDS] for x in rows]); y = np.array([float(x["result"] != "ok") for x in rows])
        w = fit(X, y); rng = np.random.default_rng(1); B = []
        for _ in range(200):
            ix = rng.integers(0, len(y), len(y)); B.append(fit(X[ix], y[ix])[1:])
        B = np.array(B); lo, hi = np.percentile(B, [2.5, 97.5], axis=0)
        fo = np.arange(len(y)) % 5; sc = np.zeros(len(y))
        for f in range(5):
            wf = fit(X[fo != f], y[fo != f]); sc[fo == f] = np.c_[np.ones((fo == f).sum()), X[fo == f]] @ wf
        print(f"FITTED ({c}): n {len(y)}, failure rate {y.mean():.2f}, held-out AUC {auc(sc, y):.2f}. Odds of failure multiply by this for each +1 in size:")
        res["fit"][c] = {"auc": auc(sc, y), "n": len(y), "rate": y.mean(), "coef": {}}
        for j in np.argsort(-w[1:]):
            k = KINDS[j]; res["fit"][c]["coef"][k] = (float(np.exp(w[1 + j])), float(np.exp(lo[j])), float(np.exp(hi[j])))
            print(f"  {NAME[k]:34s} x{np.exp(w[1+j]):.2f} ({np.exp(lo[j]):.2f}-{np.exp(hi[j]):.2f})")
l = load("data/loo_?.csv")
if l:
    n = len(set(x["run"] for x in l)); print(f"LEAVE ONE OUT: {n} draws where the fixed cart failed at size 1; share rescued when one kind is made perfect:")
    res["loo"] = {"n": n, "rescued": {}}
    for k in KINDS:
        rows = [x for x in l if x["tag"] == k]; res["loo"]["rescued"][k] = (sum(x["result"] == "ok" for x in rows), len(rows))
    for k, v in sorted(res["loo"]["rescued"].items(), key=lambda kv: -kv[1][0]): print(f"  {NAME[k]:34s} {v[0]}/{v[1]}")
json.dump(res, open("rank.json", "w"), indent=1, default=float)
