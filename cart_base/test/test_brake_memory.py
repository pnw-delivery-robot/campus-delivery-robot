"""A brake that was found not to hold is not forgotten when the program starts again. SIMULATION ONLY."""
import json

import pytest
from braked_cart import BrakedCart
from cart_base.brake_memory import BrakeMemory


@pytest.fixture
def file(tmp_path):
    return tmp_path / "cart" / "brakes.json"


def cart(file, **more):
    """A new program on a computer with this file, green pressed"""
    return BrakedCart(seed=1, memory=BrakeMemory(file), **more).ready()


def by_hand(c):
    c.who, c.ask, begin = "hand:walk", (.3, 0.0), c.board.way
    c.run(2)
    c.ask = (0.0, 0.0)
    c.run(1)
    return c.board.way - begin


def says(file, kind):
    file.parent.mkdir(exist_ok=True)
    file.write_text(json.dumps({"brakes": kind, "words": "THE LEFT BRAKE DOES NOT HOLD" if kind == "dead" else ""}))


def test_a_dead_brake_is_remembered_and_only_a_passed_test_clears_it(file):
    says(file, "hold")
    c = cart(file)
    assert by_hand(c) > .3
    c.board.brake[1] = .1
    assert "THE RIGHT BRAKE DOES NOT HOLD" in c.start()
    c.w.memory.wait()
    for _ in range(3):                                      # as often as somebody starts it again
        c = cart(file)
        c.board.brake[1] = .1
        assert by_hand(c) == pytest.approx(0, abs=.003) and "THE RIGHT BRAKE DOES NOT HOLD" in c.w.words()
    assert "THE RIGHT BRAKE DOES NOT HOLD" in c.start()
    c = cart(file)                                          # somebody mended it
    assert c.start().startswith("hold") and by_hand(c) > .3
    c.w.memory.wait()
    assert by_hand(cart(file)) > .3


def test_a_test_that_can_not_tell_changes_nothing(file):
    says(file, "dead")
    c = cart(file)
    c.board.counts_dead.add("left")
    c.start()
    c.w.memory.wait()
    assert json.loads(file.read_text())["brakes"] == "dead" and by_hand(cart(file)) < .003


@pytest.mark.parametrize("content", [None, b"", b"{", b'{"brakes": "ho', b'{"brakes": "hold"}', b'{"brakes": "fine", "words": ""}', b"[1]", b"null", b"\0" * 80, b"\xff\xfe\x00", "folder"])
def test_no_file_half_a_file_or_nonsense_is_a_brake_not_proven_good(file, content):
    if content == "folder":
        file.mkdir(parents=True)
    elif content is not None:
        file.parent.mkdir()
        file.write_bytes(content)
    c = cart(file)
    assert by_hand(c) < .003 and "no test" in c.w.words() and "Nothing drives until a test passes" in c.w.words()
    assert c.start().startswith("hold") and by_hand(c) > .3
    c.w.memory.wait()
    if content == "folder":
        assert "NOT KEPT" in c.w.words()
    else:
        assert not c.w.memory.failed and by_hand(cart(file)) > .3


def no_card(monkeypatch):
    def full(*_):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr("cart_base.brake_memory.os.fsync", full)


def test_a_card_that_takes_nothing_is_said_aloud_and_never_leaves_an_old_hold(file, monkeypatch):
    says(file, "hold")
    c = cart(file)
    no_card(monkeypatch)
    c.board.brake[0] = .1
    c.start()
    c.w.memory.wait()
    assert "THE LEFT BRAKE DOES NOT HOLD" in c.w.words() and "NOT KEPT" in c.w.words()
    monkeypatch.undo()
    assert by_hand(cart(file)) < .003


def test_a_card_that_takes_nothing_at_the_start_needs_a_test_each_time(file, monkeypatch):
    says(file, "hold")
    no_card(monkeypatch)
    c = cart(file)
    assert by_hand(c) < .003 and "can't be written" in c.w.words()
    assert c.start().startswith("hold") and by_hand(c) > .3


def test_a_power_cut_while_it_writes_leaves_the_old_file(file, monkeypatch):
    says(file, "dead")
    memory = BrakeMemory(file)
    monkeypatch.setattr("cart_base.brake_memory.os.fsync", lambda _: (_ for _ in ()).throw(KeyboardInterrupt))     # the program is gone half way
    with pytest.raises(KeyboardInterrupt):
        memory._write("hold", "")
    assert BrakeMemory(file).read() == (True, "found before the program started again: THE LEFT BRAKE DOES NOT HOLD")


def test_a_slow_card_does_not_hold_up_the_pulses(file, monkeypatch):
    import threading
    says(file, "hold")
    c, go = cart(file), threading.Event()
    monkeypatch.setattr("cart_base.brake_memory.os.fsync", lambda _: go.wait(20))
    assert c.start().startswith("hold")                     # with a card that held it up, this would hang
    assert c.loop.running and by_hand(c) > .3
    go.set()
    c.w.memory.wait()
