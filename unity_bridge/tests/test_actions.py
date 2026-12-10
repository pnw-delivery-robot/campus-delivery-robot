"""Action layout and signs, through the real ActionTuple / ActionSpec, and the yaw conventions."""

import math

import numpy as np
import pytest
from mlagents_envs.base_env import ActionSpec, ActionTuple
from mlagents_envs.exception import UnityActionException

from unity_bridge import contract
from unity_bridge.env import Spawn, heading_from_unity_yaw, to_action, unity_yaw_from_heading


def test_action_layout_is_industrynav_move_strafe_look():
    a = to_action(0.6, 0.0)
    assert a.shape == (1, 3) and a.dtype == np.float32
    assert a[0, contract.MOVE_INDEX] == pytest.approx(0.6)
    assert a[0, contract.STRAFE_INDEX] == 0.0
    assert a[0, contract.LOOK_INDEX] == 0.0


def test_turn_left_positive_becomes_look_right_positive_degrees():
    a = to_action(0.0, 1.0)  # 1 rad/s to the left
    assert a[0, contract.LOOK_INDEX] == pytest.approx(-math.degrees(1.0))
    assert to_action(0.0, -0.5)[0, contract.LOOK_INDEX] == pytest.approx(math.degrees(0.5))


def test_scales_divide():
    a = to_action(0.5, 0.1, move_scale=0.5, look_scale=2.0)
    assert a[0, contract.MOVE_INDEX] == pytest.approx(1.0)
    assert a[0, contract.LOOK_INDEX] == pytest.approx(-math.degrees(0.1) / 2.0)


def test_real_action_spec_accepts_it():
    spec = ActionSpec.create_continuous(contract.ACTION_SIZE)
    tup = ActionTuple(continuous=to_action(0.3, -0.2))
    assert spec._validate_action(tup, 1, contract.BEHAVIOR_NAME) is tup
    with pytest.raises(UnityActionException):
        spec._validate_action(ActionTuple(continuous=np.zeros((1, 2), np.float32)), 1, contract.BEHAVIOR_NAME)


def test_non_finite_commands_are_refused():
    with pytest.raises(ValueError):
        to_action(float("nan"), 0.0)
    with pytest.raises(ValueError):
        to_action(0.0, float("inf"))


@pytest.mark.parametrize("heading,yaw", [(0.0, 90.0), (math.pi / 2, 0.0), (math.pi, 270.0), (-math.pi / 2, 180.0)])
def test_unity_yaw_matches_campus_frame(heading, yaw):
    """Runtime/Campus/CampusManifest.cs CampusFrame.YawToUnityDegrees: Repeat(90 - degrees(heading), 360)."""
    assert unity_yaw_from_heading(heading) == pytest.approx(yaw)
    back = heading_from_unity_yaw(yaw)
    assert math.cos(back) == pytest.approx(math.cos(heading)) and math.sin(back) == pytest.approx(math.sin(heading))


def test_spawn_coerce_and_from_campus():
    assert Spawn.coerce((1, 2)) == Spawn(1.0, 2.0)
    assert Spawn.coerce([1, 2, 30, 0.5]) == Spawn(1.0, 2.0, 30.0, 0.5)
    assert Spawn.coerce({"x": 1, "z": 2, "yaw_deg": 45}) == Spawn(1.0, 2.0, 45.0)
    assert Spawn.from_campus(-60.0, -140.0, math.pi) == Spawn(-60.0, -140.0, 270.0)
    with pytest.raises(ValueError):
        Spawn.coerce([1])
