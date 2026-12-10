"""Our side channel and the environment parameters, byte for byte against what C# wrote or read.

The golden bytes come from ML-Agents' own C# OutgoingMessage / SideChannelManager / EnvironmentParametersChannel
(release/4.2.0) and our CampusSideChannel.cs, compiled and run under Mono by tests/csharp/run.sh. Here they meet
the real mlagents_envs Python classes.
"""

import math
import struct
import uuid

import pytest
from mlagents_envs.side_channel.environment_parameters_channel import EnvironmentParametersChannel
from mlagents_envs.side_channel.incoming_message import IncomingMessage
from mlagents_envs.side_channel.side_channel_manager import SideChannelManager

from unity_bridge import contract
from unity_bridge.side_channel import CampusSideChannel, SpawnAck, to_ascii


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def test_uuid_bytes_match_csharp_guid(golden):
    assert uuid.UUID(contract.CHANNEL_UUID).bytes_le.hex() == golden["channel_guid_bytes_hex"]
    assert CampusSideChannel().channel_id == uuid.UUID(golden["channel_uuid"])
    assert (uuid.UUID(contract.ENVIRONMENT_PARAMETERS_CHANNEL_UUID).bytes_le.hex()
            == golden["environment_parameters"]["channel_guid_bytes_hex"])
    assert EnvironmentParametersChannel().channel_id == uuid.UUID(contract.ENVIRONMENT_PARAMETERS_CHANNEL_UUID)


def test_status_from_unity(golden):
    ch = CampusSideChannel()
    g = golden["unity_to_python"]["status"]
    ch.on_message_received(IncomingMessage(bytes.fromhex(g["hex"])))
    assert ch.take_statuses() == [g["text"]]
    assert ch.take_statuses() == []


@pytest.mark.parametrize("key", ["spawn_ack", "spawn_ack_2"])
def test_spawn_ack_from_unity(golden, key):
    ch = CampusSideChannel()
    g = golden["unity_to_python"][key]
    ch.on_message_received(IncomingMessage(bytes.fromhex(g["hex"])))
    assert ch.last_spawn_ack == SpawnAck(f32(g["x"]), f32(g["y"]), f32(g["z"]), f32(g["yaw_deg"]), g["ai_control"])


def test_non_ascii_status_arrives_as_question_marks(golden):
    ch = CampusSideChannel()
    g = golden["unity_to_python"]["status_non_ascii"]
    ch.on_message_received(IncomingMessage(bytes.fromhex(g["hex"])))
    assert ch.take_statuses() == [g["text_received"]]
    assert to_ascii(g["text_sent"]) == g["text_received"]


def test_framed_stream_routes_through_real_manager(golden):
    """SideChannelManager.GetSideChannelMessage's output, through mlagents_envs' SideChannelManager."""
    ch = CampusSideChannel()
    params = EnvironmentParametersChannel()
    framed = bytes.fromhex(golden["unity_to_python"]["framed_all_hex"])
    SideChannelManager([params, ch]).process_side_channel_message(framed)
    g = golden["unity_to_python"]
    assert ch.take_statuses() == [g["status"]["text"], g["status_non_ascii"]["text_received"]]
    assert ch.last_spawn_ack.ai_control is False  # the second ack is the last one
    assert ch.unknown_numbers == []


def test_reset_request_bytes_match_csharp(golden):
    ch = CampusSideChannel()
    ch.request_reset()
    assert [bytes(m).hex() for m in ch.message_queue] == [golden["python_to_unity"]["reset_request_hex"]]


def test_text_bytes_match_csharp(golden):
    ch = CampusSideChannel()
    g = golden["python_to_unity"]["text"]
    ch.send_text(g["text"])
    assert [bytes(m).hex() for m in ch.message_queue] == [g["hex"]]


def test_framing_matches_csharp_reader(golden):
    """Python frames as [16 bytes uuid.bytes_le][int32 length][message]; the C# harness read that layout."""
    ch = CampusSideChannel()
    ch.request_reset()
    ch.send_text("hello from python")
    data = bytes(SideChannelManager([ch]).generate_side_channel_messages())
    guid = bytes.fromhex(golden["channel_guid_bytes_hex"])
    reset = bytes.fromhex(golden["python_to_unity"]["reset_request_hex"])
    text = bytes.fromhex(golden["python_to_unity"]["text"]["hex"])
    assert data == guid + struct.pack("<i", len(reset)) + reset + guid + struct.pack("<i", len(text)) + text


def test_unknown_message_number_is_kept_not_raised():
    ch = CampusSideChannel()
    ch.on_message_received(IncomingMessage(struct.pack("<i", 77)))
    assert ch.unknown_numbers == [77]


def test_environment_parameter_bytes_match_what_csharp_read(golden):
    """Python's set_float_parameter writes the bytes that ML-Agents' C# channel was fed in the harness, where
    GetWithDefault read NaN back as NaN (not the default) and kept the last value per key."""
    params = EnvironmentParametersChannel()
    expected = []
    for m in golden["environment_parameters"]["messages"]:
        value = float("nan") if m["value"] == "nan" else float(m["value"])
        params.set_float_parameter(m["key"], value)
        expected.append(m["hex"])
    assert [bytes(m).hex() for m in params.message_queue] == expected
    nan_bytes = struct.pack("<f", float("nan"))
    assert math.isnan(struct.unpack("<f", nan_bytes)[0])
