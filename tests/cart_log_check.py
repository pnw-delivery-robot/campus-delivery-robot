#!/usr/bin/env python3
"""The cart's logger with the real ROS 2 recorder and made-up messages at the rates of the real programs. No cart, no hardware.

    python tests/cart_log_check.py            # about a minute; needs ros2bag, rosbag2_storage_mcap and mcap-ros2-support
    python tests/cart_log_check.py --cost 60 [--config FILE]     # only what the logger costs in 60 s: size, processor, memory; with another list of topics

Checks: it records and tools/read_log.py reads it; a sender never waits while the recorder hangs, is killed or the disk is full;
a killed recorder is started again; a log cut off as by a power cut is readable. Prints the size per hour and what the logger costs this computer.
The disk-full part needs root (it mounts a 12 MB disk in memory) and is reported as skipped without it.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import rclpy
import yaml
from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus
from geometry_msgs.msg import PoseWithCovarianceStamped, Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import BatteryState, Imu, NavSatFix
from std_msgs.msg import Bool, Float32, String

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("read_log", ROOT / "tools/read_log.py")
read_log = importlib.util.module_from_spec(spec)
spec.loader.exec_module(read_log)
CONFIG = yaml.safe_load((ROOT / "cart_bringup/config/log_topics.yaml").read_text())


class Cart:
    """Sends every small topic, as often as the real programs do or (not written yet) as such programs usually do."""

    def __init__(self):
        self.n = rclpy.create_node("made_up_cart")
        T, S, B, F = Twist, String, Bool, Float32
        self.rates = {"/cmd_vel_joy": (T, 20), "/cmd_vel_auto": (T, 20), "/cmd_vel_in": (T, 20), "/cmd_vel": (T, 40), "/drive/mode": (S, 40),
                      "/drive/pad": (S, 2), "/drive/auto_locked": (B, 40), "/drive/inch": (B, 40), "/perception/safety": (S, 40), "/perception/stop": (B, 40),
                      "/perception/curb": (S, 20), "/perception/drop_left": (B, 20), "/perception/drop_right": (B, 20), "/perception/drop_ahead": (B, 20),
                      "/perception/curb_speed_limit": (F, 20), "/perception/clear_3d": (F, 10), "/perception/clear_3d_near": (F, 10),
                      "/perception/front_3d": (S, 10), "/odom": (Odometry, 50), "/gps/fix": (NavSatFix, 5), "/battery_state": (BatteryState, 1),
                      "/diagnostics": (DiagnosticArray, 1), "/mission/state": (S, 0.3), "/position/state": (S, 4), "/position/pose": (PoseWithCovarianceStamped, 20),
                      "/gps": (PoseWithCovarianceStamped, 5), "/imu": (Imu, 100)}
        self.pubs = {t: self.n.create_publisher(kind, t, 10) for t, (kind, _) in self.rates.items()}
        self.due = dict.fromkeys(self.rates, 0.0)
        self.slowest = 0.0

    def message(self, topic, kind):
        r = random.random
        m = kind()
        if kind is Twist:
            m.linear.x, m.angular.z = 0.5 + 0.05 * r(), 0.1 * r()
        elif kind is String:
            m.data = {"/perception/safety": f"clear clear_m={5 * r():.2f} clear3d_m={5 * r():.2f} by=- stop_m=0.80 scale=1.00 predict=on inch=off stops=0",
                      "/drive/mode": "auto pad=ok armed=yes", "/position/state": "sure", "/mission/state": f"driving to {300 * r():.1f} of 325.1 m", "/perception/front_3d": f"clear clear_m={5 * r():.2f} points={int(900 * r())} above_ground=0 returns=9000",
                      "/drive/pad": "'Test Pad' may drive. Pads here: 'Test Pad' over Bluetooth."}.get(topic, f"ok slope={r():.3f} near={r():.3f} far={r():.3f}")
        elif kind is Float32:
            m.data = 5 * r()
        elif kind is Odometry:
            m.pose.pose.position.x, m.pose.pose.position.y, m.twist.twist.linear.x, m.pose.pose.orientation.z = 100 * r(), 100 * r(), 0.5 + 0.05 * r(), r()
        elif kind is PoseWithCovarianceStamped:
            p, m.pose.covariance[0], m.pose.covariance[7] = m.pose.pose, 4e-4 * r(), 4e-4 * r()
            p.position.x, p.position.y, p.orientation.z, p.orientation.w = 100 * r(), 100 * r(), r(), r()
        elif kind is Imu:
            q, w, a = m.orientation, m.angular_velocity, m.linear_acceleration
            q.x, q.y, q.z, q.w, w.x, w.y, w.z, a.x, a.y, a.z = (r() for _ in range(10))
        elif kind is NavSatFix:
            m.latitude, m.longitude, m.altitude = 41.5 + 1e-4 * r(), -87.4 + 1e-4 * r(), 180 + r()
        elif kind is BatteryState:
            m.voltage, m.current = 12 + r(), 5 * r()
        elif kind is DiagnosticArray:
            m.status = [DiagnosticStatus(name="motor driver", message="ok")]
        return m

    def run(self, seconds, until=None):
        end = time.monotonic() + seconds
        while time.monotonic() < end and not (until and until()):
            for topic, (kind, rate) in self.rates.items():
                if time.monotonic() >= self.due[topic]:
                    self.due[topic] = time.monotonic() + 1 / rate
                    m, t0 = self.message(topic, kind), time.monotonic()
                    self.pubs[topic].publish(m)
                    self.slowest = max(self.slowest, time.monotonic() - t0)
            time.sleep(0.002)
        return bool(not until or until())

    def slow(self):
        out, self.slowest = self.slowest, 0.0
        return round(out * 1000, 1)


def logger(folder, config=None):
    return subprocess.Popen([sys.executable, ROOT / "cart_bringup/scripts/cart_log.py", "--folder", folder, *(["--config", config] if config else [])],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def recorder(log):
    out = subprocess.run(["pgrep", "-P", str(log.pid)], capture_output=True, text=True, check=False).stdout.split()
    return int(out[0]) if out else None


def runs(folder):
    return read_log.all_runs(folder)


def used(log) -> tuple[float, float]:
    """The logger and its recorder: s of processor time so far, MB of memory of their own"""
    ticks = memory = 0.0
    for pid in filter(None, (log.pid, recorder(log))):
        ticks += sum(int(v) for v in Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[11:13])
        memory += next(int(line.split()[1]) for line in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines() if line.startswith("Pss:")) / 1000
    return ticks / os.sysconf("SC_CLK_TCK"), memory


def cost(cart, seconds, config=None):
    """What recording costs, without anything else"""
    folder = Path(tempfile.mkdtemp(prefix="cart_log_cost_"))
    log = logger(folder, config)
    if not cart.run(20, lambda: runs(folder)):
        raise SystemExit("the logger did not start")
    cart.run(5)
    size, (cpu, _), t = sum(p.stat().st_size for p in folder.rglob("*.mcap")), used(log), time.monotonic()
    cart.run(seconds)
    took, (cpu_after, memory) = time.monotonic() - t, used(log)
    grew = sum(p.stat().st_size for p in folder.rglob("*.mcap")) - size
    log.send_signal(signal.SIGINT)
    log.wait(10)
    return {"mb_per_hour": round(grew / took * 3600 / 1e6, 1), "percent_of_one_core": round(100 * (cpu_after - cpu) / took, 1), "memory_mb": round(memory)}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--cost", type=float, metavar="S")
    a.add_argument("--config", type=Path, help="another log_topics.yaml, only with --cost")
    args = a.parse_args()
    rclpy.init()
    cart, res = Cart(), {}
    if args.cost:
        print(json.dumps(cost(cart, args.cost, args.config)), flush=True)
        os._exit(0)
    folder = Path(tempfile.mkdtemp(prefix="cart_log_check_"))
    cart.run(2)
    res["publish_ms_without_logger"] = cart.slow()
    log = logger(folder)
    res["starts"] = cart.run(20, lambda: runs(folder))
    cart.run(3)

    def size():
        return sum(p.stat().st_size for p in folder.rglob("*.mcap"))
    s0, t0 = size(), time.monotonic()
    cart.run(20)
    res["mb_per_hour"] = round((size() - s0) / (time.monotonic() - t0) * 3600 / 1e6, 1)
    res["publish_ms_recording"] = cart.slow()

    pid = recorder(log)
    os.kill(pid, signal.SIGSTOP)
    cart.run(8)
    res["publish_ms_recorder_hung"] = cart.slow()
    os.kill(pid, signal.SIGKILL)
    res["starts_again_after_it_was_killed"] = cart.run(25, lambda: len(runs(folder)) == 2)
    cart.run(4)
    res["publish_ms_recorder_killed"] = cart.slow()

    os.killpg(recorder(log), signal.SIGKILL)            # both gone at once, no goodbye: as near as we get to a power cut
    log.kill()
    log.wait()
    for name, run in zip(("killed_log_reads_s", "power_cut_log_reads_s"), runs(folder)):
        story, _, whole = read_log.read(run)
        res[name], res[name.replace("_s", "_whole")] = round(story.t or 0, 1), whole
    topics = set()
    for run in runs(folder):
        for p in read_log.log_files(run):
            topics |= {t for t, _, _ in read_log.messages(p)}
    res["topics_missing"] = sorted(set(cart.rates) - topics)

    log = logger(folder)
    cart.run(20, lambda: len(runs(folder)) == 3)
    cart.run(2)
    log.send_signal(signal.SIGINT)
    log.wait(10)
    res["switched_off_normally"] = "switched off normally" in (runs(folder)[-1] / "notes.txt").read_text() and read_log.read(runs(folder)[-1])[2]

    res["disk_full"] = full_disk(cart)
    ok = (res["starts"] and res["starts_again_after_it_was_killed"] and res["switched_off_normally"] and not res["topics_missing"]
          and res["killed_log_reads_s"] > 20 and res["power_cut_log_reads_s"] > 2
          and max(v for k, v in res.items() if k.startswith("publish_ms")) < 50
          and (isinstance(res["disk_full"], str) or res["disk_full"]["logger_still_there"] and res["disk_full"]["publish_ms"] < 50))
    print(json.dumps({"all_pass": bool(ok), **res}, indent=1))
    sys.stdout.flush()
    os._exit(0 if ok else 1)


def full_disk(cart):
    """How long a sender waits while the logger's disk is full."""
    res = {"disk_full": "skipped (needs root)"}
    small = Path(tempfile.mkdtemp(prefix="cart_log_small_"))
    if os.geteuid() == 0 and subprocess.run(["mount", "-t", "tmpfs", "-o", "size=12m", "none", small], check=False).returncode == 0:
        try:
            cfg = small.parent / (small.name + ".yaml")
            cfg.write_text(yaml.safe_dump(dict(topics=CONFIG["topics"], limits=dict(max_total_mb=1000, keep_free_mb=0, file_minutes=10, file_mb=1))))
            (small / "someone_elses_file").write_bytes(b"x" * 11_800_000)      # nothing to delete, and it is not ours
            log = logger(small, cfg)
            cart.slow()
            cart.run(20)
            res["disk_full"] = {"publish_ms": cart.slow(), "logger_still_there": log.poll() is None, "free_bytes": os.statvfs(small).f_bavail * 4096}
            log.send_signal(signal.SIGINT)
            log.wait(10)
        finally:
            subprocess.run(["umount", "-l", small], check=False)
    return res["disk_full"]


if __name__ == "__main__":
    main()
