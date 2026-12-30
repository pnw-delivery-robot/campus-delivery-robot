"""The port against a pretend terminal of the kernel's. No hardware."""
import os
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
    try:
        os.close(device)
    except OSError:
        pass                                             # the test pulled the cable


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
