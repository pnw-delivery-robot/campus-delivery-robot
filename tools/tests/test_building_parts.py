"""The parts of the buildings layer (tools/unity_look/building_parts/) that can be checked without a generated campus."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TOOLS), str(TOOLS / "unity_look")]

from building_parts.door_words import door_units, words_rules  # noqa: E402 - after the path
from building_parts.notes import bays_words, survey_overrides  # noqa: E402 - after the path


@pytest.mark.parametrize(("kind", "leaves", "units", "of", "style"), [
    ("glass double door", "2", 1, 2, "glass"),
    ("two double doors, glazed", "", 2, 2, "glass"),
    ("grey steel door without glass", "1", 1, 1, "solid"),
    ("roll-up doors", "2 side by side", 2, 1, "overhead"),
    ("door with a narrow glass slot", "1", 1, 1, "vision"),
])
def test_door_units(kind: str, leaves: str, units: int, of: int, style: str) -> None:
    read = door_units({"kind": kind, "leaves": leaves, "where": ""})
    assert (read["units"], read["leaves"], read["style"]) == (units, of, style)


def test_open_vehicle_lanes_are_no_door() -> None:
    read = door_units({"kind": "open vehicle lanes", "leaves": "", "where": ""})
    assert not read["is_door"]
    assert "vehicle lanes" in read["why_not"]


@pytest.mark.parametrize(("where", "place"), [
    ("middle of the wall", ("middle", None, 0.5)),
    ("a little east of the middle", ("frac_toward", "east", 0.6)),
    ("one bay in from the west end", ("bay_from", "west", 1)),
    ("close to the east corner", ("end", "east", None)),
    ("the more easterly of two, middle of the wall", ("frac_toward", "east", 0.88)),
])
def test_place_along_the_wall(where: str, place: tuple) -> None:
    read = words_rules({"side": "south", "where": where}, "")
    assert read["facing"] == "south"
    assert read["pos"] == place
    assert read["words_had_place"]


def test_words_without_a_place_say_so() -> None:
    read = words_rules({"side": "north", "where": "under a canopy"}, "")
    assert read["pos"] == ("middle", None, 0.5)
    assert not read["words_had_place"]
    assert read["canopy"] == "canopy"


@pytest.mark.parametrize(("words", "read"), [("11", (11, True)), ("about 5 in view", (5, False)), ("none", (0, True)), ("unclear", None), (4, (4, True))])
def test_bays_words(words: str | int, read: tuple | None) -> None:
    assert bays_words(words) == read


def test_survey_keeps_a_material_only_when_the_words_name_one() -> None:
    def survey(materials: str) -> dict:
        wall = {"side": "south face", "materials": materials, "windows": [{"storey": "upper floors", "bays": 7}, {"storey": "ground", "bays": "none"}]}
        return survey_overrides([{"walls": [wall], "file": "a.yaml"}])["south"]
    assert survey("red brick")["material"] == "brick_red_brown"
    assert survey("brick and siding")["material"] is None
    assert survey("red brick")["bays"] == {"upper": (7, True)}
    assert survey("red brick")["none"] == {0}
