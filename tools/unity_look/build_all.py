#!/usr/bin/env python3
"""Build every campus file Unity needs, then check each one (D-019, D-020).

    python tools/unity_look/build_all.py [--out unity/com.pnw.campus-sim/Campus] [--work /tmp/campus_work]

1. runs the campus generator into --work (never over the repo's tracked files),
2. writes the truth layer (tools/unity_export.py) and every look layer present in tools/unity_look/,
3. runs each layer's check, and stops at the first failure with its exit code.

No simulator and no Unity needed. Simulation only.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable
LAYERS = ["ground", "buildings", "props"]  # order: buildings and props read the truth layer only


def run(cmd: list, what: str) -> None:
    t = time.time()
    print(f"[build_all] {what}: {' '.join(str(c) for c in cmd)}", flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=ROOT)
    if r.returncode != 0:
        print(f"[build_all] FAILED: {what} (exit {r.returncode})", flush=True)
        sys.exit(r.returncode)
    print(f"[build_all] ok: {what} ({time.time() - t:.0f} s)", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus")
    ap.add_argument("--work", type=Path, default=Path("/tmp/campus_work"))
    ap.add_argument("--skip-checks", action="store_true", help="build only (for a quick look)")
    a = ap.parse_args()
    out, work = a.out.resolve(), a.work.resolve()
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)

    run([PY, "tools/gen_campus.py", "--world", work / "campus.sdf", "--graph", work / "g.geojson", "--no-map",
         "--no-cart", "--truth-json", work / "truth.json", "--ground-model-out", work / "models",
         "--levels-out", work / "levels.npz", "--route-json", work / "route.json"], "campus generator")
    run([PY, "tools/unity_export.py", "--from", work, "--out", out], "truth layer")
    built = []
    for layer in LAYERS:
        tool = ROOT / "tools/unity_look" / f"{layer}.py"
        if not tool.exists():
            print(f"[build_all] skip: no {tool.relative_to(ROOT)}")
            continue
        run([PY, tool, "--from", work, "--truth", out, "--out", out], f"{layer} layer")
        built.append(layer)
    if a.skip_checks:
        return
    run([PY, "tests/unity_export_check.py", "--dir", out, "--from", work], "truth layer check")
    for layer in built:
        check = ROOT / "tests" / f"unity_look_{layer}_check.py"
        if check.exists():
            extra = {"ground": ["--from", work], "props": ["--truth", out, "--from", work]}.get(layer, [])
            run([PY, check, "--dir", out, *extra], f"{layer} layer check")
    print(f"[build_all] done: truth + {', '.join(built) or 'no layers'} in {out}")


if __name__ == "__main__":
    main()
