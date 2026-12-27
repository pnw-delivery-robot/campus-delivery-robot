"""Driving by hand with a gamepad: who has the cart, and what it is told. ROS-free, tested in test/test_hand.py.

Three states:
    hold   nobody drives and autonomy is locked out. The cart starts here.
    hand   a person holds a dead-man button on the pad.
    auto   autonomy may drive. Only an explicit "resume" leads here, and only from hold.

Rules, in the order they win:
    1. A pad that is gone, late or frozen drives nothing. Gone: no message for `joy_timeout`. Late: a message whose
       time stamp is older than `max_age` is thrown away. Frozen: while the pad asks for motion, nothing on it has
       changed for `still_timeout` (0 turns this off). A Bluetooth pad whose battery dies or that walks out of range
       looks exactly like a thumb held perfectly still: the kernel keeps the last stick position, and joy_node
       repeats it, until the radio gives the link up (seconds). Only "nothing changes" tells, so over Bluetooth a
       stick pressed against its end stop also stops the cart.
    2. After any of these, and at start, the pad is not armed. It is armed again by a message with every dead-man
       button up and the stick in the middle, `let_go_for` long. Then a dead-man button must be pressed anew. So a
       link that comes back with the stick still held moves nothing. Why not one message: when joy_node opens a pad it
       starts from "all buttons up", and may say so before the pad's first report says what the thumbs really do.
    3. Pressing a dead-man button on an armed pad always takes the cart, from autonomy too. On a pad that is not armed
       it does not drive, but it stops autonomy: a person who grabs the dead-man wants the cart.
    4. Letting go, or losing the pad, ends in hold, never in auto.
    5. A required sensor that goes silent ends auto too, and so does silence of the safety monitor, which reports it.
       The sensor coming back is not enough: a person has to say "go again" (Start on the pad, or R on the keyboard).
       That press counts only while every required sensor is heard and only as a new press: one made earlier, or a
       button still held, does nothing. A thing in front of the cart is not such a stop: the safety monitor stops for it
       and lets go by itself. Whatever is said here, the safety monitor has the last word on every command.
    6. Creeping: while a LiDAR is silent the safety monitor lets no other command through. A person may then hold the creep
       button and move the cart at creep_speed; they are the lookout. It takes a press made after the LiDAR went silent, on
       an armed pad, and one press is for the LiDARs that were silent then. So it ends when the button is let go, when the
       LiDAR is back, when the other one goes silent too, and when anything but a LiDAR is silent.
       With every sensor heard the button drives nothing; like any dead-man button it stops autonomy.

Speeds: the inch button alone is slowest and tells the safety monitor to use its short distances; the dead-man
button is walking pace; dead-man plus the full-speed button is full speed. Inch wins when both are held.
The speeds themselves come from drivetrain in params/cart.yaml, through speeds() below. Without them the pad drives at 0.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from cart_perception import core

FASTER = 1.5    # full speed is this many times walking pace, as Shift + W is to W in tools/wasd_teleop.py


def speeds(drivetrain):
    """The four speeds in m/s from the drivetrain part of params/cart.yaml, as parameters of hand_drive."""
    full = float(drivetrain["max_speed"])
    return {"full_speed": full, "walk_speed": round(full / FASTER, 2), "inch_speed": min(full, float(drivetrain["inch_speed"])),
            "creep_speed": min(full, float(drivetrain["creep_speed"]))}


@dataclass
class Pad:
    """Button and axis numbers and speeds. tools/check_pad.py finds the numbers of a real pad; these are the usual ones.
    A negative button number: the pad has no such button."""
    enable_button: int = 4          # LB / L1: dead-man, walking pace
    full_button: int = 5            # RB / R1: with the dead-man, full speed
    inch_button: int = 0            # A / Cross: dead-man for indoors, slow, short safety distances
    resume_button: int = 7          # Start (Menu / Options): autonomy may drive again
    creep_button: int = -1          # X / Square: dead-man for creeping while a LiDAR is silent. -1: not checked, no creeping
    axis_linear: int = 1            # left stick, up/down
    axis_angular: int = 0           # left stick, left/right
    walk_speed: float = 0.0         # m/s at full stick, from speeds()
    full_speed: float = 0.0
    inch_speed: float = 0.0
    creep_speed: float = 0.0
    walk_turn: float = 0.8          # rad/s at full stick (the safety monitor allows 0.4)
    full_turn: float = 1.2
    inch_turn: float = 0.4
    creep_turn: float = 0.3
    neutral: float = 0.05           # stick closer to the middle than this counts as released
    let_go_for: float = 0.3         # s with everything let go before a pad that was lost, or is new, may drive
    joy_timeout: float = 0.2        # s without a usable message: the pad is gone (joy_node repeats at 20 Hz)
    max_age: float = 0.2            # s, by the message's own stamp
    still_timeout: float = 0.3      # s without any change while asking for motion; 0: off (a pad on a USB cable)
    stop_for: float = 0.5           # s of zero commands after the cart is taken away from the hand
    safety_timeout: float = 0.5     # s without a word from the safety monitor (20 a second): as bad as a silent sensor
    new_press_after: float = 1.0    # s between two asks to resume; closer together they are one key held down


class HandDrive:
    def __init__(self, pad: Pad | None = None):
        self.pad = pad or Pad()
        self.state, self.reason = "hold", "start"
        self.armed, self.let_go_at = False, None    # let_go_at: since when everything on the pad is let go
        self.cmd, self.speed = (0.0, 0.0), "-"
        self.seen = None                    # (axes, buttons) of the last usable message
        self.joy_at = self.change_at = -math.inf
        self.hold_at = -math.inf
        self.deadman = False
        self.stops = {"pad-lost": 0, "pad-frozen": 0}
        self.heard, self.safety_at = False, -math.inf   # every required sensor is heard, by the safety monitor's last word
        self.silent = frozenset()           # what is silent, by the same word
        self.creep_without = None           # what was silent when the creep button went down
        self.asked_at = -math.inf
        self.refused = False                # the pad on /joy is not the one that may drive (pads.py); its messages stay out

    # ------------------------------------------------------------ inputs
    def joy(self, axes, buttons, age, t):
        """A /joy message that arrived at steady time t, `age` seconds old by its stamp."""
        now = (tuple(axes), tuple(buttons))
        if not self._usable(now, age):
            return                          # late, or not a pad's message: as if it never came
        if t - self.joy_at > self.pad.joy_timeout:      # back after a gap, before tick() saw the gap
            self._pad_lost(t)
        before = self.seen
        if now != before:
            self.change_at = t - age        # when it was sent: a lagging link must not stretch the limit
        self.seen, self.joy_at = now, t

        p = self.pad
        lin, ang = (max(-1.0, min(1.0, now[0][n])) for n in (p.axis_linear, p.axis_angular))
        drive, creep = self._driving(now), self._down(now, p.creep_button)
        self.deadman = drive or creep
        self._count_let_go(not (self.deadman or self._down(now, p.full_button) or max(abs(lin), abs(ang)) >= p.neutral), t)
        self._new_presses(before, drive, creep, t)
        if self.state == "hand" and not (creep if self.creeping else drive):
            self._hold("released", t)
        elif self.state == "hand":
            self.speed = self._which_speed(now)
            v, w = getattr(p, f"{self.speed}_speed"), getattr(p, f"{self.speed}_turn")
            self.cmd = (lin * v, ang * w)
        elif self.armed and self._down(now, p.resume_button) and not self._down(before, p.resume_button):
            self.resume(t)                  # a new press; resume() itself refuses while a dead-man is held

    def safety(self, word, t):
        """The first word of /perception/safety."""
        code, _, names = word.partition(" ")[0].partition(":")
        self.safety_at, self.heard = t, code not in ("no-data", "clock-stopped")
        self.silent = frozenset(names.split(",") if code == "no-data" else ())
        self._listen(t)

    def sensors(self, t):
        """Every required sensor is heard, as far as the safety monitor told us a moment ago."""
        return self.heard and t - self.safety_at <= self.pad.safety_timeout

    @property
    def creeping(self):
        """A person holds the creep button and has the cart: the safety monitor is told so."""
        return self.state == "hand" and self.speed == "creep"

    def key(self, t):
        """Someone drives from the keyboard: autonomy waits until it is resumed."""
        if self.state == "auto":
            self._hold("keyboard", t)

    def ask_hold(self, t):
        """The stop button on a laptop. Not an E-stop: it needs this program, the computer and the network."""
        if self.state != "hold":
            self._hold("asked", t)
        self._disarm()

    def resume(self, t):
        """Autonomy may drive again. Refused while a person holds the dead-man or a required sensor is silent. A refused
        ask is forgotten. Returns True when autonomy has the cart."""
        if self.state == "hold" and not self.deadman and self.sensors(t):
            self.state, self.reason = "auto", ""
        return self.state == "auto"

    def ask_resume(self, t):
        """The same from the keyboard or a laptop. A key held down asks again and again: only its first ask counts."""
        held, self.asked_at = t - self.asked_at < self.pad.new_press_after, t
        return self.state == "auto" if held else self.resume(t)

    # ------------------------------------------------------------ output
    def tick(self, t):
        """Call at 20 Hz. Returns (command or None, autonomy locked, inch):
        command: (v, w) to send as the gamepad's word, None to stay quiet;
        locked: autonomy must not drive; inch: tell the safety monitor to use its short distances.
        See also `creeping`."""
        p = self.pad
        if t - self.joy_at > p.joy_timeout:
            self._pad_lost(t)
        elif (self.state == "hand" and p.still_timeout > 0 and self.cmd != (0.0, 0.0)
              and t - self.change_at > p.still_timeout):
            self.stops["pad-frozen"] += 1
            self._disarm()
            self._hold("pad-frozen", t)
        self._listen(t)
        if self.state == "hand":
            return self.cmd, True, self.speed == "inch"
        return ((0.0, 0.0) if t - self.hold_at <= p.stop_for else None), self.state != "auto", False

    def status(self, t):
        pad = "refused" if self.refused else "ok" if t - self.joy_at <= self.pad.joy_timeout else "none"
        reason = "press-start" if self.reason == "sensor-silent" and self.sensors(t) else self.reason
        what = {"hand": f"hand:{self.speed}", "hold": f"hold:{reason}", "auto": "auto"}[self.state]
        return f"{what} pad={pad} armed={'yes' if self.armed else 'no'}"

    # ------------------------------------------------------------ inside
    def _listen(self, t):
        if self.state == "auto" and not self.sensors(t):
            self._hold("sensor-silent", t)
        elif self.creeping and not self._may_creep(t):
            self._hold("lidar-back" if self.sensors(t) else "sensor-silent", t)
        elif self.creeping and self.silent != self.creep_without:
            self._hold("lidar-changed", t)

    def _may_creep(self, t):
        return core.may_creep(self.silent) and t - self.safety_at <= self.pad.safety_timeout

    def _usable(self, state, age):
        p, (axes, buttons) = self.pad, state
        return (age <= p.max_age and len(buttons) > max(p.enable_button, p.full_button, p.inch_button, p.resume_button, p.creep_button)
                and len(axes) > max(p.axis_linear, p.axis_angular) and all(map(math.isfinite, axes)))

    @staticmethod
    def _down(state, n):
        return state is not None and n >= 0 and bool(state[1][n])

    def _driving(self, state):
        """Is a dead-man button of ordinary driving down?"""
        return self._down(state, self.pad.enable_button) or self._down(state, self.pad.inch_button)

    def _count_let_go(self, let_go, t):
        if not let_go:
            self.let_go_at = None
            return
        self.let_go_at = t if self.let_go_at is None else self.let_go_at
        self.armed = self.armed or t - self.let_go_at >= self.pad.let_go_for - 1e-6

    def _new_presses(self, before, drive, creep, t):
        if creep and not self._down(before, self.pad.creep_button):
            self._grab_creep(t)
        if drive and not self._driving(before):
            self._grab(t)

    def _which_speed(self, now):
        if self.creeping:
            return "creep"
        return "inch" if self._down(now, self.pad.inch_button) else "full" if self._down(now, self.pad.full_button) else "walk"

    def _grab(self, t):
        """A dead-man button went down."""
        if self.armed and self.state != "hand":
            self.state, self.reason = "hand", ""
        elif self.state == "auto":
            self._hold("let-go-first", t)

    def _grab_creep(self, t):
        """The creep button went down. It may take over from a dead-man button that is still held."""
        if self.armed and self._may_creep(t):
            self.state, self.reason, self.speed = "hand", "", "creep"
            self.creep_without = self.silent
        elif self.state == "auto":
            self._hold("creep-not-needed" if self.sensors(t) else "sensor-silent", t)

    def _pad_lost(self, t):
        self._disarm()
        self.deadman, self.seen = False, None
        if self.state == "hand":
            self.stops["pad-lost"] += 1
            self._hold("pad-lost", t)

    def _disarm(self):
        self.armed, self.let_go_at = False, None

    def _hold(self, reason, t):
        self.state, self.reason = "hold", reason
        self.cmd, self.speed, self.hold_at = (0.0, 0.0), "-", t
