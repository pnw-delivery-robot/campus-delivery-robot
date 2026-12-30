"""The GPS receiver's program against a made-up receiver (made_up_gps.py). Not tested on hardware: no real LG290P has spoken to it."""
import math
import sys
from datetime import datetime, timezone

import numpy as np
import pytest
from made_up_gps import NOON, ROOT, WALK, along, clock_text, drive, epoch, origin_of_the_map

from cart_sensors import gps_fix
from cart_sensors.gps_fix import CENTIMETRES, OFF, ON, ORIGIN, PER_DEGREE, SETTINGS, TO_NAD83, Receiver, on_map
from cart_sensors.gps_replay import Replay
from cart_sensors.gps_stands import stands
from cart_sensors.nmea import Lines, day_seconds, read_estimate, read_gga, rtcm, sentence

TODAY = datetime(2027, 1, 20, tzinfo=timezone.utc).timestamp()
TRAVEL = .08                                           # s that the made-up bytes take to get here


def hear(receiver, told, travel=TRAVEL, wrong_by=0.0, began=1000.0):
    """The receiver's program hears it all, each fix `travel` s after it was measured. wrong_by: s that the computer's clock is off. -> [(where it really is, Fix)]"""
    out, days, before = [], 0, told[0][0]
    for utc, place, data in told:
        days, before = days + (utc < before - 43200), utc
        t = days * 86400 + utc + travel
        out += [(place, f) for f in receiver.hear(data, began + t, TODAY + t + wrong_by)]
    return out


def error(place, fix):
    return math.hypot(fix.x - place[0], fix.y - place[1])


def sure(fix):
    return max(fix.var) < CENTIMETRES


# ---- the sentences ---------------------------------------------------------------------------------------------------

def test_the_makers_own_examples_are_read():
    """Copied from Quectel's protocol specification 1.1"""
    said = (b"$GNGGA,025159.000,3149.29993210,N,11706.91264104,E,1,16,1.26,97.250,M,-4.945,M,,*5A\r\n"
            b"$GNGST,013902.500,5.387,3.734,2.172,143.088,2.836,3.258,9.274*74\r\n$PQTMEPE,2,1.000,1.000,1.000,1.414,1.732*52\r\n")
    gga, gst, epe, empty = Lines().feed(said + sentence("GNGST,000001.000,,,,,,,"))
    g = read_gga(gga)
    assert (g.lat, g.lon) == pytest.approx((31.821665535, 117.115210684)) and (g.quality, g.satellites, g.clock) == (1, 16, 10319)
    assert g.height == pytest.approx(92.305) and math.isnan(g.corrections_age)
    assert (read_estimate(gst), read_estimate(epe), read_estimate(empty)) == ((3.258, 2.836), (1.0, 1.0), None)


def test_what_we_send_has_the_makers_checksums():
    assert sentence("PQTMCFGMSGRATE,W,PQTMEPE,1,2") == b"$PQTMCFGMSGRATE,W,PQTMEPE,1,2*1D\r\n"
    assert sentence("PQTMCFGMSGRATE,W,GGA,1") == b"$PQTMCFGMSGRATE,W,GGA,1*0A\r\n" and sentence("PQTMSAVEPAR") == b"$PQTMSAVEPAR*5A\r\n"
    assert len(Lines().feed(SETTINGS)) == len(ON) + len(OFF)


def test_bytes_cut_anywhere_with_rubbish_between_give_the_same_fixes():
    told, g = drive(60), np.random.default_rng(3)
    clean = [f for _, f in hear(Receiver(), told)]
    dirty = Receiver()
    out = []
    for utc, _, data in told:
        data = g.integers(0, 256, 40, np.uint8).tobytes().replace(b"\n", b"?") + data          # the end of a correction message, say
        cuts = sorted(g.integers(0, len(data), 3))
        for part in (data[a:b] for a, b in zip([0, *cuts], [*cuts, len(data)])):
            out += dirty.hear(part, utc + 1000 + TRAVEL, TODAY + utc + TRAVEL)
    assert [(f.x, f.y) for f in out] == [(f.x, f.y) for f in clean]


def test_damaged_sentences_give_nothing():
    for utc, _, data in drive(5):
        gga = data.split(b"\r\n")[0]
        for bad in (gga.replace(b",N,", b",S,") + b"\r\n", gga[:-9] + b"\r\n", gga[20:] + b"\r\n", gga[:-2] + b"\r\n", gga[:-2] + b"ZZ\r\n"):
            assert Receiver().hear(bad, utc, TODAY + utc) == []
        one_digit = gga[:24] + bytes([gga[24] ^ 1]) + gga[25:]
        assert Receiver().hear(one_digit + b"\r\n", utc, TODAY + utc) == []      # half a kilometre or some metres beside: only the sum tells


@pytest.mark.parametrize("change", [("4135", "9935"), ("4135", "4175"), ("4135", ""), ("4135", "nan"), (",N,", ",,"), ("120000.0", "250000.0"), ("120000.000", ""),
                                    (",4,24,", ",0,24,"), (",4,24,", ",,24,"), (",4,24,", ",6,24,"), (",4,24,", ",8,24,"), ("W", "E")])
def test_a_sound_sentence_with_nonsense_in_it_gives_nothing(change):
    text = epoch(NOON, (-60, -100)).split(b"*")[0][1:].decode()
    assert change[0] in text
    r = Receiver()
    assert r.hear(sentence(text.replace(*change)), 5, 5) == []
    assert r.state(5.1).startswith("silent: ")


def test_all_zeros_is_a_place_in_the_atlantic_and_not_on_campus():
    r = Receiver()
    assert r.hear(sentence("GNGGA,120000.000,0000.00000000,N,00000.00000000,W,4,20,0.6,0,M,0,M,1.0,0001"), 5, 5) == []
    assert "km from campus" in r.state(5.1)


def test_no_fix_is_silence_and_says_so():
    r = Receiver()
    assert hear(r, drive(5, quality=0)) == []
    assert r.state(1000 + NOON + 5) == "silent: no fix"


# ---- the map and the datum -------------------------------------------------------------------------------------------

def test_the_formula_is_the_maps_own():
    assert origin_of_the_map() == ORIGIN
    assert pytest.approx((math.cos(math.radians(ORIGIN[0])) * 111320, 110574)) == PER_DEGREE
    text = (ROOT / "tools/gen_campus.py").read_text(encoding="utf-8")
    assert "math.cos(math.radians(lat0)) * 111320, 110574" in text             # if the map gets a better formula, this program has to follow


def test_the_map_is_short_of_a_true_metre_and_by_how_much():
    """Why the formula must not be "corrected" here alone: the cart would be 1.35 m off when it gets to Calumet Hall"""
    a, e2, lat = 6378137.0, 0.00669438, math.radians(ORIGIN[0])
    north = math.radians(1) * a * (1 - e2) / (1 - e2 * math.sin(lat)**2)**1.5
    east = math.radians(1) * a / math.sqrt(1 - e2 * math.sin(lat)**2) * math.cos(lat)
    assert (east / PER_DEGREE[0] - 1, north / PER_DEGREE[1] - 1) == pytest.approx((.0015, .0044), abs=1e-4)
    assert (WALK[0][1] - WALK[-1][1]) * (north / PER_DEGREE[1] - 1) == pytest.approx(1.35, abs=.01)


def test_the_datum_shift_is_the_one_the_building_report_used(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    for name in ("matplotlib", "PIL", "scipy"):
        pytest.importorskip(name)
    shift = pytest.importorskip("campus_building_fit").datum_shift
    assert tuple(-d for d in shift(*ORIGIN, 2027.0)) == pytest.approx(TO_NAD83, abs=.002)
    assert np.hypot(*np.subtract(shift(*ORIGIN, 2028.0), shift(*ORIGIN, 2027.0))) < .02
    sys.modules.pop("campus_building_fit")


@pytest.mark.parametrize(("source", "quality", "station", "shifted"), [
    ("nad83", 4, "0123", False), ("nad83", 5, "0123", False), ("itrf", 4, "0123", True), ("itrf", 5, "0123", True),
    ("nad83", 1, "", True), ("nad83", 2, "", True), ("nad83", 5, "9002", True), ("nad83", 4, "9001", True)])
def test_each_kind_of_fix_gets_the_shift_of_its_datum(source, quality, station, shifted):
    (place, fix), *_ = hear(Receiver(source), drive(.2, quality=quality, station=station, noise=0))
    assert (fix.x - place[0], fix.y - place[1]) == pytest.approx(TO_NAD83 if shifted else (0, 0), abs=1e-3)


def test_the_shift_has_the_sign_and_size_of_a_surveyed_station():
    """The NGS sheet of INGG in south-east Indiana gives the same bolt both ways: ITRF (IGS08, 2005.0, moving 15 mm a year west and 0.7 mm north) and
    NAD83(2011). https://www.ngs.noaa.gov/corsdata/coord/coord_08/ingg_08.coord.txt. A wrong sign would put every fix 2.7 m off."""
    second, years = math.radians(1 / 3600), 2027 - 2005
    east = (53.76067 - 53.73714) * second * 6378137 * math.cos(math.radians(39.36)) + .0150 * years
    north = (35.41599 - 35.44361) * second * 6358000 - .0007 * years
    assert pytest.approx((east, north), abs=.15) == TO_NAD83                      # 280 km from campus the shift is 0.1 m another


@pytest.mark.parametrize("offset", [(99.5, 0.0), (2.5, -2.5), (math.nan, 0.0), (0.0, math.inf)])
def test_an_offset_that_can_only_be_a_typing_mistake_is_refused(offset):
    with pytest.raises(ValueError, match="typing mistake"):
        Receiver(checked=True, offset=offset)


def test_the_measured_offset_is_added_to_every_kind_of_fix():
    for quality in (1, 4):
        (_, a), (_, b) = (hear(Receiver(checked=True, offset=o), drive(.2, quality=quality))[0] for o in ((0, 0), (.3, -.2)))
        assert (b.x - a.x, b.y - a.y) == pytest.approx((.3, -.2))


# ---- how far to believe it -------------------------------------------------------------------------------------------

def test_a_good_drive_with_a_checked_map_holds_centimetres():
    r = Receiver(checked=True)
    heard = hear(r, drive(120))
    assert len(heard) == 600 and max(error(p, f) for p, f in heard) < .07
    assert [sure(f) for _, f in heard] == [False] * 25 + [True] * 575           # the first 5 s it has to agree with itself
    assert r.state(1000 + NOON + 120) == "fixed 0.02 m, 24 satellites, corrections 1.2 s old"
    assert heard[-1][1].var == pytest.approx((.0146, .0146), abs=1e-4)


def test_without_the_check_on_campus_nothing_claims_centimetres():
    r = Receiver()
    assert not any(sure(f) for _, f in hear(r, drive(60)))
    assert "not checked" in r.state(1000 + NOON + 60)


def test_only_a_fixed_one_with_a_small_estimate_and_fresh_corrections_claims_centimetres():
    """Whatever the numbers are"""
    g, claimed = np.random.default_rng(5), 0
    for n in range(400):
        more = dict(quality=int(g.choice([1, 2, 4, 5])), own=g.choice([None, .001, .01, .05, .2, 3.]), age=float(g.choice([0., 1., 10., 60.])),
                    station=str(g.choice(["0123", "9002"])))
        fix = hear(Receiver(checked=True), drive(8, seed=n, **more))[-1][1]
        assert sure(fix) == (more["quality"] == 4 and more["own"] in (.001, .01, .05) and more["age"] < 20 and more["station"] == "0123"), more
        claimed += sure(fix)
    assert claimed > 10


def test_the_receivers_own_estimate_is_passed_on_and_ours_added():
    fix = hear(Receiver(checked=True), drive(8, quality=5, own=3.))[-1][1]
    assert fix.var == pytest.approx((9 + .12**2,) * 2) and fix.own == (3., 3.)
    assert hear(Receiver(), drive(8, own=.05))[-1][1].var == pytest.approx((.05**2 + .9**2,) * 2)


def test_the_worse_of_two_estimates_counts():
    told = [(t, p, d.replace(b"$PQTMEPE,2,0.014,0.014,0.028,0.020,0.034", b"$PQTMEPE,2,0.600,0.500,0.028,0.020,0.034")) for t, p, d in drive(8)]
    told = [(t, p, b"".join(sentence(q[1:].split(b"*")[0].decode()) for q in d.split(b"\r\n") if q)) for t, p, d in told]
    assert hear(Receiver(checked=True), told)[-1][1].own == (.5, .6)


def test_estimates_that_stop_are_soon_worth_nothing():
    r, told = Receiver(checked=True), drive(16)
    heard = hear(r, told[:40] + [(t, p, d.split(b"\r\n")[0] + b"\r\n") for t, p, d in told[40:]])
    assert sure(heard[41][1]) and not any(sure(f) for _, f in heard[43:])
    assert "it gives no error of its own" in r.state(1000 + NOON + 16)


def test_a_jump_while_it_claims_to_be_fixed_costs_the_trust_for_five_seconds():
    r, told = Receiver(checked=True), drive(40)
    lie = [(t, p, epoch(t, p + (np.array([1.5, 0]) if 20 <= t - NOON < 28 else 0))) for t, p, _ in told]
    heard = hear(r, lie)
    trusted = [sure(f) for _, f in heard]
    assert all(trusted[25:100]) and not any(trusted[100:125]) and not any(trusted[140:165]) and all(trusted[165:])


def test_a_short_gap_costs_nothing():
    told = drive(40)
    heard = hear(Receiver(checked=True), told[:100] + told[104:])                 # 1 s from one fix to the next
    assert all(sure(f) for _, f in heard[25:])


@pytest.mark.parametrize("away", [1.4, 5, 10, 40])
@pytest.mark.parametrize("meanwhile", ["nothing", "float"])
def test_a_fixed_place_that_comes_back_wrong_is_not_believed_at_once(away, meanwhile):
    """Under trees it loses the fixed place, and comes back "fixed" 1.5 m beside it. A cart may have driven that far meanwhile, so it is no jump to be seen"""
    told, back = [], NOON + 20 + away
    for t, p, d in drive(100):
        if NOON + 20 <= t < back:
            d = epoch(t, p, quality=5, own=.3) if meanwhile == "float" else b""
        told.append((t, p, d if t < back else epoch(t, p + (np.array([1.5, 0]) if t < back + 4 else 0))))        # 4 s later it sees its mistake
    heard = hear(Receiver(checked=True), [q for q in told if q[2]])
    assert not any(sure(f) for p, f in heard if error(p, f) > .5)
    assert all(sure(f) for _, f in heard[-100:])


# ---- frozen, late, restarted -----------------------------------------------------------------------------------------

def test_a_receiver_that_says_the_same_again_and_again_is_silent():
    r, told = Receiver(checked=True), drive(10)
    last = told[-1][2]
    hear(r, told)
    assert [r.hear(last, 1000 + NOON + 10 + n * .2, TODAY + NOON + 10 + n * .2) for n in range(50)] == [[]] * 50
    assert r.state(1000 + NOON + 20) == "silent: the receiver's clock stands still"


def test_a_place_that_stands_still_to_the_last_digit_while_the_clock_runs_is_silent():
    r, told = Receiver(checked=True), drive(10)
    stuck = [(t + 10, p, epoch(t + 10, told[-1][1])) for t, p, _ in told]
    assert len(hear(r, told + stuck)) == len(told) + 1
    assert r.state(1000 + NOON + 20) == "silent: the receiver repeats itself"


def test_a_standing_cart_is_not_a_frozen_one():
    g = np.random.default_rng(2)
    told = [(NOON + n / 5, np.zeros(2), epoch(NOON + n / 5, g.normal(size=2) * .004)) for n in range(300)]
    assert len(hear(Receiver(), told)) == 300


def test_bytes_that_wait_three_seconds_in_a_busy_computer_get_their_true_age_or_are_left_out():
    r, told = Receiver(checked=True), drive(30)
    hear(r, told[:100])
    wake = NOON + 23.0
    burst = [f for t, _, d in told[100:115] for f in r.hear(d, 1000 + wake, TODAY + wake)]
    assert 1 <= len(burst) <= 3 and all(sure(f) for f in burst)
    for f in burst:
        assert error(along(wake - f.age - NOON), f) < .07
    after = hear(r, told[115:])
    assert len(after) == 35 and all(f.age == pytest.approx(TRAVEL, abs=.01) for _, f in after)


@pytest.mark.parametrize("held_up", [.8, 1.5, 3.0])
def test_fixes_that_all_come_late_from_now_on_never_claim_centimetres(held_up):
    """Something on the way holds every single one up: the program can't tell how old they are, and the cart is somewhere else by then"""
    r, told = Receiver(checked=True), drive(60)
    hear(r, told[:75])
    late = [(along(t + held_up - f.age - NOON), f) for t, _, d in told[75:] for f in r.hear(d, 1000 + t + held_up, TODAY + t + held_up)]
    assert late and not any(sure(f) and error(p, f) > .1 for p, f in late) and not any(sure(f) for _, f in late)
    assert "comes late" in r.state(1000 + NOON + 60 + held_up)
    quick = hear(r, [(t + 60, p, epoch(t + 60, p)) for t, p, _ in drive(20)])
    assert all(sure(f) for _, f in quick[30:])


def test_a_leap_second_costs_five_seconds_and_nothing_else():
    r, heard = Receiver(checked=True), []
    texts = [clock_text(86380 + n / 5) for n in range(100)] + [f"235960.{2 * n}00" for n in range(5)] + [clock_text(n / 5) for n in range(60)]
    for n, text in enumerate(texts):
        place = np.random.default_rng(n).normal(size=2) * .01
        said = [q[1:].split(b"*")[0].decode().replace("000000.000", text) for q in epoch(0, place).split(b"\r\n") if q]
        heard += r.hear(b"".join(map(sentence, said)), 1000 + n / 5, TODAY + n / 5)
    assert len(heard) == len(texts)
    assert all(f.age <= .1 for f in heard) and all(sure(f) for f in heard[-30:])


@pytest.mark.parametrize(("wrong_by", "age"), [(0.0, .08), (-400 * 86400.0, .08), (-400 * 86400.0 - 1234.5, .1), (5.0, .1), (-1.0, .1)])
def test_a_computer_with_a_wrong_clock_still_dates_the_fixes_in_its_own_time(wrong_by, age):
    """Whole days off does not matter, nobody asks for the date. Otherwise the guessed delay counts."""
    assert all(f.age == pytest.approx(age, abs=.005) for _, f in hear(Receiver(), drive(10), wrong_by=wrong_by))


def test_a_computer_clock_that_is_set_on_the_way_changes_nothing_but_the_delay():
    r, told = Receiver(checked=True), drive(20)
    before, after = hear(r, told[:50], wrong_by=-5e6), hear(r, told[50:])
    assert all(sure(f) for _, f in before[25:] + after) and {round(f.age, 2) for _, f in before} == {.1} and {round(f.age, 2) for _, f in after} == {.08}


def test_midnight_in_greenwich_is_a_moment_like_any_other():
    """That is six in the evening on campus"""
    heard = hear(Receiver(checked=True), drive(20, start=86390.0))
    assert len(heard) == 100 and all(sure(f) for _, f in heard[25:]) and all(f.age == pytest.approx(TRAVEL, abs=.005) for _, f in heard)


@pytest.mark.parametrize("step", [18.0, -18.0, -3600.0, 5000.0])
def test_a_receiver_whose_time_jumps_starts_from_scratch(step):
    """After a cold start a receiver can be off by the leap seconds until it has heard them"""
    r, told = Receiver(checked=True), drive(40)
    heard = hear(r, told[:100])
    for t, p, _ in told[100:]:
        heard += [(p, f) for f in r.hear(epoch(t + step, p), 1000 + t + TRAVEL, TODAY + t + TRAVEL)]
    assert len(heard) == 200 and not any(sure(f) for _, f in heard[100:120]) and all(sure(f) for _, f in heard[126:])


def test_after_the_port_was_opened_again_it_has_to_agree_with_itself_first():
    r, told = Receiver(checked=True), drive(30)
    hear(r, told[:50])
    r.restarted()
    trusted = [sure(f) for _, f in hear(r, told[100:])]
    assert not any(trusted[:20]) and all(trusted[25:])


def test_a_receiver_that_measures_ten_times_a_second_is_passed_on_five_times():
    assert [len(hear(Receiver(), drive(20, rate=rate))) for rate in (1, 5, 10, 20)] == [20, 100, 100, 100]


# ---- what we say to it -----------------------------------------------------------------------------------------------

def test_the_settings_are_sent_again_when_the_receiver_forgot_them_and_never_to_a_stranger():
    r, t = Receiver(), 1000 + NOON
    assert r.wants(t) == b""
    r.hear(b"\x80\x01 a motor board \x02\n" * 9, t, t)
    assert r.wants(t) == b"" and "another device" in r.state(t + 1)
    plain = drive(20, own=None)
    r.hear(plain[0][2], t, t)
    assert r.wants(t) == SETTINGS and r.wants(t + .2) == b""
    hear(r, drive(5)[1:])
    assert r.wants(t + 5) == b""
    hear(r, plain[25:75])                              # it lost its power for a moment, and with it the settings
    assert r.wants(t + 15) == SETTINGS


def test_silence_has_a_reason():
    r = Receiver()
    assert r.state(5.0) == "silent: nothing comes from the receiver"
    r.hear(sentence("GNRMC,120000.000,V,,,,,,,,,,N"), 5, 5)
    assert r.state(8.0) == "silent: nothing comes from the receiver"
    r.hear(sentence("GNRMC,120003.000,V,,,,,,,,,,N"), 8, 8)
    assert r.state(8.1) == "silent: the receiver sends no GGA sentences"


def test_only_whole_corrections_go_through_to_the_receiver():
    station = bytes.fromhex("D300133ED7D30202980EDEEF34B4BD62AC0941986F33360B98")         # message 1005, the example in the RTCM 3 standard
    assert rtcm(station) == station and rtcm(b"ICY 200 OK\r\n" + station + station[:9] + station) == station * 2
    spoiled = station[:8] + b"\x00" + station[9:]
    hidden = b"\xd3\x00\x13$PQTMRESTOREPAR*13\r\n" + bytes(3)
    for bad in (b"", b"\xd3", spoiled, station[:-1], hidden, b"$PQTMRESTOREPAR*13\r\n", b"SOURCETABLE 200 OK", bytes([0xD3, 0xFF]) + bytes(20)):
        assert rtcm(bad) == b""
    assert rtcm(hidden + station) == station
    noise = np.random.default_rng(6).integers(0, 256, 20000, np.uint8).tobytes()
    assert rtcm(noise) == b""


# ---- recordings ------------------------------------------------------------------------------------------------------

def test_a_recording_comes_back_whole_and_at_its_own_pace(tmp_path):
    told = [q for q in drive(20) if not 8 <= q[0] - NOON < 12]                    # with a gap
    said = b"\xff rubbish \n" + b"".join(d for *_, d in told) + b"$GNGGA,1200"
    (tmp_path / "walk.nmea").write_bytes(said)
    now = [50.0]
    port, r, heard, first = Replay(str(tmp_path / "walk.nmea"), lambda: now[0]), Receiver(checked=True), [], b""
    while not port.over:
        data = port.read(1)
        first += data
        heard += [(now[0], f) for f in r.hear(data, now[0], 0)]
        now[0] += .04
    assert first == said and len(heard) == 80
    assert max(b - a for (a, _), (b, _) in zip(heard, heard[1:])) == pytest.approx(4.2, abs=.05)
    assert all(sure(f) for _, f in heard[30:40] + heard[65:]) and not any(sure(f) for _, f in heard[40:64])


def test_a_file_that_is_no_recording_says_so(tmp_path):
    (tmp_path / "x").write_text("hello")
    with pytest.raises(ValueError, match="no GGA"):
        Replay(str(tmp_path / "x"))


def test_the_corners_where_somebody_stood_are_found_in_a_recording(tmp_path):
    g, said, t = np.random.default_rng(4), b"", NOON
    walk = [np.array([-60., -20.])] * 200 + [np.array([-60., -20. - n * .2]) for n in range(100)] + [np.array([-60., -40.])] * 200
    for place in walk:
        t += .2
        said += epoch(t, place + g.normal(size=2) * .01)
    (tmp_path / "walk.nmea").write_bytes(said)
    found = stands(str(tmp_path / "walk.nmea"))
    assert [(round(q[1]), *np.round(q[2:4], 1)) for q in found] == [(40, -60, -20), (40, -60, -40)]


def test_the_clock_text_of_the_made_up_receiver_is_read_back():
    assert day_seconds(clock_text(45319.2)) == 45319.2 and on_map(*ORIGIN) == (0, 0) and gps_fix.day_part(86399) == -1
