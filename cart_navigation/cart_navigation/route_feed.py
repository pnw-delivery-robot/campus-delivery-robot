"""Starts a trip only when everything is there, and hands the route to Nav2 in short pieces.

In:  /route (nav_msgs/Path, latched: the Route Server's answer, or a file), /walk_map and /walk_map_wide (latched),
     /local_costmap/costmap, /global_costmap/costmap, /nav/points, /perception/safety, tf,
     /position/state ("sure" or why not; without a position program nobody asks),
     /drive/auto_locked (hand_drive's lock: while it is on, the mux lets nothing of Nav2's through), /drive/mode (why it is on)
Out: goals for Nav2 (navigate_to_pose), /mission/state (String): "waiting for ...", "driving to ...", "arrived", "needs a person: ..."

Start check: both costmaps really show the walk map, the lidar's points and the safety monitor's word are fresh, the position is
known, and the cart stands at the start of the route and looks along it: it never turns round by itself, someone walks beside it.
A program can miss the walk map while it starts; then Nav2 is reset once. After 40 s of waiting a person is called.

Start: the cart waits for as long as it takes until somebody presses Start (hand_drive's lock goes off), and Nav2 gets no goal before.
Nobody is called for that, nor for what is up to whoever has the cart meanwhile: where it stands. A program or a sensor that is missing
still calls a person after 40 s. So does a sensor that was silent for a moment and locked the cart, but that trip goes on after Start.

When the lock comes on during a trip, Nav2's goal is cancelled; after the next Start the cart goes on by itself from wherever it stands on
the route, if it looks along it. Put down at the end of the route, it has arrived. A position that jumps meanwhile, farther than a cart can be
pushed, ends the trip as it does on the way. No word about the lock counts as locked, as in the mux, but no press of Start brings that
program back, so it is one of the missing ones.

While the position isn't sure the cart stands, and after `unsure_for` s of that (30, unless the launch
file says otherwise) a person is called. When Nav2 finds no way to a goal, up to
four others a little nearer or farther are tried first.

Whatever ends the trip also cancels Nav2's goal, so "needs a person" means that the cart stands. If this program dies, the cart
drives to the end of the piece it has, 10 m at most, and stands there. The safety monitor stays the last word in any case.
"""
from __future__ import annotations

import math
import time
from contextlib import suppress

import numpy as np
import rclpy
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from nav2_msgs.srv import ManageLifecycleNodes
from nav_msgs.msg import OccupancyGrid, Path
from rclpy.action import ActionClient
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import PointCloud2
from std_msgs.msg import Bool, String
from tf2_ros import Buffer, TransformException, TransformListener

from cart_navigation.costmap_check import free, shows_map
from cart_navigation.route import Route, angle_between

AHEAD, FARTHEST, AGAIN = 8.0, 10.5, 4.5                # m: how far ahead a goal lies; at most; and when the next one is sent
NEAR_END = 1.4                                         # m: so near to the end of the route is good enough when there is no way closer
START_OFF, START_TURNED = 1.0, math.radians(60)        # so far from the route's start, or turned so far, a trip does not begin
LISTEN_AGAIN, RESET, GIVE_UP = 9.0, 13.0, 40.0         # s of waiting at the start
LOCK_SILENT = 1.0                                      # s without a word about the lock (20 a second). The mux shuts Nav2 out after 0.5 s already
BACK_ON = (3.0, 10.0, 30.0, 9999.0)                   # m each way in which the cart is looked for after somebody drove it by hand, nearest first
PUSHED = 2.0                                           # m/s: nobody pushes or drives the cart by hand faster than this
SURE_AGAIN, UNSURE_FOR = 1.0, 30.0                     # s: so long sure before the cart goes on; so long unsure before a person is called, unless the launch file says otherwise
LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
COSTMAPS = {"local": "/walk_map", "global": "/walk_map_wide"}
PRESS_START, SURE_PLACE = "someone to press Start", "a sure position"
STANDS, LOOKS = "the cart to stand ", "the cart to look along the route"
BLINKED = ("hold:sensor-silent", "hold:press-start")   # hand_drive's words when a silent sensor locked the cart, and nobody has touched it since
UP_TO_THE_DRIVER = (PRESS_START, SURE_PLACE, STANDS, LOOKS)      # while the lock is on, nobody is called for these


class RouteFeed(Node):
    def __init__(self):
        super().__init__("route_feed")
        self.route: Route | None = None
        self.heard: dict[str, float] = {}
        self.grids: dict[str, OccupancyGrid] = {}
        self.create_subscription(Path, "/route", self._route, LATCHED)
        for topic in COSTMAPS.values():
            self.create_subscription(OccupancyGrid, topic, lambda m, t=topic: self._grid(t, m), LATCHED)
        self._listen_to_costmaps()
        self.create_subscription(PointCloud2, "/nav/points", lambda _: self._hear("lidar points"), qos_profile_sensor_data)
        self.create_subscription(String, "/perception/safety", self._safety, 10)
        self.create_subscription(String, "/position/state", self._position_state, LATCHED)
        self.create_subscription(Bool, "/drive/auto_locked", self._lock, 10)
        self.create_subscription(String, "/drive/mode", lambda m: setattr(self, "mode", m.data), 10)
        self.locked, self.mode, self.blinked = True, "", None              # blinked: since when a sensor's silence keeps it locked
        self.position_state = ""                       # empty: nothing here says how sure the position is
        self.pub = self.create_publisher(String, "/mission/state", LATCHED)
        self.nav = ActionClient(self, NavigateToPose, "navigate_to_pose")
        self.nav2 = self.create_client(ManageLifecycleNodes, "/lifecycle_manager/manage_nodes")
        self.tf = Buffer()
        self.tf_listener = TransformListener(self.tf, self)
        self.state, self.number, self.goal_handle = "", 0, None
        self.listened_again = self.was_reset = False
        self.unsure_for = self.declare_parameter("unsure_for", UNSURE_FOR).value
        self._new_trip()
        self.create_timer(.25, self._tick)

    def _new_trip(self):
        self.began, self.ready_for, self.over = time.monotonic(), 0, False
        self.number += 1                               # what Nav2 still answers to the trip before is nobody's business
        self.on_the_way = False                        # it has driven a piece of this trip: it may go on from the middle of the route
        self.s, self.goal = 0.0, None                  # metres along the route: the cart, and Nav2's goal
        self.last_place, self.lost_since, self.goal_moved, self.failed = None, None, -math.inf, []
        self.unsure_since, self.sure_since = None, None

    # ---- what comes in
    def _hear(self, name): self.heard[name] = time.monotonic()
    def _fresh(self, name, age=1.5): return time.monotonic() - self.heard.get(name, -math.inf) < age

    def _grid(self, name, m):
        self.grids[name] = m
        self._hear(name)

    def _listen_to_costmaps(self):
        for n in COSTMAPS:
            self.create_subscription(OccupancyGrid, f"/{n}_costmap/costmap", lambda m, n=n: self._grid(n, m), 1)

    def _safety(self, m):
        if not m.data.startswith(("no-data", "clock")):
            self._hear("the safety monitor")

    def _position_state(self, m):
        self.position_state = m.data
        self._hear("the position program")

    def _lock(self, m):
        self.locked = m.data
        self._hear("the lock")

    def _shut_out(self) -> str | None:
        """What keeps Nav2 from driving the cart: nobody pressed Start, or the program that says so is silent. None: nothing"""
        if not self._fresh("the lock", LOCK_SILENT):
            return "the program for driving by hand"
        return PRESS_START if self.locked else None

    def _unsure(self):
        return bool(self.position_state) and not (self.position_state.startswith("sure") and self._fresh("the position program"))

    def _route(self, m):
        try:
            route = Route([(p.pose.position.x, p.pose.position.y) for p in m.poses])
        except ValueError as e:
            self.get_logger().error(f"ignored what came on /route: {e}")
            return
        if self.on_the_way and not self.over and np.array_equal(route.xy, self.route.xy):
            return                                     # the same route again: the cart keeps its place on it
        running, self.route = self.goal is not None and not self.over, route
        if not running or self.unsure_since is not None or self._shut_out():
            if self.over:
                self._new_trip()
            elif running:
                self._wait_again()                     # it stands, not sure of its place or locked: a new route changes nothing about that
            self.s = 0.0                               # the cart is looked for on the new route when it goes on
            return
        place = self._place()                          # rerouted on the way: only onto a route that passes here, the way the cart looks
        s, off = route.nearest(*place[:2]) if place else (0.0, math.inf)
        if not place or off > START_OFF or angle_between(place[2], route.heading(s + .5)) > START_TURNED:
            self._end("needs a person: the new route does not pass here")
            return
        self.s, self.goal = s, None
        self._send_next()

    # ---- where the cart is
    def _place(self, frame="base_link"):
        try:
            t = self.tf.lookup_transform("map", frame, rclpy.time.Time())
        except TransformException:
            return None
        age = self.get_clock().now().nanoseconds * 1e-9 - t.header.stamp.sec - t.header.stamp.nanosec * 1e-9
        if frame == "base_link" and age > .7:
            return None                                # an old position is no position
        t = t.transform
        return t.translation.x, t.translation.y, 2 * math.atan2(t.rotation.z, t.rotation.w)

    def _follow(self) -> bool:
        """Moves self.s along with the cart. False while the position is missing or has jumped, or Nav2 is gone; after 2 s of that the trip ends."""
        place, now = self._place(), time.monotonic()
        jumped = place and self.last_place and math.dist(place[:2], self.last_place[1:]) > .5 + .8 * (now - self.last_place[0])
        nav2 = self.nav.server_is_ready()              # a Nav2 that died never answers: the cart would stand for ever
        if not place or jumped or not nav2:
            self.lost_since = self.lost_since or now
            if now - self.lost_since > 2:
                self._end("needs a person: " + ("the position is gone" if not place else "the position jumped" if jumped else "Nav2 is gone"))
            return False
        self.last_place, self.lost_since = (now, *place[:2]), None
        self.s, _ = self.route.nearest(*place[:2], self.s, self.s + 1.5)
        return True

    # ---- the start check
    def _missing(self) -> list[str]:
        out, place = [], self._place()
        if self.route is None:
            out.append("the route")
        if place is None:
            out.append("the position")
        elif self.route is not None:
            if self.on_the_way:
                if self._back_on(place) is None:
                    out.append(STANDS + "on the route and look along it")
            elif math.dist(place[:2], self.route.at(0)) > START_OFF:
                out.append(STANDS + "at the start of the route")
            elif angle_between(place[2], self.route.heading(1.0)) > START_TURNED:
                out.append(LOOKS)
        if self._unsure():
            out.append(SURE_PLACE)
        out += [n for n in ("lidar points", "the safety monitor") if not self._fresh(n)]
        if not self.nav.server_is_ready():
            out.append("Nav2")
        for name, walk in COSTMAPS.items():
            if walk not in self.grids:
                out.append("the walk map")
            elif not self._fresh(name, 3.0):
                out.append(f"the {name} costmap")
            else:
                frame = self._place(self.grids[name].header.frame_id)
                if frame is None or shows_map(self.grids[name], self.grids[walk], frame) is False:
                    out.append(f"the walk map in the {name} costmap")
        shut_out = self._shut_out()
        return list(dict.fromkeys([*out, *([shut_out] if shut_out else [])]))

    def _back_on(self, place) -> float | None:
        """The metre of the route on which the cart stands and looks along it, the nearest one to where it was; None: on none"""
        for far in BACK_ON:
            s = self.route.nearest_along(*place, self.s - far, self.s + far, START_OFF, START_TURNED)
            if s is not None:
                return s
        return None

    def _jumped_meanwhile(self) -> bool:
        """True while the position is somewhere nobody can have pushed the cart to, with the position program sure all the time. After 2 s of
        that the trip ends, as it does on the way; up to 4.5 m is then taken for the position program finding itself again."""
        now, place = time.monotonic(), self._place()
        if self._unsure():
            self.last_place = self.lost_since = None   # it may find itself somewhere else
        elif place and self.last_place and math.dist(place[:2], self.last_place[1:]) > .5 + PUSHED * (now - self.last_place[0]):
            self.lost_since = self.lost_since or now
            if now - self.lost_since > 2:
                self._end("needs a person: the position jumped")
        elif place:
            self.last_place, self.lost_since = (now, *place[:2]), None
        return self.lost_since is not None

    def _start(self):
        jumped = self.on_the_way and self._jumped_meanwhile()
        if self.over:
            return
        missing, now = self._missing(), time.monotonic()
        up_to_a_person = PRESS_START in missing and all(m.startswith(UP_TO_THE_DRIVER) for m in missing)
        self.blinked = (self.blinked or now) if PRESS_START in missing and self.mode.startswith(BLINKED) else None
        if up_to_a_person:
            self.began = now                           # a person has the cart: no reason to call one
        waited = now - self.began
        self.ready_for = 0 if missing or jumped else self.ready_for + 1
        if self.ready_for >= 4:                        # everything there for a second
            self._go()
        elif up_to_a_person and self.blinked and now - self.blinked > GIVE_UP:       # nobody may know that the cart stands. The trip goes on
            self._say("needs a person: a sensor was silent and locked the cart. It waits for " + ", ".join(missing))
        elif missing:
            self._say("waiting for " + ", ".join(missing))
            self._help_the_costmaps(missing, waited)
            if waited > GIVE_UP:
                self._end("needs a person: still waiting for " + ", ".join(missing))

    def _go(self):
        """The first piece of a trip, or the next one after a pause, from where the cart stands now"""
        if self.on_the_way:
            place = self._place()
            back = self._back_on(place) if place else None
            if back is None:
                return                                 # moved a moment ago: the next look tells
            self.s = back
            if back > self.route.length - .05:         # driven by hand to the end or past it: a goal there would lie behind the cart
                self._end("arrived")
                return
        self.on_the_way = True
        self._send_next()

    def _help_the_costmaps(self, missing, waited):
        """Listens to them again when one shows no map, and resets Nav2 once"""
        if "Nav2" in missing or not any("costmap" in m for m in missing):
            return
        if waited > LISTEN_AGAIN and not self.listened_again:
            self.listened_again = True                 # perhaps only this program does not hear it
            self._listen_to_costmaps()
        elif waited > RESET and not self.was_reset and self.nav2.service_is_ready():
            self.was_reset = True
            self._say("resetting Nav2, a costmap has no map")
            order = ManageLifecycleNodes.Request
            self.nav2.call_async(order(command=order.RESET)).add_done_callback(
                lambda _: self.nav2.call_async(order(command=order.STARTUP)))

    # ---- driving
    def _tick(self):
        if self.over:
            return
        try:
            self._step()
        except Exception as e:  # noqa: BLE001 - whatever goes wrong here, the cart must not drive on
            self.get_logger().error(repr(e))
            self._end("needs a person: the route program failed")

    def _stand_until_sure(self) -> bool:
        """True while the cart has to stand because the position program does not know well enough where it is."""
        now = time.monotonic()
        if self._unsure():
            self.sure_since = None
            if self.unsure_since is None:
                self.unsure_since, self.number = now, self.number + 1      # the answer to the cancelled piece is nobody's business
                if self.goal_handle is not None:
                    self.goal_handle.cancel_goal_async()
                self._say("standing: not sure where the cart is")
            elif now - self.unsure_since > self.unsure_for:
                self._end("needs a person: not sure where the cart is")
        elif self.unsure_since is not None:
            self.sure_since = self.sure_since or now
            place = self._place()
            if place and now - self.sure_since > SURE_AGAIN:
                self.s, off = self.route.nearest(*place[:2], self.s - 3, self.s + 3)
                if off > START_OFF:
                    self._end("needs a person: the cart is not on the route")
                self.unsure_since, self.last_place, self.lost_since, self.goal = None, None, None, self.s
                if not self.over:
                    self._send_next()
        return self.unsure_since is not None or self.over

    def _stand_while_locked(self) -> bool:
        """True when Nav2 was shut out during a trip: its goal is taken back, and the trip waits as it did before its start."""
        if self._shut_out() is None:
            return False
        self._wait_again()
        self._start()
        return True

    def _wait_again(self):
        """Back to waiting, in the middle of a trip, with Nav2's goal taken back"""
        if self.goal_handle is not None:
            self.goal_handle.cancel_goal_async()
        self.goal, self.number = None, self.number + 1           # the answer to the cancelled piece is nobody's business
        self.last_place, self.lost_since, self.unsure_since, self.sure_since, self.failed = None, None, None, None, []
        self.began, self.ready_for = time.monotonic(), 0

    def _step(self):
        if self.goal is None:
            self._start()
        elif self._stand_while_locked() or self._stand_until_sure():
            pass
        elif self._follow():
            left, now = self.goal - self.s, time.monotonic()
            if left < AGAIN and self.goal < self.route.length:
                self._send_next()
            elif 1 < left < 7 and now - self.goal_moved > 2 and not self._room(self.goal):
                self.goal_moved = now                  # something stands on the goal
                self._send_next(instead=True)

    def _room(self, s):
        """Can the cart come to rest at metre s? The last 1.6 m must be free too, or it cannot get straight again after going
        round something."""
        costmap = self.grids.get("global")
        place = self._place(costmap.header.frame_id) if costmap else None
        if place is None:
            return True                                # nothing known: the planner says no if it must
        return all(free(costmap, place, *self.route.at(u)) for u in np.arange(max(s - 1.6, self.s + .3), s + .31, .1))

    def _send_next(self, instead=False) -> bool:
        """The next piece, or another place for the goal when something stands on it: a little farther if there is room, or nearer."""
        end = self.route.length
        want = self.goal if instead else self.route.before_sharp_turn(self.s, min(self.s + AHEAD, end))
        places = [want, *np.arange(want + .5, self.s + FARTHEST, .5), *np.arange(want - .5, self.s + 1.5, -.5)]
        good = [q for q in places if q <= end and all(abs(q - f) >= 1.0 for f in self.failed)
                and (q <= want or self.route.before_sharp_turn(self.s, q) == q) and self._room(q)]
        pick = good[0] if good else want
        if instead and (not good or pick == self.goal) or not instead and self.goal is not None and pick <= self.goal + .3:
            return False
        (x, y), yaw = self.route.at(pick), self.route.heading(pick)
        g = NavigateToPose.Goal()
        g.pose.header.frame_id, g.pose.pose.position.x, g.pose.pose.position.y = "map", x, y
        g.pose.pose.orientation.z, g.pose.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
        self.goal, self.number = float(pick), self.number + 1
        self.failed = self.failed if instead else []
        self._say(f"driving to {pick:.1f} of {end:.1f} m")
        number, last = self.number, pick >= end
        self.nav.send_goal_async(g).add_done_callback(lambda f: self._answered(f.result(), number, last))
        return True

    def _answered(self, handle, number, last):
        if self.over or number != self.number:         # too late: the trip ended or a newer piece is on its way
            if handle.accepted and (self.over or self.unsure_since is not None or self.goal is None):
                handle.cancel_goal_async()
        elif not handle.accepted:
            self._end("needs a person: Nav2 refused the goal")
        else:
            self.goal_handle = handle
            handle.get_result_async().add_done_callback(lambda f: self._finished(f.result().status, number, last))

    def _finished(self, status, number, last):
        if self.over or number != self.number:
            return                                     # an older piece: the newer one replaced it
        near_end = last and self.last_place and math.dist(self.last_place[1:], self.route.at(self.route.length)) < NEAR_END
        if last and (status == GoalStatus.STATUS_SUCCEEDED or near_end):      # somebody on the last metre, or a place it cannot curve onto
            self._end("arrived")
        elif self._shut_out():
            return                                     # the next look takes the trip back to waiting: no goal while it is locked
        elif status == GoalStatus.STATUS_SUCCEEDED:
            self.s, self.goal = max(self.s, self.goal - .5), self.goal - 1
            self._send_next()
        elif len(self.failed) < 4:                     # no way to this place: one a little farther or nearer may do
            self.failed.append(self.goal)
            if not self._send_next(instead=True):
                self._end("needs a person: no way through")
        else:
            self._end("needs a person: no way through")

    def _say(self, state):
        if state != self.state:
            self.state = state
            self.pub.publish(String(data=state))
            self.get_logger().info(state)

    def _end(self, state):
        self.over = True
        if self.goal_handle is not None and state != "arrived":
            self.goal_handle.cancel_goal_async()
        self._say(state)


def main():
    rclpy.init()
    with suppress(KeyboardInterrupt, ExternalShutdownException):      # the launch file ends it this way
        rclpy.spin(RouteFeed())


if __name__ == "__main__":
    main()
