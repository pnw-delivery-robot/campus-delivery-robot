"""Gives the cart its route: /route, from where it stands to the next stretch that a person has to drive. NOT TESTED ON HARDWARE.

    ros2 launch cart_navigation navigation.launch.py walk_maps:=true send_route:=true
    ros2 param set /route_sender to SULB                    # the way back. "Calumet Hall" is the way there

In:  tf map -> base_link, /position/state, /mission/state (route_feed), /drive/auto_locked (hand_drive)
Out: /route (nav_msgs/Path, latched), /route/state (String, latched: what a person has to do next), /drive/hold (Empty: locks the autopilot)
Parameters: to; graph, by_hand (files; by default the ones installed with this package), nose, tail (m from the cart's place to its front and back, from params/cart.yaml)

It never starts a trip. A route goes out only while the autopilot is locked, or in the two seconds after somebody pressed Start: then that press is
what starts the trip. When a trip is over, or somebody presses Start where the cart has no way to go, it locks the autopilot again. So outside a trip the
cart always waits for a press of Start, and after every end of a trip one press is enough to go on from where the cart stands.
A press is good for one trip. When route_feed dies on the way, it locks too: a new route_feed would find the old route and an open lock, and drive off.

config/by_hand.json lists the stretches that a person drives. The route ends before each of them; behind it, press Start again.
The speed is not in here: it stands in params/cart.yaml only. A route never leads backwards: the cart has to look along it.
When Andre's rerouting steers, something else sends /route: then leave this program out, because two senders would overrule each other.
"""
from __future__ import annotations

import math
import time
from contextlib import suppress
from pathlib import Path
from typing import NamedTuple

import rclpy
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Path as Line
from rcl_interfaces.msg import SetParametersResult
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import Bool, Empty, String
from tf2_ros import Buffer, TransformException, TransformListener

from cart_navigation.route_graph import GOAL, START, Piece, Way

LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
OLD, LOCK_SILENT = 0.7, 1.0                            # s: a place, a word about the lock, that is older than this is none. As in route_feed
NO_ROUTE_FEED = "waiting for the program route_feed. If this stays, start the navigation again"
SURE_FOR = 1.5                                         # s that a word of the position program counts


class Seen(NamedTuple):
    """What the node saw at one moment"""
    t: float
    locked: bool | None                                # None: no word about the lock
    mission: str                                       # route_feed's last word, empty: none yet
    place: tuple[float, float, float] | None           # x, y, heading; None: not known, or not sure
    feeds: frozenset = frozenset()                     # who says mission: one mark for each program, a killed one's stays for up to 20 s


class Sender:
    """What to do, and what to tell the person. ROS-free, tested in test/test_route_sender.py"""
    PRESSED = 2.0                                      # s after a press of Start in which a route may still go out
    ANSWER = 4.0                                       # s for route_feed to say something new after a route
    STILL, STILL_FOR = .05, 1.5                        # m, s: so little movement for so long is standing
    MOVED = .5                                         # m: put so far from where the last route begins, the cart gets a new one
    HELLO = 3.0                                        # s after its own start in which this program may not have heard route_feed yet
    HOLD_AGAIN = .3                                    # s: hand_drive needs a moment to answer. A second ask could take the cart from a person who just grabbed it

    def __init__(self):
        self.word, self.sent, self.sent_at, self.answered = "", None, -math.inf, True
        self.was_locked, self.pressed_at, self.mission = None, None, ""       # pressed_at: when the press was made that this trip runs on. None: there is none
        self.stood, self.stood_since, self.held_at, self.began = None, 0.0, -math.inf, None
        self.feeds, self.anew = frozenset(), False     # every route_feed so far; one more came, and the lock was not on since

    def look(self, seen: Seen, way: Way) -> Piece | str | None:
        """-> a piece to send, "hold" to lock the autopilot, or None"""
        self.began = seen.t if self.began is None else self.began
        self._presses(seen)
        self._listen(seen)
        standing = self._stands(seen)
        if seen.locked is None:
            self.word = "waiting for the program for driving by hand"
            return None
        if not seen.locked and self._drives() and not self.anew:
            self.word = f"on the way to {self.sent[0] if self.sent else way.to}"
            return None
        piece = way.from_here(*seen.place) if seen.place else "waiting for a sure position"
        if not seen.mission:
            piece = NO_ROUTE_FEED
        return self._locked(seen, way, piece, standing) if seen.locked else self._unlocked(seen, way, piece)

    def _presses(self, seen):
        if self.feeds and seen.feeds - self.feeds:     # its words alone don't tell: they can be the dead one's last ones, letter for letter
            self.pressed_at, self.anew = None, True
        self.feeds |= seen.feeds
        if seen.locked:
            self.pressed_at, self.anew = None, False
        elif self.was_locked and seen.locked is False:
            self.pressed_at = seen.t
        self.was_locked = seen.locked

    def _listen(self, seen):
        """What route_feed says. A press of Start is good for one trip: when that ends, or route_feed died and starts anew, it is used up"""
        if seen.mission != self.mission:
            if self._drives():
                self.pressed_at = None
            self.mission, self.answered = seen.mission, True
        if seen.t - self.sent_at > self.ANSWER:
            self.answered = True

    def _locked(self, seen, way, piece, standing):
        if isinstance(piece, str):
            self.word = piece
            return None
        self.word = f"press Start: {piece.end - piece.begin:.0f} m to go by itself, {piece.then}"
        new = self.sent is None or self.sent[0] != way.to or abs(self.sent[1] - piece.begin) > self.MOVED or "the route" in self._waits_for()
        if standing and new and self.answered and not self._over():      # after a trip its last word stays until somebody presses Start
            return self._send(seen, way, piece)
        return None

    def _unlocked(self, seen, way, piece):
        """Somebody pressed Start, or the lock was left open; and the cart does not drive"""
        if self.pressed_at is None:
            if not seen.mission and seen.t - self.began < self.HELLO:
                return None
            return self._hold(seen, piece if isinstance(piece, str) else "press Start to go on")
        if isinstance(piece, str) and (seen.place or not seen.mission):   # route_feed may still have a route from before that it would drive
            return self._hold(seen, piece)
        if not self._needs_a_route(way):
            self.word = self.mission
        elif self.answered and seen.t - self.pressed_at < self.PRESSED and isinstance(piece, Piece):
            return self._send(seen, way, piece)
        elif self.answered and seen.t - self.pressed_at >= self.PRESSED:
            return self._hold(seen, piece if isinstance(piece, str) else self.mission)
        return None

    def _hold(self, seen, word):
        self.word = word
        if seen.t - self.held_at < self.HOLD_AGAIN:
            return None
        self.held_at = seen.t
        return "hold"

    def _send(self, seen, way, piece):
        self.sent, self.sent_at, self.answered = (way.to, piece.begin), seen.t, False
        return piece

    def _stands(self, seen) -> bool:
        if seen.place is None:
            self.stood = None
        elif self.stood is None or math.dist(self.stood, seen.place[:2]) > self.STILL:
            self.stood, self.stood_since = seen.place[:2], seen.t
        return self.stood is not None and seen.t - self.stood_since >= self.STILL_FOR

    # ---- route_feed's words. test/test_route_sender.py looks them up in route_feed.py
    def _drives(self) -> bool:
        """On the way, or it stands for a moment and goes on by itself"""
        return self.mission.startswith(("driving to ", "standing: "))

    def _over(self) -> bool:
        return self.mission == "arrived" or self.mission.startswith("needs a person")

    def _waits_for(self) -> list[str]:
        return self.mission.removeprefix("waiting for ").split(", ") if self.mission.startswith("waiting for ") else []

    def _needs_a_route(self, way) -> bool:
        """The one it has is used up, or does not fit where the cart stands or where it is to go"""
        return self._over() or self.sent is None or self.sent[0] != way.to or any(w == "the route" or w.startswith("the cart to ") for w in self._waits_for())


class RouteSender(Node):
    def __init__(self):
        super().__init__("route_sender")
        share = Path(get_package_share_directory("cart_navigation"))
        graph = Path(self.declare_parameter("graph", str(share / "graphs" / "pnw_hammond.geojson")).value)
        by_hand = Path(self.declare_parameter("by_hand", str(share / "config" / "by_hand.json")).value)
        nose, tail = (float(self.declare_parameter(name, 0.6).value) for name in ("nose", "tail"))
        to = self.declare_parameter("to", GOAL)
        self.add_on_set_parameters_callback(self._allowed)
        self.sender, self.mission, self.position, self.lock = Sender(), "", ("", -math.inf), (True, -math.inf)
        self.route, self.state = self.create_publisher(Line, "/route", LATCHED), self.create_publisher(String, "/route/state", LATCHED)
        self.hold = self.create_publisher(Empty, "/drive/hold", 10)
        self.said, self.ways = "", {}
        try:
            if not (allowed := self._allowed([to])).successful:
                raise ValueError(f"no route: {allowed.reason}")
            self.ways = {to: Way(graph, by_hand, to == START, nose, tail) for to in (GOAL, START)}
        except ValueError as e:                        # without a route nothing ever drives: route_feed calls a person
            self.say(str(e))
            return
        self.create_subscription(String, "/mission/state", lambda m: setattr(self, "mission", m.data), LATCHED)
        self.create_subscription(String, "/position/state", lambda m: setattr(self, "position", (m.data, time.monotonic())), LATCHED)
        self.create_subscription(Bool, "/drive/auto_locked", lambda m: setattr(self, "lock", (m.data, time.monotonic())), 10)
        self.tf = Buffer()
        self.tf_listener = TransformListener(self.tf, self)
        self.create_timer(.05, self._look)

    def say(self, word: str) -> None:
        if word != self.said:
            self.said = word
            self.state.publish(String(data=word))
            self.get_logger().info(word)

    @staticmethod
    def _allowed(parameters) -> SetParametersResult:
        """Refuses a `to` that is no end of the route: a trip that ends meanwhile still has to be locked"""
        wrong = [p.value for p in parameters if p.name == "to" and p.value not in (GOAL, START)]
        return SetParametersResult(successful=not wrong, reason=f"`to` is {GOAL} or {START}, not {wrong[0]}" if wrong else "")

    def _place(self) -> tuple[float, float, float] | None:
        word, at = self.position
        if word and not (word.startswith("sure") and time.monotonic() - at < SURE_FOR):
            return None                                # without a position program nobody asks, as in route_feed
        try:
            m = self.tf.lookup_transform("map", "base_link", rclpy.time.Time())
        except TransformException:
            return None
        if (self.get_clock().now() - rclpy.time.Time.from_msg(m.header.stamp)).nanoseconds * 1e-9 > OLD:
            return None
        q = m.transform.rotation
        return m.transform.translation.x, m.transform.translation.y, 2 * math.atan2(q.z, q.w)

    def _look(self) -> None:
        to = self.get_parameter("to").value
        now = time.monotonic()
        locked = self.lock[0] if now - self.lock[1] < LOCK_SILENT else None
        feeds = frozenset(tuple(q.endpoint_gid) for q in self.get_publishers_info_by_topic("/mission/state"))
        mission = self.mission if feeds else ""        # its last word stays when route_feed is gone
        what = self.sender.look(Seen(now, locked, mission, self._place(), feeds), self.ways[to])
        self.say(self.sender.word)
        if what == "hold":
            self.hold.publish(Empty())
        elif what is not None:
            line = Line()
            line.header.stamp, line.header.frame_id = self.get_clock().now().to_msg(), "map"
            for x, y in what.points:
                p = PoseStamped(header=line.header)
                p.pose.position.x, p.pose.position.y, p.pose.orientation.w = x, y, 1.0
                line.poses.append(p)
            self.route.publish(line)
            self.get_logger().info(f"route to {to}: from {what.begin:.1f} to {what.end:.1f} m, {what.then}")


def main():
    rclpy.init()
    with suppress(KeyboardInterrupt, ExternalShutdownException):      # the launch file ends it this way
        rclpy.spin(RouteSender())


if __name__ == "__main__":
    main()
