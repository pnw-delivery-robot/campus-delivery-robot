"""A serial port from Python's own library, for the motor board and the GPS receiver. Linux and macOS.

It has the three calls cart_base/roboclaw_core.py asks of a port: write(), read(n) and flush_input(). Every failure is an OSError,
also when the cable is pulled, so nobody mistakes a lost port for a quiet one. Not tested on hardware: the tests use a pretend terminal.
"""
from __future__ import annotations

import contextlib
import fcntl
import os
import select
import termios
import time
import tty


class SerialPort:
    def __init__(self, path: str, baud: int, wait: float = 0.01):
        """wait: s that read() waits at most. OSError when the port is missing, taken by another program, or cannot do this speed."""
        self.path, self.wait = path, wait
        speed = getattr(termios, f"B{baud}", None)
        if speed is None:
            raise OSError(f"{path}: this computer has no speed {baud}")
        self.fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)      # two programs on one port steal each other's bytes
            tty.setraw(self.fd)
            settings = termios.tcgetattr(self.fd)
            settings[2] = settings[2] & ~(termios.CSTOPB | termios.PARENB) | termios.CLOCAL | termios.CREAD
            settings[4] = settings[5] = speed
            termios.tcsetattr(self.fd, termios.TCSANOW, settings)
            self.flush_input()
        except termios.error as e:
            os.close(self.fd)
            raise OSError(f"{path}: {e}") from e
        except OSError:
            os.close(self.fd)
            raise

    def read(self, n: int) -> bytes:
        """Up to n bytes; fewer when they have not come after `wait` seconds"""
        out, until = b"", time.monotonic() + self.wait
        while len(out) < n:
            ready, _, _ = select.select([self.fd], [], [], max(0.0, until - time.monotonic()))
            if not ready:
                break
            got = os.read(self.fd, n - len(out))
            if not got:                                  # readable and empty: the other end is gone
                raise OSError(f"{self.path}: the port is gone")
            out += got
        return out

    def write(self, data: bytes) -> None:
        if os.write(self.fd, data) != len(data):
            raise OSError(f"{self.path}: the port takes no more")

    def flush_input(self) -> None:
        try:
            termios.tcflush(self.fd, termios.TCIFLUSH)
        except termios.error as e:
            raise OSError(f"{self.path}: {e}") from e

    def close(self) -> None:
        """What was not sent yet is thrown away: a board that wakes up later must not find an old order, and the kernel must not wait for it"""
        with contextlib.suppress(termios.error):         # the cable is gone, and the bytes with it
            termios.tcflush(self.fd, termios.TCOFLUSH)
        os.close(self.fd)
