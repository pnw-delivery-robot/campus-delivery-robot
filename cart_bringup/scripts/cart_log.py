#!/usr/bin/env python3
"""The cart's logger: keeps `ros2 bag record` running on a short list of topics, and the disk from filling up.

Started by control.launch.py (log:=false leaves it out). By hand: ros2 run cart_bringup cart_log.py
Writes ~/cart_logs/0007_2026-12-26_14-03-05/0007_2026-12-26_14-03-05_0.mcap, _1.mcap, ... and a notes.txt beside them.
What is recorded and the limits: config/log_topics.yaml. How to read it: docs/cart-log.md, tools/read_log.py.

It must never stop or slow the cart, so:
- it is a program of its own at low priority; nothing waits for it, and no other program ends when it ends;
- it listens "best effort": a sender never waits for, or resends to, a slow or hung logger (tests/cart_log_check.py);
- it deletes the oldest log files at a size limit, and pauses rather than fill the disk;
- when the recorder dies it is started again, in a new folder, after 5 s, then 10, up to 60.
The folder NUMBER gives the order. A Raspberry Pi without a clock battery starts at an old date until it finds a time
server, so dates can be wrong or jump; a jump is written to notes.txt and read_log.py takes it out.
"""
import argparse
import ctypes
import fcntl
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

import yaml

RUN = re.compile(r"^(\d{4,})_\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d$")
STEP = 2.0                      # s between looks at the disk and the clock; also what a power cut may cost
MB = 1_000_000


def runs(folder):
    """Our own run folders, oldest first. Anything else in there is not ours and is never touched."""
    found = [(int(m[1]), p) for p in folder.iterdir() if (m := RUN.match(p.name)) and p.is_dir() and not p.is_symlink()]
    return [p for _, p in sorted(found)]


def files(folder):
    """Our log files, oldest first: by folder number, then file number. Never by date."""
    out = []
    for run in runs(folder):
        parts = [(int(p.stem.rsplit("_", 1)[1]), p) for p in run.glob("*.mcap") if re.fullmatch(re.escape(run.name) + r"_\d+", p.stem)]
        out += [p for _, p in sorted(parts)]
    return out


def new_run(folder):
    last = max((int(p.name.split("_")[0]) for p in runs(folder)), default=0)
    return folder / f"{last + 1:04d}_{time.strftime('%Y-%m-%d_%H-%M-%S')}"


def tidy(folder, max_total, keep_free, free=None):
    """Delete the oldest files until both limits hold; the newest file always stays. Returns False if the disk is still
    too full to go on writing. Sizes in bytes; free: a function, for the tests."""
    free = free or (lambda: shutil.disk_usage(folder).free)
    left = files(folder)
    total, room = sum(p.stat().st_size for p in left), free()   # asked once: a disk may take a moment to show the space
    while len(left) > 1 and (total > max_total or room < keep_free):
        old = left.pop(0)
        size = old.stat().st_size
        total, room = total - size, room + size
        old.unlink()
        if old.parent != left[0].parent:
            shutil.rmtree(old.parent, ignore_errors=True)       # its last log is gone: notes and metadata go too
    return free() >= keep_free


def command(run, topics, limits, tmp):
    """The `ros2 bag record` line and its two small settings files."""
    qos, storage = tmp / "qos.yaml", tmp / "mcap.yaml"
    listen = {"history": "keep_last", "depth": 50, "reliability": "best_effort", "durability": "volatile"}
    qos.write_text(yaml.safe_dump(dict.fromkeys(topics, listen)))
    # Small blocks: what is not yet a full block is lost when the power goes.
    storage.write_text(yaml.safe_dump({"compression": "Zstd", "compressionLevel": "Fast", "chunkSize": 16384}))
    return ["ros2", "bag", "record", "--storage", "mcap", "--output", str(run),
            "--qos-profile-overrides-path", str(qos), "--storage-config-file", str(storage),
            "--max-bag-duration", str(int(limits["file_minutes"] * 60)), "--max-bag-size", str(int(limits["file_mb"] * MB)),
            "--max-cache-size", str(10 * MB), "--disable-keyboard-controls", "--topics", *topics]


def child_setup():
    """In the recorder, before it starts: its own process group, low priority, and it ends if this program is killed."""
    os.setsid()
    os.nice(10)
    ctypes.CDLL(None).prctl(1, signal.SIGINT)                   # PR_SET_PDEATHSIG


def sync(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class Logger:
    def __init__(self, folder, topics, limits):
        self.folder, self.topics, self.limits = folder, topics, limits
        self.child = self.run = self.lock = None
        self.wait, self.not_before = 5.0, 0.0
        self.ending, self.said = False, None
        self.clock = time.time() - time.monotonic()
        self.tmp = Path(tempfile.mkdtemp(prefix="cart_log_"))

    def say(self, text):
        if text != self.said:
            print(f"cart_log: {text}", flush=True)
            self.said = text

    def note(self, text):
        """A line in the run's notes.txt. read_log.py looks for "clock moved" and "end:"."""
        if self.run and self.run.is_dir():
            with open(self.run / "notes.txt", "a") as f:
                f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} up {time.monotonic():.1f} s: {text}\n")
                f.flush()
                os.fsync(f.fileno())

    def step(self):
        """One look, every STEP seconds. An OSError (disk gone, read-only) is for the caller: try again later."""
        self.folder.mkdir(parents=True, exist_ok=True)
        if self.lock is None:                                   # two loggers would delete each other's files
            lock = open(self.folder / ".lock", "w")  # noqa: SIM115 - the lock lives as long as the program
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                lock.close()
                return self.say("another logger is already running; waiting")
            self.lock = lock
        clock = time.time() - time.monotonic()
        if abs(clock - self.clock) > 1.0:
            self.note(f"clock moved by {clock - self.clock:+.1f} s")
            self.clock = clock

        room = tidy(self.folder, self.limits["max_total_mb"] * MB, self.limits["keep_free_mb"] * MB)
        now = time.monotonic()
        if self.child and self.child.poll() is not None:
            self.note(f"end: the recorder died (code {self.child.returncode})")
            self.say(f"the recorder died (code {self.child.returncode}); again in {self.wait:.0f} s")
            self.child, self.not_before = None, now + self.wait
            self.wait = min(self.wait * 2, 60.0)
        if self.child and not room:
            self.stop("end: the disk is too full")
        if not self.child:
            if not room:
                return self.say(f"less than {self.limits['keep_free_mb']} MB free: not logging. The cart drives on")
            if now < self.not_before:
                return None
            for run in runs(self.folder):                       # a recorder that died at once leaves an empty folder
                if not any(run.glob("*.mcap")):
                    shutil.rmtree(run, ignore_errors=True)
            self.run, self.started = new_run(self.folder), now
            self.child = subprocess.Popen(command(self.run, self.topics, self.limits, self.tmp),
                                          preexec_fn=child_setup,  # noqa: PLW1509 - this program has no threads
                                          stdin=subprocess.DEVNULL)
            return self.say(f"logging to {self.run}")
        if now - self.started > 60:
            self.wait = 5.0
        newest = self.run and max(self.run.glob("*.mcap"), key=lambda p: int(p.stem.rsplit("_", 1)[1]), default=None)
        if newest:                                              # onto the disk itself, in case the power goes
            for p in (newest, newest.parent, self.folder):
                sync(p)
        return None

    def stop(self, why):
        if self.child is None:
            return
        if self.child.poll() is None:
            for sig, wait in ((signal.SIGINT, 3), (signal.SIGKILL, 1)):
                os.killpg(self.child.pid, sig)
                try:
                    self.child.wait(wait)
                    break
                except subprocess.TimeoutExpired:
                    pass
        self.child = None
        self.note(why)


def main():
    default = Path(__file__).resolve()
    default = next((p for p in (default.parent.parent / "config" / "log_topics.yaml",                   # in the repo
                                default.parents[2] / "share" / "cart_bringup" / "config" / "log_topics.yaml") if p.exists()), None)
    ap = argparse.ArgumentParser(description="Record the cart's small topics (docs/cart-log.md)")
    ap.add_argument("--folder", type=Path, default=Path.home() / "cart_logs")
    ap.add_argument("--config", type=Path, default=default)
    a, _ = ap.parse_known_args()                                # the launch file adds --ros-args
    cfg = yaml.safe_load(a.config.read_text())
    logger = Logger(a.folder.expanduser(), cfg["topics"], cfg["limits"])

    def end(*_):
        logger.ending = True

    signal.signal(signal.SIGINT, end)
    signal.signal(signal.SIGTERM, end)
    while not logger.ending:
        try:
            logger.step()
        except OSError as e:
            logger.say(f"cannot write the log ({e}); the cart drives on, trying again")
        until = time.monotonic() + STEP
        while not logger.ending and time.monotonic() < until:
            time.sleep(0.1)
    try:
        logger.stop("end: switched off normally")
    except OSError as e:
        logger.say(f"could not finish the log ({e})")
    shutil.rmtree(logger.tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
