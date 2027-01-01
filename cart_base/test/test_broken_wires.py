"""A wire breaks while the cart drives: do the pulses end, and does it stand? The whole chain with the pretend cart of wired_cart.py. SIMULATION ONLY."""
import random
import struct

import pytest
from cart_base import stop_loop
from cart_base.heartbeat import Heartbeat
from cart_base.stop_loop import StopLoop
from wired_cart import SlowBoard, WiredCart

LINK = {"command wire": {"to board"}, "answer wire": {"from board"}, "both": {"to board", "from board"}}
COUNTS = {"one track": {"encoder left A"}, "its supply": {"encoder right supply"}, "both sides": {"encoder left supply", "encoder right supply"}}


def carts(n, seed):
    """Speed loops, slopes, relays and brakes drawn anew; ticks up to 40 ms late"""
    g = random.Random(seed)
    for i in range(n):
        yield g, WiredCart(late=g.choice([0, .02, .04]), seed=i, slope=g.choice([0, .083, -.083]), k8=(g.uniform(.09, .35), .02), c1=g.uniform(.2, .95),
                           kp=g.uniform(.3, 4), ki=g.uniform(1, 20), dead=g.choice(["off", "hold", "full"]))


@pytest.mark.parametrize("wires", LINK)
def test_without_the_motor_board_the_pulses_end_at_once(wires):
    for g, c in carts(6, wires):
        r = c.go(g.choice([.55, .2]), g.choice([0, .3])).fault(lambda b: b.cut.update(LINK[wires]))
        assert r["pulses"] <= .3 and r["stands"] < 1.4 and r["way"] < .4, r


def test_a_dead_board_that_goes_on_pushing_is_cut_off():
    for g, c in carts(9, 1):
        r = c.go(g.choice([.55, .2])).fault(lambda b: setattr(b, "killed", True))
        assert r["pulses"] <= .3 and r["way"] < .5, r


@pytest.mark.parametrize("wires", COUNTS)
@pytest.mark.parametrize("v,within", [(.55, .45), (.3, .5), (.1, 1.2)])
def test_a_wheel_without_its_counts_does_not_run_away(wires, v, within):
    for g, c in carts(5, wires):
        r = c.go(v, seconds=g.uniform(.1, 4)).fault(lambda b: b.cut.update(COUNTS[wires]))
        assert r["pulses"] <= within and r["way"] < .5 and "encoder" in r["words"], r


def test_counts_lost_while_standing_are_seen_as_soon_as_it_sets_off():
    for _, c in carts(4, 2):
        c.go()
        assert c.fault(lambda b: b.cut.add("encoder left supply"), 5)["way"] < .05
        c.ask = (.55, 0)
        r = c.fault(lambda b: None)
        assert r["pulses"] <= .7 and r["way"] < .5, r


def test_a_loose_wire_that_loses_two_answers_of_three_is_a_fault():
    c = WiredCart().go(.55)
    for i in range(60):
        c.board.mute = i % 3 != 0
        c.run(.05)
    assert not c.loop.running and "loose wire" in c.w.words()


def test_a_single_lost_answer_is_none():
    c = WiredCart().go(.55)
    for i in range(400):
        c.board.mute = i % 20 == 0
        c.run(.05)
    assert c.loop.running and c.board.v[0] > .5


def test_healthy_carts_are_not_stopped():
    """Slopes, curves, pushes of up to 60 N, late ticks, relays that let go early: half an hour of driving"""
    for g, c in carts(20, 3):
        c.go()
        for _ in range(20):
            v = g.choice([.55, .55, .3, .1, 0])
            c.ask = v, g.choice([0, .3, -.8]) if v > .2 else 0
            c.board.push = [g.uniform(-30, 30) for _ in range(2)] if g.random() < .3 else [0, 0]
            c.run(.5)
            c.board.push = [0, 0]
            c.run(4)
            assert c.loop.running, c.w.words()


def test_a_program_that_hangs():
    r = WiredCart().go(.55).fault(lambda b: None, 0)
    c = WiredCart().go(.55)
    r = c.fault(lambda b: setattr(c, "hung", True))
    assert r["power"] <= .25 and r["way"] < .3


def test_a_silent_brake_sensor_ends_the_pulses_and_a_dead_coil_too():
    r = WiredCart().go(.55).fault(lambda b: setattr(b, "i2c_dead", True))
    assert r["pulses"] <= .45 and "brake coil: no reading" in r["words"]


def test_red_button_then_green_and_an_old_command_does_not_start_it():
    c = WiredCart().go(.55)
    c.fault(lambda b: setattr(b, "button", True), 1)
    c.board.button = False
    c.run(30)
    assert c.board.v == [0, 0] and "press the green button" in c.w.words()
    c.board.green = True; c.run(.3); c.board.green = False; c.run(2)
    assert c.loop.running and c.board.v == [0, 0] and "said zero once" in c.w.words()
    c.ask = (0, 0); c.run(.2); c.ask = (.55, 0); c.run(2)
    assert c.board.v[0] > .5


def test_after_a_broken_wire_green_alone_does_not_start_it():
    c = WiredCart().go(.55)
    c.fault(lambda b: b.cut.add("to board"), 2)
    c.board.cut.clear()
    c.run(40)
    c.board.green = True; c.run(.3); c.board.green = False; c.run(3)
    assert not c.loop.running and c.board.v == [0, 0] and "/wheels/reset" in c.w.words()
    assert c.w.reset()[0] is False                      # the circuit is open: "E-stop input active"
    c.ask = (0, 0)
    c.go(.55)
    assert c.board.v[0] > .5


@pytest.mark.parametrize("volts", [12.0, 13.0, 14.6])
@pytest.mark.parametrize("part,within,word", [("K5", .75, "K5"), ("F2", .5, "F2")])
def test_a_dead_relay_after_green_does_not_let_it_roll_off_a_ramp(part, within, word, volts):
    """Loaded, on 1:12, both ways up: green opens both brakes and the motors do nothing. Today it rolls until somebody presses stop"""
    for g, _ in carts(4, part):
        c = WiredCart(late=g.choice([0, .04]), slope=g.choice([.083, -.083]), k8=(g.uniform(.09, .35), .02), c1=g.uniform(.2, .95))
        c.board.lame, c.board.battery = {part}, volts
        c.run(60, lambda c=c: c.loop.heartbeat.state == "press green")
        assert c.loop.heartbeat.state == "press green", c.w.words()
        c.run(g.choice([0, 10]))                         # the pre-charge has then come as far as it goes
        r = c.fault(lambda b: setattr(b, "green", True), .3)
        c.board.green = False
        r = r if r["pulses"] else c.fault(lambda b: None, 1)
        assert r["pulses"] <= within
        c.run(30)
        assert c.board.clamped and c.board.v == [0, 0] and c.board.way < .45, c.board.way
        assert "press the green button" in c.w.words() and word in c.w.words(), c.w.words()


def test_a_wire_of_the_stop_chain_that_falls_off_on_the_way_and_then_green_again():
    c = WiredCart(slope=-.083).go(.3)
    r = c.fault(lambda b: setattr(b, "lame", {"K5"}), 3)
    assert r["pulses"] <= .3 and r["way"] < .6, r
    c.ask, way = (0, 0), c.board.way
    c.run(40)
    c.board.green = True; c.run(.3); c.board.green = False; c.run(10)
    assert c.board.clamped and c.board.way - way < .45 and "K5" in c.w.words()


@pytest.mark.parametrize("held", [.8, 2, 40])
def test_pushing_it_by_hand_with_s5_is_no_fault(held):
    """S5 feeds the brakes past the whole circuit, so ending the pulses changes nothing, and no reset is asked for"""
    c = WiredCart()
    c.run(60, lambda: c.loop.heartbeat.state == "press green")
    c.board.s5 = True; c.run(held); assert "S5" in c.w.words()
    c.board.s5 = False
    c.go(.3)
    assert c.board.v[0] > .25 and not c.loop.heartbeat.last


@pytest.mark.parametrize("on,off", [(2, 3), (1, 2.5), (.5, 4)])
def test_a_second_push_while_it_tests_itself_is_no_fault_either(on, off):
    c = WiredCart()
    c.run(60, lambda: c.loop.heartbeat.state == "press green")
    for _ in range(3):
        c.board.s5 = True; c.run(on)
        c.board.s5 = False; c.run(off)
        assert c.loop.heartbeat.state != "fault", c.w.words()
    c.go(.3)


def test_s5_that_sticks_after_a_push_is_said():
    c = WiredCart()
    c.run(60, lambda: c.loop.heartbeat.state == "press green")
    c.board.s5 = True; c.run(120)
    assert not c.loop.heartbeat.beating and "still has current: S5 held or stuck" in c.w.words()


def test_a_board_that_hides_its_own_supply_does_not_start():
    c = WiredCart()
    c.board.hides = {25}
    c.run(60, lambda: c.loop.heartbeat.state == "press green")
    c.board.green = True; c.run(.3); c.board.green = False; c.run(4)
    assert not c.loop.running and "own supply" in c.w.words()


def test_green_pressed_again_and_again_with_a_dead_relay_ends_in_a_fault_that_names_it():
    """Each press on 1:12 lets it roll a little; a press while the circuit tests itself is the end of it"""
    c = WiredCart(slope=.083, c1=.95)
    c.board.lame = {"K5"}
    c.run(60, lambda: c.loop.heartbeat.state == "press green")
    for _ in range(30):
        c.board.green = True; c.run(.3); c.board.green = False; c.run(1.7)
    assert c.loop.heartbeat.state == "fault" and "K5" in c.w.words() and c.board.clamped and c.board.way < .7, (c.board.way, c.w.words())


def test_a_dead_sensor_bus_while_it_waits_for_green_is_named_and_heals():
    c = WiredCart()
    c.run(60, lambda: c.loop.heartbeat.state == "press green")
    c.board.i2c_dead = True; c.run(30)
    assert not c.loop.heartbeat.beating and "sensor gave no answer" in c.w.words()
    c.board.i2c_dead = False
    c.go(.3)


def test_normal_starts_are_not_refused():
    """Slow K5, late ticks, lost answers, slopes, relays that let go early or late: 200 starts"""
    for g, c in carts(40, 31):
        c.board.late_k5, c.board.battery = g.uniform(0, .2), g.uniform(11.4, 14.6)
        c.board.k8_after = g.uniform(.09, .7)
        for _ in range(5):
            c.run(60, lambda c=c: c.loop.heartbeat.state == "press green")
            assert c.loop.heartbeat.state == "press green", c.w.words()
            c.run(g.uniform(0, 3))
            c.board.green = True
            lost = g.randrange(8)
            for i in range(8):
                c.board.mute = i == lost
                c.run(.05)
            c.board.green = c.board.mute = False
            c.run(2)
            assert c.loop.running and not c.loop.heartbeat.last, c.w.words()
            c.board.button = True; c.run(1); c.board.button = False


def test_a_pump_that_a_dead_pi_would_hold_is_found_before_the_start():
    c = WiredCart()
    c.board.lame = {"C20 C21"}
    c.run(60)
    assert c.loop.heartbeat.state == "fault" and "C20" in c.w.words() and c.board.clamped


@pytest.mark.parametrize("bits", [0x40, 0x100, 0x20000000])
def test_green_opens_no_brake_while_the_board_reports_a_fault(bits):
    c = WiredCart(slope=.083)
    c.board.also, c.board.green = bits, True
    for _ in range(300):
        assert c.run(.1).board.clamped, c.w.words()
    assert "A person looks" in c.w.words() and "RoboClaw" in c.w.words()


@pytest.mark.parametrize("command", [14, 133])
def test_a_board_that_does_not_take_its_settings_is_cut_off_after_green(command):
    c = WiredCart()
    c.board.ignore = {command}
    c.board.timeout = 0
    c.run(60, lambda: c.loop.heartbeat.state == "press green")
    c.board.green = True; c.run(.3); c.board.green = False; c.run(4)
    assert not c.loop.running and "does not start" in c.w.words() and "/wheels/reset" in c.w.words()
    c.board.ignore = set()
    c.board.green = True; c.run(30)
    assert c.board.clamped                              # it takes them now, and still nobody has looked


@pytest.mark.parametrize("wheels", [(0,), (1,), (0, 1)])
@pytest.mark.parametrize("v,kept", [(.55, .7), (.4, .6), (.3, .6), (.2, .5)])
def test_a_wheel_that_loses_some_of_its_counts(v, kept, wheels):
    def skip(b):
        for i in wheels:
            b.kept[i] = kept
    c = WiredCart()
    c.tilt = True
    r = c.go(v).fault(skip)
    assert r["pulses"] and r["pulses"] < 2 and r["way"] < 1.4 and r["turned"] < 50 and "skips counts" in r["words"], r
    c.board.kept, c.board.green = [1.0, 1.0], True
    assert c.run(30).board.clamped                      # only after a person's reset


def test_an_encoder_that_loses_counts_now_and_then():
    c = WiredCart().go(.55)
    for i in range(120):
        c.board.kept[0] = .6 if i % 24 < 12 else 1.0
        c.run(.05)
    assert not c.loop.running and "encoder" in c.w.words()


@pytest.mark.parametrize("slope", [.083, -.083, 0])
def test_a_wheel_that_waits_before_it_crawls_is_healthy(slope):
    for v in (.02, .03, .05):
        for kp, ki in ((.3, 1), (1, 1.5), (3, 1.1)):
            c = WiredCart(slope=slope, kp=kp, ki=ki).go(.55)
            c.ask = v, 0
            assert c.run(8).loop.running, (v, slope, kp, ki, c.w.words())


def test_a_slow_board_starts_again_after_red_and_green():
    c = WiredCart(kind=SlowBoard, k8=(.09, .02))
    c.board.thinks = .007
    c.go(.55)
    c.fault(lambda b: setattr(b, "button", True), 2)
    c.board.button = False
    c.run(30)
    c.board.green = True; c.run(.3); c.board.green = False; c.ask = (0, 0); c.run(3); c.ask = (.55, 0); c.run(3)
    assert c.board.v[0] > .5, c.w.words()


@pytest.mark.parametrize("wires", COUNTS)
def test_a_dead_encoder_at_a_crawl(wires):
    for g, c in carts(3, 6):
        c.board.slope = 0.0
        r = c.go(g.choice([.02, .03]), seconds=2).fault(lambda b: b.cut.update(COUNTS[wires]), 5)
        assert r["pulses"] and r["pulses"] <= 2.4 and r["way"] < .45, r


@pytest.mark.parametrize("v", [.55, .1])
def test_a_board_that_does_not_stop_when_told_to(v):
    c = WiredCart().go(v)
    c.board.deaf, c.ask = True, (0, 0)
    r = c.fault(lambda b: None)
    assert r["pulses"] and r["pulses"] <= 1.5 and "told to stand" in r["words"], r


@pytest.mark.parametrize("thinks", [.002, .005, .007])
def test_a_board_that_thinks_before_each_answer_and_the_most_impatient_relay(thinks):
    c = WiredCart(kind=SlowBoard, k8=(.074, .02))
    c.board.thinks = thinks
    c.go(.55, seconds=20)
    assert c.loop.running and c.board.v[0] > .5, c.w.words()


def test_a_program_that_falls_over_takes_the_short_way():
    c = WiredCart().go(.55)
    c.w.cut()
    assert c.board.off == 1
    c.w.between()                                       # must not undo it
    c.board.step(.03)
    assert c.board.off == 1 and not c.board.k8()


def test_a_program_that_is_asked_to_end_ramps_down_with_the_brakes_open():
    c = WiredCart().go(.55)
    for _ in range(8):
        c.w.stop()
        c.board.step(.025)
        c.w.between()
        c.board.step(.025)
    assert not c.board.clamped and max(map(abs, c.board.v)) < .05


def test_without_drive_there_is_no_power():
    c = WiredCart()
    c.w.drive = False
    c.board.green = True
    assert not c.run(40).board.k4 and "drive is false" in c.w.words()


class NoPins:
    def __init__(self): self.log = []
    def write(self, *levels): self.log.append(levels)
    def read(self): return True, False
    def coils(self): return 0.0, 0.0


def test_between_two_ticks_it_pulses_only_after_a_good_and_fresh_one():
    pins = NoPins(); loop = StopLoop(pins, Heartbeat())
    loop.again(5.0); assert not pins.log
    loop.at, loop.heartbeat.beating, loop.heartbeat.off = 5.0, True, 0
    loop.again(5.025); loop.again(5.06); assert [p for p, _ in pins.log] == [0, 1]
    loop.again(5.08); assert len(pins.log) == 2
    loop.heartbeat.beating = False; loop.again(5.03); assert len(pins.log) == 2


def test_the_kernel_gets_the_pins_it_should(monkeypatch):
    """The bytes for linux/gpio.h, and two bits of 12 V sense out of its answer"""
    asked = []

    def ioctl(_fd, request, data):
        asked.append((request, bytes(data)))
        if request == stop_loop.GET_LINE:
            data[-4:] = struct.pack("i", 40 + len(asked)); data[588:592] = struct.pack("i", 40 + len(asked))
        if request == stop_loop.GET_VALUES:
            data[:8] = struct.pack("Q", 0b10)
    monkeypatch.setattr(stop_loop.fcntl, "ioctl", ioctl)
    monkeypatch.setattr(stop_loop, "find_chip", lambda label: 9)
    monkeypatch.setattr(stop_loop.os, "close", lambda _fd: None)
    b = stop_loop.Board()
    assert struct.unpack_from("2I", asked[0][1]) == (17, 27) and struct.unpack_from("2I", asked[1][1]) == (23, 24)
    assert b.read() == (False, True)
    b.write(1, 0)
    assert asked[-1] == (stop_loop.SET_VALUES, struct.pack("=QQ", 1, 3))
    assert b.coils() == (None, None)                    # no such bus on this computer


def test_a_k9_that_really_sticks_is_still_named_after_a_push():
    c = WiredCart()
    c.run(60, lambda: c.loop.heartbeat.state == "press green")
    c.board.s5 = True; c.run(2); c.board.s5 = False
    c.board.lame = {"K9"}
    c.run(60)
    assert c.loop.heartbeat.state == "fault" and "K9 stuck" in c.w.words()
