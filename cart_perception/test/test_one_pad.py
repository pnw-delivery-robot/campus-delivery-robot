"""Only the one checked gamepad drives the cart (pads.py, hand_drive.py), on the made-up Linux of hand_rig.py."""
import pytest

from hand_rig import AUTO, hold, let_go, make_rig, mode
from test_silence import Msg


# ================================================================ one controller only
def why(w):
    return w.sent["/drive/pad"][-1].data


@pytest.mark.parametrize("setting,says", [(dict(), "pad_name is empty"), (dict(pad_name="Test pad", pad_checked=True), "'Test pad' is not here"),
                                          (dict(pad_name="Test", pad_checked=True), "'Test' is not here"),
                                          (dict(pad_name="Test Pad"), "are not checked"),
                                          (dict(pad_name="Test Pad", pad_checked=True, pad_id="0003:1234:0001"), "another connection"),
                                          (dict(pad_name="Test Pad", pad_checked=True, pad_uniq="aa:bb:cc:00:00:02"), "not the one paired")])
def test_a_pad_that_is_not_the_checked_one_moves_nothing_and_the_keyboard_still_does(monkeypatch, setting, says):
    w = make_rig(monkeypatch, setting=setting)
    w.auto = AUTO
    let_go(w)
    assert hold(w, 2, enable=1, y=0.9) == (0.0, 0.0)
    hold(w, 0.5, enable=0, y=0.0, resume=1)                 # nor does its Start
    assert mode(w) == "hold:start" and w.sent["/drive/mode"][-1].data.split()[1] == "pad=refused"
    assert says in why(w) and "Pads here: 'Test Pad' over Bluetooth." in why(w) and "aa:bb" not in why(w)
    w.key = 0.3
    w.cart.run(2)
    assert w.cart.told() == (0.3, 0.0)
    w.key = None
    w.cart.run(1)
    w.publish("/drive/resume", Msg())                       # the keyboard's R
    w.cart.run(1)
    hold(w, 1, enable=1, y=0.9)
    assert mode(w) == "auto"                                # and the wrong pad's dead-man is not listened to either


def test_the_right_pad_drives_whatever_else_is_plugged_in(rig):
    rig.linux.plug("other")
    let_go(rig)
    assert hold(rig, 2, enable=1, y=0.9)[0] > 0.3 and "may drive" in why(rig) and "Some Other Pad" in why(rig)


def test_joy_node_moving_to_another_pad_while_driving_stops_the_cart(rig):
    rig.linux.plug("other")
    let_go(rig)
    assert hold(rig, 2, enable=1, y=0.9)[0] > 0.3
    rig.linux.open("other")                                 # /joy goes on without a gap
    rig.cart.run(1)
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:pad-lost" and "listens to another" in why(rig)


def test_two_pads_of_the_same_model(monkeypatch):
    w = make_rig(monkeypatch)
    w.linux.plug("twin")
    let_go(w)
    assert hold(w, 2, enable=1, y=0.9) == (0.0, 0.0) and "Two gamepads" in why(w)
    mine = dict(pad_name="Test Pad", pad_checked=True, pad_uniq="AA:BB:CC:00:00:01")
    w = make_rig(monkeypatch, setting=mine)
    w.linux.plug("twin")
    let_go(w)
    assert hold(w, 2, enable=1, y=0.9)[0] > 0.3             # joy_node has mine
    w.linux.open("twin")
    w.cart.run(1)
    assert w.cart.told() == (0.0, 0.0) and "not the one paired" in why(w)


def test_a_pad_joy_node_has_not_opened_or_no_joy_node(rig):
    rig.linux.open()
    let_go(rig)
    assert hold(rig, 1, enable=1, y=0.9) == (0.0, 0.0) and "has not opened it" in why(rig)
    (rig.linux.root / "proc/77/comm").write_text("other\n")
    rig.cart.run(1)
    assert "gamepad:=true" in why(rig)
