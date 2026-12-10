"""CampusEnv end to end against FakeUnity (no Unity): connection, parameters, reset, step, episode end."""

import math

import numpy as np
import pytest

from unity_bridge import contract
from unity_bridge.env import CampusEnv, Spawn
from unity_bridge.side_channel import SpawnAck

from .fake_unity import FakeUnity


def make_env(**fake_kwargs):
    holder = {}

    def factory(**kwargs):
        holder["fake"] = FakeUnity(**kwargs, **fake_kwargs)
        return holder["fake"]

    env = CampusEnv(env_factory=factory, ego_size=(64, 48), file_name="builds/campus.x86_64")
    return env, holder["fake"]


def test_constructor_passes_launch_arguments_and_side_channels():
    env, fake = make_env()
    assert fake.kwargs["file_name"] == "builds/campus.x86_64"
    assert fake.kwargs["additional_args"] == [contract.EGO_WIDTH_ARG, "64", contract.EGO_HEIGHT_ARG, "48"]
    assert fake.kwargs["no_graphics"] is False


def test_reset_without_spawn_sends_nan_and_cart_stays_at_scene_start():
    env, fake = make_env()
    r = env.reset()
    assert fake.params[contract.USE_AI_CONTROL] == 1.0
    assert fake.params[contract.MOVE_SCALE] == 1.0 and fake.params[contract.LOOK_SCALE] == 1.0
    for key in (contract.SPAWN_X, contract.SPAWN_Y, contract.SPAWN_Z, contract.SPAWN_ROT):
        assert math.isnan(fake.params[key])
    assert r.rgb.shape == (48, 64, 3) and r.rgb.dtype == np.uint8
    np.testing.assert_array_equal(r.rgb, fake.frame())
    assert (r.east, r.north) == pytest.approx((10.0, 20.0))
    assert r.heading == pytest.approx(0.0, abs=1e-6)  # scene yaw 90 = east = heading 0
    assert not r.done
    assert env.spawn_ack == SpawnAck(10.0, 0.5, 20.0, 90.0, True)
    assert r.statuses and r.statuses[0].startswith("episode_begin")


def test_reset_with_spawn_and_ground_height():
    env, fake = make_env()
    r = env.reset(spawn=Spawn(x=-60.5, z=-140.25, yaw_deg=180.0))
    assert fake.params[contract.SPAWN_X] == -60.5 and fake.params[contract.SPAWN_Z] == -140.25
    assert math.isnan(fake.params[contract.SPAWN_Y])
    assert (r.east, r.north) == pytest.approx((-60.5, -140.25))
    assert env.spawn_ack.y == pytest.approx(0.27)  # FakeUnity's ground 0.25 + CartAgent's 0.02
    # the next reset without a spawn goes back to the scene start, because NaN is sent again
    r = env.reset()
    assert (r.east, r.north) == pytest.approx((10.0, 20.0))


def test_step_sends_move_and_look_and_cart_moves():
    env, fake = make_env()
    env.reset(spawn=(0.0, 0.0, 0.0))  # facing north
    r = env.step(forward=0.5, turn=0.0)
    np.testing.assert_allclose(fake.actions[-1], [[0.5, 0.0, 0.0]])
    assert r.north == pytest.approx(0.5 * 5 * 0.02) and r.east == pytest.approx(0.0, abs=1e-6)
    assert r.speed == pytest.approx(0.5)
    assert r.rgb[0, 0, 0] == fake.step_count % 256  # the new frame, not the old one
    r = env.step(forward=0.0, turn=0.5)  # left
    assert fake.actions[-1][0, contract.LOOK_INDEX] == pytest.approx(-math.degrees(0.5), rel=1e-6)
    assert env.last is r


def test_turning_left_raises_heading():
    env, _ = make_env()
    r0 = env.reset(spawn=(0.0, 0.0, 0.0))
    r1 = env.step(0.0, 1.0)
    assert r1.heading > r0.heading


def test_request_episode_end_gives_done_then_new_episode():
    env, fake = make_env()
    first = env.reset()
    env.request_episode_end()
    r = env.step(0.3, 0.0)
    assert r.done
    assert r.agent_id == first.agent_id  # same cart, new episode
    assert r.rgb[0, 0, 1] == 2  # FakeUnity paints the episode number into green
    assert fake.episode == 2
    r = env.step(0.3, 0.0)
    assert not r.done


def test_wrong_behaviour_name_is_reported():
    env, _ = make_env(behavior_name="WarehouseAgent?team=0")
    with pytest.raises(RuntimeError, match="no behaviour 'CampusCart\\?team=0'"):
        env.reset()


def test_wrong_action_count_is_reported():
    env, _ = make_env(continuous=2)
    with pytest.raises(RuntimeError, match="continuous"):
        env.reset()


def test_step_before_reset_and_close():
    env, fake = make_env()
    with pytest.raises(RuntimeError):
        env.step(0.0, 0.0)
    with env:
        pass
    assert fake.closed


def test_text_reaches_unity_ascii_only():
    env, fake = make_env()
    env.reset()
    env.channel.send_text("hola café")
    env.step(0.0, 0.0)
    assert fake.texts == ["hola caf?"]
