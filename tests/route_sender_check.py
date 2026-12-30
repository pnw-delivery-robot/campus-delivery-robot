#!/usr/bin/env python3
"""Does the cart get its route, and only drive the pieces it may drive? The real route_sender, route_feed, hand_drive and twist_mux on the real route graph,
with a pretend Nav2, cart and sensors. SIMULATION ONLY.

    source install/setup.bash && python tests/route_sender_check.py           # about a minute, a JSON line for each case, exit code 1 if one fails
    python tests/route_sender_check.py --case three_pieces                     # one of them

The pretend world is that of tests/route_start_check.py, which also says when a case is driven again; here the cart drives along the campus route.
"""
from __future__ import annotations

import math
import signal
import sys
import time
from pathlib import Path

from rcl_interfaces.srv import SetParameters
from rclpy.parameter import Parameter
from std_msgs.msg import Empty, String

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "cart_navigation")]
import route_start_check as rsc  # noqa: E402 - the path is set above

from cart_navigation.route_graph import Way  # noqa: E402 - the path is set above

HERE = ROOT / "cart_navigation"
NOSE, TAIL = .2565, .5035                              # footprint x_max and -x_min in params/cart.yaml
WAY = Way(HERE / "graphs/pnw_hammond.geojson", HERE / "config/by_hand.json", False, NOSE, TAIL)
SENDER = ["ros2", "run", "cart_navigation", "route_sender", "--ros-args", "-p", f"nose:={NOSE}", "-p", f"tail:={TAIL}"]


class Campus(rsc.World):
    """The same world, but the pretend Nav2 drives to a place and not only along x"""

    def __init__(self):
        super().__init__()
        self.said, self.by_hand = "", True
        self.create_subscription(String, "/route/state", lambda m: setattr(self, "said", m.data), rsc.LATCHED)
        self.on_a_stretch = 0.0                        # m that the autopilot drove where a person has to

    @property
    def s(self):
        return WAY.route.nearest(self.x, self.y)[0]

    def put(self, s, beside=0.0):
        (x, y), h = WAY.route.at(s), WAY.route.heading(s + .5)
        self.x, self.y, self.heading = x - beside * math.sin(h), y + beside * math.cos(h), h

    def _tick(self):
        before = self.moved
        super()._tick()
        if any(q.begin - NOSE < self.s < q.end + TAIL for q in WAY.by_hand):
            self.on_a_stretch += self.moved - before

    def _nav2(self):
        if self.driving is None:
            return
        g = self.driving.request.pose.pose.position
        left = math.dist((g.x, g.y), (self.x, self.y))
        if self.driving.is_cancel_requested:
            self.cancelled += 1
            self._over("canceled")
        elif left <= .1:
            self._over("succeed")
        else:
            self.heading = math.atan2(g.y - self.y, g.x - self.x)
            m = rsc.Twist()
            m.linear.x = min(rsc.SPEED, 5 * left + .1)
            self.auto.publish(m)


rsc.World = Campus


class Run(rsc.Run):
    def __init__(self, s, sender=True):
        super().__init__(rsc.RESTART)
        self.world.put(s)
        if sender:
            self.run("sender", SENDER)

    def tells(self, word, seconds=6.0):
        self.until(f"/route/state says '{word}'", lambda: word in self.world.said, seconds)
        self.expect(f"/route/state was '{self.world.said}'", word in self.world.said)

    def to(self, name):
        """As `ros2 param set /route_sender to ...`. -> taken or not; None: no answer"""
        client = self.world.create_client(SetParameters, "/route_sender/set_parameters")
        client.wait_for_service(10)
        answer = client.call_async(SetParameters.Request(parameters=[Parameter("to", value=name).to_parameter_msg()]))
        self.until("route_sender answers", answer.done, 10)
        return answer.result().results[0].successful if answer.done() else None

    def press(self):
        """Start, whatever comes of it"""
        time.sleep(1.1)
        self.world.start.publish(Empty())

    def locked_again(self, seconds=6.0):
        time.sleep(.3)
        self.until("the autopilot is locked again", lambda: self.world.locked, seconds)

    def stands_still(self, seconds):
        moved, goals = self.world.moved, len(self.world.goals)
        time.sleep(seconds)
        self.expect("no goal and no movement", self.world.moved == moved and len(self.world.goals) == goals)

    def drives(self, metres=3.0, seconds=10.0):
        begin = self.world.s
        self.until(f"it drives {metres:g} m", lambda: self.world.s > begin + metres, seconds)

    def end(self):
        self.expect(f"the autopilot stayed out of a person's stretches ({self.world.on_a_stretch:.2f} m)", self.world.on_a_stretch == 0)
        self.expect("no goal while the lock was on", not any(g[2] for g in self.world.goals))
        return super().end()


# ---- the cases
def three_pieces(r):
    r.tells("press Start: 12 m to go by itself")
    r.stands_still(rsc.LONG)
    r.press()
    r.drives()
    r.say("arrived", 20)
    r.expect("it stands before the drive", 15 < r.world.s < 16.2)
    r.locked_again()
    r.tells("drive by hand to 57 m")
    r.press()                                          # in front of the drive: nothing may come of it
    r.tells("drive by hand to 57 m")
    r.stands_still(4)
    r.locked_again()
    r.world.put(279.0)                                 # over the drive and most of the walk by hand
    r.press()
    r.say("driving")
    r.say("arrived", 20)
    r.expect("it stands before the road to Calumet Hall", 291 < r.world.s < 292.2)
    r.tells("drive by hand to the end")


def after_a_call_one_press_goes_on(r):
    r.tells("press Start")
    r.press()
    r.drives()
    s = r.world.s
    r.world.put(s, beside=12.0)                        # the position jumps, and stays wrong for a while
    r.say("needs a person: the position jumped", 6)
    r.locked_again()
    r.world.put(s)
    r.stands_still(6)
    r.expect("the call stays", r.world.mission.startswith("needs a person"))
    r.press()
    r.drives()


def pressed_too_early(r):
    r.world.word = "unsure: looking for the place"
    r.run("sender", SENDER)
    r.press()
    r.tells("waiting for a sure position", 10)
    r.locked_again(8)
    r.world.word = "sure"
    r.tells("press Start")
    r.stands_still(6)
    r.press()
    r.drives()


def the_sender_dies_and_comes_back(r):
    r.tells("press Start")
    r.press()
    r.drives()
    r.stop("sender", signal.SIGKILL)
    r.drives()
    r.world.said = ""
    r.run("sender", SENDER)
    r.tells("on the way to Calumet Hall", 10)
    r.drives(8)
    r.expect("nobody locked it", not r.world.locked)


def a_person_takes_it_on_the_way(r):
    r.tells("press Start")
    r.press()
    r.drives()
    r.taken_by_hand()
    s = r.world.s
    for k in range(40):                                # 6 m farther by hand
        r.world.put(s + k * .15)
        time.sleep(.1)
    r.stands_still(5)
    r.tells("press Start")
    r.press()
    r.drives()


def route_feed_dies_on_the_way(r):
    r.tells("press Start")
    r.press()
    r.drives()
    r.stop("route_feed", signal.SIGKILL)
    r.until("the pretend Nav2 ends its piece", lambda: r.world.driving is None, 10)
    r.run("route_feed", [sys.executable, "-c", rsc.ROUTE_FEED.format(rsc.RESTART)])
    r.locked_again(10)
    r.stands_still(4)
    r.press()
    r.drives()


def a_new_route_feed_near_the_begin(r, program=rsc.ROUTE_FEED):
    """It gets the old route from /route, and finds the lock open and the cart where that route begins"""
    r.tells("press Start")
    r.press()
    r.until("it drives", lambda: r.world.moved > .1, 10)
    r.stop("route_feed", signal.SIGKILL)
    r.until("the pretend Nav2 ends its piece", lambda: r.world.driving is None, 10)
    r.world.put(200.3)
    r.run("route_feed", [sys.executable, "-c", program.format(rsc.RESTART)])
    r.locked_again(10)
    r.stands_still(5)
    r.press()
    r.drives()


def a_new_route_feed_with_the_old_ones_words(r):
    """Everything is there at its first look, so the first it says is "driving to", word for word what the dead one said last"""
    quiet = 'import cart_navigation.route_feed as q; s = q.RouteFeed._say; q.RouteFeed._say = lambda n, w: s(n, w) if w.startswith("driving") or "Start" in w and n.on_the_way else None; '
    a_new_route_feed_near_the_begin(r, quiet + rsc.ROUTE_FEED)


def route_feed_stays_dead(r):
    r.tells("press Start")
    r.press()
    r.drives()
    r.stop("route_feed")
    r.tells("waiting for the program route_feed", 10)
    r.locked_again()
    r.press()
    r.locked_again()
    r.stands_still(3)


def the_other_way_with_the_cart_not_turned(r):
    r.tells("press Start")
    r.expect("a `to` that does not exist is refused", r.to("Calumet") is False)
    r.expect("SULB is taken", r.to("SULB") is True)
    r.tells("does not look along the route to SULB")
    r.press()
    r.locked_again()
    r.stands_still(4)
    r.world.heading += math.pi
    r.tells("press Start")
    r.press()
    begin = r.world.s
    r.until("it drives to the Student Union", lambda: r.world.s < begin - 3, 10)


STARTS = {three_pieces: 4.0, after_a_call_one_press_goes_on: 150.0, pressed_too_early: 200.0, the_sender_dies_and_comes_back: 200.0,
          a_person_takes_it_on_the_way: 150.0, route_feed_dies_on_the_way: 200.0,
          a_new_route_feed_near_the_begin: 200.0, a_new_route_feed_with_the_old_ones_words: 200.0, route_feed_stays_dead: 200.0, the_other_way_with_the_cart_not_turned: 200.0}


if __name__ == "__main__":
    rsc.CASES = list(STARTS)
    rsc.PROGRAM, rsc.make = __file__, lambda name: Run(next(s for c, s in STARTS.items() if c.__name__ == name), sender=name != pressed_too_early.__name__)
    sys.exit(rsc.main())
