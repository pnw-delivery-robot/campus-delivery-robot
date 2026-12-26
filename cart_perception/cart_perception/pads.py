"""Which game pads are plugged in or paired, which one joy_node listens to, and whether that one may drive the cart.
ROS-free, standard library only: hand_drive and tools/check_pad.py use it. Tested in test/test_pads.py.

joy_node picks a pad by name only and /joy does not say which pad it is. So hand_drive looks at Linux itself:
    /sys/class/input/event*/device/   every pad: name, connection and maker numbers, pairing address (uniq), buttons
    /proc/<joy_node>/fd/              the pad joy_node really has open
hand_drive and joy_node must therefore run on the same computer, as control.launch.py starts them. joy_node must read pads
through evdev, not hidraw: control.launch.py sets SDL_JOYSTICK_HIDAPI=0, which also keeps the numbering below true.
"""
from __future__ import annotations

import contextlib
import os
import struct
from dataclasses import dataclass
from pathlib import Path

WORD = struct.calcsize("l") * 8         # the kernel prints capabilities in its own word size
ABS_X, ABS_Y, HAT0X, HAT3Y, ABS_MAX = 0x00, 0x01, 0x10, 0x17, 0x3F
BTN_JOYSTICK, KEY_MAX = 0x120, 0x2FF
BUSES = {"0003": "USB (cable or dongle)", "0005": "Bluetooth"}


@dataclass(frozen=True)
class Found:
    event: str                          # "event7"
    name: str                           # as Linux gives it
    id: str                             # "bus:maker:product", four hex digits each
    uniq: str                           # the pad's own address if Linux knows it: mostly over Bluetooth only

    @property
    def link(self):
        return BUSES.get(self.id[:4], "connection " + self.id[:4])


def bits(text):
    """The set bits of a capabilities file: words in hex, the highest first."""
    words = [int(w, 16) for w in text.split()]
    return {i * WORD + b for i, w in enumerate(reversed(words)) for b in range(WORD) if w >> b & 1}


def is_pad(keys, axes):
    """A stick and joystick buttons, as in SDL's and udev's rule. No mouse, tablet or touch pad."""
    return {ABS_X, ABS_Y} <= axes and bool(keys & {0x120, 0x130, 0x101}) and not keys & {0x110, 0x140, 0x145, 0x14A, 0x14B}


def present(root="/"):
    """Every game pad this computer has now."""
    found = []
    for path in sorted(Path(root, "sys/class/input").glob("event*")):
        def read(name, path=path):
            return (path / "device" / name).read_text(errors="replace").strip("\n")
        try:
            if is_pad(bits(read("capabilities/key")), bits(read("capabilities/abs"))):
                found.append(Found(path.name, read("name"), ":".join(read(f"id/{n}") for n in ("bustype", "vendor", "product")), read("uniq")))
        except (OSError, ValueError):
            continue                    # it went away while we looked
    return found


class Opened:
    """The input devices every joy_node on this computer has open. Remembers the processes: looking for them is slow."""

    def __init__(self, root="/"):
        self.proc, self.pids = Path(root, "proc"), []

    def _is_joy(self, pid):
        try:
            return (self.proc / pid / "comm").read_text().strip() == "joy_node"
        except OSError:
            return False

    def look(self):
        """A set of names like "event7", or None when no joy_node runs."""
        self.pids = [p for p in self.pids if self._is_joy(p)] or [p for p in os.listdir(self.proc) if p.isdigit() and self._is_joy(p)]
        if not self.pids:
            return None
        return set().union(*map(self._files, self.pids))

    def _files(self, pid):
        out = set()
        try:
            for fd in os.scandir(self.proc / pid / "fd"):
                with contextlib.suppress(OSError):      # closed while we looked
                    out.add(os.path.basename(os.readlink(fd.path)))
        except OSError:
            pass                        # gone, or another user's: then nothing is known to be open, and nothing may drive
        return out


class Gate:
    """May the pad behind /joy drive? Only the one pad named in gamepad.yaml, after its buttons were checked."""

    def __init__(self, name="", uniq="", id="", checked=False, root="/"):
        self.name, self.uniq, self.id, self.checked, self.root = name, uniq, id, checked, root
        self.opened = Opened(root)

    def look(self):
        """(may drive, one plain sentence that says why and which pads are here). Never shows a pairing address."""
        here = present(self.root)
        ok, why = self._judge(here)
        return ok, why + " Pads here: " + (", ".join(f"'{p.name}' over {p.link}" for p in here) or "none") + "."

    def _judge(self, here):
        if not self.name:
            return False, "No gamepad may drive: pad_name is empty. Run tools/check_pad.py."
        named = [p for p in here if p.name == self.name]
        if not named:
            return False, f"The gamepad '{self.name}' is not here: switched off, asleep, not paired, or in another mode."
        if not self.checked:
            return False, f"The buttons of '{self.name}' are not checked. Run tools/check_pad.py."
        opened = self.opened.look()
        if opened is None:
            return False, "The program that reads the gamepad is not running (start with gamepad:=true)."
        held = [p for p in here if p.event in opened]
        if not held:
            return False, f"'{self.name}' is here but its reader has not opened it. Switch the gamepad off and on; if that does not help, run tools/check_pad.py on this computer."
        if len(held) > 1 or held[0].name != self.name:
            return False, "The gamepad's reader listens to another gamepad."
        if self.uniq:
            if held[0].uniq.lower() != self.uniq.lower():
                return False, f"This '{self.name}' is not the one paired with the cart (pad_uniq). Switch the other one off, then yours off and on."
        elif len(named) > 1:
            return False, f"Two gamepads are called '{self.name}'. Switch one off, or set pad_uniq (tools/check_pad.py --only-this-one)."
        if self.id and held[0].id != self.id:
            return False, f"'{self.name}' was checked over another connection or in another mode; its buttons may differ. Run tools/check_pad.py again."
        return True, f"'{self.name}' may drive."


class Numbers:
    """joy_node's button and axis numbers for a pad, from what Linux says it has.

    joy_node (ROS 2 Jazzy, 3.3.0, joy.cpp) takes SDL's numbers as they are and puts two more axes per hat (D-pad) behind the
    axes. SDL's evdev numbers (SDL_sysjoystick.c, ConfigJoystick, the same in 2.30.0 and 3.4.0): buttons by rising code from
    BTN_JOYSTICK, then the codes below it; axes by rising code without the digital hats. The sign is turned round: up and
    left are positive in ROS."""

    def __init__(self, keys, axes):
        """keys: button codes; axes: code -> (minimum, maximum, fuzz, flat, resolution)."""
        self.info = axes
        order = sorted(k for k in keys if BTN_JOYSTICK <= k < KEY_MAX) + sorted(k for k in keys if k < BTN_JOYSTICK)
        self.buttons = {code: n for n, code in enumerate(order)}
        hats = [h for h in range(HAT0X, HAT3Y + 1, 2) if self._digital([axes[c] for c in (h, h + 1) if c in axes])]
        plain = [c for c in sorted(axes) if c < ABS_MAX and not any(c in (h, h + 1) for h in hats)]
        self.axes = {code: n for n, code in enumerate(plain)}
        self.n_buttons, self.n_axes = len(order), len(plain) + 2 * len(hats)

    @staticmethod
    def _digital(pair):
        return bool(pair) and (all(a[:2] == (-1, 1) for a in pair) or not any(any(a[2:]) for a in pair))

    def value(self, code, raw):
        """-1 to 1 with ROS's sign, without joy_node's dead zone."""
        low, high = self.info[code][:2]
        return 0.0 if high == low else -(2.0 * (raw - low) / (high - low) - 1.0)
