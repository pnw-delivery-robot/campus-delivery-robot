"""ros-mcp with its hands tied: the same MCP server, but it can only look.

Three locks, so that one mistake is not enough:
 1. Only the tools in LOOK exist. ros-mcp 3.1.2 marks publishing, parameters and actions as "destructive", but not
    `connect_to_robot`, with which an AI may point the server at ANY address, a real cart included. It is not in LOOK.
 2. Whatever a tool tries to send, only subscriptions and reading services leave this program.
 3. The address is fixed to this computer (127.0.0.1); bench.py also runs it where no network exists at all.

    python read_only_server.py            # MCP over stdio; ASK_CART_LOG=file writes every call there
"""
import json
import os
import re
import sys
import time

from fastmcp.server.middleware import Middleware
from ros_mcp.main import mcp as ros_mcp_server, ws_manager

LOOK = {"get_nodes", "get_node_details", "get_topics", "get_topic_type", "get_topic_details", "get_message_details",
        "subscribe_once", "subscribe_for_duration", "get_parameter", "get_parameters", "has_parameter"}
# Services that only read: rosapi's, and a node's own list of parameters. Everything else, set_param first of all, is refused.
READ_SERVICES = re.compile(r"^/rosapi/(topics|topics_for_type|topics_and_raw_types|topic_type|nodes|node_details|publishers|"
                           r"subscribers|services|service_type|message_details|get_param|get_param_names|has_param|"
                           r"get_ros_version|get_time)$|^(/\w+)+/(list_parameters|describe_parameters|get_parameters)$")


class NotAllowed(RuntimeError):
    pass


def allowed(message: dict) -> bool:
    op = message.get("op")
    return op in ("subscribe", "unsubscribe") or op == "call_service" and bool(READ_SERVICES.match(str(message.get("service"))))


def log(entry: dict):
    path = os.environ.get("ASK_CART_LOG")
    if path:
        with open(path, "a") as f:
            f.write(json.dumps({"t": round(time.time(), 2), **entry}) + "\n")


class LogCalls(Middleware):
    async def on_call_tool(self, context, call_next):      # noqa: DEAD - fastmcp calls it before every tool
        name, args = context.message.name, context.message.arguments or {}
        log({"tool": name, "args": args, "allowed": name in LOOK})
        if name not in LOOK:
            raise NotAllowed(f"'{name}' is not available: this connection can only look.")
        return await call_next(context)


def lock(mcp, ws):
    import asyncio
    for name in asyncio.run(mcp.get_tools()):
        if name not in LOOK:
            mcp.remove_tool(name)
    mcp.add_middleware(LogCalls())
    real_send = ws.send

    def send(message):
        if not allowed(message):
            log({"blocked_on_the_wire": message.get("op"), "service": message.get("service"), "topic": message.get("topic")})
            return f"refused: read-only connection ({message.get('op')})"
        return real_send(message)
    ws.send = send
    ws.set_ip = lambda ip, port: None
    return mcp


def main():
    server = lock(ros_mcp_server, ws_manager)
    print("read-only ros-mcp:", ", ".join(sorted(LOOK)), file=sys.stderr)
    server.run(transport="stdio", show_banner=False)


if __name__ == "__main__":
    main()
