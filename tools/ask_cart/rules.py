"""What we compare the AI with: no AI at all.

first_word(): what a person gets today by reading the first word of /perception/safety.
rules(): a short script that knows the cart's wiring. It was written by someone who knew which faults the bench can make, so on
those it should do well; it can never name a cause nobody thought of.
"""
import json
import math

from bench import look

WORD = {"obstacle": "obstacle_ahead", "walking-in": "obstacle_ahead", "drop-off": "drop_off", "no-command": "route_follower_down",
        "clear": "not_stopped", "slow": "not_stopped"}
INPUT = {"2d-lidar": "lidar_2d_fault", "3d-lidar": "lidar_3d_fault", "curb-left": "curb_left_fault", "curb-right": "curb_right_fault"}


def first_word(status):
    word = status.split()[0]
    if word.startswith("no-data:"):
        return sorted(INPUT[n] for n in word.split(":")[1].split(","))
    return [WORD.get(word, "unknown")]


TOPICS = {"safety": ("/perception/safety", "std_msgs/msg/String"), "odom": ("/odom", "nav_msgs/msg/Odometry"),
          "goal": ("/route/goal", "geometry_msgs/msg/PoseStamped"), "fix": ("/gps/fix", "sensor_msgs/msg/NavSatFix"),
          "joy": ("/cmd_vel_joy", "geometry_msgs/msg/Twist"), "key": ("/cmd_vel_key", "geometry_msgs/msg/Twist"),
          "out": ("/cmd_vel", "geometry_msgs/msg/Twist"), "left": ("/perception/drop_left", "std_msgs/msg/Bool"),
          "right": ("/perception/drop_right", "std_msgs/msg/Bool")}


def rules(bench_id):
    calls = [("subscribe_once", {"topic": t, "msg_type": k, "timeout": 2}) for t, k in TOPICS.values()]
    nodes, *msgs = (json.loads(g) for g in look(bench_id, ("get_nodes", {}), *calls))
    return explain(nodes["nodes"], {name: r.get("msg") for name, r in zip(TOPICS, msgs, strict=True)})


def explain(nodes, m):
    """The causes, from the running programs and the last message of each topic (None: nothing came)."""
    if not m["odom"] or not m["safety"]:
        return ["unknown"]
    if abs(m["odom"]["twist"]["twist"]["linear"]["x"]) > 0.02:
        return ["not_stopped"]
    causes = in_the_way(m["safety"]["data"])
    if any(m[s] and m[s]["data"] for s in ("left", "right")):
        causes.add("drop_off")
    causes |= nobody_drives(nodes, m)
    if m["out"] and abs(m["out"]["linear"]["x"]) > 0.05:
        causes.add("motors_not_following")
    return sorted(causes) or ["unknown"]


def in_the_way(text):
    """Sensors the monitor misses, and whether one of the others sees something too close."""
    word, status = text.split()[0], dict(p.split("=", 1) for p in text.split() if "=" in p)
    causes = set(first_word(word)) if word.startswith("no-data") else set()

    def metres(name, dead):
        try:
            v = float(status[name])
            return math.inf if dead in causes or math.isnan(v) else v
        except ValueError:
            return math.inf
    if min(metres("clear_m", "lidar_2d_fault"), metres("clear3d_m", "lidar_3d_fault")) <= float(status["stop_m"]) or word == "walking-in":
        causes.add("obstacle_ahead")
    return causes


def nobody_drives(nodes, m):
    """Why the route follower asks for nothing, if it doesn't."""
    if m["joy"] or m["key"]:
        return {"held_by_person"}
    if "/route_follower" not in nodes:
        return {"route_follower_down"}
    if m["goal"] and m["odom"]["pose"]["pose"]["position"]["x"] > m["goal"]["pose"]["position"]["x"] - 0.3:
        return {"arrived"}
    if not m["fix"] or m["fix"]["status"]["status"] < 0:
        return {"gps_lost"}
    return set()
