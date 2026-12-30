"""Starts a trip only when everything is there, and hands the route to Nav2 in short pieces.

In:  /route (nav_msgs/Path, latched: the Route Server's answer, or a file), /walk_map and /walk_map_wide (latched),
     /local_costmap/costmap, /global_costmap/costmap, /nav/points, /perception/safety, tf,
     /position/state ("sure" or why not; without a position program nobody asks)
Out: goals for Nav2 (navigate_to_pose), /mission/state (String): "waiting for ...", "driving to ...", "arrived", "needs a person: ..."

Start check: both costmaps really show the walk map, the lidar's points and the safety monitor's word are fresh, the position is
known, and the cart stands at the start of the route and looks along it: it never turns round by itself, someone walks beside it.
A program can miss the walk map while it starts; then Nav2 is reset once. After 40 s of waiting a person is called.

While the position isn't sure the cart stands, and after `unsure_for` s of that, 30 unless the launch file says otherwise, a person is called. When Nav2 finds no way to a goal, up to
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
from std_msgs.msg import String
from tf2_ros import Buffer, TransformException, TransformListener

from cart_navigation.costmap_check import free, shows_map
from cart_navigation.route import Route, angle_between

AHEAD, FARTHEST, AGAIN = 8.0, 10.5, 4.5                # m: how far ahead a goal lies; at most; and when the next one is sent
NEAR_END = 1.4                                         # m: so near to the end of the route is good enough when there is no way closer
START_OFF, START_TURNED = 1.0, math.radians(60)        # so far from the route's start, or turned so far, a trip does not begin
LISTEN_AGAIN, RESET, GIVE_UP = 9.0, 13.0, 40.0         # s of waiting at the start
SURE_AGAIN, UNSURE_FOR = 1.0, 30.0                     # s: so long sure before the cart goes on; so long unsure before a person is called, if the launch file says nothing else
LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
COSTMAPS = {"local": "/walk_map", "global": "/walk_map_wide"}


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

    def _unsure(self):
        return bool(self.position_state) and not (self.position_state.startswith("sure") and self._fresh("the position program"))

    def _route(self, m):
        try:
            route = Route([(p.pose.position.x, p.pose.position.y) for p in m.poses])
        except ValueError as e:
            self.get_logger().error(f"ignored what came on /route: {e}")
            return
        running, self.route = self.goal is not None and not self.over, route
        if not running:
            if self.over:
                self._new_trip()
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
        """Moves self.s along with the cart. False while the position is missing or has jumped; after 2 s of that the trip ends."""
        place, now = self._place(), time.monotonic()
        jumped = place and self.last_place and math.dist(place[:2], self.last_place[1:]) > .5 + .8 * (now - self.last_place[0])
        if not place or jumped:
            self.lost_since = self.lost_since or now
            if now - self.lost_since > 2:
                self._end("needs a person: the position " + ("jumped" if place else "is gone"))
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
            if math.dist(place[:2], self.route.at(0)) > START_OFF:
                out.append("the cart to stand at the start of the route")
            elif angle_between(place[2], self.route.heading(1.0)) > START_TURNED:
                out.append("the cart to look along the route")
        if self._unsure():
            out.append("a sure position")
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
        return list(dict.fromkeys(out))

    def _start(self):
        missing, waited = self._missing(), time.monotonic() - self.began
        self.ready_for = 0 if missing else self.ready_for + 1
        if self.ready_for >= 4:                        # everything there for a second
            self._send_next()
            return
        if missing:
            self._say("waiting for " + ", ".join(missing))
        if "Nav2" not in missing and any("costmap" in m for m in missing):
            if waited > LISTEN_AGAIN and not self.listened_again:
                self.listened_again = True             # perhaps only this program does not hear it
                self._listen_to_costmaps()
            elif waited > RESET and not self.was_reset and self.nav2.service_is_ready():
                self.was_reset = True
                self._say("resetting Nav2, a costmap has no map")
                order = ManageLifecycleNodes.Request
                self.nav2.call_async(order(command=order.RESET)).add_done_callback(
                    lambda _: self.nav2.call_async(order(command=order.STARTUP)))
        if waited > GIVE_UP:
            self._end("needs a person: still waiting for " + ", ".join(missing))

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

    def _step(self):
        if self.goal is None:
            self._start()
        elif self._stand_until_sure():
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
            if handle.accepted and (self.over or self.unsure_since is not None):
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
