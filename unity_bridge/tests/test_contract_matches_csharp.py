"""Every name and number in unity_bridge/contract.py equals its C# twin (read from the .cs source)."""

import re

from unity_bridge import contract


def _const(source: str, name: str) -> str:
    m = re.search(r"public const (?:string|int|float) " + re.escape(name) + r"\s*=\s*([^;]+);", source)
    assert m, f"no public const {name} in the C# source"
    return m.group(1).strip().strip('"')


def test_cart_agent_constants(csharp_bridge):
    src = (csharp_bridge / "CartAgent.cs").read_text()
    assert _const(src, "CampusBehaviorName") == contract.BEHAVIOR_BASE_NAME
    assert int(_const(src, "ActionSize")) == contract.ACTION_SIZE
    assert int(_const(src, "MoveIndex")) == contract.MOVE_INDEX
    assert int(_const(src, "StrafeIndex")) == contract.STRAFE_INDEX
    assert int(_const(src, "LookIndex")) == contract.LOOK_INDEX
    assert int(_const(src, "VectorObservationSize")) == contract.VECTOR_OBSERVATION_SIZE
    assert _const(src, "SpawnXParameter") == contract.SPAWN_X
    assert _const(src, "SpawnYParameter") == contract.SPAWN_Y
    assert _const(src, "SpawnZParameter") == contract.SPAWN_Z
    assert _const(src, "SpawnRotParameter") == contract.SPAWN_ROT
    assert _const(src, "UseAiControlParameter") == contract.USE_AI_CONTROL
    assert _const(src, "MoveScaleParameter") == contract.MOVE_SCALE
    assert _const(src, "LookScaleParameter") == contract.LOOK_SCALE


def test_vector_observation_has_four_add_observation_calls(csharp_bridge):
    src = (csharp_bridge / "CartAgent.cs").read_text()
    body = src[src.index("public override void CollectObservations"):]
    body = body[: body.index("\n        }\n")]
    assert body.count("sensor.AddObservation(") == contract.VECTOR_OBSERVATION_SIZE


def test_camera_rig_constants(csharp_bridge):
    src = (csharp_bridge / "CartCameraRig.cs").read_text()
    assert _const(src, "DefaultSensorName") == contract.EGO_SENSOR_NAME
    assert _const(src, "WidthArgument") == contract.EGO_WIDTH_ARG
    assert _const(src, "HeightArgument") == contract.EGO_HEIGHT_ARG
    assert "Sensor.ObservationStacks = 1;" in src  # more would rename the sensor (StackingSensor)


def test_side_channel_constants(csharp_bridge, golden):
    src = (csharp_bridge / "CampusSideChannel.cs").read_text()
    assert _const(src, "ChannelUuid") == contract.CHANNEL_UUID
    enum = dict((k, int(v)) for k, v in re.findall(r"^\s*(\w+)\s*=\s*(\d+),", src, re.M))
    assert enum == {"Status": contract.MSG_STATUS, "ResetRequest": contract.MSG_RESET_REQUEST,
                    "SpawnAck": contract.MSG_SPAWN_ACK, "Text": contract.MSG_TEXT}
    assert golden["message_numbers"] == enum
    assert golden["channel_uuid"] == contract.CHANNEL_UUID


def test_golden_is_from_the_current_csharp(csharp_bridge, golden):
    """The golden file must be regenerated (tests/csharp/run.sh) when the C# channel changes."""
    assert "4.2.0" in golden["mlagents_source"]
    assert golden["generated_by"].startswith("unity_bridge/tests/csharp/run.sh")
