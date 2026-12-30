"""The GPS logger on a made-up receiver: every sentence here is invented, no receiver was connected.

    cd tools && python -m pytest -q tests/test_gps_log.py
"""
import csv
import json
import os
import random
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools/campus_walk"), str(ROOT / "exam")]
import gps_log  # noqa: E402 - found through the path above
from route_stops import latlon, route  # noqa: E402 - the same

LINE, SPEED = route(), .55


def framed(body: str) -> str:
    total = 0
    for c in body:
        total ^= ord(c)
    return f"${body}*{total:02X}"


def spoken(t: float, lat: float, lon: float, quality: int, talker="GN") -> str:
    """A GGA sentence; without a fix a receiver leaves the place out"""
    t %= 86_400
    clock = f"{int(t // 3600):02d}{int(t % 3600 // 60):02d}{t % 60:06.3f}"
    lat, lon = abs(lat), abs(lon)
    place = f"{int(lat):02d}{lat % 1 * 60:011.8f},N,{int(lon):03d}{lon % 1 * 60:011.8f},W" if quality else ",,,"
    return framed(f"{talker}GGA,{clock},{place},{quality},{24 if quality else 0:02d},0.6,{'187.2' if quality else ''},M,-33.9,M,{'1.0' if quality > 1 else ''},")


def walk(quality, begin=50_000.0, pace=1.4, rate=2, way=LINE, ends=(0.0, 325.5), off=(0.0, 0.0)):
    """(clock, sentence) of somebody walking the route; quality is a function of the metres, None is silence"""
    s, t = ends[0], 0.0
    while s <= ends[1]:
        q = quality(s)
        if q is not None:
            x, y = way.at(s)
            lat, lon = latlon(x + off[0], y + off[1])
            yield begin + t, spoken(begin + t, lat, lon, q)
        s, t = s + pace / rate, t + 1 / rate


def raw(path: Path, lines) -> Path:
    path.write_text("".join(f"{t:.3f}\t{q}\n" for t, q in lines), encoding="ascii")
    return path


def run(folder: Path, monkeypatch, recording: Path) -> tuple[int, dict | None, str]:
    out = folder / "out"
    monkeypatch.setattr(sys, "argv", ["gps_log.py", "--replay", str(recording), "--out", str(out)])
    code = gps_log.main()
    made = out / "survey-gps.json"
    return code, json.loads(made.read_text(encoding="utf-8")) if made.exists() else None, (out / "report.md").read_text(encoding="utf-8")


def roof(*pieces, inside=0, outside=4):
    return lambda s: next((inside for a, b in pieces if a <= s < b), outside)


def test_a_roof_becomes_the_time_the_cart_needs_under_it(tmp_path, monkeypatch):
    code, out, text = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", walk(roof((100, 114)))))
    (seconds,) = out["guesses"]["gps"]["gap_seconds"]["value"]
    assert code == 0
    assert seconds == pytest.approx(14 / SPEED, abs=2.7)             # the walker was through after 10 s
    assert "with 1 gaps" in text
    assert "| 99 m | 10.5 | 15 | 27 |" in text


def test_standing_under_the_roof_counts_as_it_was(tmp_path, monkeypatch):
    lines = [*walk(roof((198, 202)), ends=(0, 200)), *walk(roof((198, 202)), begin=50_000 + 200 / 1.4 + 60, ends=(200.2, 325.5))]
    _, out, _ = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", lines))
    assert out["guesses"]["gps"]["gap_seconds"]["value"] == [pytest.approx(63.5, abs=1)]


@pytest.mark.parametrize("inside", [0, 1, 5, None])
def test_every_kind_of_lost_fix_is_a_gap(tmp_path, monkeypatch, inside):
    _, out, _ = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", walk(roof((50, 60), (100, 110), (200, 220), inside=inside))))
    assert len(out["guesses"]["gps"]["gap_seconds"]["value"]) == 3


def test_the_time_to_a_new_fix_needs_three_returns(tmp_path, monkeypatch):
    def quality(s):
        return next((0 if s < a + 7 else 5 for a in (50, 100, 200) if a <= s < a + 14), 4)
    _, out, _ = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", walk(quality)))
    q = out["guesses"]["gps"]["refix"]
    assert q["low"] < q["typical"] < q["high"]
    assert q["typical"] == pytest.approx(5, abs=.6)                  # 7 m of float at 1.4 m/s


def test_one_sentence_a_second_that_comes_late_is_no_gap(tmp_path, monkeypatch):
    r = random.Random(1)
    lines = [(t + r.uniform(0, .3), q) for t, q in walk(roof(), rate=1)]
    _, out, text = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", lines))
    assert out == {"guesses": {"gps": {"gap_seconds": {"value": []}}}}
    assert "Fixed for 100%" in text


@pytest.mark.parametrize(("lines", "why"), [
    (list(walk(roof(outside=1))), "did it get corrections?"), (list(walk(roof(outside=0))), "never knew where it was"),
    (list(walk(roof((0, 200), inside=5))), "says more about the corrections"), (list(walk(roof(), ends=(0, 200))), "only 0 m to 200 m"),
    (list(walk(roof(), off=(3000, 0))), "not on the route"), ([], "Nothing was recorded"), ([(1.0, "noise"), (2.0, "$GNGGA,,*00")], "Nothing was recorded"),
    (list(walk(roof()))[:1], "Nothing was recorded")])
def test_a_walk_that_cannot_say_it_gives_the_exam_nothing(tmp_path, monkeypatch, lines, why):
    code, out, text = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", lines))
    assert (code, out) == (1, None)
    assert why in text


def test_damaged_sentences_are_left_out(tmp_path, monkeypatch):
    lines, r = list(walk(roof(), rate=10)), random.Random(3)
    hurt = [(t, q.replace("N,", "S,", 1) if k % 29 == 0 else q[:r.randrange(len(q))] if k % 29 == 9 else "\x00\ufffd".encode("ascii", "replace").decode() + q if k % 29 == 5 else q)
            for k, (t, q) in enumerate(lines)]
    code, _, text = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", hurt))
    assert code == 0
    assert "of the walk, with 0 gaps" in text


# ---- found by a checker, 30 December 2026: each of these used to make the receiver look better than it was

@pytest.mark.parametrize(("quality", "cart"), [
    (lambda s: 5 if s < 100 else 4, 100 / SPEED), (lambda s: None if s < 13 else 4, 13 / SPEED), (lambda s: 0 if s > 311 else 4, 14.5 / SPEED), (lambda s: None if s > 311 else 4, 14.5 / SPEED)],
    ids=["float at the start", "switched on late", "lost at the door", "silent at the door"])
def test_a_gap_at_a_door_is_a_gap(tmp_path, monkeypatch, quality, cart):
    _, out, _ = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", walk(quality)))
    assert out["guesses"]["gps"]["gap_seconds"]["value"] == [pytest.approx(cart, abs=2.6)]


@pytest.mark.parametrize(("pace", "metres"), [(1.4, 2.1), (3.0, 4.0)])
def test_a_hole_is_as_long_as_the_cart_needs_for_it(tmp_path, monkeypatch, pace, metres):
    _, out, _ = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", walk(roof((100, 100 + metres)), pace=pace, rate=10)))
    (seconds,) = out["guesses"]["gps"]["gap_seconds"]["value"]
    assert metres / SPEED <= seconds <= metres / SPEED + 1.2


def test_float_from_the_door_counts_from_that_door(tmp_path, monkeypatch):
    lat, lon = latlon(*LINE.at(325.5))
    lines = [*walk(roof(outside=5), ends=(0, 200)), *walk(roof(), begin=50_000 + 200 / 1.4 + 1, ends=(200.5, 325.5)),
             *((t, spoken(t, lat, lon, 4)) for t in (50_234 + k / 2 for k in range(300)))]
    _, out, _ = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", lines))
    assert max(out["guesses"]["gps"]["gap_seconds"]["value"]) == pytest.approx(200 / SPEED, abs=3)


def test_a_fix_that_flickers_back_is_timed_from_the_first_sign(tmp_path, monkeypatch):
    def quality(s):
        return next((0 if s < a + 7 or 1 < (s - a) % 3 < 2 else 5 for a in (50, 100, 200) if a <= s < a + 21), 4)
    _, out, _ = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", walk(quality)))
    assert out["guesses"]["gps"]["refix"]["typical"] == pytest.approx(10, abs=1.1)


def test_a_short_loss_at_a_door_is_named(tmp_path, monkeypatch):
    _, out, text = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", walk(roof((323, 400)))))
    assert out["guesses"]["gps"]["gap_seconds"]["value"] == []
    assert "at the door at 326 m: too short to count" in text


def test_a_walk_full_of_holes_gives_no_entries(tmp_path, monkeypatch):
    code, out, text = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", walk(lambda s: 0 if s % 4.2 < 1.7 else 4, rate=10)))
    assert (code, out) == (1, None)
    assert "without standing still" in text


@pytest.mark.parametrize("jump", [-3600, -30, -9, 100])
def test_a_computer_clock_that_is_set_changes_nothing(tmp_path, monkeypatch, jump):
    lines = [(t + (jump if (t - 50_000) * 1.4 > 107 else 0), q) for t, q in walk(roof((100, 114)))]
    _, out, text = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", lines))
    assert out["guesses"]["gps"]["gap_seconds"]["value"] == [pytest.approx(26, abs=2.7)]
    assert "clock was set" in text


def test_a_dropped_sentence_says_nothing_about_a_new_fix(tmp_path, monkeypatch):
    _, out, _ = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", walk(roof((50, 50.2), (100, 100.2), (150, 150.2), (200, 200.2)), rate=10)))
    assert "refix" not in out["guesses"]["gps"]


@pytest.mark.parametrize("order", ["GN first", "GP first"])
def test_all_satellites_together_count_in_any_order(tmp_path, monkeypatch, order):
    lines = []
    for (t, q), (_, p) in zip(walk(roof()), walk(roof(outside=1))):
        both = [(t, q), (t, framed(p[1:].partition("*")[0].replace("GN", "GP", 1)))]
        lines += both if order == "GN first" else both[::-1]
    _, _, text = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", lines))
    assert "Fixed for 100%" in text


def test_noise_with_a_line_break_in_it_keeps_the_clock(tmp_path, monkeypatch):
    lines = [(t, "no\rise " + q if k == 40 else q) for k, (t, q) in enumerate(walk(roof((100, 114)), begin=1_798_588_815.0))]
    _, out, _ = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", lines))
    assert out["guesses"]["gps"]["gap_seconds"]["value"] == [pytest.approx(26, abs=2.7)]


def test_there_and_back_in_one_recording_is_said(tmp_path, monkeypatch):
    there = list(walk(roof((100, 114))))
    stands = [(t, *latlon(*LINE.at(325.5 - (t - 51_000) * 1.4))) for t in (51_000 + k / 2 for k in range(460))]
    back = [(t, spoken(t, lat, lon, 4)) for t, lat, lon in stands]
    _, _, text = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", there + back))
    assert "there and back in one recording" in text


@pytest.mark.parametrize("sentence", ["", "$", "*", "$GNGGA*", "$*00", "GNGGA,1*22", framed("GNGGA"), framed("GNRMC,1,2,3"), framed("GNGGA" + "," * 14), framed("GNGGA,1,x,N,y,W,4,,,,,,,,")])
def test_odd_sentences_stop_nothing(sentence):
    q = gps_log.gga(sentence, 0.0)
    assert q is None or q.quality == 0


def test_a_plain_file_over_midnight_keeps_its_time(tmp_path, monkeypatch):
    path = tmp_path / "other-program.nmea"
    path.write_text("\r\n".join(["$GNTXT,01,hello", *(q for _, q in walk(roof((100, 114)), begin=86_400 - 60))]), encoding="ascii")
    _, out, text = run(tmp_path, monkeypatch, path)
    assert out["guesses"]["gps"]["gap_seconds"]["value"] == [pytest.approx(26, abs=2.7)]
    assert "3.9 min" in text


def test_letters_are_held_against_the_map(tmp_path, monkeypatch):
    lines = list(walk(roof()))
    at = min(lines, key=lambda q: abs((q[0] - 50_000) * 1.4 - 120))[0]
    (tmp_path / "marks.csv").write_text(f"{at},d1\n3.0,B1\nbroken\n", encoding="utf-8")
    _, _, text = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", lines))
    assert "d1: at 120." in text or "d1: at 119." in text
    assert "the map has it at 120 m" in text
    assert "B1: no place at that moment" in text


def test_a_folder_in_use_is_not_written_into(tmp_path, monkeypatch):
    (tmp_path / "out").mkdir()
    (tmp_path / "out/raw.nmea").write_text("the walk of this morning", encoding="ascii")
    with pytest.raises(SystemExit):
        run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", walk(roof())))
    assert (tmp_path / "out/raw.nmea").read_text(encoding="ascii") == "the walk of this morning"


@pytest.mark.skipif(not hasattr(os, "openpty"), reason="Windows has no such pretended port")
def test_a_pretended_port_a_letter_and_ctrl_c(tmp_path):
    pytest.importorskip("serial")
    ours, theirs = os.openpty()
    out = tmp_path / "live"
    p = subprocess.Popen([sys.executable, str(ROOT / "tools/campus_walk/gps_log.py"), "--port", os.ttyname(theirs), "--out", str(out)], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    stop = threading.Event()

    lat, lon = latlon(*LINE.at(0))

    def receiver():
        while not stop.wait(.1):
            for part in (spoken(time.time(), lat, lon, 4) + "\r\n").partition("GGA"):       # a sentence comes in pieces
                os.write(ours, part.encode("ascii"))

    speaker = threading.Thread(target=receiver, daemon=True)
    speaker.start()
    try:
        until = time.monotonic() + 20
        while time.monotonic() < until and not ((out / "fixes.csv").exists() and len((out / "fixes.csv").read_text().splitlines()) > 3):
            time.sleep(.1)
        p.stdin.write("A\n")
        p.stdin.flush()
        time.sleep(.5)
        p.send_signal(2)
        text, errors = p.communicate(timeout=20)
    finally:
        p.kill()
        stop.set()
        speaker.join()
        os.close(ours)
        os.close(theirs)
    assert "It covers only 0 m to 0 m" in text, errors
    assert "A: at 0.0 m" in text
    with (out / "fixes.csv").open(encoding="utf-8") as f:
        assert {q["quality"] for q in csv.DictReader(f)} == {"4"}
    assert (out / "raw.nmea").read_text(encoding="ascii").count("GGA") > 3


@pytest.mark.skipif(not (ROOT / "exam/trips.py").exists(), reason="the exam is not on this branch")
def test_the_exam_takes_the_entries(tmp_path, monkeypatch):
    import trips
    _, out, _ = run(tmp_path, monkeypatch, raw(tmp_path / "raw.nmea", walk(roof((50, 60), (100, 130), (200, 201)))))
    for made in (out, {"guesses": {"gps": {"gap_seconds": {"value": []}}}}):
        for trip in trips.drawn(range(1, 6), {"date": "made up", "walked_by": "nobody", **made}).values():
            assert sorted(q["seconds"] for q in trip["gps"]["gaps"]) == made["guesses"]["gps"]["gap_seconds"]["value"]
