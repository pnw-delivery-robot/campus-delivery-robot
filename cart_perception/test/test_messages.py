"""No program of the cart may pass messages through shared memory or over the network (cart_perception/messages.py). With ROS and in real time: tests/stop_chain_check.py"""
from pathlib import Path
from xml.etree import ElementTree

import pytest

from cart_perception import messages

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "cart_perception" / "config" / "this_computer_only.xml"
LAUNCH_FILES = sorted(ROOT.glob("cart_*/launch/*.py"))


@pytest.mark.parametrize("env", [{}, {"ROS_AUTOMATIC_DISCOVERY_RANGE": "SUBNET"}, {"ROS_AUTOMATIC_DISCOVERY_RANGE": "LOCALHOST"}, {"ROS_LOCALHOST_ONLY": "1"}, {"RMW_IMPLEMENTATION": ""},
                                 {"FASTRTPS_DEFAULT_PROFILES_FILE": "somebody's own"}, {"FASTDDS_BUILTIN_TRANSPORTS": "SHM"}, {"RMW_IMPLEMENTATION": "rmw_fastrtps_dynamic_cpp"}])
def test_only_the_file_decides_whatever_was_set_before(env):
    new = {**env, **messages.settings(env, "f")}
    assert new["FASTRTPS_DEFAULT_PROFILES_FILE"] == "f" and new["ROS_AUTOMATIC_DISCOVERY_RANGE"] == "SYSTEM_DEFAULT" and new.get("ROS_LOCALHOST_ONLY", "0") == "0"


def test_a_messaging_library_nobody_tried_is_refused():
    with pytest.raises(RuntimeError, match="nobody knows"):
        messages.settings({"RMW_IMPLEMENTATION": "rmw_cyclonedds_cpp"}, "f")


def test_the_file_knows_one_way_only_and_it_ends_at_this_computer():
    ns = {"d": "http://www.eprosima.com"}
    root = ElementTree.parse(FILE).getroot()
    assert [t.text for t in root.findall(".//d:transport_descriptor/d:type", ns)] == ["UDPv4"]
    assert [t.text for t in root.findall(".//d:interfaceWhiteList/d:address", ns)] == ["127.0.0.1"]
    assert root.find(".//d:useBuiltinTransports", ns).text == "false"


@pytest.mark.parametrize("file", LAUNCH_FILES, ids=lambda f: f.name)
def test_every_launch_file_sets_it_before_its_first_program(file):
    text = file.read_text(encoding="utf-8")
    assert "LaunchDescription([\n        *messages.on_this_computer(),\n" in text
