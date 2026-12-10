"""The camera picture's way through the real mlagents_envs code, and back to the bytes Unity encoded."""

import numpy as np
import pytest
from mlagents_envs.rpc_utils import _observation_to_np_array, behavior_spec_from_proto, process_pixels, steps_from_proto

from unity_bridge import contract
from unity_bridge.observations import observation_indices, rgb_to_visual, visual_to_rgb

from .fake_unity import agent_info, brain, ego_proto, png_bytes


def every_byte_image(width=64, height=12):
    """All 256 byte values in every channel, plus some structure, so a flip or a channel swap shows."""
    rng = np.random.default_rng(0)
    rgb = rng.integers(0, 256, size=(height, width, 3), dtype=np.uint8)
    flat = rgb.reshape(-1, 3)  # a view: rgb is contiguous
    n = min(256, flat.shape[0])
    flat[:n, 0] = np.arange(n)
    flat[:n, 1] = np.arange(256)[::-1][:n]
    flat[:n, 2] = np.arange(n)
    return rgb


def test_png_through_process_pixels_is_channels_first_float():
    rgb = every_byte_image()
    obs = process_pixels(png_bytes(rgb), expected_channels=3)
    assert obs.shape == (3, rgb.shape[0], rgb.shape[1])
    assert obs.dtype == np.float32
    assert 0.0 <= obs.min() and obs.max() <= 1.0


def test_round_trip_is_exact_for_every_byte_value():
    rgb = every_byte_image()
    back = visual_to_rgb(process_pixels(png_bytes(rgb), expected_channels=3))
    assert back.dtype == np.uint8 and back.shape == rgb.shape
    np.testing.assert_array_equal(back, rgb)


def test_rounding_and_truncating_agree_for_all_bytes():
    """rpc_utils makes float32(b) / 255.0; times 255 gives b back exactly for every byte, so IndustryNav's
    truncating obs_to_rgb and our rounding visual_to_rgb agree. Rounding just does not rely on it."""
    b = np.arange(256, dtype=np.uint8)
    f = np.asarray(b, dtype=np.float32) / 255.0
    assert f.dtype == np.float32
    np.testing.assert_array_equal((f * 255).astype(np.uint8), b)
    np.testing.assert_array_equal(np.rint(f * np.float32(255)).astype(np.uint8), b)


def test_observation_proto_as_unity_sends_it():
    rgb = every_byte_image(40, 30)
    arr = _observation_to_np_array(ego_proto(rgb), expected_shape=[3, 30, 40])
    np.testing.assert_array_equal(visual_to_rgb(arr), rgb)


def test_decision_steps_from_proto_and_indices_by_name():
    rgb = every_byte_image(32, 24)
    info = agent_info(rgb, [1.5, -2.25, 0.5, 0.3], agent_id=7)
    spec = behavior_spec_from_proto(brain(), info)
    names = [s.name for s in spec.observation_specs]
    assert names == [contract.EGO_SENSOR_NAME, contract.VECTOR_SENSOR_NAME]
    assert spec.observation_specs[0].shape == (3, 24, 32)
    assert spec.action_spec.continuous_size == contract.ACTION_SIZE
    decision, terminal = steps_from_proto([info], spec)
    ego, vec = observation_indices(spec.observation_specs)
    assert (ego, vec) == (0, 1)
    assert decision.obs[ego].shape == (1, 3, 24, 32)
    np.testing.assert_array_equal(visual_to_rgb(decision.obs[ego][0]), rgb)
    np.testing.assert_allclose(decision.obs[vec][0], [1.5, -2.25, 0.5, 0.3])
    assert list(decision.agent_id) == [7] and len(terminal) == 0


def test_indices_found_by_name_not_position():
    info = agent_info(every_byte_image(8, 6), [0, 0, 0, 0], agent_id=1)
    info.observations[0].name, info.observations[1].name = "zzz", "ego"  # wrong names
    spec = behavior_spec_from_proto(brain(), info)
    with pytest.raises(RuntimeError, match="lacks"):
        observation_indices(spec.observation_specs)


def test_grayscale_and_batch_and_uint8_inputs():
    gray = np.full((1, 4, 5), 0.5, dtype=np.float32)
    out = visual_to_rgb(gray)
    assert out.shape == (4, 5, 3) and (out == 128).all()
    batch = rgb_to_visual(every_byte_image(5, 4))[None]
    np.testing.assert_array_equal(visual_to_rgb(batch), every_byte_image(5, 4))
    with pytest.raises(ValueError):
        visual_to_rgb(np.zeros((2, 3, 4, 5), np.float32))
    with pytest.raises(ValueError):
        visual_to_rgb(np.zeros((2, 4, 5), np.float32))
