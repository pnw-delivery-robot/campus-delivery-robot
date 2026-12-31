"""While the remote stop is not in, only a person may move the wheels. No ROS. NOT TESTED ON HARDWARE.

A cart that drives itself goes on when the gamepad is lost; the remote stop is there for that. Until it is built, and whenever a bridge stands in for its contact, the program
`wheels` obeys /cmd_vel only while hand_drive says that the autopilot is locked out (/drive/auto_locked, 20 times a second). It sits in the last program before the motors:
only the real cart runs that one, so no simulator has to know.

    no word from hand_drive for `FRESH`     the wheels stop until it speaks again; who holds a key then drives on
    the autopilot is let in (Start, R)      the wheels stop, and hand_drive is asked to lock it again
    locked again                            nothing moves until /cmd_vel has said zero: the safety monitor repeats the last command for 0.3 s, and that one may be the autopilot's

NOT SEEN: a program that sends to /cmd_vel_in past the mux. And a person who says `remote_stop:=true` with the bridge in: when the wire is there that tells the Pi of the bridge, it has to
overrule the setting, in `may_drive_itself`.
"""
import math

FRESH = 0.3             # s, as everywhere in the stop chain
ASK_AGAIN = 0.3         # s for hand_drive to answer before it is asked again. A second ask could take the cart from a person who has just taken it
WHY = "self-driving is off, the remote stop is not in: drive by hand"


class ByHand:
    def __init__(self, remote_stop: bool):
        self.may_drive_itself = remote_stop
        self.locked, self.heard_at, self.asked_at, self.said_zero = False, -math.inf, -math.inf, False

    def lock(self, locked: bool, t: float) -> bool:
        """hand_drive's word. True: ask it to lock the autopilot out again"""
        self.locked, self.heard_at, self.said_zero = locked, t, self.said_zero and locked
        if self.may_drive_itself or locked or t - self.asked_at < ASK_AGAIN:
            return False
        self.asked_at = t
        return True

    def allows(self, v: float, w: float, t: float) -> tuple[float, float]:
        """What of a command goes to the wheels"""
        if self.may_drive_itself:
            return v, w
        if self.closed(t):
            return 0.0, 0.0
        self.said_zero = self.said_zero or v == w == 0
        return (v, w) if self.said_zero else (0.0, 0.0)

    def closed(self, t: float) -> str:
        """Why nobody may move the wheels now, or nothing"""
        if self.may_drive_itself:
            return ""
        if not t - self.heard_at <= FRESH:
            return "no word from hand_drive (control.launch.py)"
        return "" if self.locked else "the autopilot asks for the cart"

    def words(self, t: float) -> str:
        closed = self.closed(t)
        return "IT MAY DRIVE ITSELF, somebody said that the remote stop is in" if self.may_drive_itself else WHY + (f". Now nobody can: {closed}" if closed else "")
