"""Start and stop one pretend cart in a network of its own, or look at one through the read-only server.

    python bench.py start scenario.json ID     # needs root (network namespaces), a sourced ROS 2 and --ws or ASK_CART_WS
    python bench.py look ID TOOL '{"json": "arguments"}'
    python bench.py tools ID
    python bench.py stop ID
Each bench lives in /tmp/ask_cart/ID (ASK_CART_HOME). COMPUTER ONLY, see cart_stub.py.
"""
import argparse
import asyncio
import contextlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("ASK_CART_HOME", "/tmp/ask_cart"))
PY = os.environ.get("ASK_CART_PY", sys.executable)          # the Python that has ros-mcp


def server_command(bench_id):
    """The read-only MCP server, inside that bench's network. Also what Inspect or Claude Code would be given."""
    d = HOME / bench_id
    return "nsenter", ["-t", (d / "pid").read_text().strip(), "-n", "env", "-u", "PYTHONPATH", f"ASK_CART_LOG={d / 'calls.jsonl'}", PY,
                       str(HERE / "read_only_server.py")]


async def session(bench_id, calls):
    """Run [(tool, args)] over one connection; calls=None lists the tools."""
    from fastmcp import Client
    from fastmcp.client.transports import StdioTransport
    cmd, args = server_command(bench_id)
    with open(HOME / bench_id / "server.log", "a") as log:
        return await _ask(Client(StdioTransport(cmd, args, log_file=log)), calls)


async def _ask(client, calls):
    async with client as c:
        if calls is None:
            return await c.list_tools()
        out = []
        for name, a in calls:
            r = await c.call_tool(name, a, raise_on_error=False)
            out.append("\n".join(getattr(b, "text", "[not text]") for b in r.content))
        return out


def look(bench_id, *calls):
    return asyncio.run(session(bench_id, list(calls)))


def read(bench_id):
    """The four things that tell whether the bench is up and what the monitor says."""
    got = look(bench_id, *(("subscribe_once", {"topic": t, "msg_type": k, "timeout": 3}) for t, k in (
        ("/perception/safety", "std_msgs/msg/String"), ("/odom", "nav_msgs/msg/Odometry"), ("/cmd_vel", "geometry_msgs/msg/Twist"))))
    try:
        s, o, c = (json.loads(g)["msg"] for g in got)
        return {"safety": s["data"], "x": o["pose"]["pose"]["position"]["x"], "v": o["twist"]["twist"]["linear"]["x"],
                "asked": c["linear"]["x"]}
    except (KeyError, ValueError):
        return None


def start(scenario, bench_id, ws, settle=5.0, limit=60.0):
    d = HOME / bench_id
    d.mkdir(parents=True)
    (d / "scenario.json").write_text(json.dumps(scenario))
    with open(d / "scenario.json") as given, open(d / "inner.log", "w") as log:
        p = subprocess.Popen(["unshare", "--net", "--ipc", "--mount", "--pid", "--fork", "--mount-proc", "--kill-child", "bash",
                              str(HERE / "inner.sh"), str(Path(ws).resolve()), str(d)], stdin=given,
                             stdout=subprocess.DEVNULL, stderr=log, start_new_session=True)
    (d / "scenario.json").unlink()      # the program keeps it open; the answer must not lie about in the folder
    (d / "outer_pid").write_text(str(p.pid))
    t0, wants_stop = time.time(), bool(scenario["faults"]) or scenario.get("goal_m", 400) < 100
    while time.time() - t0 < limit:
        time.sleep(1)
        kids = subprocess.run(["pgrep", "-P", str(p.pid)], capture_output=True, text=True, check=False).stdout.split()
        if p.poll() is not None:
            break
        if not kids:
            continue
        (d / "pid").write_text(kids[0])
        s = read(bench_id)
        if s and s["x"] > 1.5 and (abs(s["v"]) < 0.01) == wants_stop:
            time.sleep(settle)
            s = read(bench_id)
            if s and (abs(s["v"]) < 0.01) == wants_stop:
                (d / "calls.jsonl").unlink(missing_ok=True)     # those were ours
                return s
    stop(bench_id)
    raise SystemExit(f"bench {bench_id} did not reach the wanted state in {limit:.0f} s, see {d}")


def stop(bench_id):
    """Ends only what start() began, by its recorded process id."""
    with contextlib.suppress(ProcessLookupError):       # already ended
        os.killpg(int((HOME / bench_id / "outer_pid").read_text()), signal.SIGTERM)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("start", "stop", "look", "tools"))
    ap.add_argument("rest", nargs="+")
    ap.add_argument("--ws", default=os.environ.get("ASK_CART_WS"))
    a = ap.parse_args()
    if a.what == "start":
        print(json.dumps(start(json.loads(Path(a.rest[0]).read_text()), a.rest[1], a.ws)))
    elif a.what == "stop":
        stop(a.rest[0])
    elif a.what == "tools":
        for t in asyncio.run(session(a.rest[0], None)):
            print(f"{t.name}: {t.description.splitlines()[0]}\n    arguments: {json.dumps(t.inputSchema.get('properties', {}))}")
    else:
        print(look(a.rest[0], (a.rest[1], json.loads(a.rest[2]) if len(a.rest) > 2 else {}))[0])


if __name__ == "__main__":
    main()
