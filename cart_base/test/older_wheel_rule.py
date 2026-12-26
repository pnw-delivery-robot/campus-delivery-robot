"""The older rule that test_wheel_watch.py holds WheelWatch against: WheelFault, word for word as in cart_perception/core.py on the branch
feat/stop-on-silence. It is a yardstick, so WheelWatch must not share its code. When that branch is merged, import it from there and delete this file."""


class WheelFault:
    """Wheel speed commanded against measured, for ONE wheel: a dead motor, a jam, a loose encoder plug, a runaway.

    A wheel needs time to follow, so any speed between the command and a slow follower of it (`accel`) is right,
    give or take `tolerance`. Outside that band for `hold` seconds is a fault. It stays a fault until reset():
    a person's act, with the cart standing still. No reading (None, NaN) counts as outside the band.
    It judges only when called: the caller must also stop when the measurement itself goes quiet.
    It cannot see a stripped gearbox or a slipping hub: the encoder sits on the motor.
    The numbers are provisional, never tried on the real motors.
    """

    def __init__(self, tolerance=0.15, hold=0.2, accel=0.5):
        self.tolerance, self.hold, self.accel = tolerance, hold, accel
        self.reset()

    def reset(self):
        self.fault, self.follower, self.t, self.bad_since = False, 0.0, None, None

    def update(self, commanded, measured, t):
        """Speeds in m/s, t in seconds. Returns True while the cart must stand still."""
        step = self.accel * (0.0 if self.t is None else t - self.t)
        self.follower += max(-step, min(step, commanded - self.follower))
        self.t = t
        lo, hi = sorted((commanded, self.follower))
        if measured is not None and lo - self.tolerance <= measured <= hi + self.tolerance:
            self.bad_since = None
        else:
            if self.bad_since is None:
                self.bad_since = t
            self.fault = self.fault or t - self.bad_since >= self.hold
        return self.fault
