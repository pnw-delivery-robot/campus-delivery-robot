"""The measuring sheet, the phone's recordings and the pins become the exam's survey.json: every number here is made up.

    cd tools && python -m pytest -q tests/test_campus_walk.py
"""
import csv
import io
import json
import math
import random
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools/campus_walk"), str(ROOT / "exam")]
import boxes  # noqa: E402 - found through the path above
import notes  # noqa: E402 - the same
import phone  # noqa: E402 - the same
import survey  # noqa: E402 - the same
import written  # noqa: E402 - the same
from route_stops import FEET, STOPS, latlon, route  # noqa: E402 - the same

LINE = route()
FLUSH = {f"ramp.{k}.what": "flush" for k in ("B1", "B2", "C1", "C2", "E1", "E2")}
ALL = {**FLUSH, "checked.steps": "yes"}
WIDTHS = {"width.C2-D1.width": "2.6", "width.D1.width": "2.7", "width.D2.width": "2.8"}


def table(folder: Path, answers: dict[str, str], name="sheet.csv") -> Path:
    path = folder / name
    path.write_text("field,value\n" + "".join(f"{k},{v}\n" for k, v in answers.items()), encoding="utf-8")
    return path


def run(folder: Path, monkeypatch, answers: dict[str, str], *more) -> tuple[int, dict, str]:
    """-> exit code, survey.json, report.md"""
    monkeypatch.setattr(sys, "argv", ["survey.py", "--sheet", str(table(folder, answers)), "--out", str(folder / "out"), *map(str, more)])
    code = survey.main()
    return code, json.loads((folder / "out/survey.json").read_text(encoding="utf-8")), (folder / "out/report.md").read_text(encoding="utf-8")


def step(n: int, **q) -> dict[str, str]:
    return {f"step.{n}.{k}": v for k, v in {"stop": "D1", "metres": "10", "left": "14", "middle": "14", "right": "14", "up_down": "up", **q}.items()}


# ---- what people write

@pytest.mark.parametrize(("text", "mm"), [("14", 14), ("14mm", 14), ("~1.4 cm", 14), ("13/14", 14), ("14,5", 14.5), ("12-15", 15), ("1/2 in", 12.7), ('1/2"', 12.7),
                                          ("½ in", 12.7), ("1 1/2 in", 38.1), ("14?", 14), ("flush", 0), ("None", 0), ("0", 0), ("", None), ("n/a", None), ("-", None)])
def test_heights_are_read(text, mm):
    assert written.length_mm(text, "mm") == (mm if mm is None else pytest.approx(mm))


@pytest.mark.parametrize("text", ["a lot", "1/2", "3/4", "14 apples", "tall", "photo 7", "-14", "1.2.3"])
def test_a_height_that_is_not_clear_is_not_guessed(text):
    with pytest.raises(written.Unreadable):
        written.length_mm(text, "mm")


@pytest.mark.parametrize(("text", "deg"), [("4.8", 4.8), ("8.33%", 4.76), ("1:12", 4.76), ("3-4", 4), ("-3", 3), ("4,8°", 4.8), ("flat", 0), ("", None)])
def test_slopes_are_read(text, deg):
    assert written.degrees(text) == (deg if deg is None else pytest.approx(deg, abs=.01))


@pytest.mark.parametrize(("text", "m"), [("10", 10), ("12 paces", 9), ("-3", -3), ("10 ft", 3.048), ("", None), ("250 cm", 2.5)])
def test_metres_past_a_letter(text, m):
    assert survey.metres(text) == (m if m is None else pytest.approx(m))


# ---- the lips

def test_a_whole_walk_gives_every_lip_its_place(tmp_path, monkeypatch):
    answers = {**ALL, "ramp.B1.what": "ramp", "ramp.B1.left": "12", "ramp.B1.middle": "15", "ramp.B1.right": "9", "ramp.B1.up_down": "down",
               **step(1), **step(2, stop="d 2", metres="5", left="22", middle="8", right="0", up_down="Down", angle="20")}
    code, out, _ = run(tmp_path, monkeypatch, answers)
    assert code == 0
    assert out["lips"] == [{"s": FEET["B1"], "height_mm": -15, "skew_deg": 0, "side": "all"}, {"s": 130, "height_mm": 14, "skew_deg": 0, "side": "all"},
                           {"s": 201, "height_mm": -22, "skew_deg": 20, "side": "left"}]


@pytest.mark.parametrize(("change", "asked"), [
    ({"checked.steps": ""}, "whole walk"), ({"checked.steps": "D2"}, "d2"), ({"ramp.E2.what": ""}, "E2"), ({"ramp.C2.what": "ramp"}, "C2"), ({"ramp.C2.what": "stairs"}, "stairs"),
    # found by a checker, 29 December 2026: each of these used to pass, and lost a step or a warning
    ({"checked.steps": "Yes, D3"}, "d3"), ({"checked.steps": "yes but not near the lot"}, "near the lot"), (step(1, left="1.4", middle="1.6", right="1.2"), "centimetres"),
    ({k: v for n in range(1, 13) for k, v in step(n, metres=str(5 * n)).items()}, "more"), ({"ramp.B1.what": "none"}, "B1"), (step(1, left="6/8", middle="", right=""), "step 1"),
    (step(1, up_down="up then down"), "step 1"),
    (step(1, left="a lot"), "step 1"), (step(1, stop="D"), "step 1"), (step(1, stop=""), "step 1"), (step(1, left="", middle="", right=""), "step 1"),
    (step(1, metres="500"), "step 1"), (step(1, left="900"), "step 1"), (step(13, stop="Q"), "step 13"), (step(1, up_down="sideways"), "step 1"), (step(1, angle="100"), "step 1")])
def test_a_walk_with_a_hole_in_it_never_looks_smooth(tmp_path, monkeypatch, change, asked):
    code, out, text = run(tmp_path, monkeypatch, {**ALL, **change})
    assert code == 1
    assert "lips" not in out
    assert asked in text.split("## Ask")[1].split("##")[0]


def test_what_is_assumed_is_the_harder_case_and_is_said(tmp_path, monkeypatch):
    _, out, text = run(tmp_path, monkeypatch, {**ALL, **step(1, up_down="", left="", right=""), **step(2, metres="30", angle="85")})
    assert [(q["height_mm"], q["side"]) for q in out["lips"]] == [(14, "all"), (14, "all")]
    assert out["lips"][1]["skew_deg"] == 5
    assert "taken as up" in text
    assert "only middle measured" in text


def test_two_sheets_that_disagree_are_a_question(tmp_path, monkeypatch):
    other = table(tmp_path, step(1, stop="D2", left="8", middle="8", right="8"), "note.csv")
    code, out, text = run(tmp_path, monkeypatch, {**ALL, **step(1, left="30")}, "--sheet", other)
    assert code == 1
    assert "lips" not in out
    assert "step.1 is filled in twice, differently" in text


def test_twelve_full_rows_and_no_more_is_an_answer(tmp_path, monkeypatch):
    answers = {**ALL, "checked.more": "no", **{k: v for n in range(1, 13) for k, v in step(n, metres=str(5 * n)).items()}}
    assert len(run(tmp_path, monkeypatch, answers)[1]["lips"]) == 12


def test_two_heights_with_a_comma_are_two(tmp_path, monkeypatch):
    table(tmp_path, {})
    _, out, _ = run(tmp_path, monkeypatch, {**ALL, **step(1, left="14,20")})
    assert out["lips"][0]["height_mm"] == 20


def test_a_dash_in_an_unused_row_is_no_step(tmp_path, monkeypatch):
    assert run(tmp_path, monkeypatch, {**ALL, "step.4.left": "-", "step.4.angle": "n/a"})[0] == 0


@pytest.mark.parametrize("coded", ["utf-8", "utf-8-sig", "utf-16", "cp1252"])
def test_tables_from_any_office_program_are_read(tmp_path, coded):
    path = tmp_path / "excel.csv"
    path.write_bytes("field;value\r\nabout.name;Zoë\r\nstep.1.left;½ in\r\n".encode(coded))
    assert survey.read_sheet(path) == [("about.name", "Zoë"), ("step.1.left", "½ in")]


@pytest.mark.parametrize(("steps", "lip"), [
    ({**step(1, left="3 mm", middle="4 mm", right="0"), **step(2, metres="20"), **step(3, metres="20.5", left="18")}, (140.5, 18, "all")),
    ({**step(1, left="20", middle="0", right="0"), **step(2, metres="10.5", left="0", middle="0", right="18")}, (130, 20, "all"))],
    ids=["a level one and one written twice", "the left and the right of one edge"])
def test_one_edge_counts_once(tmp_path, monkeypatch, steps, lip):
    _, out, _ = run(tmp_path, monkeypatch, {**ALL, **steps})
    assert [(q["s"], q["height_mm"], q["side"]) for q in out["lips"]] == [lip]


def test_a_fix_wins_over_a_sheet_and_a_blank_corrects_nothing(tmp_path, monkeypatch):
    fix = table(tmp_path, {"step.1.left": "16", "step.1.middle": "", "nonsense": "4"}, "fix.csv")
    _, out, text = run(tmp_path, monkeypatch, {**ALL, **step(1, left="a lot")}, "--fix", fix)
    assert out["lips"][0]["height_mm"] == 16
    assert "nonsense" in text


# ---- found by a second checker, 30 December 2026: each of these used to lose a step without a word

@pytest.mark.parametrize("text", ["yes 90%", "yes, 3/4", "yes, 271", "y 200", "yes 1-7", "yes?", "F - 50", "yes, mostly", "A-D3", "no"])
def test_almost_the_whole_walk_is_not_the_whole_walk(tmp_path, monkeypatch, text):
    assert "lips" not in run(tmp_path, monkeypatch, {**ALL, "checked.steps": text})[1]


@pytest.mark.parametrize("text", ["yes", "Yes.", "Y", "yep", "yes F", "A-F", "up to F", "whole thing", "all of it", "yes, the whole walk", "done", "100%", "✓", "sí"])
def test_the_whole_walk_in_many_words(tmp_path, monkeypatch, text):
    assert run(tmp_path, monkeypatch, {**ALL, "checked.steps": text})[1]["lips"] == []


@pytest.mark.parametrize("answers", [
    step(1, left="~1.4", middle="1.4?", right="about 1.4"), step(1, left="1.4-1.6", middle="1.5 or 2", right="1.4, 2"), step(1, left="2", middle="2", right="2"),
    step(1, left="0", middle="?", right="?"), step(1, left="0", middle="", right=""), step(1, left="?", middle="?", right="?"), step(1, left="ok", middle="ok", right="no"),
    {"ramp.C2.what": "ramp", "ramp.C2.left": "0", "ramp.C2.middle": "?"}, {"ramp.B1.what": "ramp", "ramp.B1.left": "~1.5", "ramp.B1.middle": "~1.8", "ramp.B1.right": "~1.5"},
    {"ramp.C2.what": "step 20 mm", "ramp.C2.left": "0", "ramp.C2.middle": "0", "ramp.C2.right": "0"}, {"ramp.C2.what": "curb 6in", "ramp.C2.left": "0", "ramp.C2.middle": "0", "ramp.C2.right": "0"},
    {"checked.more": "yes"}])
def test_half_an_answer_is_a_question(tmp_path, monkeypatch, answers):
    code, out, _ = run(tmp_path, monkeypatch, {**ALL, **answers})
    assert code == 1
    assert "lips" not in out


@pytest.mark.parametrize(("text", "mm"), [('1-1/2"', 38.1), ("1-1/2 in", 38.1), ("14 20", 20), ("14 & 20", 20), ("14ish", 14), ("abt 14", 14), ("(14)", 14), ("20mm high", 20), ("half inch", 12.7),
                                          ('"flush"', 0), ("1 1/2 in", 38.1), ("10-12 mm", 12)])
def test_more_ways_to_write_a_height(text, mm):
    assert written.length_mm(text, "mm") == pytest.approx(mm)


@pytest.mark.parametrize(("text", "m"), [("3 before", -3), ("10m before", -10), ("~12 paces", 9), ("10 past", 10), ("- 3 m", -3), ("10m past it", 10)])
def test_more_ways_to_write_metres(text, m):
    assert survey.metres(text) == pytest.approx(m)


@pytest.mark.parametrize("text", ["left coming back", "right (when facing back)", "not up"])
def test_a_side_seen_from_the_way_back_is_a_question(text):
    with pytest.raises(written.Unreadable):
        (written.up_or_down if "up" in text else written.left_or_right)(text)


def test_an_empty_table_as_a_fix_settles_nothing(tmp_path, monkeypatch):
    other, fix = table(tmp_path, step(1, stop="D2", left="8", middle="8", right="8"), "two.csv"), table(tmp_path, {**dict.fromkeys(boxes.ROWS, ""), "step.1.photo": "7"}, "fix.csv")
    code, out, _ = run(tmp_path, monkeypatch, {**ALL, **step(1, left="30")}, "--sheet", other, "--fix", fix)
    assert code == 1
    assert "lips" not in out


def test_one_row_typed_twice_is_a_question(tmp_path, monkeypatch):
    path = table(tmp_path, {**ALL, **step(1, left="30")}, "twice.csv")
    path.write_text(path.read_text(encoding="utf-8") + "step.1.left,8\n", encoding="utf-8")
    assert "step.1 is filled in twice" in run(tmp_path, monkeypatch, {}, "--sheet", path)[2]


def test_the_same_answer_on_two_sheets_is_one_answer(tmp_path, monkeypatch):
    other = table(tmp_path, step(1, stop="d1", left="14 mm", up_down="Up"), "two.csv")
    assert run(tmp_path, monkeypatch, {**ALL, **step(1)}, "--sheet", other)[0] == 0


def test_a_note_on_top_of_the_pdf_is_a_question(tmp_path, monkeypatch):
    pypdf = pytest.importorskip("pypdf")
    from pypdf.annotations import FreeText
    writer = pypdf.PdfWriter(clone_from=ROOT / "docs/survey/measuring-sheet.pdf")
    writer.update_page_form_field_values(writer.pages[0], ALL)
    writer.add_annotation(0, FreeText(text="2: D2 5m 35 35 35 up", rect=(50, 50, 200, 80)))
    writer.write(tmp_path / "filled.pdf")
    monkeypatch.setattr(sys, "argv", ["survey.py", "--sheet", str(tmp_path / "filled.pdf"), "--out", str(tmp_path / "out")])
    assert survey.main() == 1
    assert "2: D2 5m 35 35 35 up" in (tmp_path / "out/report.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("text", ["8.5", "about 8", "8 to 9", "5", "4.5"])
def test_a_width_that_may_be_feet_is_not_taken(tmp_path, monkeypatch, text):
    code, out, report = run(tmp_path, monkeypatch, {**ALL, **dict.fromkeys(WIDTHS, text)})
    assert code == 0
    assert "walk_width_m" not in out
    assert "metres or feet" in report


@pytest.mark.parametrize("text", ["ok", "none", "1500", "9", "20"])
def test_a_free_walk_that_is_not_clear_is_said(tmp_path, monkeypatch, text):
    answers = {**ALL, **WIDTHS, "thing.1.what": "bin", "thing.1.stop": "D1", "thing.1.metres": "1", "thing.1.side": "L", "thing.1.free": text}
    _, out, report = run(tmp_path, monkeypatch, answers)
    assert out["narrow"] == []
    assert "thing 1: " in report


@pytest.mark.parametrize("more", [("--sheet", "gone.csv"), ("--pins", "gone.csv"), ("--notes", "."), ("--out", "sheet.csv")])
def test_a_file_that_is_not_there_is_named(tmp_path, monkeypatch, more):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit):
        run(tmp_path, monkeypatch, ALL, *more)


# ---- loose texts instead of the sheet

HEAD = "what,where,height,across,up_down,angle,width,side,free,words\n"
LOOSE = """nothing,B1,,,,,,,,smooth
nothing,B2 to C1
step,C2,18,whole,up
checked,A to D1
step,20 m after C2,14,whole,up,15,,,,"bump 14mm all the way across, 20 m after C2"
nothing,D1 to D3
checked,D3 to F
nothing,E1
step,E2,0/12/20,,up
step,5m before F,22,left side,down
width,halfway C2 to D1,,,,,2.6
width,D2,,,,,2.7
width,D2 + 30,,,,,2.8
bin,10 m past D2,,,,,,left,140
"""


def texts(folder: Path, monkeypatch, rows: str) -> tuple[int, dict, str]:
    (folder / "notes.csv").write_text(HEAD + rows, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["survey.py", "--notes", str(folder / "notes.csv"), "--out", str(folder / "out")])
    code = survey.main()
    return code, json.loads((folder / "out/survey.json").read_text(encoding="utf-8")), (folder / "out/report.md").read_text(encoding="utf-8")


def test_loose_texts_become_the_same_inputs(tmp_path, monkeypatch):
    code, out, text = texts(tmp_path, monkeypatch, LOOSE)
    assert code == 0, text
    assert out["lips"] == [{"s": 56.7, "height_mm": 18, "skew_deg": 0, "side": "all"}, {"s": 76, "height_mm": 14, "skew_deg": 15, "side": "all"},
                           {"s": 299.2, "height_mm": 20, "skew_deg": 0, "side": "right"}, {"s": 320.5, "height_mm": -22, "skew_deg": 0, "side": "left"}]
    assert out["walk_width_m"] == 2.7
    assert out["narrow"] == [{"kind": "bin", "s": 206, "side_m": pytest.approx(1.4 + .275 - 1.35, abs=.011), "turn_deg": 0}]


@pytest.mark.parametrize(("change", "said"), [
    (("nothing,D1 to D3\n", ""), "between 120 m and 271 m (D1 to D3)"), (("nothing,D1 to D3", "not measured,D1 to D2\nnothing,D1 to D3"), "between 120 m and 196 m"),
    (("nothing,B1,,,,,,,,smooth", "not measured,B1"), "B1: not measured"), (("nothing,E1\n", ""), "E1: not measured"), ((",14,whole", ",,whole"), "no height"),
    (("20 m after C2,14", "a bit after C2,14"), "how many metres"), (("20 m after C2,14", "20 m from C2,14"), "before or after"), (("14,whole", "1.4,whole"), "centimetres"),
    (("step,20 m after C2,14", "step,C2 to D1,14"), "where between"), (("nothing,D1 to D3", "nothing,D1"), "120 m and 271 m")])
def test_what_nobody_measured_is_not_nothing(tmp_path, monkeypatch, change, said):
    code, out, text = texts(tmp_path, monkeypatch, LOOSE.replace(*change))
    assert (code, "lips" in out) == (1, False), text
    assert said in text


# ---- found by a third checker, 30 December 2026: each of these lines used to lose its step

LOOKED = "checked,A to F\nnothing,B1\nnothing,B2\nnothing,C1\nnothing,C2\nnothing,E1\nnothing,E2\n"


def test_a_walk_with_nothing_on_it(tmp_path, monkeypatch):
    code, out, _ = texts(tmp_path, monkeypatch, LOOKED)
    assert (code, out["lips"]) == (0, [])


@pytest.mark.parametrize("line", [
    'pothole,10 m after D1,,,,,,,,"deep, had no ruler"', "bumps,10 m after D1,,whole,up", 'cracks,D2 to D3,,,,,,,,"lots, did not measure"', "stairs,D2", "root,D2 + 4",
    "not measured,20 m after C2,,,,,,,,big bump no ruler", "not measured,D1", "not measured,halfway D1 to D2", "not measured,after D3", "didn't measure,D1 to D2", "couldn't check,D1 to D2",
    "closed,D1 to D2", "n/a,D1 to D2", "skip,D1 to D2", "not done,D1 to D2", "not measured,C2",
    "checked,20 m after C2,14,whole,up", "nothing,20 m after C2,14,whole,up", "checked,C2 to D1,14,whole,up", "flush,C2,14,whole,up", "none,C2 to D1,25",
    'nothing,C2 to D1,,,,,,,,"nothing except one 20mm lip near the tree"', "curb,D1 + 5,60,left,up,,,left,180", "step,10 m after D1,25,whole,up,,,left,140",
    "step,D1,25,doesn't reach the right,up", "step,D1,25,everything but the left,up", "step,D1,25,right wheel misses it,up", "step,D1,25,mostly left,up", "step,D1,25,2/3 from left,up",
    "step,D1,>20,whole,up", "step,D1,20+,whole,up", "step,C2,1.8,whole,up"])
def test_a_line_that_is_not_clear_keeps_the_lips_out(tmp_path, monkeypatch, line):
    code, out, text = texts(tmp_path, monkeypatch, LOOKED + line + "\n")
    assert (code, "lips" in out) == (1, False), text


@pytest.mark.parametrize(("height", "mm"), [("2/2/2 cm", 20), ("1/1/1 in", 25.4), ("3/4/3 cm", 40), ("20/21/22mm", 22)])
def test_a_unit_written_once_counts_for_all_three(tmp_path, monkeypatch, height, mm):
    _, out, text = texts(tmp_path, monkeypatch, LOOKED.replace("nothing,C2\n", f"step,C2,{height},,up,30\n"))
    assert [(q["height_mm"], q["side"], q["skew_deg"]) for q in out.get("lips", [])] == [(mm, "all", 30)], text


@pytest.mark.parametrize(("across", "side"), [("whole", "all"), ("the whole way across", "all"), ("all across", "all"), ("yes", "all"), ("full width", "all"), ("both sides", "all"),
                                              ("left", "left"), ("only the left side", "left"), ("right half", "right"), ("middle", "all"), ("", "all")])
def test_how_far_a_step_goes_across(tmp_path, monkeypatch, across, side):
    assert texts(tmp_path, monkeypatch, LOOKED + f"step,D1,25,{across},up\n")[1]["lips"][0]["side"] == side


def test_two_millimetres_at_a_ramp_are_level_and_said(tmp_path, monkeypatch):
    assert "C2: 2 mm counts as level" in texts(tmp_path, monkeypatch, LOOKED.replace("nothing,C2\n", "step,C2,2,whole,up\n"))[2]


def test_a_drop_beside_the_walk_is_reported_and_is_no_step(tmp_path, monkeypatch):
    code, out, text = texts(tmp_path, monkeypatch, LOOKED + "drop,D1 to D2,9 cm,,,,,right\ndrop,5 m after D3,60,,,,,left\ndrop,D3,12\n")
    assert (code, out["lips"]) == (0, [])
    assert "D1 to D2, right: 90 mm. DEEP" in text
    assert "5 m after D3, left: 60 mm\n" in text
    assert "D3, side not said: 12 mm" in text


@pytest.mark.parametrize("line", ["drop,D1", "drop,D1,?", "drop,D1,2", "drop,somewhere,90", "drop,D1,90,whole"])
def test_a_drop_that_is_not_clear_is_a_question(tmp_path, monkeypatch, line):
    assert texts(tmp_path, monkeypatch, LOOKED + line + "\n")[0] == 1


def test_a_quotation_mark_that_never_ends_is_refused(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="never closed"):
        texts(tmp_path, monkeypatch, LOOKED + 'step,D1,14,whole,up,,,,,"bump at D1\nstep,D2,30,whole,up\n')


def test_a_ramps_foot_outside_the_stretch_is_not_flush(tmp_path, monkeypatch):
    code, _, text = texts(tmp_path, monkeypatch, "checked,A to B1\nnothing,B1 to B2\nnothing,B2 to C1\nnothing,C1 to C2\nchecked,C2 to F\nnothing,E1 to E2\n")
    assert code == 1
    assert all(f"{k}: not measured" in text for k in ("B1", "C2", "E2"))


def test_a_note_that_nobody_looked_beats_a_yes_on_the_sheet(tmp_path, monkeypatch):
    path = tmp_path / "notes.csv"
    path.write_text(HEAD + "not measured,D1 to D2,,,,,,,,it was dark\n", encoding="utf-8")
    code, out, text = run(tmp_path, monkeypatch, ALL, "--notes", path)
    assert (code, "lips" in out) == (1, False)
    assert "nobody looked between 120 m and 196 m" in text


def test_a_width_at_a_ramp_or_a_door_is_not_the_walks(tmp_path, monkeypatch):
    _, out, text = texts(tmp_path, monkeypatch, LOOKED + "width,C2,,,,,3.6\nwidth,E2,,,,,3.6\nwidth,D1,,,,,2.5\nwidth,D2,2.6\n")
    assert "walk_width_m" not in out
    assert "nothing in its column" in text


def test_a_misspelt_step_is_still_a_step(tmp_path, monkeypatch):
    assert texts(tmp_path, monkeypatch, LOOSE.replace("step,20", "stpe,20"))[1]["lips"][1]["height_mm"] == 14


@pytest.mark.parametrize("path", ["", "a,b\n1,2\n", "what,where,hight\nstep,D1,4\n"])
def test_a_table_with_other_columns_is_refused(tmp_path, monkeypatch, path):
    (tmp_path / "notes.csv").write_text(path, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["survey.py", "--notes", str(tmp_path / "notes.csv"), "--out", str(tmp_path / "out")])
    with pytest.raises(SystemExit):
        survey.main()


@pytest.mark.parametrize(("where", "s"), [("20 m after C2", 76), ("C2 + 20", 76), ("C2+20m", 76), ("about 20m past C2", 76), ("3 m before d2", 193), ("D1 - 5", 115), ("D1", 120), ("d-1", 120),
                                          ("at D1", 120), ("12 steps after D1", 129), ("10 ft after D1", 123.05), ("20m after door A", 20)])
def test_places_in_words(where, s):
    letter, past = notes.spot(where, LINE)
    assert STOPS[letter] + past == pytest.approx(s, abs=.01)


def test_a_photos_own_place_is_a_place():
    lat, lon = latlon(*LINE.at(150))
    assert notes.spot(f"{lat:.6f}, {lon:.6f}", LINE)[1] == pytest.approx(150, abs=.5)


def test_notes_add_to_a_sheet_and_a_clash_is_a_question(tmp_path, monkeypatch):
    path = tmp_path / "notes.csv"
    path.write_text(HEAD + "step,D2,25,whole,up\n", encoding="utf-8")
    assert [q["height_mm"] for q in run(tmp_path, monkeypatch, {**ALL, **step(1)}, "--notes", path)[1]["lips"]] == [14, 25]
    path.write_text(HEAD + "step,B1,25,whole,down\n", encoding="utf-8")
    code, _, text = run(tmp_path, monkeypatch, ALL, "--notes", path)
    assert code == 1
    assert "ramp.B1.what: the sheet says 'flush'" in text


# ---- width and things

def test_things_leave_the_gap_that_was_measured(tmp_path, monkeypatch):
    answers = {**ALL, **WIDTHS, "thing.1.what": "trash can", "thing.1.stop": "D1", "thing.1.metres": "4", "thing.1.side": "R", "thing.1.free": "150",
               "thing.2.what": "lamp post", "thing.2.stop": "D2", "thing.2.metres": "0", "thing.2.side": "left", "thing.2.free": "1.9",
               "thing.3.what": "bench", "thing.3.stop": "D3", "thing.3.side": "left", "thing.3.free": "4 m"}
    _, out, text = run(tmp_path, monkeypatch, answers)
    assert out["walk_width_m"] == 2.7
    assert [q["kind"] for q in out["narrow"]] == ["bin", "bin"]
    right, left = (q["side_m"] for q in out["narrow"])
    assert 2.7 / 2 - (right + .275) == pytest.approx(1.5, abs=.01)          # from its near side to the left edge
    assert (left - .275) + 2.7 / 2 == pytest.approx(1.9, abs=.01)
    assert "no lamp post" in text
    assert "stands beside it" in text


def test_ranges_count_with_their_narrow_end_and_feet_are_a_question(tmp_path, monkeypatch):
    answers = {**ALL, **WIDTHS, "width.D3.width": "2.4-2.8", "width.D2-D3.width": "8.5", "thing.1.what": "bin", "thing.1.stop": "D1", "thing.1.metres": "1",
               "thing.1.side": "L", "thing.1.free": "90-150"}
    _, out, text = run(tmp_path, monkeypatch, answers)
    assert out["walk_width_m"] == 2.65                 # the middle of 2.4, 2.6, 2.7 and 2.8
    assert out["narrow"][0]["side_m"] == pytest.approx(.9 + .275 - 2.65 / 2, abs=.01)
    assert "metres or feet" in text


def test_a_narrow_spot_has_something_on_both_sides(tmp_path, monkeypatch):
    answers = {**ALL, **WIDTHS, "thing.1.what": "fence", "thing.1.stop": "D1", "thing.1.metres": "1", "thing.1.side": "L+R", "thing.1.free": "120"}
    _, out, text = run(tmp_path, monkeypatch, answers)
    assert sorted(q["side_m"] for q in out["narrow"]) == [pytest.approx(-.875, abs=.01), pytest.approx(.875, abs=.01)]
    assert "however long" in text


def test_without_three_widths_the_exam_goes_on_guessing(tmp_path, monkeypatch):
    _, out, text = run(tmp_path, monkeypatch, {**ALL, "width.D1.width": "2.7", "width.A_door.width": "0.9", "width.D2.width": "wide", "thing.1.what": "bin"})
    assert "walk_width_m" not in out
    assert "narrow" not in out
    assert "1 widths of the walk" in text


def test_centimetres_are_noticed(tmp_path, monkeypatch):
    _, out, text = run(tmp_path, monkeypatch, {**ALL, "width.C2-D1.width": "260", "width.D1.width": "270cm", "width.D2.width": "8 ft 10 in"})
    assert out["walk_width_m"] == 2.69
    assert "taken as centimetres" in text


# ---- the phone

def recording(folder: Path, name="there.zip", back=False, marks=True, spoil=None, inside="walk/", header="text") -> Path:
    """A made-up export: 1.3 m/s, places 3 m off like a phone's, 10 s of standing at each letter"""
    g, t, places, noted = random.Random(1), 0.0, [], []
    wander = [0.0, 0.0]
    for letter in sorted(STOPS, key=STOPS.get, reverse=back):
        while places and abs(places[-1][1] - STOPS[letter]) > 1.3:
            t += 1
            places.append((t, places[-1][1] + 1.3 * (-1 if back else 1)))
        for _ in range(11):
            t += 1
            places.append((t, STOPS[letter]))
        noted.append((t, letter.lower()))
    rows = []
    for when, s in places:
        x, y = LINE.at(s)
        wander = [.95 * w + g.gauss(0, .6) for w in wander]
        lat, lon = latlon(x + wander[0], y + wander[1])
        rows.append({"time": int(1.8e18 + when * 1e9), "seconds_elapsed": when, "latitude": lat, "longitude": lon, "horizontalAccuracy": 4.8})
    if spoil:
        spoil(rows)
    path = folder / name
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(inside + "Location.csv", as_csv(rows))
        z.writestr(inside + "Accelerometer.csv", "time,seconds_elapsed,x,y,z\n")
        if marks:
            z.writestr(inside + "Annotation.csv", as_csv([{"time": int(1.8e18 + when * 1e9), "seconds_elapsed": when, header: text} for when, text in noted]))
    return path


def as_csv(rows: list[dict]) -> str:
    f = io.StringIO()
    w = csv.DictWriter(f, rows[0])
    w.writeheader()
    w.writerows(rows)
    return f.getvalue()


@pytest.mark.parametrize("back", [False, True])
def test_the_letters_are_found_where_one_stood(tmp_path, back):
    walk = phone.read(recording(tmp_path, back=back, inside="" if back else "walk/", header="whatever" if back else "text"), LINE)
    found, others = phone.at_marks(walk)
    assert not others
    assert set(found) == set(STOPS)
    assert max(abs(found[k][0] - STOPS[k]) for k in STOPS) < 8
    assert phone.gaps(walk) == []


def test_damaged_places_and_silences_are_counted(tmp_path):
    def spoil(rows):
        rows[5]["latitude"] = "NaN"
        rows[6]["latitude"], rows[6]["longitude"] = 0, 0
        rows[7]["longitude"] = ""
        rows[8]["latitude"] = 48.1
        del rows[100:130]

    walk = phone.read(recording(tmp_path, spoil=spoil), LINE)
    assert any("3 of" in n and "damaged" in n for n in walk.notes)
    assert any("more than 40 m" in n for n in walk.notes)
    assert max(t for _, t in phone.gaps(walk)) == pytest.approx(31)


@pytest.mark.parametrize("make", [lambda p: p.write_bytes(b"PK no zip"), lambda p: p.write_bytes(b""), lambda p: zipfile.ZipFile(p, "w").close()])
def test_a_broken_export_says_so_and_stops_nothing(tmp_path, monkeypatch, make):
    make(tmp_path / "broken.zip")
    code, _, text = run(tmp_path, monkeypatch, ALL, "--walk", tmp_path / "broken.zip", "--walk", recording(tmp_path))
    assert code == 0
    assert "broken.zip" in text
    assert "there.zip: from 0 m to 32" in text


def test_a_ramp_somewhere_else_is_noticed(tmp_path, monkeypatch):
    def spoil(rows):
        for q in rows:                                 # the whole track 25 m further north
            q["latitude"] += 25 / 110574

    _, _, text = run(tmp_path, monkeypatch, ALL, "--walk", recording(tmp_path, spoil=spoil))
    assert "Is the ramp somewhere else?" in text


def test_damage_inside_a_zip_and_a_way_back_in_one_recording(tmp_path):
    whole = recording(tmp_path).read_bytes()
    (tmp_path / "hurt.zip").write_bytes(whole[:3000] + b"\0" * 400 + whole[3400:])
    assert any("cannot be opened" in n for n in phone.read(tmp_path / "hurt.zip", LINE).notes)
    walk = phone.read(tmp_path / "there.zip", LINE)
    walk.marks += [(walk.places[-1][0], "A")]
    found, others = phone.at_marks(walk)
    assert found["A"][0] < 10
    assert others == ["A again"]


def test_the_receivers_entries_go_along(tmp_path, monkeypatch):
    entries = {"guesses": {"gps": {"gap_seconds": {"value": [12.5]}}}}
    (tmp_path / "survey-gps.json").write_text(json.dumps(entries), encoding="utf-8")
    _, out, text = run(tmp_path, monkeypatch, ALL, "--gps", tmp_path / "survey-gps.json")
    assert out["guesses"] == entries["guesses"]
    assert "12.5" in text


@pytest.mark.parametrize("text", ["", "[]", "{}", '{"guesses": {"steps": {}}}', '{"guesses": 3}'])
def test_a_wrong_file_for_the_receiver_is_refused(tmp_path, monkeypatch, text):
    (tmp_path / "wrong.json").write_text(text, encoding="utf-8")
    with pytest.raises(SystemExit, match="gps_log"):
        run(tmp_path, monkeypatch, ALL, "--gps", tmp_path / "wrong.json")


# ---- pins

def test_pins_place_only_what_the_sheet_leaves_open(tmp_path, monkeypatch):
    lat, lon = latlon(*LINE.at(150))
    pins = tmp_path / "pins.csv"
    pins.write_text(f"name,latitude,longitude\nstep 1,{lat},{lon}\n2,{lat},{lon}\nParis,48.8566,2.3522\n,{lat},{lon}\n", encoding="utf-8")
    _, out, text = run(tmp_path, monkeypatch, {**ALL, **step(1, stop="", metres=""), **step(2, metres="60")}, "--pins", pins)
    assert [q["s"] for q in out["lips"]] == [pytest.approx(150, abs=.2), 180]
    assert "Paris" in text
    assert "the sheet is used" in text


def test_pins_out_of_google_maps_and_two_of_one_name(tmp_path):
    lat, lon = latlon(*LINE.at(150))
    path = tmp_path / "map.csv"
    path.write_text(f'WKT,name,description\n"POINT ({lon} {lat})",step 1,\n"POINT ({lon} {lat})",Step 1,again\n', encoding="utf-8")
    found, _ = phone.pins(path, LINE)
    assert list(found) == ["step.1"] or list(found) == ["step 1", "Step 1,again"]
    assert next(iter(found.values()))[0] == pytest.approx(150, abs=.5)
    with zipfile.ZipFile(tmp_path / "map.kmz", "w") as z:
        z.writestr("doc.kml", f"<kml><Placemark><name>D2</name><Point><coordinates>{lon},{lat},0</coordinates></Point></Placemark></kml>")
    assert list(phone.pins(tmp_path / "map.kmz", LINE)[0]) == ["D2"]
    path.write_text(f"step 1,{lat},{lon}\nstep 1,{lat},{lon}\n", encoding="utf-8")
    assert "two pins are called step.1" in phone.pins(path, LINE)[1][0]


def test_a_pin_nobody_uses_is_named_and_one_far_from_its_letter_asked_about(tmp_path, monkeypatch):
    lat, lon = latlon(*LINE.at(150))
    pins = tmp_path / "pins.csv"
    pins.write_text(f"big crack 25mm,{lat},{lon}\nstep 1,{lat},{lon}\n", encoding="utf-8")
    code, _, text = run(tmp_path, monkeypatch, {**ALL, **step(1, stop="D3", metres="")}, "--pins", pins)
    assert code == 1
    assert "big crack 25mm" in text
    assert "its pin is at 150 m" in text


def test_pins_come_from_kml_and_from_a_message(tmp_path):
    lat, lon = latlon(*LINE.at(56))
    kml, note = tmp_path / "a.kml", tmp_path / "b.txt"
    kml.write_text(f"<kml><Placemark><name><![CDATA[C2]]></name><Point><coordinates>{lon},{lat},0</coordinates></Point></Placemark></kml>", encoding="utf-8")
    note.write_text(f"C2: {lat:.6f}, {lon:.6f}\nhi there\n", encoding="utf-8")
    for path in (kml, note):
        assert phone.pins(path, LINE)[0]["C2"][0] == pytest.approx(56, abs=.3)


# ---- the sheet, the stops and the exam agree

def test_the_pdf_has_every_box_and_its_answers_are_read(tmp_path):
    pypdf = pytest.importorskip("pypdf")
    pdf = ROOT / "docs/survey/measuring-sheet.pdf"
    assert set(pypdf.PdfReader(pdf).get_fields()) == set(boxes.ROWS)
    writer = pypdf.PdfWriter(clone_from=pdf)
    for page in writer.pages:
        writer.update_page_form_field_values(page, {"ramp.B1.left": "14", "thing.7.what": "bin"})
    writer.write(tmp_path / "filled.pdf")
    got = survey.read_sheet(tmp_path / "filled.pdf")
    assert {k: v for k, v in got if v} == {"ramp.B1.left": "14", "thing.7.what": "bin"}


def test_the_stops_lie_where_the_survey_page_says():
    text = (ROOT / "docs/survey/README.md").read_text(encoding="utf-8")
    listed = [[c.strip() for c in row.split("|")[1:-1]] for row in text.splitlines() if row.startswith("| ") and "41.58" in row]
    assert len(listed) == len(STOPS)
    for name, _, metres, place in listed:
        assert float(metres) == STOPS[name]
        x, y = LINE.at(STOPS[name])
        lat, lon = (float(v) for v in place.split(","))
        assert math.dist((lat * 110574, lon * 83270), [v * k for v, k in zip(latlon(x, y), (110574, 83270))]) < 1.0


def test_the_exam_takes_the_file(tmp_path, monkeypatch):
    trips = pytest.importorskip("trips", reason="the trip exam is not on this branch")
    answers = {**ALL, **WIDTHS, **step(1), "thing.1.what": "bin", "thing.1.stop": "D1", "thing.1.metres": "4", "thing.1.side": "R", "thing.1.free": "150"}
    _, out, _ = run(tmp_path, monkeypatch, answers)
    for trip in trips.drawn(range(1, 4), out).values():
        assert trip["lips"] == out["lips"]
        assert trip["walk"]["width_m"] == out["walk_width_m"]
        assert out["narrow"][0] in trip["things"]
