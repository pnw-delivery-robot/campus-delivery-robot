#!/usr/bin/env python3
"""Does a trip wait for Start? The real route_feed, hand_drive and twist_mux with a pretend Nav2, cart and sensors. SIMULATION ONLY.

    source install/setup.bash && python tests/route_start_check.py            # about a minute, a JSON line for each case, exit code 1 if one fails
    python tests/route_start_check.py --case moved_off_the_route              # one of them

The pretend Nav2 drives straight to every goal it is given, on /cmd_vel_auto; the pretend cart moves only by what comes out of the mux. A
person's 40 s of patience are 4 s here (GIVE_UP), and the cart does 2 m/s, so that a trip of 30 m is over soon.

A case that fails while the pretend sensors were silent for 0.4 s says nothing about the programs: a computer that busy locks a real cart too. It
is driven again, alone, until it says something, AGAIN times at most; still nothing is a failure. A case that fails with the sensors awake counts at once. The line says how
long they were silent.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import signal
import subprocess
import sys
import threading
import time
from contextlib import suppress

import rclpy
from geometry_msgs.msg import PoseStamped, TransformStamped, Twist
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import OccupancyGrid, Path
from rclpy.action import ActionServer, CancelResponse
from rclpy.executors import ExternalShutdownException, SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rclpy.task import Future
from sensor_msgs.msg import PointCloud2
from std_msgs.msg import Bool, Empty, String
from tf2_msgs.msg import TFMessage

AGAIN = 4
DRIVE_AGAIN = 3                                        # exit code of a case that says nothing
# Messages go over the network code of this computer, not through shared memory. With it Fast DDS held the pretend safety monitor for 1/3 to 2 s now and then, while it
# looked at the memory of a program that had just started, and the programs then rightly saw a silent sensor. ROS adds shared memory by itself under LOCALHOST.
# The cart's own safety monitor is held up the same way: that is a fault of the cart and has a check and a pull request of its own, not a matter of this check.
NETWORK_ONLY = {"FASTDDS_BUILTIN_TRANSPORTS": "UDPv4", "ROS_AUTOMATIC_DISCOVERY_RANGE": "SUBNET"}
VOID = 0.4                                             # s that the pretend sensors may fall silent: from 0.5 s on hand_drive locks the cart, and is right
GIVE_UP, LONG = 4.0, 9.0                               # s: route_feed's patience in this check, and well over twice that
RESTART = 20.0                                         # s: its patience where a launch file has to start again meanwhile, which alone takes 4 s on a busy computer
LENGTH, SPEED = 30.0, 2.0                              # m and m/s
LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
ROUTE_FEED = "import cart_navigation.route_feed as r; r.GIVE_UP = {}; r.main()"
START, STANDS = "waiting for someone to press Start", "the cart to stand on the route and look along it"


def straight(y: float = 0.0, length: float = LENGTH) -> Path:
    r = Path()
    r.header.frame_id = "map"
    for x in (0.0, length):
        r.poses.append(PoseStamped())
        r.poses[-1].pose.position.x, r.poses[-1].pose.position.y = x, y
    return r


class World(Node):
    """Everything round the three programs"""

    def __init__(self):
        super().__init__("pretend_world")
        self.x, self.y, self.heading, self.goals, self.cancelled, self.driving = 0.0, 0.0, 0.0, [], 0, None
        self.asked, self.asked_at, self.mission, self.locked, self.moved = 0.0, -math.inf, "", True, 0.0
        self.points_on, self.word, self.safety_word, self.silent = True, "sure", "clear", 0.0
        self.nav = ActionServer(self, NavigateToPose, "navigate_to_pose", self._goal,
                                handle_accepted_callback=self._accepted, cancel_callback=lambda _: CancelResponse.ACCEPT)
        make = self.create_publisher
        self.tf, self.points = make(TFMessage, "/tf", 20), make(PointCloud2, "/nav/points", qos_profile_sensor_data)
        self.safety, self.position = make(String, "/perception/safety", 10), make(String, "/position/state", LATCHED)
        self.auto, self.route = make(Twist, "/cmd_vel_auto", 10), make(Path, "/route", LATCHED)
        self.start, self.hold = make(Empty, "/drive/resume", 10), make(Empty, "/drive/hold", 10)
        self.walk = OccupancyGrid()                    # nothing near to compare: the walk map itself is somebody else's check
        self.walk.header.frame_id, self.walk.info.resolution, self.walk.info.width, self.walk.info.height = "map", .5, 100, 40
        self.walk.info.origin.position.x, self.walk.info.origin.position.y, self.walk.data = -5.0, -10.0, [0] * 4000
        for topic in ("/walk_map", "/walk_map_wide"):
            pub = make(OccupancyGrid, topic, LATCHED)
            pub.publish(self.walk)
        self.costmaps = [make(OccupancyGrid, f"/{n}_costmap/costmap", 1) for n in ("local", "global")]
        self.create_subscription(Twist, "/cmd_vel_in", self._asked, 10)
        self.create_subscription(String, "/mission/state", lambda m: setattr(self, "mission", m.data), LATCHED)
        self.create_subscription(Bool, "/drive/auto_locked", lambda m: setattr(self, "locked", m.data), 10)
        self.create_timer(.05, self._tick)
        self.create_timer(.05, self._nav2)
        self.create_timer(.5, lambda: [p.publish(self.walk) for p in self.costmaps])

    def _asked(self, m):
        self.asked, self.asked_at = m.linear.x, time.monotonic()

    def _tick(self):
        v = self.asked if time.monotonic() - self.asked_at < .3 else 0.0
        self.x, self.y = self.x + v * .05 * math.cos(self.heading), self.y + v * .05 * math.sin(self.heading)
        self.moved += abs(v) * .05
        t = TransformStamped(child_frame_id="base_link")
        t.header.stamp, t.header.frame_id = self.get_clock().now().to_msg(), "map"
        t.transform.translation.x, t.transform.translation.y = self.x, self.y
        t.transform.rotation.z, t.transform.rotation.w = math.sin(self.heading / 2), math.cos(self.heading / 2)
        self.tf.publish(TFMessage(transforms=[t]))
        if self.points_on:
            self.points.publish(PointCloud2())
        self.position.publish(String(data=self.word))

    def heartbeat(self):
        """The pretend safety monitor, 20 words a second in a thread of its own, and the longest it was ever silent"""
        last = time.monotonic()
        while rclpy.ok():
            self.safety.publish(String(data=f"{self.safety_word} clear_m=5.00 by=-"))
            now = time.monotonic()
            self.silent, last = max(self.silent, now - last), now
            time.sleep(.05)

    # ---- the pretend Nav2
    def _accepted(self, handle):
        self.goals.append((time.monotonic(), handle.request.pose.pose.position.x, self.locked))
        self._over("abort")                            # a new goal replaces the old one
        self.driving, self.how_it_ended = handle, Future(executor=self.executor)
        handle.execute()

    async def _goal(self, handle):
        getattr(handle, await self.how_it_ended)()
        return NavigateToPose.Result()

    def _over(self, how):
        if self.driving is not None:
            self.driving = None
            self.how_it_ended.set_result(how)

    def _nav2(self):
        """Drives to the goal, 20 commands a second"""
        if self.driving is None:
            return
        left = self.driving.request.pose.pose.position.x - self.x
        if self.driving.is_cancel_requested:
            self.cancelled += 1
            self._over("canceled")
        elif left <= .05:
            self._over("succeed")
        else:
            m = Twist()
            m.linear.x = min(SPEED, 5 * left + .1)
            self.auto.publish(m)


class Run:
    """One case: the programs, the world, and what a person does"""

    def __init__(self, patience):
        rclpy.init()
        self.world, self.programs, self.problems = World(), {}, []
        executor = SingleThreadedExecutor()            # six threads that take turns at Python's one lock kept the pretend safety monitor from it for up to 1.9 s
        executor.add_node(self.world)
        threading.Thread(target=self._spin, args=(executor,), daemon=True).start()
        threading.Thread(target=self.world.heartbeat, daemon=True).start()
        self.run("control", ["ros2", "launch", "cart_bringup", "control.launch.py", "log:=false"])
        self.until("hand_drive speaks", lambda: self.world.count_publishers("/drive/auto_locked") > 0 and self.world.count_publishers("/cmd_vel_in") > 0, 20)
        self.run("route_feed", [sys.executable, "-c", ROUTE_FEED.format(patience)])

    @staticmethod
    def _spin(executor):
        with suppress(ExternalShutdownException):      # the case is over
            executor.spin()

    def run(self, name, words):
        self.programs[name] = subprocess.Popen(words, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

    def stop(self, name, how=signal.SIGINT):
        os.killpg(self.programs.pop(name).pid, how)

    def expect(self, what, true):
        if not true:
            w = self.world
            self.problems.append(f"{what}: not so. mission '{w.mission}', x {w.x:.1f}, goals {[(round(g[1], 1), g[2]) for g in w.goals]}")

    def until(self, what, true, seconds=6.0):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if true():
                return
            time.sleep(.02)
        self.expect(f"{what} within {seconds:g} s", False)

    def press_start(self):
        """hand_drive counts presses under 1 s apart as one"""
        time.sleep(1.1)
        self.world.start.publish(Empty())
        self.until("Start is taken", lambda: not self.world.locked, 1)

    def push(self, dx=0.0, dy=0.0):
        """Somebody moves the cart by hand, at 1.5 m/s: a place that jumps is a wrong place"""
        for _ in range(steps := math.ceil(math.hypot(dx, dy) / 1.5 / .05)):
            self.world.x, self.world.y = self.world.x + dx / steps, self.world.y + dy / steps
            time.sleep(.05)

    def say(self, word, seconds=6.0):
        self.until(f"it says '{word}'", lambda: word in self.world.mission, seconds)

    def stands(self, seconds, word=START):
        """Nothing moves, nothing is asked of Nav2 and nobody is called"""
        goals, moved, end = len(self.world.goals), self.world.moved, time.monotonic() + seconds
        while time.monotonic() < end:
            if word not in self.world.mission:
                break
            time.sleep(.02)
        self.expect(f"it says '{word}' for {seconds:g} s", word in self.world.mission)
        self.expect("no goal and no movement meanwhile", len(self.world.goals) == goals and self.world.moved == moved)

    def arrives(self):
        self.say("arrived", 60)                        # 13 s on an idle computer; a busy one moves the pretend cart more slowly
        self.expect("it is at the end of the route", self.world.x > LENGTH - 1.5)
        self.expect("no goal while the lock was on", not any(g[2] for g in self.world.goals))

    def on_the_way(self):
        """Start pressed, route given, the first metres driven"""
        self.press_start()
        self.world.route.publish(straight())
        self.until("it drives", lambda: self.world.x > 5, 12)

    def taken_by_hand(self):
        cancelled = self.world.cancelled
        self.world.hold.publish(Empty())
        self.until("Nav2's goal is cancelled", lambda: self.world.cancelled > cancelled, 1.5)
        self.say(START, 1)
        time.sleep(.5)

    def end(self):
        for name in list(self.programs):
            self.stop(name)
        time.sleep(.3)
        return self.problems


# ---- the cases
def start_before_the_route(r):
    r.press_start()
    r.world.route.publish(straight())
    r.say("driving")
    r.arrives()


def start_late(r):
    r.world.route.publish(straight())
    r.say(START)
    r.stands(LONG)
    r.press_start()
    r.say("driving", 3)
    r.arrives()


def never_started_with_the_cart_elsewhere(r):
    r.world.y = 4.0                                    # it is still being pushed to the start
    r.world.route.publish(straight())
    r.say("the cart to stand at the start of the route, someone to press Start")
    r.stands(LONG, "someone to press Start")


def a_sensor_missing_before_start_still_calls(r):
    r.world.route.publish(straight())
    r.say(START)
    r.stands(LONG)
    r.world.points_on = False
    r.say("waiting for lidar points", 3)
    r.expect("it waits for the sensor before it calls", not r.world.mission.startswith("needs a person"))
    r.say("needs a person: still waiting for lidar points", GIVE_UP + 2)


def driven_by_hand_on_the_way(r):
    r.on_the_way()
    r.taken_by_hand()
    r.push(6.0)
    r.stands(LONG)
    before = len(r.world.goals)
    r.press_start()
    r.until("it goes on, to a place ahead of where it was put", lambda: len(r.world.goals) > before and r.world.goals[-1][1] > 11, 3)
    r.arrives()


def pushed_back(r):
    r.on_the_way()
    r.taken_by_hand()
    r.push(-4.5)
    r.press_start()
    r.arrives()


def moved_off_the_route(r):
    r.on_the_way()
    r.taken_by_hand()
    r.push(dy=2.5)
    r.say(STANDS, 2)
    r.stands(LONG, "someone to press Start")
    r.press_start()
    r.stands(2, STANDS)
    r.push(dy=-2.2)
    r.arrives()


def left_looking_back(r):
    r.on_the_way()
    r.taken_by_hand()
    r.world.heading = math.pi
    r.press_start()
    r.stands(GIVE_UP - 2, STANDS)
    r.say("needs a person: still waiting for " + STANDS, 4)


def the_lock_goes_silent(r):
    r.on_the_way()
    cancelled = r.world.cancelled
    r.stop("control", signal.SIGKILL)
    r.until("Nav2's goal is cancelled", lambda: r.world.cancelled > cancelled, 2.5)
    r.say("waiting for the program for driving by hand", 1)
    r.run("control", ["ros2", "launch", "cart_bringup", "control.launch.py", "log:=false"])
    r.say(START, RESTART)
    r.stands(LONG)
    r.press_start()
    r.arrives()


def the_lock_stays_silent(r):
    r.on_the_way()
    r.stop("control", signal.SIGKILL)
    r.say("needs a person: still waiting for the program for driving by hand", GIVE_UP + 4)


def a_sensor_dies_and_locks_it(r):
    """What hand_drive does when the safety monitor misses a sensor; the lidar does not come back"""
    r.on_the_way()
    r.world.points_on = False
    r.world.hold.publish(Empty())
    r.say("needs a person: still waiting for lidar points", GIVE_UP + 3)


def a_sensor_blinks_and_locks_it(r):
    """The sensor is back at once, but the cart stays locked until a person comes: somebody has to call that person"""
    r.on_the_way()
    r.world.safety_word = "no-data:curb-left"
    r.until("hand_drive locks it", lambda: r.world.locked, 1)
    r.world.safety_word = "clear"
    r.say(START, 2)
    r.say("needs a person: a sensor was silent", GIVE_UP + 2)
    r.press_start()
    r.arrives()


def driven_by_hand_past_the_end(r):
    r.on_the_way()
    r.taken_by_hand()
    r.push(LENGTH + .8 - r.world.x)
    goals = len(r.world.goals)
    r.press_start()
    r.arrives()
    r.expect("no goal behind the cart", len(r.world.goals) == goals)


def nav2_dies_on_the_way(r):
    r.on_the_way()
    r.world.nav.destroy()
    r.say("needs a person", 6)


def a_new_route_while_locked(r):
    r.on_the_way()
    r.taken_by_hand()
    r.world.route.publish(straight(.3))
    r.stands(2)
    r.press_start()
    r.arrives()


def a_new_route_while_not_sure_where_it_is(r):
    r.on_the_way()
    r.world.word = "unsure: GPS, wheels and the map disagree"
    r.say("standing: not sure where the cart is", 2)
    time.sleep(.5)
    goals, x = len(r.world.goals), r.world.x
    r.world.route.publish(straight(.3))
    time.sleep(2)
    r.expect("no goal and no movement while it isn't sure", len(r.world.goals) == goals and abs(r.world.x - x) < .1)
    r.world.word = "sure"
    r.arrives()


CASES = [start_before_the_route, start_late, never_started_with_the_cart_elsewhere, a_sensor_missing_before_start_still_calls, driven_by_hand_on_the_way,
         pushed_back, moved_off_the_route, left_looking_back, the_lock_goes_silent, the_lock_stays_silent, a_sensor_dies_and_locks_it, a_sensor_blinks_and_locks_it,
         driven_by_hand_past_the_end, nav2_dies_on_the_way, a_new_route_while_locked, a_new_route_while_not_sure_where_it_is]


PROGRAM = __file__                                     # tests/route_sender_check.py drives its own cases with this file's world


def make(name: str) -> Run:
    return Run(RESTART if name == the_lock_goes_silent.__name__ else GIVE_UP)


def one(name: str) -> int:
    r = make(name)
    try:
        {c.__name__: c for c in CASES}[name](r)
    finally:
        problems = r.end()
    void = bool(problems) and r.world.silent > VOID    # the computer stood still, not the programs
    print(json.dumps({"case": name, "ok": not problems, "void": void, "pretend_sensors_silent_s": round(r.world.silent, 2), "problems": problems}), flush=True)
    os._exit(DRIVE_AGAIN if void else bool(problems))  # rclpy can hang on the way out


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--case", choices=[c.__name__ for c in CASES])
    a.add_argument("--domain", type=int, default=60, help="first of the ROS domains it uses")
    a.add_argument("--jobs", type=int, default=4)
    args = a.parse_args()
    if args.case:
        os.environ.update(NETWORK_ONLY)
        return one(args.case)
    waiting, running, failed, void = list(enumerate(CASES)), {}, 0, []
    while waiting or running:
        while waiting and len(running) < args.jobs:
            k, case = waiting.pop(0)
            running[k] = start(case, args.domain + k)
        time.sleep(.1)
        for k in [k for k, p in running.items() if p.poll() is not None]:
            code = running.pop(k).returncode
            void += [k] * (code == DRIVE_AGAIN)
            failed += code not in (0, DRIVE_AGAIN)
    for k in void:                                     # with nothing beside it
        failed += again(CASES[k], args.domain + k) != 0
    print(json.dumps({"cases": len(CASES), "failed": failed, "driven_again": len(void)}))
    return int(failed > 0)


def again(case, domain: int) -> int:
    """Its exit code as soon as it says something"""
    codes = (start(case, domain).wait() for _ in range(AGAIN))
    return next((code for code in codes if code != DRIVE_AGAIN), DRIVE_AGAIN)


def start(case, domain: int) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, PROGRAM, "--case", case.__name__], env={**os.environ, "ROS_DOMAIN_ID": str(domain)})


if __name__ == "__main__":
    sys.exit(main())
