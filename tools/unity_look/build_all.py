#!/usr/bin/env python3
"""Build every campus file Unity needs, then check each one (D-019, D-020).

    python tools/unity_look/build_all.py [--out unity/com.pnw.campus-sim/Campus] [--work build/campus]

1. runs the campus generator into --work (never over the repo's tracked files); --work is then a built campus
   (campus/, models/) that the campus tools and checks read by default (--share),
2. writes the truth layer (tools/unity_export.py) and every look layer present in tools/unity_look/,
3. runs each layer's check, and stops at the first failure with its exit code,
4. prints each GLB's size against its limit and the headroom left (the limits are the checks' own; they fail a file
   over its limit, this table only reports).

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
LAYERS = ["ground", "buildings", "props", "landmarks"]  # landmarks last: it reads what it stands in for
# Each GLB's limit in bytes, as its check holds it (tests/unity_export_check.py MAX_MB, tests/unity_look_*_check.py).
SIZE_LIMITS = {"campus.glb": 40.0e6, "campus_ground.glb": 15e6, "campus_buildings.glb": 15e6,
               "campus_props.glb": 8.0e6, "campus_landmarks.glb": 15e6}


def run(cmd: list, what: str) -> None:
    t = time.time()
    print(f"[build_all] {what}: {' '.join(str(c) for c in cmd)}", flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=ROOT)
    if r.returncode != 0:
        print(f"[build_all] FAILED: {what} (exit {r.returncode})", flush=True)
        sys.exit(r.returncode)
    print(f"[build_all] ok: {what} ({time.time() - t:.0f} s)", flush=True)


def share_layout(work: Path) -> None:
    """Make --work a built campus for tools/campus_surface.py's find_share: campus/ holds the generator's data
    under the names the campus tools and checks read (models/ is already there)."""
    campus = work / "campus"
    campus.mkdir(exist_ok=True)
    for name, src in (("levels.npz", "levels.npz"), ("truth.json", "truth.json"),
                      ("pnw_hammond.geojson", "g.geojson"), ("route_sulb_calumet.json", "route.json")):
        link = campus / name
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(Path("..") / src)


def size_report(out: Path) -> None:
    """Each layer's GLB against its limit, and the headroom left."""
    print("[build_all] GLB sizes (limit from each layer's check):", flush=True)
    for name, limit in SIZE_LIMITS.items():
        path = out / name
        if not path.exists():
            continue
        size = path.stat().st_size
        print(f"[build_all]   {name:22s} {size / 1e6:6.2f} MB of {limit / 1e6:5.1f} MB, "
              f"headroom {(limit - size) / 1e6:5.2f} MB ({100 * (limit - size) / limit:4.1f} %)", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus")
    ap.add_argument("--work", type=Path, default=ROOT / "build/campus",
                    help="the generator's output; also the built campus the campus tools and checks read (--share)")
    ap.add_argument("--skip-checks", action="store_true", help="build only (for a quick look)")
    a = ap.parse_args()
    out, work = a.out.resolve(), a.work.resolve()
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)

    run([PY, "tools/gen_campus.py", "--world", work / "campus.sdf", "--graph", work / "g.geojson", "--no-map",
         "--no-cart", "--truth-json", work / "truth.json", "--ground-model-out", work / "models",
         "--levels-out", work / "levels.npz", "--route-json", work / "route.json"], "campus generator")
    share_layout(work)
    run([PY, "tools/unity_export.py", "--from", work, "--out", out], "truth layer")
    built = []
    for layer in LAYERS:
        tool = ROOT / "tools/unity_look" / f"{layer}.py"
        if not tool.exists():
            print(f"[build_all] skip: no {tool.relative_to(ROOT)}")
            continue
        run([PY, tool, "--from", work, "--truth", out, "--out", out], f"{layer} layer")
        built.append(layer)
    # what moves (streets, crossings, the walkway graph, doors): data, not a mesh (docs/unity/life.md)
    run([PY, "tools/unity_life.py", "--truth", out, "--from", work, "--out", out], "campus life data")
    if a.skip_checks:
        return
    run([PY, "tests/unity_export_check.py", "--dir", out, "--from", work], "truth layer check")
    for layer in built:
        check = ROOT / "tests" / f"unity_look_{layer}_check.py"
        if check.exists():
            extra = {"ground": ["--from", work], "props": ["--truth", out, "--from", work], "landmarks": ["--truth", out]}.get(layer, [])
            run([PY, check, "--dir", out, *extra], f"{layer} layer check")
    size_report(out)
    print(f"[build_all] done: truth + {', '.join(built) or 'no layers'} in {out}")


if __name__ == "__main__":
    main()
