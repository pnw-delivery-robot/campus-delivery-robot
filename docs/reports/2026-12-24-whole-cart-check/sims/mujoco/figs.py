"""Three figures for beginners and the combined CSV."""
from ld import *
import numpy as np, json, csv, glob
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from rank import NAME, KINDS
plt.rcParams.update({"font.size": 15, "axes.titlesize": 17, "axes.labelsize": 16, "axes.spines.top": False, "axes.spines.right": False})
CD, CF, CX = "#c0392b", "#1f77b4", "#2e8b57"
# ---- figure 1: failure against size
d = load("data/scale_?.csv") + [r for r in load("data/main_?.csv") if r["run"] < 120]
S = ["0", "0.5", "1", "1.5", "2", "2.5", "3"]; fig, ax = plt.subplots(figsize=(10, 6.2))
for c, col, lab in (("drawn", CD, "cart as drawn (0.77 m/s, no brake on E-stop)"), ("fixed", CF, "fixed cart from the brief (0.55 m/s)")):
    P = []
    for s in S:
        rows = [r for r in d if r["cart"] == c and r["tag"] == s]; P.append(wilson(sum(r["result"] != "ok" for r in rows), len(rows)))
    P = np.array(P) * 100; x = [float(s) for s in S]
    ax.plot(x, P[:, 0], "o-", color=col, lw=3, ms=9, label=lab); ax.fill_between(x, P[:, 1], P[:, 2], color=col, alpha=.18, lw=0)
    for xi, pi in zip(x, P[:, 0]): ax.annotate(f"{pi:.0f}", (xi, pi), textcoords="offset points", xytext=(-4, 10) if c == "drawn" else (14, -18), ha="center", color=col, fontsize=13)
ax.axvline(1, color="0.5", ls="--", lw=1.5); ax.text(.97, 92, "size 1 = the ranges\nreviewers expect", color="0.35", fontsize=13, ha="right")
ax.set_xlabel("Size of every imperfection at once\n(0 = perfect cart, 1 = as expected, 3 = three times worse)"); ax.set_ylabel("Runs that failed, %"); ax.set_ylim(0, 105); ax.set_xlim(-.1, 3.1)
ax.set_title("How much imperfection does the cart survive?\n120 identical random draws per point, band = 95 % range"); ax.legend(loc="lower right", frameon=False, bbox_to_anchor=(1.0, .08)); fig.tight_layout(); fig.savefig("fig1_failure_vs_size.png", dpi=130); plt.close(fig)
# ---- figure 2: which kinds matter (fixed cart)
R = json.load(open("rank.json")); oat = R["oat"]; fit = R["fit"]["fixed"]["coef"]
order = sorted(KINDS, key=lambda k: (oat[k]["fixed"][0], fit[k][0]))
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 9), sharey=True, gridspec_kw=dict(wspace=.06)); y = np.arange(len(order))
n = oat[order[0]]["fixed"][1]
a1.barh(y, [100 * oat[k]["fixed"][0] / n for k in order], color=CF); a1.set_yticks(y); a1.set_yticklabels([NAME[k] for k in order], fontsize=13)
a1.set_xlabel("Runs failed, %"); a1.set_title(f"One kind alone at 3x size,\neverything else perfect ({n} runs each)", fontsize=15)
v = np.array([fit[k] for k in order]); a2.errorbar(v[:, 0], y, xerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], fmt="o", color=CF, ms=8, lw=2, capsize=3); a2.axvline(1, color="0.5", ls="--")
a2.set_xlabel("Odds of failure multiply by this\nfor each +1 in size (1 = no effect)"); a2.set_title("Fitted from 500 runs where every kind\nhad its own random size (0 to 3)", fontsize=15)
fig.suptitle("Fixed cart: which imperfections matter most", fontsize=19, y=.985); fig.subplots_adjust(left=.27, right=.98, top=.88, bottom=.11); fig.savefig("fig2_which_matter.png", dpi=130); plt.close(fig)
# ---- figure 3: what goes wrong, drawn vs fixed vs fixed + cheap changes
m = load("data/main_?.csv"); fx = load("data/fix_?.csv"); cnt = collections.Counter(r["run"] for r in fx); nv = len(set(r["tag"] for r in fx)); full = {k for k, v in cnt.items() if v == nv}
bars = [("As drawn\n(1,500 runs)", [r for r in m if r["cart"] == "drawn"]), ("Fixed cart\n(same 1,500 draws)", [r for r in m if r["cart"] == "fixed"]),
        ("Fixed cart,\nfresh draws", [r for r in fx if r["tag"] == "base" and r["run"] in full]), ("+ casters shimmed level,\nignore unfixed GPS,\nturn limit 1.0 rad/s", [r for r in fx if r["tag"] == "combo_s" and r["run"] in full])]
types = [("off path", "left the path by > 0.5 m", "#e67e22"), ("rolls away", "rolled > 1 m after E-stop", "#8e44ad"), ("stuck", "stuck", "#7f8c8d"), ("self-stop", "stopped itself (alarm)", "#f1c40f"), ("tipped", "tipped over", "#2c3e50"), ("not stopped", "did not stop in 0.6 m", "#16a085")]
fig, ax = plt.subplots(figsize=(11.5, 6.5)); bot = np.zeros(len(bars))
for t, lab, col in types:
    h = np.array([100 * sum(r["result"] == t for r in rows) / max(1, len(rows)) for _, rows in bars])
    if h.max() > 0: ax.bar(range(len(bars)), h, bottom=bot, color=col, label=lab, width=.62); bot += h
for i, (nm, rows) in enumerate(bars): ax.text(i, bot[i] + 1.5, f"{bot[i]:.0f} % failed\n(n = {len(rows)})", ha="center", fontsize=14)
ax.set_xticks(range(len(bars))); ax.set_xticklabels([b[0] for b in bars], fontsize=13); ax.set_ylabel("Runs that failed, %"); ax.set_ylim(0, 105)
ax.set_title("What goes wrong, with every imperfection at size 1"); ax.legend(frameon=False, loc="upper right", fontsize=13); fig.tight_layout(); fig.savefig("fig3_what_goes_wrong.png", dpi=130); plt.close(fig)
# ---- one CSV of every run
rows = []
for fn in sorted(glob.glob("data/*.csv")): rows += list(csv.DictReader(open(fn)))
keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
w = csv.DictWriter(open("runs.csv", "w"), fieldnames=keys); w.writeheader(); w.writerows(rows); print("runs.csv rows", len(rows), collections.Counter(r["set"] for r in rows))
