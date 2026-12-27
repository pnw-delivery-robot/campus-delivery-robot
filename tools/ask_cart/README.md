# Ask the cart why it stopped

**Computer only.** A pretend cart stops for a reason we chose, and somebody (Claude, a script, you) has to find it by looking at its ROS 2 topics.
Result and pass line: [docs/ideas/2026-12-25-ros-mcp.md](../../docs/ideas/2026-12-25-ros-mcp.md).

Real: the mux, the curb detector, the 3D lidar check and the safety monitor, from pull request 74. Pretend: every sensor, the motors and the
route follower (`cart_stub.py`). It says nothing about how the cart drives; that is Unity's job.

| File | Does |
| --- | --- |
| `bench.py`, `inner.sh`, `cart_stub.py` | one pretend cart in a network of its own: only that computer, no way out, no way in |
| `read_only_server.py` | ROS MCP that can only look. `test_read_only.py` tries to get past it |
| `cases.py`, `run_cases.py`, `broken_parts.py` | the 24 cases, and the 5 breakdowns nobody listed |
| `rules.py` | the script without AI |
| `inspect_task.py` | scores it with Inspect AI |
| `cart_guide.md`, `guide_no_list.md`, `ask_task.md` | what the asked Claude gets to read (the first two as `/tmp/ask/guide.md`) |

## Run it

Linux, as root (it makes a network without a way out). Two Pythons: ROS 2 Jazzy as in `environment.yml` plus `ros-jazzy-rosbridge-suite`,
and a plain one with `pip install ros-mcp==3.1.2 inspect-ai==0.3.298 pytest`. Build pull request 74's `cart_perception`, `cart_description` and
`cart_bringup` with colcon. With ROS 2 active:

```bash
export ASK_CART_WS=/path/to/colcon_ws ASK_CART_PY=/path/to/plain/python ROS_PYPATH=$PYTHONPATH; unset PYTHONPATH
$ASK_CART_PY run_cases.py up practice /tmp/practice     # prints the carts' names; /tmp/practice/key.json has the answers
$ASK_CART_PY bench.py look NAME subscribe_once '{"topic": "/perception/safety", "msg_type": "std_msgs/msg/String"}'
$ASK_CART_PY run_cases.py down /tmp/practice
$ASK_CART_PY -m pytest test_read_only.py                # needs no ROS
```

At most 8 carts at once on 4 processor cores: with more, the safety monitor may stop because the computer is late.

**Never point this at the real cart.** rosbridge lets any program that reaches it drive, without a password. The read-only server only ties
the hands of the AI that uses it.
