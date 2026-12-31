"""Which key presses are fresh enough to drive with? For tools/wasd_teleop.py, used through ssh over Wi-Fi. No ROS.

A key carries no time. When the Wi-Fi is slow, a key that was let go long ago still arrives, and the cart would drive on. So the program asks the terminal "are you there?" (ESC[5n)
ten times a second. The laptop's terminal answers by itself (ESC[0n), through the same connection and in line behind the keys. So a key that comes after an answer was pressed
after the question was asked: with the last answered question less than `LATE` old, no key is older than that.

Late, or no answer at all: every key is thrown away except stop and quit, and the cart is told to stop. It drives again only after `LET_GO` without a key, as with a gamepad that was lost.
"""
import math
import os
import re
from pathlib import Path

LATE = 0.5              # s
ASK_EVERY = 0.1         # s, and never a second question before the first is answered: they look alike
LET_GO = 0.4            # s; a held key repeats some 30 times a second
QUESTION = b"\x1b[5n"
ANSWER = re.compile(rb"\x1b\[\d*n")
SEQUENCE = re.compile(rb"\x1b(\[[0-?]*[ -/]*[@-~]|O[@-~])")        # an arrow key is ESC [ A: without this it reads as a capital A, "turn left fast". Esc alone is a key and takes nothing with it, or the next answer is lost and nothing drives again
UNFINISHED = re.compile(rb"\x1b(\[[0-?]*[ -/]*|O)?\Z")
ALWAYS = " xX\x03"      # stop and quit are never too late
ANSWERS_FOR_THE_LAPTOP = ("tmux", "screen", "mosh-server")      # they run on the cart and answer there: the question would never reach the laptop


class Keys:
    def __init__(self):
        self.asked, self.waiting, self.fresh_to, self.last, self.open, self.rest = -math.inf, False, -math.inf, -math.inf, False, b""

    def ask(self, t: float, write) -> None:
        """write(bytes) sends them to the terminal, and says whether they went"""
        if not self.waiting and t - self.asked >= ASK_EVERY:
            self.asked, self.waiting = t, write(QUESTION)

    def may_drive(self, t: float) -> bool:
        """Call it in every round, also when no key came"""
        late = t - self.fresh_to > LATE
        self.open = not late and (self.open or t - self.last >= LET_GO)
        return self.open

    def read(self, data: bytes, t: float) -> str:
        """The keys of `data` that count, in their order"""
        self.may_drive(t)
        data, self.rest, keys = self.rest + data, b"", ""
        while data:
            if data[:1] != b"\x1b":
                key, data = data[:1].decode("ascii", "replace"), data[1:]
                self.last = t
                keys += key if self.open or key in ALWAYS else ""
            elif UNFINISHED.match(data):
                self.rest, data = data, b""
            else:
                whole = SEQUENCE.match(data)
                size = whole.end() if whole else 1
                if ANSWER.fullmatch(data[:size]):
                    self.waiting, self.fresh_to = False, self.asked
                data = data[size:]
        return keys


def someone_answers_for_the_laptop(proc: Path = Path("/proc"), environment=os.environ) -> str:
    """The name of a program between this one and the laptop that answers the question itself, or nothing"""
    if environment.get("TMUX") or environment.get("STY"):
        return "tmux" if environment.get("TMUX") else "screen"
    pid = os.getpid()
    while pid > 1:
        try:
            stat = (proc / str(pid) / "stat").read_text()
        except OSError:
            return ""                                   # no /proc: not Linux
        name, pid = stat[stat.index("(") + 1:stat.rindex(")")], int(stat[stat.rindex(")") + 2:].split()[1])
        for program in ANSWERS_FOR_THE_LAPTOP:
            if name.lower().startswith(program):
                return program
    return ""
