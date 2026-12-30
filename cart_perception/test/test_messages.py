"""No program of the cart may pass messages through shared memory (cart_perception/messages.py). With ROS and in real time: tests/stop_chain_check.py"""
from pathlib import Path
from xml.etree import ElementTree

import pytest

from cart_perception import messages

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "cart_perception" / "config" / "this_computer_only.xml"
LAUNCH_FILES = sorted(ROOT.glob("cart_*/launch/*.py"))


@pytest.mark.parametrize("env", [{}, {"ROS_AUTOMATIC_DISCOVERY_RANGE": "SUBNET"}, {"ROS_LOCALHOST_ONLY": "0"}])
def test_a_laptop_may_listen_unless_somebody_said_no(env):
    assert messages.settings(env, "f") == {"FASTDDS_BUILTIN_TRANSPORTS": "UDPv4"}


@pytest.mark.parametrize("env", [{"ROS_AUTOMATIC_DISCOVERY_RANGE": "LOCALHOST"}, {"ROS_AUTOMATIC_DISCOVERY_RANGE": "localhost"}, {"ROS_LOCALHOST_ONLY": "1"},
                                 {"ROS_LOCALHOST_ONLY": "1", "ROS_AUTOMATIC_DISCOVERY_RANGE": "SUBNET"}])
def test_what_was_kept_to_this_computer_stays_there(env):
    new = {**env, **messages.settings(env, "f")}
    assert new["FASTRTPS_DEFAULT_PROFILES_FILE"] == "f" and new["ROS_AUTOMATIC_DISCOVERY_RANGE"] == "SYSTEM_DEFAULT" and new.get("ROS_LOCALHOST_ONLY", "0") == "0"


def test_another_messaging_library_is_left_alone():
    assert messages.for_this_computer({"RMW_IMPLEMENTATION": "rmw_cyclonedds_cpp", "ROS_AUTOMATIC_DISCOVERY_RANGE": "LOCALHOST"}) == {}


def test_the_file_knows_one_way_only_and_it_ends_at_this_computer():
    ns = {"d": "http://www.eprosima.com"}
    root = ElementTree.parse(FILE).getroot()
    assert [t.text for t in root.findall(".//d:transport_descriptor/d:type", ns)] == ["UDPv4"]
    assert [t.text for t in root.findall(".//d:interfaceWhiteList/d:address", ns)] == ["127.0.0.1"]
    assert root.find(".//d:useBuiltinTransports", ns).text == "false"


@pytest.mark.parametrize("file", LAUNCH_FILES, ids=lambda f: f.name)
def test_every_launch_file_sets_it_before_its_first_program(file):
    text = file.read_text(encoding="utf-8")
    assert "LaunchDescription([\n        *messages.without_shared_memory(),\n" in text
