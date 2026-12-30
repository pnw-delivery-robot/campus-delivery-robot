"""ONE command for every check of the wiring. It ends with exit code 0 only if all of them pass.

    python docs/reports/2026-12-24-whole-cart-check/sims/wiring/check_all.py           # about half a minute
    python .../check_all.py --full                                                      # also every pair of faults: some minutes more
    python .../check_all.py --no-boards                                                 # without step 4 (tools/check_cart.py --quick uses it)

What it runs:
  1. faults.py: every single fault, the faults with one cause and two losses, wires that touch, tracks and wires against their fuses.
  2. faults.py --round9: the same checks on the circuit as it was BEFORE the council's review. This one must FAIL, or the checks have no teeth.
  3. wire_list.py: wire_list.csv in the folder must be what the table in the script gives (nobody edited one without the other).
  4. KiCad's rule check (DRC) on both boards: no error, no open connection. Needs kicad-cli, or the `cad` tool that carries one;
     without either the step is SKIPPED and says so: that is not a pass.
  5. The Pi's own tests of the heartbeat and the brake watch (cart_base/test), if pytest is there.
  6. tools/power_budget.py: the battery's limit against the worst case.
  7. No file here names a folder outside the repository.
  8. solver_check.py: the quick solver of faults.py gives the same as the slow one it replaced, after every step, and planted wrong solvers are caught.
It checks the drawing against itself. It does not say the cart is safe: nothing is built."""
import csv
import io
import json
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
PY = sys.executable


def run(cmd, cwd=HERE):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def faults_now():
    code, out = run([PY, "faults.py"] + ([] if "--full" in sys.argv else ["--no-pairs"]))
    last = [x for x in out.strip().splitlines() if x.strip()][-2:]
    if code == 0 and "--full" in sys.argv and out != (HERE / "faults.txt").read_text():
        return False, "faults.txt is not what the script prints now: python faults.py > faults.txt"
    return code == 0 and "Every single fault ends stopped and held" in out, " ".join(last) if code == 0 else out[out.find("NOT COVERED"):][:1500] if "NOT COVERED" in out else out[-800:]


def faults_before():
    code, out = run([PY, "faults.py", "--round9", "--no-pairs"])
    want = ("BUTTON HEAD OFF", "K9 stuck over", "WIRES TOUCH", "net RCB")
    tail = out[out.find("NOT COVERED:"):] if "NOT COVERED:" in out else ""
    missing = [w for w in want if w not in tail]
    return code == 1 and not missing, f"the old circuit fails as it must: {tail.count(chr(10)) } lines under NOT COVERED" if code == 1 and not missing else f"exit {code}; not caught: {missing}"


def wire_list():
    with tempfile.TemporaryDirectory() as d:
        code, out = run([PY, "wire_list.py", d])
        if code:
            return False, out[-600:]
        same = (Path(d) / "wire_list.csv").read_text() == (HERE / "wire_list.csv").read_text()
        rows = list(csv.reader(io.StringIO((HERE / "wire_list.csv").read_text())))
        return same, f"{len(rows) - 1} wires; the csv is {'the table' if same else 'NOT what the table gives: run wire_list.py'}"


def drc():
    if "--no-boards" in sys.argv:
        return None, "SKIPPED by --no-boards. The boards are NOT checked."
    cli, cad = shutil.which("kicad-cli"), shutil.which("cad")
    if not cli and not cad:
        return None, "SKIPPED: neither kicad-cli nor cad is installed here. The boards are NOT checked."
    notes = []
    for b in ("control_board", "brake_board"):
        f = HERE / b / (b + ".kicad_pcb")
        if not f.exists():
            return False, f"{f.name} is missing: run boards.py"
        if cli:
            with tempfile.TemporaryDirectory() as d:
                rep = Path(d) / "drc.json"
                run([cli, "pcb", "drc", "--format", "json", "--severity-error", "-o", str(rep), str(f)])
                j = json.loads(rep.read_text())
                bad = [v for v in j.get("violations", []) if v.get("type") != "lib_footprint_issues"] + j.get("unconnected_items", [])
        else:
            code, out = run([cad, "kicad_pcb", "drc", str(f)])
            bad = [x for x in out.splitlines() if x.startswith("error")]
            if code and not bad:
                bad = [out[-300:]]
        if bad:
            return False, f"{b}: {len(bad)} error(s) or open connection(s), first: {str(bad[0])[:300]}"
        notes.append(f"{b} clean")
    return True, ", ".join(notes) + (" (kicad-cli)" if cli else " (KiCad inside the cad tool)")


def pi_tests():
    code, out = run([PY, "-m", "pytest", "-q", str(ROOT / "cart_base" / "test")], cwd=ROOT)
    if "No module named pytest" in out:
        return None, "SKIPPED: pytest is not installed"
    return code == 0, out.strip().splitlines()[-1]


def power():
    code, out = run([PY, "power_budget.py"], cwd=ROOT / "tools")
    line = [x for x in out.splitlines() if "worst case" in x]
    return code == 0, line[0].strip() if line else out[-300:]


def solver():
    code, out = run([PY, "solver_check.py"] + (["--all"] if "--full" in sys.argv else []))
    return code == 0 and "QUICK AND SLOW SOLVER AGREE" in out, " ".join(out.split())[-1500:]


def no_outside_paths():
    bad = []
    for f in list(HERE.rglob("*")) + list((HERE.parents[1] / "details").glob("*.md")):
        if f.is_file() and f.suffix in (".py", ".md", ".txt", ".csv", ".svg") and f.name != "check_all.py":
            t = f.read_text(errors="ignore")
            bad += [f.name for w in ("tmp", "home", "root") if "/" + w + "/" in t]
    return not bad, "none" if not bad else "outside folders named in: " + ", ".join(sorted(set(bad)))


CHECKS = [("1 every fault, as drawn now", faults_now), ("2 the same checks fail on the round 9 circuit", faults_before), ("3 wire list", wire_list), ("4 boards, KiCad rule check", drc),
          ("5 the Pi's tests", pi_tests), ("6 power budget", power), ("7 no outside folders in the files", no_outside_paths),
          ("8 the quick solver against the slow one", solver)]

if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda c: c[1](), CHECKS))
    fail = skip = 0
    for (name, _), (ok, note) in zip(CHECKS, res):
        print(f"{'PASS' if ok else 'SKIP' if ok is None else 'FAIL'}  {name}: {note}")
        fail += ok is False
        skip += ok is None
    print(f"\n{'ALL WIRING CHECKS PASS' if not fail else str(fail) + ' WIRING CHECK(S) FAIL'}" + (f"; {skip} skipped, see above" if skip else "") + ". Nothing is built: this checks the drawing against itself.")
    sys.exit(1 if fail else 0)
