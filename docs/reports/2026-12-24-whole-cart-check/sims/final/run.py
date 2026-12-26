"""usage: run.py <set> <first> <last> <out.csv> [seconds]   Resumable: rows already in the file are skipped.
sets: main (size 1) | scale (0..3) | oat (one kind at 3x, rest perfect) | rnd (each kind its own random size 0..3) |
      chk (size 1 at finer solver settings) | fix:<name> (trial changes on fresh draws)"""
import sys, csv, os, time, json
from imp import *
FIX = {  # trial changes to the FIXED cart, all software or settings
    "base": {},
    "fixflag": dict(use_fix_flag=True),                      # ignore GPS fixes flagged 'not fixed'
    "slowlip": dict(slow_lip=0.35),                           # slow to 0.35 m/s over a known lip
    "mon04": dict(mon=(0.20, 0.4)),                           # wheel-speed alarm waits 0.4 s
    "mon03_05": dict(mon=(0.30, 0.5)),
    "wmax1": dict(wmax=1.0),
    "v045": dict(v=0.45),
    "shim": dict(shim=0.25),                                 # casters shimmed level to about 1 mm
    "pivot": dict(pivot=(30., 4.0)),                         # rear caster beam on one centre bolt, +-4 deg stops
    "combo_s": dict(shim=0.25, use_fix_flag=True, wmax=1.0),
    "combo_p": dict(pivot=(30., 4.0), use_fix_flag=True, wmax=1.0),
    "combo": dict(use_fix_flag=True, mon=(0.30, 0.5), wmax=1.0),
    "combo2": dict(use_fix_flag=True, mon=(0.30, 0.5), wmax=1.0, v=0.45),
}
SCALES = (0, .5, 1.5, 2, 2.5, 3)
def flat(q):
    o = {k: v for k, v in q.items() if not isinstance(v, (list, tuple))}
    o["bump_max"] = max(h for _, _, h in q["bumps"]); o["n_bumps"] = len(q["bumps"]); o["mu_spread"] = max(q["mu_d"]); return o
def jobs(setn, a, b):
    if setn == "main":
        for i in range(a, b):
            for c in ("drawn", "fixed"): yield i, c, "1", {"all": 1.}, {}, {}
    elif setn == "scale":
        for i in range(a, b):
            for s in SCALES:
                for c in ("drawn", "fixed"): yield i, c, str(s), {"all": float(s)}, {}, {}
    elif setn == "oat":
        for i in range(a, b):
            for k in ["none"] + KINDS:
                for c in ("drawn", "fixed"): yield i, c, k, {"all": 0., k: 3.}, {}, {}
    elif setn == "rnd":
        for i in range(a, b):
            r = np.random.default_rng(900000 + i); sv = {k: float(r.uniform(0, 3)) for k in KINDS}
            for c in ("drawn", "fixed"): yield i, c, "rnd", sv, {}, {"sv": sv}
    elif setn == "chk":
        for i in range(a, b):
            for c in ("drawn", "fixed"):
                yield i, c, "fine", {"all": 1.}, dict(dt=.0005), {}
                yield i, c, "hard", {"all": 1.}, dict(shape="sphere", tc=.008, imp=".95 .99 .001"), {}
                yield i, c, "soft3", {"all": 1.}, dict(tc=.04), {}
    elif setn == "loo":      # fixed cart, size 1, one kind made perfect: which kind was to blame?
        import ld
        bad = sorted(int(r["run"]) for r in ld.load("data/main_?.csv") if r["cart"] == "fixed" and r["result"] != "ok")
        for i in bad[a:b]:
            for k in KINDS: yield i, "fixed", k, {"all": 1., k: 0.}, {}, {}
    elif setn == "yaw":      # final cart, four yaw limits, same fresh draws
        for i in range(a, b):
            for wl in (0.4, 0.6, 0.8, 1.0): yield i, "final", f"w{wl}", {"all": 1.}, dict(over=dict(wmax=wl)), {}
    elif setn == "w04":
        for i in range(a, b): yield i, "final", "w0.4", {"all": 1.}, dict(over=dict(wmax=0.4)), {}
    elif setn == "wfcmd":    # WheelFault fed with the monitor's command, as the README plans
        for i in range(a, b): yield i, "final", "wfcmd", {"all": 1.}, dict(over=dict(wf="cmd")), {}
    elif setn == "q2":       # same draws: casters shimmed within 0.5 mm + unfixed GPS ignored; the same with operating rules
        for i in range(a, b):
            yield i, "final", "shim_gps", {"all": 1.}, dict(over=dict(shim_mm=.5, use_fix_flag=True)), {}
            yield i, "final", "ops", {"all": 1.}, dict(over=dict(shim_mm=.5, use_fix_flag=True, ops=True)), {}
    elif setn == "size":     # final cart on round 2's own 120 draws
        for i in range(a, b):
            for s in (.5, 1, 1.5, 2, 3): yield i, "final", str(s), {"all": float(s)}, {}, {}
    elif setn.startswith("var:"):   # var:<json over>:<tag>
        _, js, tg = setn.split(":", 2) if False else (setn[:3], setn[4:setn.rindex("@")], setn[setn.rindex("@") + 1:])
        for i in range(a, b): yield i, "final", tg, {"all": 1.}, dict(over=json.loads(js)), {}
    elif setn.startswith("fix:"):
        for i in range(a, b):
            for n in setn[4:].split(","): yield i, "fixed", n, {"all": 1.}, dict(over=FIX[n]), {}
if __name__ == "__main__":
    setn, a, b, fn = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; lim = float(sys.argv[5]) if len(sys.argv) > 5 else 160; T0 = time.time()
    done = set()
    if os.path.exists(fn):
        for r in csv.DictReader(open(fn)): done.add((r["run"], r["cart"], r["tag"]))
    f = open(fn, "a"); w = None; n = 0
    for i, c, tag, sv, kw, extra in jobs(setn, a, b):
        if (str(i), c, tag) in done: continue
        if time.time() - T0 > lim: print("time up at draw", i, "rows", n); break
        q = draw(i); o = simulate(q, sv, c, **kw)
        row = dict(set=setn.split(":")[0], run=i, cart=c, tag=tag); row.update({k: (float(v) if not isinstance(v, str) else v) for k, v in o.items()})
        if setn == "rnd": row.update({"s_" + k: round(v, 3) for k, v in extra["sv"].items()})
        else: row.update({"q_" + k: (round(v, 5) if isinstance(v, float) else v) for k, v in flat(q).items() if k != "run"})
        if w is None:
            w = csv.DictWriter(f, fieldnames=list(row.keys()))
            if not done: w.writeheader()
        w.writerow(row); n += 1
        if n % 20 == 0: f.flush()
    else: print("finished", setn, a, b, "rows", n)
    f.close()
