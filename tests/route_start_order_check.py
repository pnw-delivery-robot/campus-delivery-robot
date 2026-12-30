#!/usr/bin/env python3
"""Awkward orders of events for route_feed: answers that come late, corners and crossings after driving by hand. SIMULATION ONLY.

    source install/setup.bash && python tests/route_start_order_check.py      # a few seconds, a JSON line for each case, exit code 1 if one fails

The real RouteFeed class with a made-up clock, Nav2, position and costmaps, so that an event falls between two others exactly as written here.
tests/route_start_check.py runs the real programs together.
"""
from __future__ import annotations

import json
import math
import os
from types import SimpleNamespace as Bag

import rclpy
from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import OccupancyGrid, Path
from std_msgs.msg import Bool, String

import cart_navigation.route_feed as route_feed

DT = 0.05
WALK = [(0, 0), (30, 0)]
CORNER = [(0, 0), (30, 0), (30, 30)]
CROSSING = [(0, 0), (20, 0), (20, 10), (10, 10), (10, -10)]
TWO_LAPS = [(0, 0), (20, 0), (20, 20), (0, 20), (0, 0), (20, 0), (40, 0)]


class Goal:
    """One goal at the pretend Nav2, and the handle that route_feed gets for it"""

    def __init__(self, x: float, y: float):
        self.x, self.y, self.accepted, self.cancelled, self.on_result = x, y, True, False, None

    def cancel_goal_async(self):
        self.cancelled = True

    def get_result_async(self):
        return Bag(add_done_callback=lambda tell: setattr(self, "on_result", tell))

    def ends(self, status):
        self.on_result(Bag(result=lambda: Bag(status=status)))


class PretendNav2:
    def __init__(self):
        self.goals, self.unanswered, self.slow, self.up = [], [], False, True

    def server_is_ready(self):
        return self.up

    def send_goal_async(self, g):
        goal = Goal(g.pose.pose.position.x, g.pose.pose.position.y)
        self.goals.append(goal)
        return Bag(add_done_callback=lambda tell: self.unanswered.append((tell, goal)))

    def answer(self):
        waiting, self.unanswered = self.unanswered, []
        for tell, goal in waiting:
            tell(Bag(result=lambda goal=goal: goal))


class Rig:
    def __init__(self):
        self.now, self.nav, self.problems = 1000.0, PretendNav2(), []
        route_feed.time = Bag(monotonic=lambda: self.now)
        self.feed = route_feed.RouteFeed()
        self.x, self.y, self.heading, self.locked, self.mode, self.word, self.points = 0.0, 0.0, 0.0, True, "hold:start", "sure", True
        self.feed.nav, self.feed._place = self.nav, lambda _="base_link": (self.x, self.y, self.heading)
        self.nothing = OccupancyGrid(data=[0] * 4)     # no wall anywhere: the walk map is somebody else's check
        self.nothing.info.width, self.nothing.info.height, self.nothing.info.resolution = 2, 2, .05

    def run(self, seconds: float):
        for k in range(round(seconds / DT)):
            self.now += DT
            for name in ("/walk_map", "/walk_map_wide", "local", "global"):
                self.feed._grid(name, self.nothing)
            self.feed._lock(Bool(data=self.locked))
            self.feed.mode = self.mode
            self.feed._hear("the safety monitor")
            if self.points:
                self.feed._hear("lidar points")
            self.feed._position_state(String(data=self.word))
            if not self.nav.slow:
                self.nav.answer()
            if k % 5 == 4:
                self.feed._tick()

    def route(self, points):
        r = Path()
        for x, y in points:
            r.poses.append(PoseStamped())
            r.poses[-1].pose.position.x, r.poses[-1].pose.position.y = float(x), float(y)
        self.feed._route(r)

    def drives(self, points, at=0.0):
        """The route is given, Start is pressed, and the cart is at metre `at`"""
        self.route(points)
        self.locked, self.mode = False, "auto"
        self.run(1.5)
        self.feed.s, self.feed.last_place = at, None
        (self.x, self.y), self.heading = self.feed.route.at(at), self.feed.route.heading(at + .5)

    def lock(self, seconds=1.0, mode="hold:released"):
        self.locked, self.mode = True, mode
        self.run(seconds)

    def push(self, x, y, degrees=0.0, speed=1.0):
        x0, y0, n = self.x, self.y, math.ceil(math.dist((x, y), (self.x, self.y)) / speed / DT)
        for k in range(1, n + 1):
            self.x, self.y, self.heading = x0 + (x - x0) * k / n, y0 + (y - y0) * k / n, math.radians(degrees)
            self.run(DT)
        self.run(.5)

    def start(self, seconds=2.0):
        self.locked, self.mode = False, "auto"
        self.run(seconds)

    def expect(self, what, true):
        if not true:
            self.problems.append(f"{what}: not so. mission '{self.feed.state}', metre {self.feed.s:.1f}, goals {[(round(g.x, 1), round(g.y, 1)) for g in self.nav.goals]}")

    def says(self, word):
        self.expect(f"it says '{word}'", word in self.feed.state)


# ---- where the cart goes on
def put_down_at_a_corner_already_turned(r):
    """The first leg is nearer, the second one is the one it looks along"""
    r.drives(CORNER, 27)
    r.lock()
    r.push(29.2, .75, 75)
    r.start()
    r.says("driving")
    r.expect("the goal is round the corner", r.nav.goals[-1].y > 5)


def put_down_at_a_crossing(r):
    """The piece that crosses is nearer than its own"""
    r.drives(CROSSING, 22)
    r.lock()
    r.push(9.7, .6)
    r.start()
    r.says("driving")
    r.expect("it takes the piece it looks along", r.feed.s < 11)


def the_same_route_again_while_locked(r):
    """On its second lap: it does not begin with the first one again"""
    r.drives(TWO_LAPS, 88)
    r.lock()
    r.route(TWO_LAPS)
    r.start()
    r.expect("it is still on the second lap", r.feed.s > 87)


def put_down_past_the_end(r):
    r.drives(WALK, 28)
    r.lock()
    r.push(30.8, 0)
    goals = len(r.nav.goals)
    r.start()
    r.says("arrived")
    r.expect("no goal behind the cart", len(r.nav.goals) == goals)


def the_next_trip_begins_at_its_start(r):
    """Only a trip that has driven already may go on from the middle of its route"""
    r.drives(WALK, 30)
    r.run(.5)
    r.nav.goals[-1].ends(GoalStatus.STATUS_SUCCEEDED)
    r.says("arrived")
    r.route([(20, 0), (60, 0)])
    r.run(3)
    r.says("waiting for the cart to stand at the start of the route")


def the_position_jumps_while_locked(r):
    r.drives([(0, 0), (300, 0)], 5)
    r.lock()
    r.x, goals = 250.0, len(r.nav.goals)
    r.start(5)
    r.says("needs a person: the position jumped")
    r.expect("no goal over there", len(r.nav.goals) == goals)


def the_position_finds_itself_again_while_locked(r):
    r.drives([(0, 0), (300, 0)], 5)
    r.lock()
    r.word = "unsure: what the lidar sees does not belong here"
    r.run(3)
    r.x, r.word = 20.0, "sure"
    r.start(3)
    r.says("driving to 28.0")


# ---- answers that come late
def nav2_takes_the_goal_after_the_lock(r):
    r.nav.slow = True
    r.drives(WALK)
    r.lock()
    r.nav.answer()
    r.expect("the late goal is cancelled", r.nav.goals[0].cancelled)


def a_piece_ends_in_the_moment_of_the_lock(r):
    r.drives(WALK, 7.8)
    r.feed._lock(Bool(data=True))
    goals = len(r.nav.goals)
    r.nav.goals[-1].ends(GoalStatus.STATUS_SUCCEEDED)
    r.expect("no goal while it is locked", len(r.nav.goals) == goals)
    r.lock()
    r.says("waiting for someone to press Start")
    r.start()
    r.says("driving to 15.8")


def a_new_route_in_the_moment_of_the_lock(r):
    r.drives(WALK, 3)
    r.feed._lock(Bool(data=True))
    r.route([(0, .3), (30, .3)])
    r.expect("no goal while it is locked, and the old one cancelled", len(r.nav.goals) == 1 and r.nav.goals[0].cancelled)


def the_old_trip_answers_the_new_one(r):
    """The cancel of a trip that ended comes back when the next route is there already"""
    r.drives(WALK, 3)
    r.route([(0, 9), (30, 9)])
    r.says("needs a person: the new route does not pass here")
    r.route(WALK)
    r.nav.goals[0].ends(GoalStatus.STATUS_CANCELED)      # nobody's business, and no crash
    r.expect("the new trip is untouched", not r.feed.over and not r.feed.failed)


def nav2_takes_the_goal_of_a_trip_that_ended(r):
    r.nav.slow = True
    r.drives(WALK, 3)
    r.route([(0, 9), (30, 9)])
    r.route(WALK)
    r.nav.answer()
    r.expect("it is cancelled", r.nav.goals[0].cancelled)


# ---- who is told
def a_sensor_blinks_and_locks_it(r):
    """The sensor is back at once, but only a person can unlock the cart, and nobody may be looking"""
    r.drives(WALK, 3)
    r.lock(35, "hold:press-start")
    r.says("waiting for someone to press Start")
    r.run(10)
    r.says("needs a person: a sensor was silent")
    r.start()
    r.says("driving")                                  # the trip was not given up
    r.lock(100, "hold:released")
    r.says("waiting for someone to press Start")


def it_goes_on_after_a_blink_with_something_missing(r):
    """The 40 s for what else is missing begin with Start, not with the blink"""
    r.drives(WALK, 3)
    r.lock(60, "hold:press-start")
    r.word = "unsure: GPS, wheels and the map disagree"
    r.start(5)
    r.says("waiting for a sure position")
    r.word = "sure"
    r.run(2)
    r.says("driving")


def nav2_dies_on_the_way(r):
    r.drives(WALK, 3)
    r.nav.up = False
    r.run(1)
    r.says("driving")
    r.run(2)
    r.says("needs a person: Nav2 is gone")


CASES = [put_down_at_a_corner_already_turned, put_down_at_a_crossing, the_same_route_again_while_locked, put_down_past_the_end, the_next_trip_begins_at_its_start,
         the_position_jumps_while_locked, the_position_finds_itself_again_while_locked, nav2_takes_the_goal_after_the_lock,
         a_piece_ends_in_the_moment_of_the_lock, a_new_route_in_the_moment_of_the_lock, the_old_trip_answers_the_new_one,
         nav2_takes_the_goal_of_a_trip_that_ended, a_sensor_blinks_and_locks_it, it_goes_on_after_a_blink_with_something_missing, nav2_dies_on_the_way]


def main() -> int:
    rclpy.init()
    failed = 0
    for case in CASES:
        r = Rig()
        try:
            case(r)
        except Exception as e:  # noqa: BLE001 - a crash of route_feed is a failed case, and the others still run
            r.problems.append(repr(e))
        r.feed.destroy_node()
        failed += bool(r.problems)
        print(json.dumps({"case": case.__name__, "ok": not r.problems, "problems": r.problems}), flush=True)
    print(json.dumps({"cases": len(CASES), "failed": failed}), flush=True)
    return int(failed > 0)


if __name__ == "__main__":
    os._exit(main())                                   # rclpy can hang on the way out
