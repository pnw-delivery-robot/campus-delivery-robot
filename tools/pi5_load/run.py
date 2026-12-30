"""The load test: every program of the cart at once, on a whole recorded trip. run.sh calls it; see README.md. SIMULATED SENSORS.

    python run.py RECORDING OUT                                             # on a Raspberry Pi 5
    python run.py RECORDING OUT --cloud --slow 0.55 --memory-mb 3400        # on a cloud computer: cores slowed, memory held
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "exam"))
from stack import built, versions  # noqa: E402 - found through the path above

import verdict  # noqa: E402 - found through the path above
from meter import family, name  # noqa: E402 - found through the path above

UP = "Managed nodes are active"                        # said once by each of the two lifecycle managers
STOPS = ["safety_monitor", "front_clearance", "curb_detector", "twist_mux", "hand_drive", "motor_loop.py"]
MEMORY = Path("/sys/fs/cgroup/memory/pi5_load")        # cgroup v1, as on the cloud computers


def hold_memory(mb: int) -> None:
    """This program and all it starts may use no more than this"""
    MEMORY.mkdir(exist_ok=True)
    (MEMORY / "memory.limit_in_bytes").write_text(str(mb * 2**20), encoding="utf-8")
    (MEMORY / "memory.max_usage_in_bytes").write_text("0", encoding="utf-8")
    (MEMORY / "cgroup.procs").write_text(str(os.getpid()), encoding="utf-8")


def graph_without_blanks(out: Path) -> Path:
    """The campus graph as nav2_route 1.3 takes it: it refuses the committed file for its empty `surface` and `name` fields"""
    g = json.loads((REPO / "cart_navigation" / "graphs" / "pnw_hammond.geojson").read_text(encoding="utf-8"))
    for f in g["features"]:
        if "metadata" in f["properties"]:
            f["properties"]["metadata"] = {k: v for k, v in f["properties"]["metadata"].items() if v is not None}
    (out / "graph.geojson").write_text(json.dumps(g), encoding="utf-8")
    return out / "graph.geojson"


def slowed(share: float, out: Path) -> subprocess.Popen:
    tool = out / "slow_cores"
    subprocess.run(["gcc", "-O2", "-pthread", str(HERE / "slow_cores.c"), "-o", str(tool)], check=True)
    return subprocess.Popen([str(tool), str(share)])


def named(words: list[str]) -> list[int]:
    """Programs of this test with one of these names"""
    return [pid for pid in family(os.getpid()) if name(pid) in words]


def stop(p: subprocess.Popen) -> None:
    for how, wait in ((signal.SIGINT, 8), (signal.SIGTERM, 3), (signal.SIGKILL, 3)):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(p.pid, how)
        with contextlib.suppress(subprocess.TimeoutExpired):
            p.wait(wait)
            return


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("recording", type=Path)
    a.add_argument("out", type=Path)
    a.add_argument("--seconds", type=float, default=1e9, help="stop after so many seconds of the trip; the pass line asks for all of it")
    a.add_argument("--cloud", action="store_true", help="not a Pi: says so in the result, and counts only the cart's own programs")
    a.add_argument("--slow", type=float, default=0.0, help="share of every core to take away, 0 to 0.9 (cloud only, needs root)")
    a.add_argument("--memory-mb", type=int, default=0, help="most memory the cart's programs may use (cloud only, needs root)")
    a.add_argument("--leave-out", nargs="*", default=[], metavar="PROGRAM", help="end these once everything is up, to see what they cost")
    a.add_argument("--stops-first", action="store_true", help="the programs that stop the cart go before all others (needs root)")
    a.add_argument("--repo", type=Path, default=REPO, help="the checkout to test")
    args = a.parse_args()
    out, recording = args.out.resolve(), args.recording.resolve()
    out.mkdir(parents=True)
    about = json.loads((recording / "about.json").read_text(encoding="utf-8"))
    install = built(args.repo.resolve())
    model = Path("/proc/device-tree/model")
    told = {"cloud": args.cloud, "slow": args.slow, "memory_mb": args.memory_mb, "left_out": args.leave_out, "stops_first": args.stops_first, "metres": about["metres"], "whole": args.seconds > about["seconds"], "versions": versions(),
            "computer": model.read_text(encoding="utf-8").strip("\0") if model.exists() else os.uname().machine, "began": time.strftime("%Y-%m-%d %H:%M")}
    (out / "about.json").write_text(json.dumps(told), encoding="utf-8")
    burner = slowed(args.slow, out) if args.slow else None
    if args.memory_mb:
        hold_memory(args.memory_mb)
    env = {"ROS_DOMAIN_ID": "77", "ROS_LOCALHOST_ONLY": "1", **os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1", "ROS_LOG_DIR": str(out / "ros")}
    x, y, h = about["told"]
    words = (f"source '{install}/setup.bash' && exec ros2 launch '{HERE / 'everything.launch.py'}' map:='{REPO / 'exam' / 'saved_map.npz'}' "
             f"start:='[{x:.4f}, {y:.4f}, {h:.4f}]' logs:='{out / 'cart_logs'}' graph:='{graph_without_blanks(out)}'")
    log, up = out / "programs.log", out / "up"

    def start(*command) -> subprocess.Popen:
        return subprocess.Popen([sys.executable, *map(str, command)], env=env, start_new_session=True)

    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))       # so that `finally` below runs, and no program stays behind
    helpers = [start(HERE / "meter.py", os.getpid(), out), start(HERE / "motor_loop.py", out), start(HERE / "watch.py", out)]
    with log.open("w", encoding="utf-8") as f:
        stack = subprocess.Popen(["bash", "-c", words], stdout=f, stderr=subprocess.STDOUT, env=env, start_new_session=True)
    player = start(HERE / "player.py", recording, out, "--up", up, "--seconds", args.seconds)
    try:
        while player.poll() is None and stack.poll() is None:
            if not up.exists() and log.read_text(encoding="utf-8", errors="replace").count(UP) >= 2:
                for pid in named(args.leave_out):
                    os.kill(pid, signal.SIGKILL)
                for pid in named(STOPS) if args.stops_first else []:
                    for thread in Path(f"/proc/{pid}/task").iterdir():
                        os.setpriority(os.PRIO_PROCESS, int(thread.name), -15)
                up.touch()
            time.sleep(1)
    finally:
        started = family(os.getpid())
        for p in (player, stack, *reversed(helpers)):
            stop(p)
        if burner:
            burner.kill()
        for pid in started.keys() & family(1).keys() - {os.getpid()}:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
    (out / "up").unlink(missing_ok=True)
    text, passed = verdict.judge(out)
    (out / "result.md").write_text(text, encoding="utf-8")
    print(text)
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
