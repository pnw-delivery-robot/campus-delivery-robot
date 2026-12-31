"""A pretend laptop that runs tools/wasd_teleop.py through ssh: a pseudo terminal, a link that is slow, stalls or drops, and a terminal that answers ESC[5n. For tests."""
import os
import pty
import re
import select
import subprocess
import threading
import time
from collections import deque
from contextlib import suppress


class Laptop:
    def __init__(self, delay=0.0, answers=True):
        """delay: s each way"""
        self.delay, self.answers, self.up, self.held, self.shown, self.reads = delay, answers, True, "", b"", True
        self.device, self.program = pty.openpty()
        self.to_cart, self.to_laptop, self.lock, self.next_repeat, self.over = deque(), deque(), threading.Lock(), 0.0, False
        os.set_blocking(self.device, False)     # a program that reads nothing must not hold up close()
        self.threads = [threading.Thread(target=work, daemon=True) for work in (self._read, self._link)]
        for thread in self.threads:
            thread.start()

    def start(self, *command, **how):
        return subprocess.Popen(command, stdin=self.program, start_new_session=True, **how)

    def press(self, keys):
        with self.lock:
            self.to_cart.append((time.monotonic() + self.delay, keys.encode()))

    def hold(self, key):
        """"" lets go. A held key repeats 30 times a second"""
        self.held = key

    def fill(self):
        """It reads nothing more, and what is on its way fills the way"""
        self.reads = False
        time.sleep(.1)
        full = os.open(os.ttyname(self.program), os.O_WRONLY | os.O_NOCTTY | os.O_NONBLOCK)
        for size in (512, 1):
            with suppress(BlockingIOError):
                while True:
                    os.write(full, b"." * size)
        os.close(full)

    def close(self):
        """The threads end first: the next file that is opened gets the closed terminal's number, and a thread that still ran would type its keys into that file"""
        if self.over:
            return
        self.over = True
        for thread in self.threads:
            thread.join()
        os.close(self.device)

    def _read(self):
        while not self.over:
            if not self.reads:
                time.sleep(.01)
                continue
            if not select.select([self.device], [], [], .02)[0]:
                continue
            try:
                data = os.read(self.device, 4096)
            except OSError:
                return
            with self.lock:
                self.to_laptop.append((time.monotonic() + self.delay, data))

    def _link(self):
        """Each way in order. A stalled link gives everything at once when it is back, as TCP does"""
        while not self.over:
            time.sleep(.002)
            now = time.monotonic()
            if self.held and now >= self.next_repeat:
                self.next_repeat = now + .033
                self.press(self.held)
            if not self.up:
                continue
            with self.lock:
                came = b"".join(self._due(self.to_laptop, now))
                self.shown += came
                if self.answers:
                    self.to_cart.extend((now + self.delay, b"\x1b[0n") for _ in re.findall(rb"\x1b\[5n", came))
                goes = b"".join(self._due(self.to_cart, now))
            if goes:
                with suppress(OSError):
                    os.write(self.device, goes)

    @staticmethod
    def _due(queue, now):
        while queue and queue[0][0] <= now:
            yield queue.popleft()[1]
