#!/usr/bin/env python3
"""Tells the cart which gamepad it may listen to, and which button is which. Until this has run, no gamepad moves the cart.

    python3 tools/check_pad.py                    # walks you through eight short steps, then writes the result
    python3 tools/check_pad.py --list             # which gamepads this computer sees; changes nothing
    python3 tools/check_pad.py --only-this-one    # also remember the pad's own address (Bluetooth), if a friend has the same model

Needs Linux and Python 3, no ROS. Run it on the cart's own computer, with the pad connected the way you will drive (Bluetooth,
dongle or cable, and the same mode): another connection can give other names and numbers, and then the cart asks for a new
check. It writes the lines marked [check_pad] in cart_bringup/config/gamepad.yaml. Nothing is written if you stop halfway.
How the numbers are made the same as joy_node's: class Numbers in cart_perception/cart_perception/pads.py.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
import select
import struct
import sys
import time
from pathlib import Path

if sys.platform != "linux":
    sys.exit("This only works on Linux: run it on the cart's computer (docs/drive-by-hand.md).")
import fcntl  # noqa: E402 - only Linux and macOS have it, and the line above speaks first

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cart_perception"))
from cart_perception import pads  # noqa: E402 - found through the path above

SYN, KEY, ABS, SYN_DROPPED = 0, 1, 3, 3
EVENT = struct.Struct("llHHi")


class GiveUp(Exception):
    pass


# ---------------------------------------------------------------- the walk: no hardware in here, so tests can play the person
class Walk:
    """Asks for one button or stick at a time. poll(seconds) returns what the pad sent: [(type, code, value), ...]."""

    def __init__(self, numbers, rest, poll, say=print, clock=time.monotonic):
        self.n, self.poll, self.say, self.clock = numbers, poll, say, clock
        self.raw = dict(rest)                       # axis code -> last raw value
        self.down, self.rest = set(), dict.fromkeys(numbers.axes, 0.0)

    def take(self, seconds=0.05):
        """Read the pad. Returns the buttons that went down."""
        pressed = []
        for kind, code, value in self.poll(seconds):
            if kind == SYN and code == SYN_DROPPED:
                raise GiveUp("The computer missed some of the pad's messages. Please start again.")
            if kind == KEY and code in self.n.buttons and value in (0, 1):
                (self.down.add if value else self.down.discard)(code)
                if value:
                    pressed.append(code)
            elif kind == ABS and code in self.n.axes:
                self.raw[code] = value
        return pressed

    def moved(self):
        """axis code -> how far it is from where it rested, sign as in ROS."""
        return {c: self.n.value(c, self.raw[c]) - self.rest[c] for c in self.n.axes}

    def let_go(self, seconds=20):
        """Wait until nothing is held for half a second."""
        end, since, told, last = self.clock() + seconds, self.clock(), False, dict(self.raw)
        while self.clock() - since < 0.5:
            self.take()
            wide = any(abs(self.n.value(c, self.raw[c]) - self.n.value(c, last[c])) > 0.1 for c in self.n.axes)
            if self.down or wide:
                since, last = self.clock(), dict(self.raw)
            if self.clock() > end:
                raise GiveUp("Something on the pad stays pressed.")
            if not told and self.clock() > end - seconds + 3:
                self.say("  (let go of everything)")
                told = True
        self.rest = {c: self.n.value(c, self.raw[c]) for c in self.n.axes}

    def button(self, what, taken=(), seconds=30):
        """The number of the one button that goes down and up again alone."""
        self.let_go()
        self.say(f"Press {what} and let go.")
        end, seen = self.clock() + seconds, set()
        while self.clock() < end:
            seen |= set(self.take())
            if not seen and max((abs(v) for v in self.moved().values()), default=0) > 0.6:
                self.say("  That moved a stick or a trigger, not a button. Again, please.")
                self.let_go()
            elif seen and not self.down:
                number = self.n.buttons[next(iter(seen))]
                if len(seen) > 1:
                    self.say("  That was more than one button. Again, please.")
                elif number in taken:
                    self.say("  That button already has another job. Another one, please.")
                else:
                    self.say(f"  ok (button {number})")
                    return number
                seen = set()
        raise GiveUp(f"No button seen for: {what}.")

    def stick(self, what, taken=(), seconds=30):
        """The number of the axis that goes to its plus end (up or left in ROS) and back."""
        self.let_go()
        self.say(f"Push {what}, all the way, and let it go.")
        end = self.clock() + seconds
        while self.clock() < end:
            self.take()
            far = self.moved()
            code = max(far, key=lambda c: abs(far[c]), default=None)
            if code is None or abs(far[code]) < 0.7:
                continue
            others = max((abs(v) for c, v in far.items() if c != code), default=0)
            if abs(self.rest[code]) > 0.2:
                self.say("  That was a trigger, not a stick. Again, please.")
            elif others > 0.5:
                self.say("  That went diagonally. Again, straight, please.")
            elif self.n.axes[code] in taken:
                self.say("  That was the other direction of before. Again, please.")
            elif far[code] < 0:
                self.say("  That reads as the opposite direction. Again, please. If it stays so, this pad does not fit the cart.")
            else:
                self.say(f"  ok (axis {self.n.axes[code]})")
                self.let_go()
                return self.n.axes[code]
            self.let_go()
        raise GiveUp(f"No clean movement seen for: {what}.")

    def everything(self):
        r = {}
        r["enable_button"] = self.button("LB (left shoulder, the upper one)")
        r["full_button"] = self.button("RB (right shoulder, the upper one)", r.values())
        r["inch_button"] = self.button("A (the lowest of the four round ones; X on PlayStation)", r.values())
        r["creep_button"] = self.button("X (the left one of the four round ones; Square on PlayStation)", r.values())
        r["resume_button"] = self.button("Start (the small one right of the middle, Menu or Options)", r.values())
        r["axis_linear"] = self.stick("the LEFT stick UP (away from you)")
        r["axis_angular"] = self.stick("the LEFT stick to the LEFT", [r["axis_linear"]])
        if self.button("LB once more, to be sure") != r["enable_button"]:
            raise GiveUp("That was another button than the first time.")
        self.let_go()
        return r


# ---------------------------------------------------------------- the real pad
def ask_kernel(fd, number, size):
    """ioctl _IOR('E', number, size)"""
    return fcntl.ioctl(fd, 2 << 30 | size << 16 | ord("E") << 8 | number, bytes(size))


class Device:
    def __init__(self, event):
        self.fd = os.open(f"/dev/input/{event}", os.O_RDONLY | os.O_NONBLOCK)

        def held(kind):
            data = ask_kernel(self.fd, 0x20 + kind, 96)
            return {i * 8 + b for i, byte in enumerate(data) for b in range(8) if byte >> b & 1}
        info = {c: struct.unpack("6i", ask_kernel(self.fd, 0x40 + c, 24)) for c in held(ABS) if c < pads.ABS_MAX}
        self.rest = {c: v[0] for c, v in info.items()}
        self.numbers = pads.Numbers(held(KEY), {c: v[1:] for c, v in info.items()})
        # while we ask, nobody else gets the pad: a running cart must not see these presses
        fcntl.ioctl(self.fd, 0x40044590, 1)         # EVIOCGRAB

    def poll(self, seconds):
        if not select.select([self.fd], [], [], seconds)[0]:
            return []
        data = os.read(self.fd, EVENT.size * 64)
        return [EVENT.unpack_from(data, i)[2:] for i in range(0, len(data), EVENT.size)]


def ask_sdl(event):
    """(name, buttons, axes) as SDL, the library under joy_node, sees this pad; None if SDL is not on this computer."""
    os.environ["SDL_JOYSTICK_HIDAPI"] = "0"         # as control.launch.py starts joy_node
    for lib in ("libSDL2-2.0.so.0", os.path.join(sys.prefix, "lib", "libSDL2-2.0.so.0"),
                os.path.join(os.environ.get("CONDA_PREFIX", sys.prefix), "lib", "libSDL2-2.0.so.0")):
        try:
            sdl = ctypes.CDLL(lib)
            break
        except OSError:
            continue
    else:
        return None
    if not hasattr(sdl, "SDL_JoystickPathForIndex"):
        return None
    sdl.SDL_JoystickPathForIndex.restype = sdl.SDL_JoystickNameForIndex.restype = ctypes.c_char_p
    sdl.SDL_JoystickOpen.restype = ctypes.c_void_p
    if sdl.SDL_Init(0x200) != 0:                    # SDL_INIT_JOYSTICK
        return None
    try:
        for i in range(sdl.SDL_NumJoysticks()):
            if (sdl.SDL_JoystickPathForIndex(i) or b"").decode() == f"/dev/input/{event}":
                name, stick = sdl.SDL_JoystickNameForIndex(i), ctypes.c_void_p(sdl.SDL_JoystickOpen(i))
                if name and stick:
                    return name.decode(errors="replace"), sdl.SDL_JoystickNumButtons(stick), sdl.SDL_JoystickNumAxes(stick) + 2 * sdl.SDL_JoystickNumHats(stick)
        return "", 0, 0
    finally:
        sdl.SDL_Quit()


# ---------------------------------------------------------------- writing it down
def write(path, values):
    """Replace the values of these settings in the file and keep everything else, comments too."""
    text = path.read_text()
    for key, value in values.items():
        line = re.compile(rf"""^(\s*{key}:[ ]*)("(?:[^"\\\n]|\\.)*"|[^\s#]+)(.*)$""", re.MULTILINE)
        if len(line.findall(text)) != 1:
            raise GiveUp(f"{path} has no single line for {key}. Nothing was written.")
        new = json.dumps(value, ensure_ascii=False)
        text = line.sub(lambda m, new=new: m[1] + new + (m[3] if m[3].startswith(" ") or not m[3] else " " + m[3]), text)
    fresh = path.with_name(path.name + ".new")
    fresh.write_text(text)
    os.replace(fresh, path)


NOT_SEEN = """This computer sees no gamepad.
- Is the pad on and connected? Bluetooth: the light is steady, not blinking (docs/drive-by-hand.md, "Pair it").
- `lsusb` shows a Flydigi (37d7) but there is no gamepad here? Then this Linux is older than 6.17 and does not know the pad
  over its dongle or cable. See docs/drive-by-hand.md, "The Vader 5 Pro"."""


def choose(found):
    if len(found) == 1:
        return found[0]
    print("More than one gamepad is connected:")
    for i, p in enumerate(found, 1):
        print(f"  {i}  {p.name}  ({p.link})")
    answer = input("Which one drives the cart? Number: ").strip()
    if not answer.isdigit() or not 1 <= int(answer) <= len(found):
        raise GiveUp("That is not one of the numbers.")
    return found[int(answer) - 1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="only show the gamepads")
    ap.add_argument("--only-this-one", action="store_true", help="also remember the pad's own address")
    ap.add_argument("--file", type=Path, default=ROOT / "cart_bringup/config/gamepad.yaml")
    a = ap.parse_args()
    found = pads.present()
    if a.list or not found:
        print("\n".join(f"{p.name}  ({p.link}, {p.id}{', has its own address' if p.uniq else ''})" for p in found) or NOT_SEEN)
        return 0 if found else 1
    pad = choose(found)
    if a.only_this_one and not pad.uniq:
        raise GiveUp("Linux knows no address for this pad (usual for a dongle or a cable). Leave out --only-this-one.")
    try:
        sdl = ask_sdl(pad.event)
        device = Device(pad.event)
    except PermissionError:
        raise GiveUp("Not allowed to read the pad. Run  sudo usermod -aG input $USER , log out and in, and try again.") from None
    except OSError as e:
        raise GiveUp(f"Cannot read the pad ({e}). Stop other programs that use it, Steam for example.") from None
    n = device.numbers
    if sdl and (sdl[1:] != (n.n_buttons, n.n_axes)):
        raise GiveUp(f"This computer's SDL counts {sdl[1]} buttons and {sdl[2]} axes, this tool {n.n_buttons} and {n.n_axes}. "
                     "The numbers would not be joy_node's. Nothing was written.")
    print(f"Pad: {pad.name}, {pad.link}\n\nPUT THE CART ON BLOCKS, ALL WHEELS OFF THE GROUND, or switch the motor power off with the E-stop.")
    input("Done? Press Enter. ")
    result = Walk(n, device.rest, device.poll).everything()
    result.update(device_name=sdl[0] if sdl else pad.name.strip(), pad_name=pad.name, pad_id=pad.id,
                  pad_uniq=pad.uniq if a.only_this_one else "", pad_checked=True)
    write(a.file, result)
    print(f"\nWritten to {a.file}.")
    if not sdl:
        print("SDL, which joy_node uses, is not on this computer, so the name for joy_node is a guess. If /drive/pad says that the reader "
              "has not opened the pad, run this again on the cart's computer.")
    print("Now, still on blocks: colcon build --packages-select cart_bringup, start the cart again, and try every button once.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except GiveUp as why:
        sys.exit(f"\n{why}\nNothing was changed.")
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nStopped. Nothing was changed.")
    except OSError as e:
        sys.exit(f"\nThe pad went away ({e}). Nothing was changed.")
