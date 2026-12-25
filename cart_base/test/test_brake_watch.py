import random

from cart_base.brake_watch import WITHOUT_DRIVERS, CoilWatch, Limits, StartTest
from sim_brake_watch import Cart, start

def test_coil_watch():
    for opened, amps, say in (((1, 1), (.24, 0), "right"), ((1, 1), (None, .24), "left"), ((0, 1), (.24, .24), "left")):
        W = CoilWatch(); r = [W.update(k * .05, opened, amps) for k in range(6)]; assert say in r[-1] and r[:4] == [""] * 4
    W = CoilWatch(); assert not any(W.update(k * .05, (1, 1), (0, .24) if k % 4 < 3 else (.24, .24)) for k in range(100))
def test_push_never_beats_a_healthy_brake():
    assert 1.10 * Limits().push_amps - .2 < 2.0 * .85
def test_known_faults():
    for f in ("coil open", "does not clamp", "coil stays on"):
        assert all(start(Cart(random.Random(k), f)).result for k in range(100)), f
def test_healthy(): assert not any(start(Cart(random.Random(k))).result for k in range(100))
def test_lost_reading_fails_the_test():
    T = StartTest(); T.update(0, (0, 0), (0, 0), (0, 0)); T.update(.1, (None, 0), (0, 0), (0, 0)); assert T.result
def test_c1_keeps_the_coils_warm_after_a_stop():
    """Without the drivers C1 holds the coils for a second or so: no alarm. A coil that never goes dead is one."""
    W = CoilWatch(WITHOUT_DRIVERS); assert not any(W.update(k * .05, (0, 0), (.48 * .92 ** k,) * 2) for k in range(80))
    W = CoilWatch(WITHOUT_DRIVERS); assert "left" in [W.update(k * .05, (0, 0), (.48, 0)) for k in range(80)][-1]
    W = CoilWatch(WITHOUT_DRIVERS); assert "right" in [W.update(k * .05, (1, 1), (.40, 0)) for k in range(6)][-1]
