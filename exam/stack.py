"""Builds the programs of one checkout and starts and stops them. What is tested is that checkout; this folder can sit in another one."""
from __future__ import annotations

import fcntl
import hashlib
import importlib.metadata
import math
import os
import re
import shutil
import signal
import subprocess
import sys
from pathlib import Path

PACKAGES = ("cart_bringup", "cart_description", "cart_navigation", "cart_perception")
CACHE = Path.home() / ".cache" / "cart-exam"
ENDED = re.compile(r"\[(\S+?)-\d+\]: process has (?:died \[pid \d+, exit code (-?\d+)|finished cleanly)")
KILLED = ("-9", "-15")                                 # exit codes of a program that somebody else ended: the computer or the exam, not a crash
VERSIONS = ("nav2_controller", "nav2_mppi_controller", "nav2_planner", "nav2_smac_planner", "nav2_collision_monitor", "nav2_bt_navigator", "twist_mux", "rclcpp")
OLD_CLOUDS = "old clouds"
LATE = {"late control loops": re.compile(r"missed its desired rate"), OLD_CLOUDS: re.compile(r"node timestamps differ on")}


def fingerprint(repo: Path) -> str:
    """Of every file of the packages and params/, so that a change that is not committed counts as another version"""
    h = hashlib.sha256()
    for folder in (*PACKAGES, "params"):
        for f in sorted((repo / folder).rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts and ".pytest_cache" not in f.parts:
                h.update(str(f.relative_to(repo)).encode() + b"\0" + f.read_bytes())
    return h.hexdigest()[:12]


def versions() -> dict[str, str]:
    """Of what the exam ran with and does not hold itself: a result can hang on them"""
    out = {name: importlib.metadata.version(name) for name in ("numpy", "scipy", "small_gicp")}
    for name in VERSIONS:
        text = (Path(sys.prefix) / "share" / name / "package.xml").read_text(encoding="utf-8")
        out[name] = re.search(r"<version>(.*?)</version>", text).group(1)
    return out


def built(repo: Path) -> Path:
    """The installed workspace of this checkout; built the first time (about 10 s)."""
    name = fingerprint(repo)
    home = CACHE / f"ws-{name}"
    CACHE.mkdir(parents=True, exist_ok=True)
    with (CACHE / "build.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (home / "done").exists():
            shutil.rmtree(home, ignore_errors=True)
            for folder in (*PACKAGES, "params"):
                shutil.copytree(repo / folder, home / "src" / folder, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
            log = subprocess.run(["colcon", "build", "--merge-install", "--packages-select", *PACKAGES], cwd=home, capture_output=True, text=True, check=False)
            if log.returncode:
                raise RuntimeError(f"colcon could not build {repo}:\n{log.stdout[-2000:]}\n{log.stderr[-2000:]}")
            (home / "done").write_text(name, encoding="utf-8")
    return home / "install"


class Stack:
    """Nav2, the position program, route_feed, the safety monitor and the mux, as their launch files start them."""

    def __init__(self, install: Path, saved_map: Path, start: tuple[float, float, float], folder: Path):
        self.log = folder / "programs.log"
        here = Path(__file__).with_name("stack.launch.py")
        usual = f"exec nice -n {-os.nice(0)} " if os.nice(0) < 0 else "exec "     # the programs under test run at the ordinary priority
        words = f"source '{install}/setup.bash' && {usual}ros2 launch '{here}' map:='{saved_map}' start:='[{start[0]:.4f}, {start[1]:.4f}, {start[2]:.4f}]'"
        env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1", "ROS_LOG_DIR": str(folder / "ros")}
        self.out = self.log.open("w", encoding="utf-8")
        self.waits = folder / "canary.txt"
        self.canary = subprocess.Popen(["bash", "-c", f"{usual}'{sys.executable}' '{here.with_name('canary.py')}' '{self.waits}'"])
        self.group = subprocess.Popen(["bash", "-c", words], stdout=self.out, stderr=subprocess.STDOUT, env=env, start_new_session=True)
        self.read, self.blind = 0, False

    def ended(self) -> list[tuple[str, bool]]:
        """Programs that ended since the last time this was asked, and whether somebody else ended them"""
        with self.log.open(encoding="utf-8", errors="replace") as f:
            f.seek(self.read)
            new, self.read = f.read(), f.tell()
        gone = [("ros2 launch", True)] if self.group.poll() is not None else []
        return gone + [(name, code in KILLED) for name, code in ENDED.findall(new)]

    def up(self) -> bool:
        """Nav2 says that all its parts run"""
        return "Managed nodes are active" in self.log.read_text(encoding="utf-8", errors="replace")

    def longest_wait(self, since: float) -> float:
        """s an ordinary program had to wait for the computer at worst, from `since` (steady clock) on; endless if nobody looked"""
        if self.blind or not self.waits.exists():
            return math.inf
        told = [line.split() for line in self.waits.read_text(encoding="utf-8").splitlines()]
        return max((float(q[1]) for q in told if len(q) == 2 and float(q[0]) >= since), default=0.0)

    def late(self) -> dict[str, int]:
        """How often Nav2 said since the start that it ran late: signs of a computer that is too busy."""
        text = self.log.read_text(encoding="utf-8", errors="replace")
        return {name: len(pattern.findall(text)) for name, pattern in LATE.items()}

    def stop(self) -> None:
        for how, wait in ((signal.SIGINT, 6), (signal.SIGTERM, 2), (signal.SIGKILL, 2)):
            try:
                os.killpg(self.group.pid, how)
            except ProcessLookupError:
                break
            try:
                self.group.wait(wait)
            except subprocess.TimeoutExpired:
                continue
        self.blind = self.canary.poll() is not None    # it ended before it should have: nobody knows how busy the computer was
        self.canary.kill()
        self.canary.wait()
        self.out.close()
