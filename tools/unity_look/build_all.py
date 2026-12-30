#!/usr/bin/env python3
"""Build every campus file Unity needs, then check each one (D-019, D-020).

    python tools/unity_look/build_all.py [--out unity/com.pnw.campus-sim/Campus] [--work build/campus]

1. runs the campus generator into --work (never over the repo's tracked files); --work is then a built campus
   (campus/, models/) that the campus tools and checks read by default (--share),
2. writes the truth layer (tools/unity_export.py) and every look layer of tools/unity_look/ (LAYERS),
3. runs each layer's check, and stops at the first failure with its exit code; what does not read each other's files runs side by side,
4. prints each GLB's size against its limit and the headroom left (the limits are the checks' own; they fail a file
   over its limit, this table only reports).

No simulator and no Unity needed. Simulation only.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable
LAYERS = ["ground", "buildings", "props", "landmarks"]
# Each GLB's limit in bytes, as its check holds it (tests/unity_export_check.py MAX_MB, tests/unity_look_*_check.py).
SIZE_LIMITS = {"campus.glb": 40.0e6, "campus_ground.glb": 15e6, "campus_buildings.glb": 15e6,
               "campus_props.glb": 8.0e6, "campus_landmarks.glb": 15e6}


class Failed(Exception):
    """A program of the build ended with an error: its exit code."""


class Runner:
    """Runs the build's programs, up to `jobs` at the same time, and prints what each one said in one piece when it is done.
    The first that fails ends the build: the others are stopped, none is started any more, and its exit code is the build's."""

    def __init__(self, jobs: int):
        self.pool, self.lock = ThreadPoolExecutor(jobs), threading.Lock()
        self.running: set[subprocess.Popen] = set()
        self.exit = 0                                  # of the first that failed

    def start(self, cmd: list, what: str) -> Future[None]:
        return self.pool.submit(self._run, [str(c) for c in cmd], what)

    def _run(self, cmd: list[str], what: str) -> None:
        with self.lock:
            if self.exit:
                raise Failed(self.exit)
            print(f"[build_all] started: {what}", flush=True)
            began = time.time()
            process = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
            self.running.add(process)
        said, _ = process.communicate()
        with self.lock:
            self.running.discard(process)
            if not self.exit:
                good = process.returncode == 0
                how = f"ok: {what} ({time.time() - began:.0f} s)" if good else f"FAILED: {what} (exit {process.returncode})"
                print(f"[build_all] {what}: {' '.join(cmd)}\n{said}[build_all] {how}", flush=True)
                if good:
                    return
                self._stop(process.returncode)
            else:
                print(f"[build_all] stopped: {what}", flush=True)
            raise Failed(self.exit)                    # its own code, or that of the one that got it stopped

    def _stop(self, code: int) -> None:
        self.exit = code
        for process in self.running:
            process.terminate()

    def close(self) -> None:
        """Nothing is left running when the build ends, by a failure or by Ctrl-C."""
        with self.lock:
            self._stop(self.exit or 1)
        self.pool.shutdown()

    @staticmethod
    def wait(*steps: Future[None]) -> None:
        """Until all are done; an error if one failed. What comes next must never read half a build, or yesterday's."""
        for step in as_completed(steps):
            step.result()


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


def build(runner: Runner, out: Path, work: Path) -> None:
    """Every file, each program only after the ones whose files it reads."""
    runner.wait(runner.start([PY, "tools/gen_campus.py", "--world", work / "campus.sdf", "--graph", work / "g.geojson", "--no-map",
                              "--no-cart", "--truth-json", work / "truth.json", "--ground-model-out", work / "models",
                              "--levels-out", work / "levels.npz", "--route-json", work / "route.json"], "campus generator"))
    share_layout(work)
    runner.wait(runner.start([PY, "tools/unity_export.py", "--from", work, "--out", out], "truth layer"))

    def layer(name: str) -> Future[None]:
        return runner.start([PY, f"tools/unity_look/{name}.py", "--from", work, "--truth", out, "--out", out], f"{name} layer")
    ground, buildings, props = layer("ground"), layer("buildings"), layer("props")
    runner.wait(buildings, props)
    runner.wait(layer("landmarks"))                    # reads what it stands in for: the manifests of the buildings and the props
    # what moves (streets, crossings, the walkway graph, doors): data, not a mesh (docs/unity/life.md). Reads the buildings' and landmarks' doors
    runner.wait(ground, runner.start([PY, "tools/unity_life.py", "--truth", out, "--from", work, "--out", out], "campus life data"))


def check(runner: Runner, out: Path, work: Path) -> None:
    """Only when every file is there: each check also reads the other layers' names, and says nothing of one that is missing."""
    extra = {"ground": ["--from", work], "buildings": [], "props": ["--truth", out, "--from", work], "landmarks": ["--truth", out]}
    runner.wait(runner.start([PY, "tests/unity_export_check.py", "--dir", out, "--from", work], "truth layer check"),
                *(runner.start([PY, f"tests/unity_look_{name}_check.py", "--dir", out, *extra[name]], f"{name} layer check") for name in LAYERS))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus")
    ap.add_argument("--work", type=Path, default=ROOT / "build/campus",
                    help="the generator's output; also the built campus the campus tools and checks read (--share)")
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1),
                    help="how many programs at the same time (default: %(default)s here). 4 need up to 9 GB of memory; 1 runs one after another")
    ap.add_argument("--skip-checks", action="store_true", help="build only (for a quick look)")
    a = ap.parse_args()
    out, work = a.out.resolve(), a.work.resolve()
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    runner = Runner(a.jobs)
    try:
        build(runner, out, work)
        if not a.skip_checks:
            check(runner, out, work)
    except Failed as e:
        sys.exit(e.args[0])
    finally:
        runner.close()
    if a.skip_checks:
        return
    size_report(out)
    print(f"[build_all] done: truth + {', '.join(LAYERS)} in {out}")


if __name__ == "__main__":
    main()
