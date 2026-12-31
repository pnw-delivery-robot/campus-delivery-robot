#!/usr/bin/env python3
"""Why did the cart stop? Prints a cart log as a plain timeline. Runs on any laptop, without ROS. docs/cart-log.md

    pip install mcap-ros2-support                       # once
    python tools/read_log.py --from cart@cart.local     # copy the newest log from the cart (ssh) and print it
    python tools/read_log.py                            # the newest log in ./cart_logs
    python tools/read_log.py --list                     # which logs there are
    python tools/read_log.py cart_logs/0007_...         # that one (a folder or one .mcap file)
    python tools/read_log.py --all                      # also every small change, for someone who knows the code

A log cut short by a power cut is read up to where it ends.
"""
import argparse
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import ClassVar

RUN = re.compile(r"^(\d{4,})_")
# the first word of /perception/safety, in words. Order as in safety_monitor.py
HELD = {"clock-stopped": "the cart's computer clock (ROS time) stood still",
        "no-data": "no fresh data from",
        "drop-off": "a drop in the ground ahead (curb, stairs), seen by the",
        "obstacle": "something in the way",
        "walking-in": "someone or something was about to cross the cart's path",
        "too-close-to-turn": "turning that way would swing the cart into something close; straight on or the other way is free",
        "too-close-behind": "backing on would touch something behind the cart that it sees, or has seen on its way; forward is free"}
SENSORS = {"2d-lidar": "the 2D LiDAR", "3d-lidar": "the 3D LiDAR", "curb-left": "the left curb sensor", "curb-right": "the right curb sensor",
           "odom": "the wheel sensors"}
# /drive/mode, from hand.py
HOLD = {"start": "nobody has taken the cart since it was switched on", "released": "the person let go of the gamepad button",
        "pad-lost": "the gamepad went silent (battery, range, or its program)",
        "pad-frozen": "nothing on the gamepad changed for 0.3 s (dead Bluetooth pad, or a stick held perfectly still)",
        "sensor-silent": "a sensor went silent, so self-driving is locked until it is back and someone presses Start (or R)",
        "lidar-back": "the LiDAR is back, so creeping is over: let go and drive as usual, or press Start",
        "lidar-changed": "while creeping, another LiDAR went silent or one came back: let go of the creep button and press again",
        "creep-not-needed": "someone pressed the creep button, which only drives while a LiDAR is silent",
        "press-start": "the sensor is back; self-driving waits for Start on the gamepad (or R on the keyboard)",
        "let-go-first": "the gamepad's button was held before the pad was let go once: let go, press again",
        "keyboard": "the keyboard went quiet", "asked": "something asked for a stop: the laptop's stop button, the end of a trip, or the wheels, which refuse self-driving without the remote stop (/drive/hold)"}
WHO = {"hand:walk": "a person drives, gamepad, walking pace", "hand:full": "a person drives, gamepad, full speed",
       "hand:inch": "a person drives, gamepad, inching",
       "hand:creep": "a person creeps the cart along WITH A SILENT LIDAR (creep button held); they are the lookout",
       "auto": "the cart drives itself", "hold:keyboard": "a person drives, keyboard"}
QUIET = 0.5             # s without a message that normally comes 20 times a second
SETTLE = 0.15           # s after a stop before its reason is read: the reason arrives just after the zero


def moving(m):
    return abs(m.linear.x) > 1e-3 or abs(m.angular.z) > 1e-3


class Story:
    """Messages in, in the order they were recorded; events out: [seconds since start, text]."""

    def __init__(self, clock_moves=(), every_change=False):
        self.events, self.stops = [], []
        self.moves, self.every = list(clock_moves), every_change
        self.t = self.last = self.wall0 = 0.0       # t: seconds since start, clock jumps taken out
        self.empty = True
        self.at, self.msg = {}, {}                  # topic -> when, last message
        self.state = None                           # "driving", or why it stands
        self.pending = None                         # when the motors were last told zero after moving
        self.watch = None                           # the stop whose wheels are still turning
        self.before = {}                            # last values, to print changes only
        self.volts = []

    def add(self, text, t=None):
        self.events.append([self.t if t is None else t, text])
        return self.events[-1]

    # ---------------------------------------------------------------- time
    def tick(self, stamp):
        if self.empty:
            self.empty, self.last, self.wall0 = False, stamp, stamp
            return
        d = stamp - self.last
        self.last = stamp
        if -0.5 < d < 1.0:                          # neighbours can be recorded a little out of order
            self.t += max(d, 0.0)
            return
        jump = min(self.moves, key=lambda m: abs(m - d), default=None)
        if d <= -0.5 or jump is not None and abs(jump - d) < 3.0:
            if jump is not None and abs(jump - d) < 3.0:
                self.moves.remove(jump)
            self.wall0 += d                         # the later clock is the better one: it found the real time
            self.add(f"the cart's clock was set {'forward' if d > 0 else 'back'} by {span(abs(d))}; nothing else happened")
        else:
            if min(self.ago("/cmd_vel"), self.ago("/drive/mode")) < 1.0:        # something fast was being recorded
                self.add(f"then nothing was recorded for {span(d)} (computer busy, or programs off)")
            self.t += d
            self.at = {k: at + d for k, at in self.at.items()}                  # do not blame the monitor for the hole

    def ago(self, topic):
        return self.t - self.at[topic] if topic in self.at else float("inf")

    # ---------------------------------------------------------------- messages
    def feed(self, topic, m, stamp):
        self.tick(stamp)
        self.quiet()
        self.at[topic], self.msg[topic] = self.t, m
        if self.pending is not None and self.t - self.pending >= SETTLE:
            self.stopped()
        if topic in self.WORDS:
            self.WORDS[topic](self, m)
        else:
            self.other(topic, m)

    def changed(self, key, value):
        old, self.before[key] = self.before.get(key), value
        return old != value

    def quiet(self):
        """The safety monitor sends 20 times a second. If it stops, the motors keep the last thing they were told."""
        if self.ago("/cmd_vel") > QUIET and "/cmd_vel" in self.at and self.changed("monitor", "quiet"):
            if moving(self.msg["/cmd_vel"]):
                self.stops.append(self.add("DANGER: the safety monitor went silent and the last thing the motors heard was GO. "
                                           "Only the motor driver's own timeout or the E-stop stops the cart now", self.at["/cmd_vel"]))
            else:
                self.add("the safety monitor went silent (cart standing)", self.at["/cmd_vel"])
            self.state, self.pending = "silent", None

    def on_cmd_vel(self, m):
        if self.changed("monitor", "alive") and self.state == "silent":
            self.add("the safety monitor is back")
        if moving(m):
            self.watch = None
            if self.pending is not None:            # zero for less than SETTLE: not a stop
                self.pending = None
            if self.state != "driving":
                self.state = "driving"
                who = WHO.get(self.mode()) or (None if self.mode() or self.t < 1 else "nobody known drives (no word from hand_drive)")
                self.add(f"DRIVES: {who}" if who else "DRIVES")         # who is known a moment later: "now ..."
        elif self.state == "driving" and self.pending is None:
            self.pending = self.t

    def mode(self):
        return self.msg["/drive/mode"].data.split(" ")[0] if "/drive/mode" in self.msg else ""

    def held(self):
        """Why the safety monitor keeps the cart still: (short, sentence), or None."""
        if "/perception/safety" not in self.msg:
            return None
        text = self.msg["/perception/safety"].data
        code, _, what = text.split(" ")[0].partition(":")
        fields = dict(w.split("=", 1) for w in text.split(" ")[1:] if "=" in w)
        if code == "no-data" and fields.get("creep", "off") != "off":       # a person creeps it: what stops it now, if anything?
            code, what = fields["creep"], ""
        if code == "resuming":                      # the reason is gone, the 1 s wait is not
            return self.before.get("held")
        out = None
        if code in HELD:
            out = HELD[code]
            if code == "no-data":
                out += " " + " and ".join(str(SENSORS.get(w, w)) for w in what.split(","))
            elif code == "drop-off":
                sides = [s for s in ("left", "right") if getattr(self.msg.get(f"/perception/drop_{s}"), "data", False)]
                by = "3D LiDAR beside the cart" if not sides and ":edge" in fields.get("round", "") else f"{' and '.join(sides) or 'left or right'} curb sensor"
                out += " " + by
            elif code == "obstacle":
                near = fields.get("clear3d_m" if fields.get("by") == "3d" else "clear_m", "?").split("(")[0]
                out += f" about {near} m ahead ({fields.get('by', '?').upper()} LiDAR); the cart keeps {fields.get('stop_m', '?')} m"
                if fields.get("inch") == "on":
                    out += " when inching"
            out = (code + ":" + what, out)
        self.before["held"] = out
        return out

    def person(self):
        """Why nobody asks for movement."""
        mode = self.mode()
        if mode.startswith("hold:"):
            return mode, HOLD.get(mode[5:], mode[5:])
        if mode.startswith("hand"):
            return mode, "the person's stick was in the middle"
        if mode == "auto":
            sent = self.ago("/cmd_vel_auto") < QUIET
            return "auto", "the self-driving program " + ("asked for zero speed" if sent else "went silent")
        return "nobody", "nobody asked it to move, and there is no word from hand_drive"

    def stopped(self):
        """The motors were told zero a moment ago: say why."""
        t, self.pending = self.pending, None
        why = self.held()
        self.state, text = why or self.person()
        gps = self.msg.get("/gps/fix")
        where = f" At {gps.latitude:.6f}, {gps.longitude:.6f}." if gps and self.ago("/gps/fix") < 2 and gps.status.status >= 0 else ""
        self.watch = (t, self.add(f"STOPPED by the {'safety monitor' if why else 'driver'}: {text}.{where}", t))
        self.stops.append(self.watch[1])

    def on_safety(self, _):
        why = self.held()
        if self.state == "driving" or self.pending is not None:
            return
        cmd = self.msg.get("/cmd_vel_in")
        wants = cmd is not None and self.ago("/cmd_vel_in") < 0.3 and moving(cmd)
        if why and (wants or self.state is None) and why[0] != self.state:
            self.state = why[0]
            self.add(f"{'will not start' if wants else 'stands'}: {why[1]}")
        elif self.state is None:
            self.state = "standing"
            self.add("stands, and the safety monitor sees no reason not to drive")

    def on_mode(self, _):
        mode = self.mode()
        if not self.changed("mode", mode):
            return
        if mode.startswith("hold:"):
            if self.state != "driving" and self.pending is None:
                self.add(f"nobody drives: {HOLD.get(mode[5:], mode[5:])}")
        else:
            self.add(f"now {WHO.get(mode, mode)}")

    def on_drive_resume(self, _):
        if self.ago("said resume") > 1:
            self.add("someone asked for self-driving again (R key or laptop, /drive/resume)")
        self.at["said resume"] = self.t

    def on_drive_pad(self, m):
        if self.changed("pad", m.data):
            self.add(f"gamepad: {m.data}")

    def on_drive_hold(self, _):
        if self.ago("said hold") > 1:
            self.add("something asked for a stop (/drive/hold): the laptop's stop button, the end of a trip, or the wheels, which refuse self-driving without the remote stop")
        self.at["said hold"] = self.t

    def on_odom(self, m):
        if self.watch is None:
            return
        t, event = self.watch
        if abs(m.twist.twist.linear.x) < 0.02 and abs(m.twist.twist.angular.z) < 0.05:
            event[1] += f" The wheels stood still after {self.t - t:.1f} s."
            self.watch = None
        elif self.t - t > 2.0:
            self.add("DANGER: 2 s after the stop the wheels were still turning")
            self.watch = None

    def on_battery_state(self, m):
        self.volts.append(m.voltage)

    def on_diagnostics(self, m):
        for s in m.status:
            level = s.level if isinstance(s.level, int) else int.from_bytes(s.level, "little")
            if self.changed(("diag", s.name), (level, s.message)) and level:
                self.add(f"{ {1: 'warning', 2: 'FAULT', 3: 'no news'}.get(level, level)} from {s.name}: {s.message}")

    def on_rosout(self, m):
        own_words = m.name == "safety_monitor" and m.msg.startswith(("stopped:", "every required"))
        if m.level >= 30 and not own_words and self.t - self.before.get(("log", m.name, m.msg), -1e9) > 10:
            self.before["log", m.name, m.msg] = self.t
            self.add(f"{'warning' if m.level < 40 else 'ERROR'} from {m.name}: {m.msg}")

    KNOWN = ("/cmd_vel_joy", "/cmd_vel_key", "/cmd_vel_auto", "/cmd_vel_in", "/gps/fix", "/drive/auto_locked", "/drive/inch", "/drive/creep",
             "/perception/stop", "/perception/curb", "/perception/drop_left", "/perception/drop_right", "/perception/drop_ahead",
             "/perception/curb_speed_limit", "/perception/clear_3d", "/perception/clear_3d_near", "/perception/front_3d")

    def other(self, topic, m):
        """A topic without words of its own: say when a yes/no or a text changes (the numbers in a text do not count)."""
        value = getattr(m, "data", None)
        if topic in self.KNOWN and not self.every or not isinstance(value, (bool, str)):
            return
        if self.changed(topic, re.sub(r"[-+]?\d[\d.]*", "#", value) if isinstance(value, str) else value):
            self.add(f"{topic}: {value}")

    WORDS: ClassVar = {"/cmd_vel": on_cmd_vel, "/perception/safety": on_safety, "/drive/mode": on_mode,
                       "/drive/resume": on_drive_resume, "/drive/hold": on_drive_hold, "/drive/pad": on_drive_pad, "/odom": on_odom,
                       "/battery_state": on_battery_state, "/diagnostics": on_diagnostics, "/rosout": on_rosout}

    def finish(self):
        if self.pending is not None:
            self.stopped()


def span(s):
    s = round(s, 1)
    if s < 60:
        return f"{s:g} s"
    if s < 7200:
        return f"{int(s // 60)} min {int(s % 60)} s"
    return f"{s / 3600:.0f} hours" if s < 172800 else f"{s / 86400:.0f} days"


def messages(path, only=None):
    """(topic, message, seconds) of one file in recorded order, or of the topics in `only`. Ends quietly where the file is cut; returns True if whole."""
    from mcap.records import Channel, Message, Schema
    from mcap.stream_reader import StreamReader
    from mcap_ros2.decoder import DecoderFactory
    schemas, channels, decoders, factory = {}, {}, {}, DecoderFactory()
    with open(path, "rb") as f:
        records = iter(StreamReader(f, record_size_limit=100_000_000).records)
        while True:
            try:
                r = next(records)
            except StopIteration:
                return True
            except Exception:  # noqa: BLE001 - a cut file ends in the middle of anything
                return False
            if isinstance(r, Schema):
                schemas[r.id] = r
            elif isinstance(r, Channel):
                channels[r.id] = r
                decoders[r.id] = factory.decoder_for(r.message_encoding, schemas.get(r.schema_id)) if only is None or r.topic in only else None
            elif isinstance(r, Message) and decoders.get(r.channel_id):
                yield channels[r.channel_id].topic, decoders[r.channel_id](r.data), r.log_time * 1e-9


def number(text):
    return int(text) if text.isdecimal() else 0


def log_files(run):
    return sorted(run.glob("*.mcap"), key=lambda p: number(p.stem.rsplit("_", 1)[-1]))


def all_runs(folder):
    found = [p for p in folder.iterdir() if p.is_dir() and RUN.match(p.name) and log_files(p)] if folder.is_dir() else []
    return sorted(found, key=lambda p: (number(p.name.split("_")[0]), p.name))


def read(path, every_change=False):
    """Returns (story, notes, whole): the story of a run folder or one file."""
    paths = log_files(path) if path.is_dir() else [path]
    notes = (path if path.is_dir() else path.parent) / "notes.txt"
    notes = notes.read_text(errors="replace").splitlines() if notes.exists() else []
    story = Story([float(m[1]) for n in notes if (m := re.search(r"clock moved by ([-+][\d.]+) s", n))], every_change)
    whole = True
    for p in paths:
        reader = messages(p)
        while True:
            try:
                topic, m, stamp = next(reader)
            except StopIteration as e:
                whole = bool(e.value)
                break
            story.feed(topic, m, stamp)
    story.finish()
    return story, notes, whole


def fetch(cart, folder, only_list):
    """Copy the newest log of the cart into `folder` with ssh and scp, which Windows, macOS and Linux have. Returns its path."""
    try:
        there = subprocess.run(["ssh", "--", cart, "ls -1 cart_logs"], stdout=subprocess.PIPE, text=True, check=True).stdout.split()
        found = sorted((n for n in there if re.fullmatch(r"\d{4,}_[\d_-]+", n)), key=lambda n: int(n.split("_")[0]))
        if only_list or not found:
            print("\n".join(found) or f"There are no logs on {cart} yet.")
            return None
        folder.mkdir(exist_ok=True)
        subprocess.run(["scp", "-r", "--", f"{cart}:cart_logs/{found[-1]}", str(folder)], check=True)
    except FileNotFoundError:
        sys.exit("This laptop has no ssh program.")
    except subprocess.CalledProcessError:
        sys.exit(f"Could not copy from {cart}. Is the cart on, and does  ssh {cart}  work? See docs/cart-log.md")
    return folder / found[-1]


def show(path, story, notes, whole):
    print(f"Log {path.name}")
    if story.empty:
        print("There is nothing in it: no program of the cart was running, or the power went at once.")
        return

    def clock(t):
        return time.strftime("%H:%M:%S", time.localtime(story.wall0 + t))

    print(f"{time.strftime('%a %d %b %Y', time.localtime(story.wall0))}, {span(story.t)} long. The time of day is the cart's clock "
          "as last set, in this laptop's time zone; without internet or a clock battery it can be wrong. The time since the start is right.\n")
    print("  since start  time      what happened")
    for t, text in sorted(story.events, key=lambda e: e[0]):
        print(f"  {int(t // 60):6d}:{t % 60:04.1f}  {clock(t)}  {text}")
    end = [n for n in notes if "end:" in n]
    how = (end[-1].split("end:")[1].strip() if end else "no proper end: the power went, or the log was copied while the cart was on"
           if not whole else "a complete file")
    print(f"  {int(story.t // 60):6d}:{story.t % 60:04.1f}  {clock(story.t)}  the log ends ({how})\n")
    if "/perception/safety" not in story.msg:
        print("The safety monitor never spoke in this log: perception.launch.py was not running.")
    if story.volts:
        print(f"Battery: {story.volts[0]:.1f} V at the start, {story.volts[-1]:.1f} V at the end, lowest {min(story.volts):.1f} V.")
    if story.stops:
        t, text = story.stops[-1]
        print(f"{len(story.stops)} stop{'s' * (len(story.stops) > 1)}. The last one, {int(t // 60)}:{t % 60:04.1f} after the start: {text}")
    else:
        print("The cart was never told to move, so there is no stop to explain.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log", nargs="?", type=Path, default=Path("cart_logs"), help="cart_logs, one numbered folder in it, or one .mcap file")
    ap.add_argument("--list", action="store_true", help="which logs there are")
    ap.add_argument("--all", action="store_true", help="also every change of the small topics")
    ap.add_argument("--from", dest="cart", metavar="USER@CART", help="first copy the newest log from the cart over ssh")
    a = ap.parse_args()
    try:
        import mcap_ros2  # noqa: F401 - only asks whether it is there
    except ImportError:
        sys.exit("One thing is missing. Run this once:  pip install mcap-ros2-support")
    if a.cart:
        a.log = fetch(a.cart, a.log, a.list)
        if a.log is None:
            return
    if not a.log.exists():
        sys.exit(f"{a.log} is not here. Copy it from the cart first:  python tools/read_log.py --from cart@cart.local")
    path = a.log
    if path.is_dir() and not log_files(path):
        found = all_runs(path)
        if not found:
            sys.exit(f"There are no logs in {path}.")
        if a.list:
            for p in found:
                print(f"{p.name}   {sum(f.stat().st_size for f in log_files(p)) / 1e6:.1f} MB")
            return
        path = found[-1]
    show(path, *read(path, a.all))


if __name__ == "__main__":
    main()
