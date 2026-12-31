from cart_base.brake_watch import WITHOUT_DRIVERS, CoilWatch, RollWatch

def test_coil_watch():
    for opened, amps, say in (((1, 1), (.24, 0), "right"), ((1, 1), (None, .24), "left"), ((0, 1), (.24, .24), "left")):
        W = CoilWatch(); r = [W.update(k * .05, opened, amps) for k in range(6)]; assert say in r[-1] and r[:4] == [""] * 4
    W = CoilWatch(); assert not any(W.update(k * .05, (1, 1), (0, .24) if k % 4 < 3 else (.24, .24)) for k in range(100))
def test_c1_keeps_the_coils_warm_after_a_stop():
    """Without the drivers C1 holds the coils for a second or so: no alarm. A coil that never goes dead is one."""
    W = CoilWatch(WITHOUT_DRIVERS); assert not any(W.update(k * .05, (0, 0), (.48 * .92 ** k,) * 2) for k in range(80))
    W = CoilWatch(WITHOUT_DRIVERS); assert "left" in [W.update(k * .05, (0, 0), (.48, 0)) for k in range(80)][-1]
    W = CoilWatch(WITHOUT_DRIVERS); assert "right" in [W.update(k * .05, (1, 1), (.40, 0)) for k in range(6)][-1]
def roll(w, rad, secs=70, stopped=True): return [w.update(k * .05, stopped, rad(k * .05)) for k in range(round(secs / .05))]
def test_roll_watch():
    assert not any(roll(RollWatch(), lambda t: (min(t, 1.5) * 3, min(t, 1.5) * 3)))                     # stops within the 2 s
    assert not any(roll(RollWatch(), lambda t: (.07 * (t > 5), 0)))                                       # the gears' play, 4 deg
    r = roll(RollWatch(), lambda t: (0, max(0, t - 30) * .1)); assert "right" in r[-1] and not r[620] and r[630]     # 1 cm/s, half a minute after the stop
    assert "left" in roll(RollWatch(), lambda t: (t * 3, 0), secs=2.2)[-1]                                # never stopped at all
    assert not any(roll(RollWatch(), lambda t: (t, t), stopped=False))
    assert "encoder" in roll(RollWatch(), lambda t: (None, 0), secs=3)[-1]
def test_roll_watch_starts_anew_after_every_stop_and_an_alarm_needs_a_person():
    w = RollWatch(); roll(w, lambda t: (0, 0), 20)
    for k in range(20): w.update(20 + k * .05, False, (k, k))
    for k in range(100): a = w.update(21 + k * .05, True, (19 + k * .01, 19))
    assert a and w.update(99, False, (0, 0)) == a; w.reset(); assert not w.alarm
def test_nan_is_no_reading():
    nan = float("nan"); W = CoilWatch(); assert "no reading" in [W.update(k * .05, (1, 1), (nan, .24)) for k in range(6)][-1]
    assert "encoder" in roll(RollWatch(), lambda t: (nan, 0), secs=3)[-1]
