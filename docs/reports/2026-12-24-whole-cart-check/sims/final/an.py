from ld import *
import numpy as np, collections
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
DANG = ("tipped", "rolls away", "not stopped", "sim error"); W = lambda k, n: "%.1f %% (%.1f-%.1f), %d of %d" % (100 * wilson(k, n)[0], 100 * wilson(k, n)[1], 100 * wilson(k, n)[2], k, n)
def summ(name, rows):
    n = len(rows); c = collections.Counter(r["result"] for r in rows); f = n - c["ok"]; dg = sum(c[k] for k in DANG)
    es = [r for r in rows if r["estopped"] == 1 and r["result"] == "ok"]; cr = sum(r["end_speed"] > .02 for r in es)
    print(f"{name}: failed {W(f, n)} | dangerous {W(dg, n)} | nuisance {W(f - dg, n)} | {dict(c)} | E-stop ok runs still creeping {cr}/{len(es)}, max tilt {max(r['tilt'] for r in rows)}")
y = load("data/yaw_?.csv"); cnt = collections.Counter(r["run"] for r in y); full = {k for k, v in cnt.items() if v == 4}; y = [r for r in y if r["run"] in full]
print("== Q1 yaw limit, draws:", len(full)); T = {t: {r["run"]: r for r in y if r["tag"] == t} for t in ("w0.4", "w0.6", "w0.8", "w1.0")}
allok = [k for k in full if all(T[t][k]["result"] == "ok" and T[t][k]["estopped"] == 0 for t in T)]
for t, d in T.items():
    rows = list(d.values()); summ(t, rows)
    tm = np.array([d[k]["t_end"] for k in allok]); tl = np.array([r["tail_max"] for r in rows]); t95 = np.array([r["tail_p95"] for r in rows]); wz = np.array([r["wz_max"] for r in rows])
    print(f"     trip time (ok in all, n={len(allok)}) median {np.median(tm):.1f} s mean {tm.mean():.1f}; tail sideways peak: median {np.median(tl):.2f}, 95th pct of runs {np.percentile(tl,95):.2f}, max {tl.max():.2f} m/s; within-run 95th pct median {np.median(t95):.2f}; yaw rate peak median {np.median(wz):.2f}; cmds limited {np.mean([r['lim_frac'] for r in rows]):.2f}")
    oth = [x for x in T if x != t]
for t in ("w0.6", "w0.8", "w1.0"): print("  paired vs 0.4:", t, "rescued", sum(T["w0.4"][k]["result"] != "ok" and T[t][k]["result"] == "ok" for k in full), "newly failed", sum(T["w0.4"][k]["result"] == "ok" and T[t][k]["result"] != "ok" for k in full))
print("== Q2"); fin = {r["run"]: r for r in y if r["tag"] == "w0.4"}; fin.update({r["run"]: r for r in load("data/w04_?.csv")}); fin.update({r["run"]: r for r in load("data/yaw_?.csv") if r["tag"] == "w0.4"})
q2 = load("data/q2_?.csv"); S = {r["run"]: r for r in q2 if r["tag"] == "shim_gps"}; O = {r["run"]: r for r in q2 if r["tag"] == "ops"}
summ("final (0.4)", list(fin.values())); summ("final, same draws as shim", [fin[k] for k in S if k in fin]); summ("shim+gps", list(S.values())); summ("shim+gps+rules", list(O.values()))
com = [k for k in S if k in fin and k in O]
print("paired n", len(com), "final->shim rescued", sum(fin[k]["result"] != "ok" and S[k]["result"] == "ok" for k in com), "new", sum(fin[k]["result"] == "ok" and S[k]["result"] != "ok" for k in com),
      "| shim->ops rescued", sum(S[k]["result"] != "ok" and O[k]["result"] == "ok" for k in com), "new", sum(S[k]["result"] == "ok" and O[k]["result"] != "ok" for k in com))
print("== Q3 causes"); 
def assoc(name, rows):
    bad = [r for r in rows if r["result"] != "ok"]; print(name, "failures", len(bad))
    for lab, fn in (("gust drawn", lambda r: r["q_gusty"] == 1), ("gust > 12 m/s", lambda r: r["q_gusty"] == 1 and r["q_gust"] > 12), ("nudge", lambda r: r["q_nudge"] == 1), ("GPS unfixed spell", lambda r: r["q_float"] == 1), ("slippery patch", lambda r: r["q_patch"] == 1),
                    ("caster >=3 mm off", lambda r: abs(r["q_cast_high"] + r["q_oos"]) >= .003), ("slope", lambda r: r["q_grade"] != 0), ("lip >= 10 mm", lambda r: r["q_lip_mm"] >= 10), ("wet", lambda r: r["q_mu_base"] < .6), ("one-sided lip", lambda r: r["q_one_sided"] == 1 and r["q_lip_mm"] > 0)):
        a = [r for r in rows if fn(r)]; b = [r for r in rows if not fn(r)]
        print(f"   {lab:20s} with: {100*sum(r['result']!='ok' for r in a)/max(1,len(a)):5.1f} % of {len(a):3d} | without: {100*sum(r['result']!='ok' for r in b)/max(1,len(b)):5.1f} % of {len(b)}")
    for r in bad:
        if r["result"] in DANG: print("   DANGEROUS", int(r["run"]), r["result"], "tilt", r["tilt"], "stop_dist", r["stop_dist"], "nudge", r["q_nudge"], round(r["q_nudge_f"]), "N at z", round(r["q_nudge_z"], 2), "gust", r["q_gusty"], round(r["q_gust"], 1), "grade", r["grade_real"], "estop", r["estopped"], "end_speed", r["end_speed"])
    print("   off-path speed when leaving: median", np.median([r["off_v"] for r in bad if r["result"] == "off path"] or [0]), " t_end median", np.median([r["t_end"] for r in bad] or [0]))
assoc("final", list(fin.values())); assoc("shim+gps", list(S.values())); assoc("ops", list(O.values()))
for nm, d in (("final", fin), ("ops", O)):
    es = [r for r in d.values() if r["estopped"] == 1]; sd = np.array([r["stop_dist"] for r in es if r["stop_dist"] == r["stop_dist"]]); dn = [r for r in es if r["grade_real"] < 0 and r["stop_dist"] == r["stop_dist"]]
    print(nm, "E-stop runs", len(es), "dist median %.2f p90 %.2f max %.2f" % (np.median(sd), np.percentile(sd, 90), sd.max()), "| downhill n", len(dn), "creeping>0.02:", sum(r["end_speed"] > .02 for r in dn), "end speed max %.3f" % max(r["end_speed"] for r in dn))
    st = np.array([r["stop_dist"] for r in d.values() if r["estopped"] == 0 and r["result"] in ("ok", "not stopped")]); print("   commanded stop dist max %.3f median %.3f" % (st.max(), np.median(st)))
print("== Q5 wheel fault fed with the monitor's command"); wf = load("data/wfcmd_?.csv"); summ("wfcmd", wf); summ("same draws, default", [fin[r["run"]] for r in wf if r["run"] in fin])
print("fault time median", np.median([r["fault_at"] for r in wf if r["tripped"] == 1] or [0]))
old = load("imperfect_mujoco/data/fix_?.csv"); ob = [r for r in old if r["tag"] == "base" and r["result"] == "ok" and r["estopped"] == 0]
print("trip time: round-2 fixed cart ok runs median", np.median([r["t_end"] for r in ob]), "| final ok", np.median([r["t_end"] for r in fin.values() if r["result"] == "ok" and r["estopped"] == 0]), "sat_frac final mean", np.mean([r["sat_frac"] for r in fin.values()]), "tq_rms>2.29:", np.mean([r["tq_rms"] > 2.29 for r in fin.values()]), "self-stops", sum(r["tripped"] for r in fin.values()), "wd pauses", sum(r["wd_stops"] > 0 for r in fin.values()))
# ---- size sweep figure
sz = load("data/size_?.csv"); runs = sorted({r["run"] for r in sz}); nmax = max(runs) + 1
od = [r for r in load("imperfect_mujoco/data/scale_?.csv") + load("imperfect_mujoco/data/main_?.csv") if r["run"] < nmax]
plt.rcParams.update({"font.size": 17, "axes.titlesize": 19, "axes.labelsize": 18, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(figsize=(11, 7)); X = [.5, 1, 1.5, 2, 3]; print("== Q4 size sweep, draws", len(runs))
for src, cart, col, lab, off in ((od, "drawn", "#c0392b", "Cart as first drawn (0.77 m/s)", (0, 12)), (od, "fixed", "#e6a117", "First fixed cart (0.55 m/s, turn limit 0.6)", (0, 12)), (sz, "final", "#1f77b4", "Final cart (monitor, turn limit 0.4)", (0, -24))):
    P = []
    for s in X:
        rows = [r for r in src if r["cart"] == cart and float(r["tag"]) == s]; k = sum(r["result"] != "ok" for r in rows); P.append(wilson(k, len(rows))); print("  ", cart, s, W(k, len(rows)), dict(collections.Counter(r["result"] for r in rows)))
    P = np.array(P) * 100; ax.plot(X, P[:, 0], "o-", color=col, lw=3.5, ms=11, label=lab); ax.fill_between(X, P[:, 1], P[:, 2], color=col, alpha=.15, lw=0)
    for xi, pi in zip(X, P[:, 0]): ax.annotate(f"{pi:.0f} %", (xi, pi), textcoords="offset points", xytext=off, ha="center", color=col, fontsize=15, fontweight="bold")
ax.axvline(1, color="0.5", ls="--", lw=1.5); ax.text(1.04, 3, "1 = the amount of\nimperfection we expect", color="0.3", fontsize=14)
ax.set_xticks(X); ax.set_xticklabels(["half", "as expected", "1.5 times", "twice", "three times"]); ax.set_xlabel("How imperfect the cart and the path are (everything at once)"); ax.set_ylabel("Trips that failed, out of 100"); ax.set_ylim(0, 108); ax.set_xlim(.35, 3.15)
ax.set_title(f"How much imperfection can the cart take?\n{len(runs)} identical simulated trips per point; shaded = 95 % range"); ax.legend(loc="lower right", frameon=False, fontsize=15); fig.tight_layout(); fig.savefig("fig_size_sweep.png", dpi=130)
