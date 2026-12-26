"""Tables from the run files. usage: analyse.py"""
from ld import *
import numpy as np, sys, json
from imp import KINDS
FAIL = ["off path", "self-stop", "stuck", "tipped", "not stopped", "rolls away", "sim error"]
def rate(rows, pred=lambda r: r["result"] != "ok"):
    k = sum(1 for r in rows if pred(r)); p, lo, hi = wilson(k, len(rows)); return f"{100*p:.0f} % ({100*lo:.0f}-{100*hi:.0f}), {k}/{len(rows)}"
out = {}
d = load("data/main_?.csv"); print("MAIN rows", len(d))
by = {c: {int(r["run"]): r for r in d if r["cart"] == c} for c in ("drawn", "fixed")}
runs = sorted(set(by["drawn"]) & set(by["fixed"])); print("paired draws", len(runs))
for c in ("drawn", "fixed"):
    rows = [by[c][i] for i in runs]; print(f" {c}: any failure {rate(rows)}")
    for f in FAIL: print(f"     {f:12s} {rate(rows, lambda r: r['result'] == f)}")
    ne = [r for r in rows if r["q_estop"] == 0]; es = [r for r in rows if r["q_estop"] == 1]
    print(f"   drive-and-stop runs: {rate(ne)};  E-stop-on-slope runs: {rate(es)}")
    ee = [r for r in es if r["estopped"] == 1]
    dn = [r for r in ee if r["q_grade"] < 0]; up = [r for r in ee if r["q_grade"] > 0]
    for nm, s in (("downhill", dn), ("uphill", up)):
        if s: print(f"     E-stop reached, {nm}: n {len(s)}, rolls away {rate(s, lambda r: r['result']=='rolls away')}, travel median {np.median([r['stop_dist'] for r in s]):.2f} m, 90th pct {np.percentile([r['stop_dist'] for r in s],90):.2f} m, still moving > 0.02 m/s after 5 s: {rate(s, lambda r: r['end_speed']>.02)}, median speed then {np.median([r['end_speed'] for r in s]):.3f}")
    st = [r["stop_dist"] for r in ne if r["result"] in ("ok", "not stopped")]
    if st: print(f"   commanded stop distance: median {np.median(st):.2f}, 95th pct {np.percentile(st,95):.2f}, max {max(st):.2f} m (pass line 0.6)")
    print(f"   motor torque rms median {np.median([r['tq_rms'] for r in rows]):.2f} N.m, share of runs above 2.29: {rate(rows, lambda r: r['tq_rms']>2.29)}; watchdog stops per run {np.mean([r['wd_stops'] for r in rows]):.2f}; lowest battery V median {np.median([r['v_min'] for r in rows]):.1f}")
a = sum(1 for i in runs if by["drawn"][i]["result"] != "ok" and by["fixed"][i]["result"] != "ok"); b = sum(1 for i in runs if by["drawn"][i]["result"] != "ok" and by["fixed"][i]["result"] == "ok")
c_ = sum(1 for i in runs if by["drawn"][i]["result"] == "ok" and by["fixed"][i]["result"] != "ok"); e = len(runs) - a - b - c_
print(f" paired: both fail {a}, only drawn fails {b}, only fixed fails {c_}, both ok {e}")
# what goes with failure of the fixed cart at size 1 (simple splits)
fx = [by["fixed"][i] for i in runs]
print(" fixed cart, failure rate by condition:")
for nm, pr in (("gust in run", lambda r: r["q_gusty"] == 1), ("no gust", lambda r: r["q_gusty"] == 0), ("GPS not fixed episode", lambda r: r["q_float"] == 1), ("GPS fixed", lambda r: r["q_float"] == 0),
               ("nudge", lambda r: r["q_nudge"] == 1), ("no nudge", lambda r: r["q_nudge"] == 0), ("lip >= 13 mm", lambda r: r["q_lip_mm"] >= 13), ("lip < 13 mm", lambda r: r["q_lip_mm"] < 13),
               ("one-sided lip", lambda r: r["q_one_sided"] == 1 and r["q_lip_mm"] > 0), ("slope", lambda r: r["q_grade"] != 0), ("flat", lambda r: r["q_grade"] == 0), ("uphill", lambda r: r["q_grade"] > 0), ("downhill", lambda r: r["q_grade"] < 0),
               ("biggest bump >= 15 mm", lambda r: r["q_bump_max"] >= 15), ("biggest bump < 15 mm", lambda r: r["q_bump_max"] < 15), ("comms gap in run", lambda r: r["q_burst"] == 1),
               ("no gust, GPS fixed", lambda r: r["q_gusty"] == 0 and r["q_float"] == 0), ("no gust, GPS fixed, no nudge", lambda r: r["q_gusty"] == 0 and r["q_float"] == 0 and r["q_nudge"] == 0)):
    s = [r for r in fx if pr(r)]; s2 = [by["drawn"][int(r["run"])] for r in s]; print(f"     {nm:30s} fixed {rate(s)}   drawn {rate(s2)}")
