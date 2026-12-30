"""The port against a pretend terminal of the kernel's. No hardware."""
import contextlib
import os
import termios
import time

import pytest

from cart_sensors.serial_port import SerialPort


@pytest.fixture
def ends():
    """(the device's end, the path that the program opens)"""
    device, program = os.openpty()
    path = os.ttyname(program)
    os.close(program)
    yield device, path
    with contextlib.suppress(OSError):  # the test pulled the cable
        os.close(device)


def test_bytes_pass_both_ways_untouched(ends):
    device, path = ends
    port = SerialPort(path, 115200)
    every = bytes(range(256))
    port.write(every)
    assert os.read(device, 999) == every
    os.write(device, every)
    assert port.read(256) == every


def test_a_silent_device_gives_little_and_soon(ends):
    device, path = ends
    port = SerialPort(path, 115200, wait=.05)
    os.write(device, b"ab")
    began = time.monotonic()
    assert port.read(5) == b"ab"
    assert time.monotonic() - began < .5


def test_what_came_before_a_question_is_thrown_away(ends):
    device, path = ends
    port = SerialPort(path, 115200)
    os.write(device, b"old")
    time.sleep(.05)
    port.flush_input()
    assert port.read(3) == b""


def test_a_pulled_cable_is_an_error_and_not_silence(ends):
    device, path = ends
    port = SerialPort(path, 115200)
    os.close(device)
    with pytest.raises(OSError):
        port.read(1)
    with pytest.raises(OSError):
        port.write(b"x")


def test_a_port_that_is_missing_taken_or_too_fast(ends):
    _, path = ends
    with pytest.raises(OSError):
        SerialPort("/dev/no-such-port", 115200)
    with pytest.raises(OSError):
        SerialPort(path, 123)
    first = SerialPort(path, 115200)
    with pytest.raises(OSError):
        SerialPort(path, 115200)
    first.close()
    SerialPort(path, 115200).close()


def test_what_was_never_sent_is_thrown_away_before_the_port_closes(ends, monkeypatch):
    """Else a board that wakes up later finds an old order. A pretend terminal hands its bytes over at once, so this only sees that the kernel is told"""
    port, told = SerialPort(ends[1], 115200), []
    monkeypatch.setattr(termios, "tcflush", lambda fd, what: told.append((fd, what)))
    port.close()
    assert told == [(port.fd, termios.TCOFLUSH)]
