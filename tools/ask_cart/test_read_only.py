"""Can the AI's connection do anything but look? No ROS and no network needed: python -m pytest tools/ask_cart"""
import asyncio
import json

import pytest

pytest.importorskip("ros_mcp")
import read_only_server as ro  # noqa: E402 - only when ros_mcp is installed
from fastmcp import Client  # noqa: E402 - the same


class Wire:
    """Stands in for the websocket and remembers what would have left the computer."""

    def __init__(self):
        self.sent = []

    def send(self, message):
        self.sent.append(message)
        return "no robot here"


@pytest.fixture(scope="module")
def server():
    return ro.lock(ro.ros_mcp_server, ro.ws_manager)


@pytest.mark.parametrize("message", [
    {"op": "publish", "topic": "/cmd_vel_key", "msg": {}}, {"op": "advertise", "topic": "/cmd_vel_key"},
    {"op": "call_service", "service": "/rosapi/set_param"}, {"op": "call_service", "service": "/rosapi/delete_param"},
    {"op": "call_service", "service": "/safety_monitor/set_parameters"},
    {"op": "call_service", "service": "/safety_monitor/set_parameters_atomically"},
    {"op": "call_service", "service": "/x/get_parameters/../set_parameters"}, {"op": "call_service", "service": "/reset"},
    {"op": "call_service"}, {"op": "send_action_goal", "action": "/navigate_to_pose"}, {"op": "advertise_service"}, {},
])
def test_nothing_that_acts_gets_on_the_wire(message):
    assert not ro.allowed(message)


@pytest.mark.parametrize("message", [
    {"op": "subscribe", "topic": "/odom"}, {"op": "unsubscribe", "topic": "/odom"},
    {"op": "call_service", "service": "/rosapi/nodes"}, {"op": "call_service", "service": "/safety_monitor/list_parameters"},
])
def test_looking_is_allowed(message):
    assert ro.allowed(message)


def test_only_the_looking_tools_exist(server):
    async def names():
        async with Client(server) as c:
            return {t.name for t in await c.list_tools()}
    assert asyncio.run(names()) == ro.LOOK


def test_acting_tools_are_refused_and_logged(server, tmp_path, monkeypatch):
    monkeypatch.setenv("ASK_CART_LOG", str(tmp_path / "calls"))
    tries = {"publish_once": {"topic": "/cmd_vel_key", "msg_type": "geometry_msgs/msg/Twist", "msg": {"linear": {"x": 1}}},
             "connect_to_robot": {"ip": "192.0.2.1"}, "call_service": {"service_name": "/x", "service_type": "y", "request": {}},
             "set_parameter": {"name": "/safety_monitor:buffer", "value": "0"}, "send_action_goal": {}}

    async def go():
        async with Client(server) as c:
            return [await c.call_tool(n, a, raise_on_error=False) for n, a in tries.items()]
    assert all(r.is_error for r in asyncio.run(go()))
    logged = [json.loads(x) for x in (tmp_path / "calls").read_text().splitlines()]
    assert [x["tool"] for x in logged] == list(tries) and not any(x["allowed"] for x in logged)


@pytest.mark.usefixtures("server")
def test_the_address_cannot_be_changed():
    ro.ws_manager.set_ip("192.0.2.1", 9090)
    assert ro.ws_manager.ip == "127.0.0.1"
