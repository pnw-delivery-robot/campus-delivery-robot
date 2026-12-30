"""The two I2C wires on the Pi's pins 3 and 5, through the kernel. Linux only."""
from __future__ import annotations

import fcntl
import os

PATH = "/dev/i2c-1"
I2C_TIMEOUT, I2C_SLAVE = 0x0702, 0x0703                # linux/i2c-dev.h
TIMEOUT = 3                                            # x 10 ms for one question; the kernel's own is 1 s. It holds for everybody on the bus


class I2cBus:
    """OSError when nobody answers at an address, or when the wires hang"""

    def __init__(self, path: str = PATH):
        self.fd = os.open(path, os.O_RDWR)
        fcntl.ioctl(self.fd, I2C_TIMEOUT, TIMEOUT)
        self.address = -1

    def _to(self, address: int) -> None:
        if address != self.address:
            fcntl.ioctl(self.fd, I2C_SLAVE, address)
            self.address = address

    def write(self, address: int, data: bytes) -> None:
        self._to(address)
        os.write(self.fd, data)

    def read(self, address: int, n: int) -> bytes:
        self._to(address)
        return os.read(self.fd, n)

    def close(self) -> None:
        os.close(self.fd)
