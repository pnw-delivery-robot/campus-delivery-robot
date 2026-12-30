"""The judge of the Raspberry Pi 5 load test (tools/pi5_load/verdict.py): a slow, a missed or an unheard stop must fail. No ROS."""
import json
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pi5_load"))
import verdict  # noqa: E402

LIMIT = 0.20                                           # reading_to_zero_s, version 1


def written(out: Path, stop_after: float = 0.05, stops: bool = True, late: float = 0.0, mb: float = 900.0, seconds: int = 100) -> Path:
    """A made-up run of the test in the files that its programs write"""
    planted, heard, motor, meter = ["10.0 route"], ["9 mission driving to 8 m", "9 stop 0"], [], []
    for k in range(seconds * 20):
        t = 10 + k * .05
        heard += [f"{t:.3f} cmd 0.5", f"{t + .001:.3f} place "]
        motor.append(f"{t:.3f} {.05 + (late if k == 500 else 0):.3f}")
        if k % 4 == 0:
            planted.append(f"{t:.3f} cloud")
            heard.append(f"{t + .03:.3f} clear3d 5.0")
        if k % 100 == 50:
            planted.append(f"{t:.3f} {'2d' if k % 200 == 50 else '3d'}")
            heard += [f"{t + stop_after:.3f} stop 1", f"{t + 1.4:.3f} stop 0"] if stops else []
        if k % 20 == 0:
            meter.append({"t": t, "programs": {"safety_monitor": (.2, .2)}, "cores": [.2] * 4, "used_mb": 1500, "swap_mb": 0, "memory_mb": {"safety_monitor": mb}})
    planted.append(f"{10 + seconds}.0 end played")
    heard.sort(key=lambda line: float(line.split(" ")[0]))
    (out / "about.json").write_text(json.dumps({"cloud": True, "slow": 0.0, "whole": True, "metres": 325, "began": "", "computer": ""}), encoding="utf-8")
    (out / "meter.jsonl").write_text("\n".join(map(json.dumps, meter)), encoding="utf-8")
    for name, lines in (("planted.txt", planted), ("heard.txt", heard), ("motor.txt", motor), ("programs.log", [])):
        (out / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def test_a_good_run_passes(tmp_path):
    text, passed = verdict.judge(written(tmp_path))
    assert passed, text


@pytest.mark.parametrize("fault", [{"stop_after": LIMIT + .01}, {"stops": False}, {"late": .09}, {"mb": 2700.0}])
def test_one_fault_fails_the_run(tmp_path, fault):
    text, passed = verdict.judge(written(tmp_path, **fault))
    assert not passed
    assert "**too much**" in text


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


def test_an_obstacle_planted_while_the_cart_stands_says_nothing_and_a_missed_one_is_endless():
    stops = [(0.0, "1"), (5.0, "0"), (9.0, "1")]
    got = verdict.answers([["2.0", "2d"], ["7.0", "2d"], ["8.95", "3d"]], stops)
    assert got["2d"] == [math.inf]
    assert got["3d"] == [pytest.approx(.05)]
