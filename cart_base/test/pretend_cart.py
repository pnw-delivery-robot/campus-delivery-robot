"""A pretend cart for the tests of odometry and wheels: the pretend motor board, two wheels, a tilt sensor whose chip adds up the yaw. Fixed seeds."""
import bisect
import math
import random

from cart_base.roboclaw_core import Config
from cart_base.wheels import Wheels
from conftest import CART
from fake_roboclaw import FakeRoboClaw

EPOCH = 1.8e9


class PretendCart:
    """drive() moves time on. The knobs: chip_yaw (the chip's own zero), gyro_scale, imu_on, imu_late (s), imu_frozen, imu_nan, clock (added to ROS
    time), twist (rad/s that the ground adds to the turn while the wheels don't know), plugged."""
    def __init__(self, drive=True, seed=1, **board):
        self.board, self.random = FakeRoboClaw(saved_timeout=3, **board), random.Random(seed)
        self.clock = self.yaw = self.chip_yaw = self.x = self.y = self.twist = self.imu_late = 0.0
        self.gyro_scale, self.imu_on, self.imu_frozen, self.imu_nan, self.plugged = 1.0, True, False, False, True
        self.places, self.last, self.late, self.truth, self.moment = [], None, [], [], {}
        self.w = Wheels(self.open, Config.from_params(CART), self.clocks, drive)

    def open(self):
        if not self.plugged:
            raise OSError("no such device")
        self.board.unplugged = False
        return self.board

    def unplug(self): self.plugged, self.board.unplugged = False, True
    def clocks(self): return EPOCH + self.board.now + self.clock, self.board.now + 1000

    def imu(self, rate):
        # it leans and shakes a little, as on a pavement; numbers in the steps of the chip
        lean = self.random.gauss(0, .002)
        half = (self.yaw * self.gyro_scale + self.chip_yaw + self.random.gauss(0, .0005)) / 2
        q = [round(a * 16384) / 16384 for a in (lean, lean, math.sin(half), math.cos(half))]
        message = (self.clocks()[0], [math.nan] * 4 if self.imu_nan else q, rate * self.gyro_scale + self.random.gauss(0, .003))
        if self.imu_frozen and self.last:
            message = (message[0], *self.last[1:])
        self.last = message
        self.late.append(message)

    def drive(self, seconds, v=0.0, w=0.0, silent=False):
        """In steps of 10 ms: /imu every one, the wheels every fifth"""
        for i in range(round(seconds * 100)):
            left, right = (a / 3305.17 for a in self.board.speed)
            rate = (right - left) / CART["drivetrain"]["track_width"] + self.twist
            self.yaw += rate * .01
            self.x += (left + right) / 2 * .01 * math.cos(self.yaw)
            self.y += (left + right) / 2 * .01 * math.sin(self.yaw)
            self.board.step(.01)
            self.truth.append((self.board.now, self.x, self.y, self.yaw))
            if self.imu_on:
                self.imu(rate)
            while self.late and self.late[0][0] + self.imu_late <= self.clocks()[0] + 1e-9:
                self.w.turn(*self.late.pop(0))
            if i % 5 == 0:
                self.w.mode("hand:walk")
                if not silent:
                    self.w.command(v, w)
                self.w.tick()
            for p in self.w.odometry.take():
                self.places.append((self.board.now, p))
                self.moment[id(p)] = p.stamp - EPOCH - self.clock
        return self

    def ready(self):
        """Started, and /cmd_vel has said zero"""
        self.drive(1.5)
        assert self.words().startswith("/odom ok | motors: "), self.words()
        return self

    def words(self): return self.w.words()
    def spoke(self, since): return [p for t, p in self.places if t > since + 1e-9]
    def longest_gap(self, since):
        """s between two stamps, and since the last one"""
        stamps = [p.stamp for t, p in self.places if t > since - .1] + [self.clocks()[0]]
        return max(b - a for a, b in zip(stamps, stamps[1:]))
    def truth_at(self, place):
        """(s, x, y, yaw) at the moment that its stamp means, whatever the computer's clock did since"""
        i = bisect.bisect(self.truth, (self.moment[id(place)],))
        return min(self.truth[max(0, i - 1):i + 1], key=lambda t: abs(t[0] - self.moment[id(place)]))
    def error(self):
        """m and rad between the last place sent and the truth at its time"""
        p = self.places[-1][1]
        _, x, y, yaw = self.truth_at(p)
        return math.hypot(p.x - x, p.y - y), abs(math.remainder(p.heading - yaw, 2 * math.pi))
