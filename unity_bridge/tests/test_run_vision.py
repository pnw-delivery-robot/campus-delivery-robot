"""run_vision: model loading, command parsing, the loop and the frame writer, against FakeUnity."""

import csv
import sys
import types

import numpy as np
import pytest
from PIL import Image

from unity_bridge import demo_models, run_vision
from unity_bridge.env import CampusEnv, Spawn

from .fake_unity import FakeUnity


def test_load_model_by_module_and_function():
    assert run_vision.load_model("unity_bridge.demo_models:walkway_follower") is demo_models.walkway_follower
    with pytest.raises(ValueError):
        run_vision.load_model("unity_bridge.demo_models")
    with pytest.raises(AttributeError):
        run_vision.load_model("unity_bridge.demo_models:nope")


@pytest.mark.parametrize("out,expected", [((0.5, -0.1), (0.5, -0.1)), ([1, 0], (1.0, 0.0)),
                                          ({"forward": 0.2, "turn": 0.3, "extra": 1}, (0.2, 0.3))])
def test_parse_command(out, expected):
    assert run_vision.parse_command(out) == pytest.approx(expected)


@pytest.mark.parametrize("bad", [None, 0.5, (1, 2, 3), {"forward": 1}, (float("nan"), 0.0)])
def test_parse_command_rejects(bad):
    with pytest.raises(ValueError):
        run_vision.parse_command(bad)


def test_parse_spawn_and_size():
    assert run_vision.parse_spawn("1,2,90") == Spawn(1.0, 2.0, 90.0)
    assert run_vision.parse_spawn(None) is None
    assert run_vision.parse_size("640x360") == (640, 360)


def test_run_loop_with_frames(tmp_path):
    fakes = []

    def factory(**kwargs):
        fakes.append(FakeUnity(**kwargs))
        return fakes[-1]

    seen = []

    def model(rgb):
        seen.append(rgb.shape)
        return 0.4, 0.0

    env = CampusEnv(env_factory=factory)
    writer = run_vision.FrameWriter(str(tmp_path))
    n = run_vision.run(env, model, steps=6, spawn=Spawn(0.0, 0.0, 0.0), writer=writer, log_every=0)
    writer.close()
    assert n == 6 and seen == [(48, 64, 3)] * 6
    assert len(list(tmp_path.glob("frame_*.png"))) == 6
    first = np.asarray(Image.open(tmp_path / "frame_000000.png"))
    assert first.shape == (48, 64, 3)
    rows = list(csv.DictReader(open(tmp_path / "steps.csv")))
    assert len(rows) == 6 and float(rows[-1]["forward_cmd"]) == pytest.approx(0.4)
    assert float(rows[-1]["north_m"]) > float(rows[0]["north_m"])


def test_main_runs_with_a_fake_unity(monkeypatch, tmp_path):
    monkeypatch.setattr(run_vision, "CampusEnv",
                        lambda *a, **k: CampusEnv(*a, env_factory=lambda **kw: FakeUnity(**kw), **k))
    mod = types.ModuleType("tmp_model_mod")
    mod.act = lambda rgb: {"forward": 0.1, "turn": 0.0}
    monkeypatch.setitem(sys.modules, "tmp_model_mod", mod)
    assert run_vision.main(["--model", "tmp_model_mod:act", "--steps", "3", "--save-frames", str(tmp_path)]) == 0
    assert len(list(tmp_path.glob("frame_*.png"))) == 3


def _band(width=80, height=60, left=0, right=80, grey=200):
    rgb = np.zeros((height, width, 3), np.uint8)
    rgb[..., 1] = 120  # green lawn
    rgb[int(height * 0.6):, left:right] = grey  # light grey walk in the ground band
    return rgb


def test_walkway_follower_steers_towards_the_walk():
    f_mid, t_mid = demo_models.walkway_follower(_band(left=20, right=60))
    assert f_mid > 0 and abs(t_mid) < 0.05
    _, t_right = demo_models.walkway_follower(_band(left=50, right=80))
    assert t_right < 0  # walk on the right: turn right (negative, left-positive convention)
    _, t_left = demo_models.walkway_follower(_band(left=0, right=30))
    assert t_left > 0
    f_none, t_none = demo_models.walkway_follower(_band(left=0, right=0))
    assert f_none == 0.0 and t_none == demo_models.SEARCH_TURN
    assert demo_models.stand_still(_band()) == (0.0, 0.0)
