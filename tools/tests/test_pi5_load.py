"""The judge of the Raspberry Pi 5 load test (tools/pi5_load/verdict.py): a slow, a missed or an unheard stop must fail. No ROS."""
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pi5_load"))
import verdict  # noqa: E402 - found through the path above

LIMIT = 0.20                                           # reading_to_zero_s, version 1


@dataclass
class Made:
    """A made-up run; every change from these values is a fault"""

    stop_after: float = 0.05
    stops: bool = True
    late: float = 0.0
    mb: float = 40.0
    seconds: int = 250
    word: str = "obstacle"
    cloud_late: float = .03
    dies: str = ""
    motor_until: float = 1e9
    routes: bool = True


def written(out: Path, **fault) -> Path:
    """The made-up run in the files that the test's programs write"""
    f = Made(**fault)
    planted, heard, motor, meter = ["10.0 route"], ["9 mission driving to 8 m", "9 position sure", "9 stop 0", "9 safety clear"], [], []
    for k in range(f.seconds * 20):
        t = 10 + k * .05
        heard += [f"{t:.3f} cmd 0.5", f"{t + .001:.3f} place "]
        if t < f.motor_until:
            motor.append(f"{t:.3f} {.05 + (f.late if k == 500 else 0):.3f}")
        if k % 4 == 0:
            wall = k % 200 == 148
            planted += [f"{t:.3f} 3d"] * wall + [f"{t:.3f} cloud"]
            heard.append(f"{t + f.cloud_late:.3f} clear3d {.4 if wall else 5.0}")
        if k % 200 in (48, 148):
            planted += [f"{t:.3f} 2d"] * (k % 200 == 48)
            heard += [f"{t + f.stop_after:.3f} stop 1", f"{t + f.stop_after:.3f} safety {f.word}", f"{t + 1.4:.3f} stop 0", f"{t + 1.4:.3f} safety clear"] if f.stops else []
        if k % 400 == 0:
            planted += [f"{t:.3f} asked", *([f"{t + .01:.3f} answered 12"] if f.routes else [])]
        if k % 20 == 0:
            alive = {n: (.05, .05) for n in verdict.ALWAYS if n != f.dies or t < 100}
            meter.append({"t": t, "programs": alive, "cores": [.2] * 4, "used_mb": 1500, "swap_mb": 7, "memory_mb": dict.fromkeys(alive, f.mb)})
    planted.append(f"{10 + f.seconds}.0 end played")
    heard.sort(key=lambda line: float(line.split(" ")[0]))
    (out / "about.json").write_text(json.dumps({"cloud": True, "slow": 0.0, "whole": True, "metres": 325, "began": "", "computer": ""}), encoding="utf-8")
    (out / "meter.jsonl").write_text("\n".join(map(json.dumps, meter)), encoding="utf-8")
    for name, lines in (("planted.txt", planted), ("heard.txt", heard), ("motor.txt", motor), ("programs.log", [])):
        (out / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def test_a_good_run_passes(tmp_path):
    text, passed = verdict.judge(written(tmp_path))
    assert passed, text


@pytest.mark.parametrize("fault", [{"stop_after": LIMIT + .01}, {"stops": False}, {"late": .09}, {"mb": 140.0}, {"cloud_late": .25}])
def test_one_fault_fails_the_run(tmp_path, fault):
    text, passed = verdict.judge(written(tmp_path, **fault))
    assert not passed
    assert "**too much**" in text


@pytest.mark.parametrize(("hole", "says"), [
    ({"dies": "route_server"}, "life from route_server at 90 s"), ({"dies": "collision_monitor"}, "life from collision_monitor"), ({"motor_until": 200.0}, "life from the motor loop"),
    ({"routes": False}, "a route for"), ({"word": "no-data:odom"}, "20 judged 3D obstacles")])
def test_what_an_attacker_got_past_the_first_judge_fails_now(tmp_path, hole, says):
    text, passed = verdict.judge(written(tmp_path, **hole))
    assert not passed
    assert says in text


def test_a_part_of_a_trip_never_passes(tmp_path):
    out = written(tmp_path)
    about = json.loads((out / "about.json").read_text(encoding="utf-8"))
    (out / "about.json").write_text(json.dumps({**about, "whole": False}), encoding="utf-8")
    assert not verdict.judge(out)[1]


def test_on_a_pi_a_run_without_a_reading_of_heat_does_not_pass(tmp_path):
    out = written(tmp_path)
    about = json.loads((out / "about.json").read_text(encoding="utf-8"))
    (out / "about.json").write_text(json.dumps({**about, "cloud": False}), encoding="utf-8")
    text, passed = verdict.judge(out)
    assert not passed
    assert "heat" in text


def test_only_the_word_obstacle_answers_a_planted_one():
    stops, words = [(0.0, "1"), (5.0, "0"), (9.0, "1"), (9.6, "0"), (20.0, "1")], [(0.0, "resuming"), (5.0, "clear"), (9.0, "obstacle"), (9.6, "clear"), (20.0, "drop-off")]
    got, nothing = verdict.answers([["2.0", "2d"], ["7.0", "2d"], ["8.95", "3d"], ["19.9", "3d"]], stops, words)
    assert got["2d"] == [math.inf]                     # at 7.0 nothing stopped the cart; at 2.0 it stood already
    assert got["3d"] == [pytest.approx(.05)]           # at 19.9 a drop-off stopped it
    assert nothing == 2


def test_heat_and_voltage_before_the_run_do_not_count_and_new_ones_do(tmp_path):
    for bits, fine in ((["0x50000"] * 3, True), (["0x0", "0x50000", "0x50000"], False), (["0x0", "0x4", "0x0"], False)):
        out = written(tmp_path)
        rows = [json.loads(q) for q in (out / "meter.jsonl").read_text(encoding="utf-8").splitlines()]
        for r, word in zip((rows[1], rows[50], rows[90]), bits):
            r.update(celsius=60.0, throttled=word)
        (out / "meter.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
        assert verdict.judge(out)[1] is fine
