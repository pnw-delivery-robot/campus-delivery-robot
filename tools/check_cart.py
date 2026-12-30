#!/usr/bin/env python3
"""ONE command after any change to the cart: every check there is, one table, an error code when anything fails.

    python tools/check_cart.py            # everything: about 5 minutes. Needs the `cad` tool (uv tool install cad)
    python tools/check_cart.py --quick    # without the CAD model and the circuit boards' rule check: no `cad` needed, about 2.5 minutes. CI runs this one
    python tools/check_cart.py --list     # names of the checks;  --only "power budget"  runs those whose name contains the words

Needs pyyaml and pytest. What a line says: PASS; BELOW AIM = it holds, but not with the margin asked for: a person should look; SKIP = not run here, which is
NOT a pass; FAIL. Exit code 1 on any FAIL, and in the full run also on any SKIP.

It compares the drawing, the lists and the sums with each other. Nothing here was measured on a real cart, and a full PASS does not make the cart safe.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WIRING = ROOT / "docs/reports/2026-12-24-whole-cart-check/sims/wiring"
PARTS = ROOT / "docs/reports/2026-12-24-cad-sensor-mounts/make/parts.csv"
CART_JSON = ROOT / "unity/com.pnw.campus-sim/Campus/cart.json"
PY = sys.executable
PASS, AIM, SKIP, FAIL = "PASS", "BELOW AIM", "SKIP", "FAIL"
NEAR = 2.0                   # mm a box on the wiring drawing may stand from its place in the CAD
# the wiring drawing's box -> its line in params/components.yaml, layout
SAME = {"BAT": "battery", "F1": "fuse_f1", "FB": "fuse_disconnect", "K1": "estop_contactor", "D1": "d1", "RC": "roboclaw", "K2": "relay_k2", "K3": "relay_k3", "K9": "relay_k9", "K12": "relay_k12",
        "K6": "relay_k6", "CB": "board_control", "BB": "board_brake", "CJ": "dcdc", "JET": "jetson", "C24": "dcdc_24v", "C5": "dcdc_5v", "PI": "pi5", "CL": "dcdc_l2", "RAD": "radio_stop", "GPS": "gnss"}
# ready-made cables of the wire list -> the words of their line in parts.csv
CABLES = {("PI", "RC"): r"Pi to RoboClaw", ("PI", "LID"): r"2D LiDAR's adapter", ("PI", "GPS"): r"Pi to the GPS board", ("PI", "JET"): r"Pi to Jetson", ("PI", "L2"): r"Ethernet lead of the 3D LiDAR",
          ("PI", "PAD"): r"for the gamepad"}


def run(cmd, cwd=ROOT, limit=1500):
    try:
        p = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, timeout=limit, check=False)
    except subprocess.TimeoutExpired:
        return 1, f"stopped after {limit} s"
    return p.returncode, p.stdout + p.stderr


def last(out, word=None):
    lines = [x.strip() for x in out.splitlines() if x.strip()]
    hit = [x for x in lines if word and word in x]
    return (hit or lines or ["no output"])[-1][:230]


def cad(quick):
    if quick:
        return SKIP, "left out by --quick"
    if not shutil.which("cad"):
        return SKIP, "the cad tool is not installed: the drawing is NOT checked"
    run(["cad", "server", "start"])
    code, out = run(["cad", "run", "src/check_all.py"], ROOT / "cad")
    return (PASS, last(out, "check_all:")) if code == 0 else (FAIL, last(out, "FAILED") + " (cd cad && cad run src/check_all.py says where)")


def wiring(quick):
    code, out = run([PY, WIRING / "check_all.py", *(["--no-boards"] if quick else [])])
    bad = [x for x in out.splitlines() if x.startswith(("FAIL", "SKIP"))]
    if code:
        return FAIL, (bad or [last(out)])[0][:230]
    if bad and not quick:
        return SKIP, bad[0][:230]
    return PASS, last(out, "WIRING CHECKS") + (" Without the boards' rule check" if quick else "")


def designators(text):
    """'D2 to D6, D8 and D10' -> {D2, D3, D4, D5, D6, D8, D10}."""
    out = set(re.findall(r"\b(?:MOV|TH|[A-Z])\d+\b", text))
    for a, lo, b, hi in re.findall(r"\b([A-Z])(\d+) to ([A-Z])(\d+)\b", text):
        if a == b:
            out |= {f"{a}{i}" for i in range(int(lo), int(hi) + 1)}
    return out


def wire_list():
    """The wire list's module, from the folder of the wiring drawing."""
    spec = importlib.util.spec_from_file_location("wire_list", WIRING / "wire_list.py")
    if spec is None or spec.loader is None:
        raise ImportError(f"no wire_list.py in {WIRING}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def place_faults(layout, kinds, boxes):
    """1. Every box of the layout stands at the same place on both drawings, and is as big."""
    faults = [f"{k} is in the CAD's layout but has no box in wire_list.py" for k in layout if k not in SAME.values()]
    for box, key in SAME.items():
        at, part = layout[key]["at"], kinds[layout[key].get("part", key)]
        size = part["size"][:2][::-1] if layout[key].get("rot90") else part["size"][:2]
        _, x, y, _, sx, sy = boxes[box]
        if max(abs(x - at[0]), abs(y - at[1])) > NEAR:
            faults.append(f"{box}: the wiring has it at ({x}, {y}), the CAD at ({at[0]}, {at[1]})")
        if max(abs(sx - size[0]), abs(sy - size[1])) > NEAR:
            faults.append(f"{box}: the wiring draws it {sx} x {sy}, the CAD {size[0]} x {size[1]}")
    return faults


def board_faults(rows, kinds):
    """2. The two circuit boards: the size, and every part on them is on the list."""
    faults, listed = [], {d for r in rows for d in designators(r["what"])}
    for name, key in (("brake board", "board_brake"), ("control board", "board_control")):
        w, h = (f"{v:g}" for v in kinds[key]["size"][:2])
        if not any(r["what"].startswith(name) and f"{w} x {h}" in r["what"] for r in rows):
            faults.append(f"parts.csv has no {name} of {w} x {h}")
        text = (WIRING / name.replace(" ", "_") / f"{name.replace(' ', '_')}.kicad_pcb").read_text()
        # H, J and U are holes and plugs; U1 and U2 are the two INA260 boards
        faults += [f"{d} is on the {name} but in no line of parts.csv" for d in sorted(set(re.findall(r'property "Reference" "([^"]+)"', text)))
                   if d[0] not in "HJU" and d not in listed]
    return faults


def fuse_faults(rows, fuses):
    """3. Fuses: the size in the wires is the size on the list, and there is one piece for each."""
    faults, by_size = [], {}
    for fuse, amps in fuses.items():
        by_size.setdefault(amps, set()).add(fuse)
    for amps, names in by_size.items():
        line = [r for r in rows if r["what"].startswith(f"blade fuse {amps} A")]
        have = designators(line[0]["what"]) if line else set()
        if names - have or not line or int(line[0]["count"]) < len(names):
            faults.append(f"fuses of {amps} A: the wires need {', '.join(sorted(names))}, parts.csv has {line[0]['what'] if line else 'none'}")
    return faults


def cable_fault(rows, ends, metres):
    """Is a cable long enough for this ready-made run on the list? The fault, or None."""
    if ends not in CABLES:
        return f"the cable {ends[0]} to {ends[1]} has no line named in tools/check_cart.py"
    line = [r["what"] for r in rows if re.search(CABLES[ends], r["what"])]
    long = re.search(r"(\d+(?:\.\d+)?) m\b", line[0]) if line else None
    if not line or (long and float(long.group(1)) < metres - 1e-6):
        return f"the cable {ends[0]} to {ends[1]} runs {metres:.2f} m; parts.csv has {line[0] if line else 'no such cable'}"
    return None


def wire_faults(rows, wl):
    """4. Enough wire of every gauge, and a cable long enough for every ready-made run."""
    faults, need = [], {}
    for w in wl.BUILT:
        ends, gauge = (w[1], w[3]), w[5]
        if gauge:
            need[gauge] = need.get(gauge, 0) + wl.length(*ends) * wl.CORES(w)
        elif fault := cable_fault(rows, ends, wl.length(*ends)):
            faults.append(fault)
    for gauge, metres in need.items():
        line = [r for r in rows if r["what"].startswith(f"wire {gauge} AWG")]
        if not line or float(line[0]["count"]) < metres:
            faults.append(f"wire {gauge} AWG: {metres:.1f} m needed, parts.csv has {line[0]['count'] if line else 'none'}")
    return faults


def lists_agree(_quick):
    """The parts list, the CAD's places and the wiring against each other. (parts.csv against the drawn model is the CAD check's.)"""
    comp = yaml.safe_load((ROOT / "params/components.yaml").read_text())
    kinds = {k: v for g in ("sensors", "compute", "power") for k, v in comp[g].items()}
    wl = wire_list()
    with PARTS.open(newline="") as f:
        rows = list(csv.DictReader(f))
    fuses = {m.group(1): m.group(2) for w in wl.BUILT for m in [re.match(r"(F\d+) (\d+)$", w[7])] if m}
    faults = place_faults(comp["layout"], kinds, wl.B) + board_faults(rows, kinds) + fuse_faults(rows, fuses) + wire_faults(rows, wl)
    # 5. bought parts named with a maker's code in the params are bought under the same code. The caster comes from one line of cart.yaml
    cart = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    if not any(cart["caster"]["part"] in r["material or maker"] for r in rows):
        faults.append(f"parts.csv does not buy the caster of the params, {cart['caster']['part']}")
    if faults:
        return FAIL, f"{len(faults)}: " + "; ".join(faults[:4]) + ("; ..." if len(faults) > 4 else "")
    return PASS, f"{len(rows)} lines, {len(SAME)} boxes, {len(fuses)} fuses, both boards, all wire and cables agree"


def tool(name, word=None, aim=None):
    def check(_quick):
        code, out = run([PY, f"{name}.py"], ROOT / "tools")
        if code:
            return FAIL, last(out.replace("\n  - ", " "), "FAILED")
        low = [x.strip() for x in out.splitlines() if aim and aim in x]
        return (AIM, low[0][:230]) if low else (PASS, last(out, word))
    return check


def gen_model(_quick):
    code, out = run([PY, "gen_model.py"], ROOT / "tools")
    if code:
        return FAIL, last(out.replace("\n  - ", " "), "FAILED")

    def said(key):
        m = re.search(rf"^{key}: (.+)$", out, re.MULTILINE)
        if m is None:
            raise ValueError(f"gen_model.py printed no {key}")          # main() turns this into a FAIL
        return m.group(1)
    note = f"{said('mass_total_kg')} kg, com {said('com_m')}"
    m = re.search(r"tips at ([\d.]+) m/s2, ([\d.]+) x", out)
    if m and float(m.group(2)) < 1.5:
        return AIM, f"{note}; badly placed cargo, braking down 1:12: tips at {m.group(2)} x what the brakes may do (aim 1.5, fails at 1.0)"
    return PASS, note


def placement_eval(_quick):
    code, out = run([PY, "placement_eval.py"], ROOT / "tools")
    if code:
        return FAIL, last(out)
    problems = re.search(r'"problems": \[(.*?)\]', out, re.DOTALL)
    if problems is None:
        return FAIL, "its answer has no list of problems: the check cannot tell"
    return (FAIL, " ".join(problems.group(1).split())[:230]) if problems.group(1).strip() else (PASS, "no part on another, every cable run within its limit")


def tests(folder, extra=()):
    def check(_quick):
        code, out = run([PY, "-m", "pytest", "-q", "test", *extra], ROOT / folder)
        if "No module named pytest" in out:
            return SKIP, "pytest is not installed"
        return (PASS if code == 0 else FAIL), last(out, " passed") if code == 0 else last(out, "failed")
    return check


def cart_json(_quick):
    """The Unity cart repeats the params. unity_export_check.py compares all of it; this is the short form that needs no campus."""
    if not CART_JSON.exists():                      # it is a build output, not in git
        return SKIP, "no cart.json here: run tools/unity_look/build_all.py first (it is not in git)"
    p, c = yaml.safe_load((ROOT / "params/cart.yaml").read_text()), json.loads(CART_JSON.read_text())
    old = [k for k in ("envelope", "mass_budget", "footprint", "body", "anti_tip") if c.get(k) != p.get(k)]
    old += [f"{k}.{q}" for k in ("wheel", "caster") for q, v in c[k].items() if p[k].get(q) != v]
    return (FAIL, "older than params/cart.yaml in " + ", ".join(old) + ": run tools/unity_look/build_all.py") if old else (PASS, "cart.json repeats params/cart.yaml")


CHECKS = [("CAD: fit, cut files, reach, lists, words", cad), ("wiring: every fault, wire list, boards", wiring), ("parts list, CAD places and wiring agree", lists_agree),
          ("money: the parts list and the 3,500 USD (budget_check)", tool("budget_check", "budget: ")), ("mass, size, tipping (gen_model)", gen_model), ("brakes, motors, stops at this weight", tool("weight_checks", "cart ", "BELOW AIM")), ("layout and cables (placement_eval)", placement_eval),
          ("body mass in the params (placement_search)", tool("placement_search", "params/cart.yaml says")), ("power budget", tool("power_budget", "worst case")),
          ("cart_base tests", tests("cart_base")), ("cart_perception tests", tests("cart_perception")), ("Unity's cart.json is today's", cart_json)]


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--quick", action="store_true", help="without the CAD model and the boards' rule check")
    ap.add_argument("--only", default="", help="only checks whose name contains this")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    todo = [c for c in CHECKS if a.only.lower() in c[0].lower()]
    if a.list or not todo:
        print("\n".join(n for n, _ in CHECKS))
        return 0 if a.list else 2

    def one(c):
        t = time.time()
        try:
            state, note = c[1](a.quick)
        except Exception as e:                      # noqa: BLE001 - whatever breaks in a check is reported: a check that breaks is a fault, not a pass
            state, note = FAIL, f"the check itself broke: {e!r}"[:230]
        return c[0], state, note, time.time() - t
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(one, todo))
    wide = max(len(r[0]) for r in res)
    for name, state, note, sec in res:
        print(f"{state:9}  {name:{wide}}  {sec:4.0f} s  {note}")
    n = {s: sum(r[1] == s for r in res) for s in (PASS, AIM, SKIP, FAIL)}
    bad = n[FAIL] or (n[SKIP] and not a.quick)
    print(f"\n{'FAULT' if bad else 'OK'}: {n[PASS]} pass, {n[AIM]} below aim, {n[SKIP]} not run, {n[FAIL]} fail. Drawings and sums only: nothing is built or measured.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
