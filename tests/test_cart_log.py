"""The logger's housekeeping and the log reader, without ROS: a fake log is written by this script (made-up drive, no
real data). With real ROS 2: tests/cart_log_check.py.

    pip install mcap-ros2-support pyyaml pytest && python -m pytest tests/test_cart_log.py
"""
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cart_log, read_log = load("cart_bringup/scripts/cart_log.py"), load("tools/read_log.py")
CONFIG = yaml.safe_load((ROOT / "cart_bringup/config/log_topics.yaml").read_text())

SEP = "\n" + "=" * 80 + "\nMSG: "
TWIST = ("geometry_msgs/msg/Twist", "Vector3 linear\nVector3 angular" + SEP + "geometry_msgs/Vector3\nfloat64 x\nfloat64 y\nfloat64 z")
BOOL, STRING = ("std_msgs/msg/Bool", "bool data"), ("std_msgs/msg/String", "string data")
T0 = 1_790_000_000.0


class Fake:
    """A cart that writes a log: 20 rounds a second of what the real programs send."""

    def __init__(self, path, t=T0, chunk=4096):
        from mcap_ros2.writer import Writer
        self.file = open(path, "wb")  # noqa: SIM115 - close() closes it
        self.w, self.t, self.types = Writer(self.file, chunk_size=chunk), t, {}

    def send(self, topic, kind, msg):
        if kind[0] not in self.types:
            self.types[kind[0]] = self.w.register_msgdef(*kind)
        self.w.write_message(topic, self.types[kind[0]], msg, log_time=int(self.t * 1e9))

    def text(self, topic, data):
        self.send(topic, STRING, {"data": data})

    def twist(self, topic, v):
        self.send(topic, TWIST, {"linear": {"x": v, "y": 0.0, "z": 0.0}, "angular": {"x": 0.0, "y": 0.0, "z": 0.0}})

    def drive(self, seconds, mode="hand:walk", asked=0.4, out=0.4, safety="clear clear_m=5.00 by=- stop_m=0.80", drop=False, monitor=True):
        for _ in range(round(seconds * 20)):
            if asked is not None:
                self.twist("/cmd_vel_in", asked)
            if monitor:
                self.twist("/cmd_vel", out)
                self.send("/perception/drop_left", BOOL, {"data": drop})
                self.text("/perception/safety", safety)
            self.text("/drive/mode", f"{mode} pad=ok armed=yes")
            self.t += 0.05

    def close(self, whole=True):
        if whole:
            self.w.finish()
        self.file.close()


def story(folder, **kw):
    s, _, whole = read_log.read(folder, **kw)
    return s, [re.sub(r"\s+", " ", text) for _, text in s.events], whole


@pytest.fixture
def run(tmp_path):
    folder = tmp_path / "0001_2026-12-26_14-00-00"
    folder.mkdir()
    return folder


def test_every_kind_of_stop_is_said_in_words(run):
    log = Fake(run / f"{run.name}_0.mcap")
    cases = [(dict(safety="obstacle clear_m=0.62 clear3d_m=0.71 by=2d stop_m=0.80 inch=off", out=0.0), "something in the way about 0.62 m ahead (2D LiDAR); the cart keeps 0.80 m"),
             (dict(safety="obstacle clear_m=3.00 clear3d_m=0.55 by=3d stop_m=0.80 inch=off", out=0.0), "about 0.55 m ahead (3D LiDAR)"),
             (dict(safety="drop-off clear_m=9.00", drop=True, out=0.0), "a drop in the ground ahead (curb, stairs), seen by the left curb sensor"),
             (dict(safety="no-data:2d-lidar,curb-right clear_m=9.00", out=0.0), "no fresh data from the 2D LiDAR and the right curb sensor"),
             (dict(safety="walking-in clear_m=9.00", out=0.0), "about to cross the cart's path"),
             (dict(safety="too-close-to-turn clear_m=9.00 turn=left-blocked", out=0.0), "turning that way would swing the cart into something close"),
             (dict(safety="too-close-behind clear_m=9.00 round=0.00:thing-remembered", out=0.0), "backing on would touch something behind the cart"),
             (dict(safety="drop-off clear_m=9.00 round=0.00:edge", drop=False, out=0.0), "seen by the 3D LiDAR beside the cart"),
             (dict(safety="no-data:odom clear_m=9.00", out=0.0), "no fresh data from the wheel sensors"),
             (dict(safety="clock-stopped clear_m=9.00", out=0.0), "clock (ROS time) stood still"),
             (dict(mode="hold:released", asked=0.0, out=0.0), "the person let go of the gamepad button"),
             (dict(mode="hold:pad-lost", asked=0.0, out=0.0), "the gamepad went silent"),
             (dict(mode="hold:pad-frozen", asked=0.0, out=0.0), "nothing on the gamepad changed for 0.3 s"),
             (dict(mode="hold:asked", asked=0.0, out=0.0), "the laptop's stop button"),
             (dict(mode="hand:walk", asked=0.0, out=0.0), "the person's stick was in the middle"),
             (dict(mode="auto", asked=None, out=0.0, safety="no-command clear_m=9.00"), "the self-driving program went silent")]
    for how, _ in cases:
        log.drive(2.0, mode="auto" if how.get("mode") == "auto" else "hand:walk")
        log.drive(2.0, **how)
    log.close()
    s, _, whole = story(run)
    assert whole and len(s.stops) == len(cases)
    for (t, text), (how, want), i in zip(s.stops, cases, range(99)):
        assert want in text and text.startswith("STOPPED by the " + ("driver" if "safety" not in how or "no-command" in how["safety"] else "safety monitor"))
        assert t == pytest.approx(4 * i + 2, abs=0.11)


def test_a_silent_sensor_and_the_press_that_ends_the_wait(run):
    log = Fake(run / f"{run.name}_0.mcap")
    log.text("/drive/pad", "'Test Pad' may drive. Pads here: 'Test Pad' over Bluetooth.")
    log.drive(2.0, mode="auto", asked=0.55, out=0.55)
    log.drive(1.0, mode="hold:sensor-silent", asked=None, out=0.0, safety="no-data:2d-lidar clear_m=0.0")
    log.drive(3.0, mode="hold:press-start", asked=None, out=0.0, safety="no-command clear_m=5.0")
    log.drive(1.0, mode="auto", asked=0.55, out=0.55)
    log.close()
    s, events, _ = story(run)
    text = " | ".join(events)
    assert len(s.stops) == 1 and "no fresh data from the 2D LiDAR" in s.stops[0][1]
    assert text.index("gamepad: 'Test Pad' may drive") < text.index("STOPPED") < text.index("waits for Start on the gamepad") < text.rindex("now the cart drives itself") and "nobody known" not in text


def test_creeping_with_a_dead_lidar_is_in_the_log_and_so_is_what_stops_it(run):
    log = Fake(run / f"{run.name}_0.mcap")
    log.drive(1.0, asked=0.2, out=0.0, safety="no-data:2d-lidar clear_m=none creep=off")
    log.drive(1.0, mode="hand:creep", asked=0.2, out=0.2, safety="no-data:2d-lidar clear_m=none creep=on")
    log.drive(1.0, mode="hand:creep", asked=0.2, out=0.0, safety="no-data:2d-lidar clear_m=none clear3d_m=0.21 by=3d stop_m=0.25 inch=on creep=obstacle")
    log.drive(1.0, mode="hand:creep", asked=0.2, out=0.2, safety="no-data:2d-lidar clear_m=none creep=on")
    log.drive(1.0, mode="hold:lidar-back", asked=None, out=0.0)
    log.close()
    s, said, _ = story(run)
    text = "\n".join(said)
    assert text.count("WITH A SILENT LIDAR") >= 1 and len(s.stops) == 2
    assert "something in the way about 0.21 m ahead (3D LiDAR); the cart keeps 0.25 m when inching" in s.stops[0][1]
    assert "the LiDAR is back" in s.stops[1][1]


def test_the_monitor_dying_while_driving_is_the_loudest_line(run):
    log = Fake(run / f"{run.name}_0.mcap")
    log.drive(3.0)
    log.drive(2.0, monitor=False)
    log.close()
    s, _, _ = story(run)
    assert "DANGER: the safety monitor went silent and the last thing the motors heard was GO" in s.stops[-1][1]
    assert s.stops[-1][0] == pytest.approx(2.95, abs=0.1) and len(s.stops) == 1


def test_waiting_behind_something_and_a_parked_cart_with_people_around(run):
    log = Fake(run / f"{run.name}_0.mcap")
    log.drive(1.0, mode="hold:start", asked=None, out=0.0, safety="no-data:3d-lidar clear_m=0.0")
    log.drive(1.0, out=0.0, safety="obstacle clear_m=0.50 by=2d stop_m=0.80")           # wants to go, may not
    for _ in range(20):                                                                 # nobody asks: people walk by
        log.drive(0.5, mode="hold:released", asked=None, out=0.0, safety="obstacle clear_m=0.50 by=2d stop_m=0.80")
        log.drive(0.5, mode="hold:released", asked=None, out=0.0, safety="no-command clear_m=5.0")
    log.close()
    s, events, _ = story(run)
    assert any(e.startswith("stands: no fresh data from the 3D LiDAR") for e in events)
    assert any(e.startswith("will not start: something in the way") for e in events)
    assert len(events) < 8 and not s.stops


def test_a_clock_that_finds_the_real_time_on_the_way(run):
    log = Fake(run / f"{run.name}_0.mcap", t=1_700_000_000.0)
    log.drive(5.0)
    log.t += 90_000_000.0
    log.drive(5.0)
    log.drive(1.0, asked=0.0, out=0.0, mode="hold:released")
    log.close()
    (run / "notes.txt").write_text("2023-11-14 up 9 s: clock moved by +90000000.0 s\n")
    s, events, _ = story(run)
    assert s.t == pytest.approx(11, abs=0.2) and s.stops[-1][0] == pytest.approx(10, abs=0.2)
    assert s.wall0 + s.t == pytest.approx(log.t, abs=0.2)                               # true time for the whole log
    assert any("clock was set forward" in e for e in events)


def test_a_hole_in_the_log_is_not_blamed_on_the_monitor_or_the_clock(run):
    log = Fake(run / f"{run.name}_0.mcap")
    log.drive(2.0)
    log.t += 7
    log.drive(2.0)
    log.close()
    s, events, _ = story(run)
    assert any("nothing was recorded for 7" in e for e in events) and not s.stops and s.t == pytest.approx(11, abs=0.3)


def test_a_log_cut_anywhere_reads_up_to_the_cut(run):
    path = run / f"{run.name}_0.mcap"
    log = Fake(path)
    log.drive(5.0)
    log.drive(5.0, asked=0.0, out=0.0, mode="hold:pad-lost")
    log.close()
    data = path.read_bytes()
    long = 0
    for cut in range(0, len(data) - 1, 97):
        path.write_bytes(data[:cut] + (b"\0" * 3000 if cut % 2 else b""))               # some disks leave zeros at the end
        s, _, _ = story(run)
        if cut and s.stops:
            assert "the gamepad went silent" in s.stops[-1][1]
            long += 1
    assert long > 20


def test_a_new_yes_no_or_text_topic_shows_up_without_new_code(run):
    log = Fake(run / f"{run.name}_0.mcap")
    for state in (False, False, True, True, False):
        log.drive(0.2)
        log.send("/drive/override", BOOL, {"data": state})
        log.text("/drive/override_text", f"held by hand {log.t:.2f}")
    log.close()
    _, events, _ = story(run)
    assert [e for e in events if e.startswith("/drive/override:")] == [f"/drive/override: {v}" for v in (False, True, False)]
    assert sum(e.startswith("/drive/override_text") for e in events) == 1


def test_the_command_a_beginner_types(run):
    log = Fake(run / f"{run.name}_0.mcap")
    log.drive(2.0)
    log.drive(1.0, out=0.0, safety="obstacle clear_m=0.62 by=2d stop_m=0.80")
    log.close()
    older = run.parent / "0000_2027-01-01_00-00-00"             # a later date, a lower number: not the newest
    older.mkdir()
    (older / f"{older.name}_0.mcap").write_bytes(b"")
    out = subprocess.run([sys.executable, ROOT / "tools/read_log.py", run.parent], capture_output=True, text=True, check=True).stdout
    assert run.name in out and "1 stop. The last one, 0:02.0 after the start: STOPPED by the safety monitor" in out
    assert older.name in subprocess.run([sys.executable, ROOT / "tools/read_log.py", run.parent, "--list"], capture_output=True, text=True, check=True).stdout
    empty = subprocess.run([sys.executable, ROOT / "tools/read_log.py", older], capture_output=True, text=True, check=True).stdout
    assert "There is nothing in it" in empty


def test_fetching_the_newest_log_with_one_command(run, tmp_path):
    """ssh and scp are played by two small scripts; the cart is a folder."""
    log = Fake(run / f"{run.name}_0.mcap")
    log.drive(2.0)
    log.drive(1.0, out=0.0, safety="obstacle clear_m=0.62 by=2d stop_m=0.80")
    log.close()
    cart, programs, laptop = tmp_path / "cart", tmp_path / "bin", tmp_path / "laptop"
    for d in (cart / "cart_logs", programs, laptop):
        d.mkdir(parents=True)
    run.rename(cart / "cart_logs" / "0010_2026-12-26_14-00-00")
    (cart / "cart_logs" / "0010_2026-12-26_14-00-00" / f"{run.name}_0.mcap").rename(cart / "cart_logs/0010_2026-12-26_14-00-00/x_0.mcap")
    (cart / "cart_logs" / "0009_2027-01-01_00-00-00").mkdir()
    (cart / "cart_logs" / "$(touch oops)").mkdir()
    (programs / "ssh").write_text(f'#!/bin/sh\ncd "{cart}" && $3\n')
    (programs / "scp").write_text(f'#!/bin/sh\ncp -r "{cart}/${{3#*:}}" "$4"\n')
    for p in programs.iterdir():
        p.chmod(0o755)
    line = [sys.executable, ROOT / "tools/read_log.py", "--from", "me@cart"]
    env = dict(os.environ, PATH=f"{programs}:{os.environ['PATH']}")
    out = subprocess.run(line, cwd=laptop, env=env, capture_output=True, text=True, check=True).stdout
    assert "Log 0010_" in out and "STOPPED by the safety monitor: something in the way" in out
    assert [p.name[:4] for p in (laptop / "cart_logs").iterdir()] == ["0010"]
    assert "0009_2027" in subprocess.run([*line, "--list"], cwd=laptop, env=env, capture_output=True, text=True, check=True).stdout
    (programs / "ssh").write_text("#!/bin/sh\nexit 255\n")
    assert "Could not copy" in subprocess.run(line, cwd=laptop, env=env, capture_output=True, text=True, check=False).stderr


# ---------------------------------------------------------------- the logger's housekeeping
def make(folder, number, parts, size=100, date="2026-01-01_00-00-00"):
    run = folder / f"{number:04d}_{date}"
    run.mkdir()
    (run / "notes.txt").write_text("x")
    for i in range(parts):
        (run / f"{run.name}_{i}.mcap").write_bytes(b"x" * size)
    return run


def test_the_oldest_goes_first_by_number_not_by_date(tmp_path):
    make(tmp_path, 1, 2, date="2030-01-01_00-00-00")
    make(tmp_path, 2, 12)
    assert cart_log.tidy(tmp_path, 1000, 0)
    left = [p.name[:4] + p.stem.rsplit("_", 1)[1] for p in cart_log.files(tmp_path)]
    assert left == [f"0002{i}" for i in range(2, 12)] and not list(tmp_path.glob("0001*"))
    assert cart_log.new_run(tmp_path).name.startswith("0003_")


def test_a_full_disk_costs_old_logs_then_says_stop_and_never_the_newest(tmp_path):
    make(tmp_path, 1, 3)
    run = make(tmp_path, 2, 1)
    assert cart_log.tidy(tmp_path, 10_000, 500, free=lambda: 450) is False      # not seen as free yet: one file is enough
    assert len(cart_log.files(tmp_path)) == 3
    assert cart_log.tidy(tmp_path, 10_000, 10**9, free=lambda: 0) is False
    assert cart_log.files(tmp_path) == [run / f"{run.name}_0.mcap"]


def test_what_is_not_ours_is_never_deleted(tmp_path):
    others = [tmp_path / "thesis.mcap", tmp_path / "keep" / "a_0.mcap", make(tmp_path, 1, 1) / "copy_of_the_crash.mcap"]
    others[1].parent.mkdir()
    for p in others[:2] + others[2:]:
        p.write_bytes(b"x" * 500)
    (tmp_path / "0009_2026-01-01_00-00-00").symlink_to(others[1].parent)
    cart_log.tidy(tmp_path, 0, 10**9, free=lambda: 0)
    assert all(p.exists() for p in others)


def test_nothing_that_shows_people_is_on_the_list():
    assert len(set(CONFIG["topics"])) == len(CONFIG["topics"])
    for topic in CONFIG["topics"]:
        assert not re.search(r"image|camera|scan|points|obstacles|markers|detect|track|tof|depth", topic), topic


def test_the_recorder_line_listens_best_effort(tmp_path):
    line = cart_log.command(tmp_path / "x", CONFIG["topics"], CONFIG["limits"], tmp_path)
    qos = yaml.safe_load((tmp_path / "qos.yaml").read_text())
    assert set(qos) == set(CONFIG["topics"]) == set(line[line.index("--topics") + 1:])
    assert {q["reliability"] for q in qos.values()} == {"best_effort"}
    assert "--all" not in line and "-a" not in line


@pytest.mark.skipif(os.geteuid() == 0 and not Path("/proc").exists(), reason="needs Linux")
def test_a_recorder_that_cannot_start_or_a_disk_that_fails_does_not_end_the_logger(tmp_path, monkeypatch):
    log = cart_log.Logger(tmp_path / "logs", ["/x"], {"max_total_mb": 10, "keep_free_mb": 0, "file_minutes": 1, "file_mb": 1})
    monkeypatch.setattr(cart_log, "command", lambda run, *a: ["false"])
    now = [100.0]
    monkeypatch.setattr(cart_log.time, "monotonic", lambda: now[0])
    starts = 0
    for _ in range(200):
        log.step()
        if log.child:
            starts += log.child.args == ["false"] and not getattr(log.child, "seen", False)
            log.child.seen = True
            log.child.wait()
        now[0] += 2.0
    assert 5 <= starts <= 12                                    # 400 s: after 5, 10, 20, 40, 60, 60 ... s
    assert len(cart_log.runs(tmp_path / "logs")) <= 1           # no pile of empty folders
