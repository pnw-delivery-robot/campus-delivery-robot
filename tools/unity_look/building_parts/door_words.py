"""Read a door out of the words of a Street View note: what kind it is, and where on the building."""
from __future__ import annotations

import re

from building_parts.walls import CRX

BUILDING_ALIASES = [(r"\banderson\b", "Edward D. Anderson Building"), (r"\bpotter\b", "Andrey A. Potter Laboratory Building"),
                    (r"\bclo\b|classroom office", "Classroom Office Building"), (r"garage", "169th St. Parking Garage"),
                    (r"porter hall", "Gene Stratton Porter Hall"), (r"\bpowers\b", "Donald S. Powers Computer Education Building"),
                    (r"\bgyte\b", "Millard E. Gyte Science Building")]


def door_units(e: dict) -> dict:
    """How many door units, how many leaves each, what kind, from the note's kind and leaves words."""
    leaves, where = str(e.get("leaves") or "").lower(), (e.get("where") or "").lower()
    txt = (e.get("kind") or "").lower() + " | " + leaves
    out = {"units": 1, "leaves": 1, "style": "solid", "transom": False, "sidelights": 0, "paint": "door_dark", "is_door": True}
    why_not = _not_a_door(txt, where)
    if why_not:
        return dict(out, is_door=False, why_not=why_not)
    overhead = bool(re.search(r"roll-up|overhead|dock door|loading dock|loading entrance", txt))
    out["units"], out["leaves"] = _units_and_leaves(txt, leaves, where, overhead)
    if overhead:
        return dict(out, leaves=1, style="overhead", paint="door_overhead")
    if re.search(r"narrow glass (slot|pane)|glass slot", txt):
        out["style"] = "vision"
    elif re.search(r"glass|glazed", txt) and not re.search(r"without glass|no glass", txt):
        out["style"] = "glass"
    out["transom"] = bool(re.search(r"transom|top lights", txt))
    if re.search(r"side lights|sidelights|side panel|side glazing|glazed side", txt):
        out["sidelights"] = 2 if re.search(r"side lights|sidelights", txt) else 1
    if re.search(r"light coloured|light-coloured", txt):
        out["paint"] = "door_light"
    elif re.search(r"grey", txt):
        out["paint"] = "door_grey"
    return out


def _not_a_door(txt: str, where: str) -> str:
    if re.search(r"not a door|open vehicle lanes", txt):
        return "not a door: open vehicle lanes"
    if re.search(r"indoor connection|link .* joins", txt + where):
        return "not a door in this wall: a glazed link joins here"
    return ""


def _units_and_leaves(txt: str, leaves: str, where: str, overhead: bool) -> tuple[int, int]:
    if re.search(r"two double doors|2 pairs|4 leaves|about 4 leaves", txt):
        return 2, 2
    if re.search(r"\b2 doors\b|1 each \(2 doors\)", txt) or re.search(r"two doors, one either side", where):
        return 2, 1
    if overhead and re.search(r"\b2\b|two|side by side", txt + where):
        return 2, 1
    if re.search(r"\b2 dark service openings|\b2 large", txt):
        return 2, 2
    if re.search(r"double|pair|2 leaves|two glass doors|leaves: 2|^2$|at least 2|glass doors", txt) or leaves.strip() == "2":
        return 1, 2
    return 1, 1


def words_rules(e: dict, self_name: str) -> dict:
    """What a note's words say of a door's place. `rule` lists how each part was read, for the manifest."""
    side, where = (e.get("side") or "").lower(), (e.get("where") or "").lower().replace("(position left out)", "")
    txt, rule = side + " | " + where, []
    facing = _facing(e, side, where, rule)
    part = _part(side, where, rule)
    wing = re.search(CRX + r"\s+of the wing", txt)
    if wing:
        rule.append(f"'{wing.group(0)}'")
    m = re.search(r"end of the (?:" + CRX + r"\s+)?(?:north-south\s+)?wing", txt)
    if m and not part:
        part = m.group(1) or facing
        rule.append(f"'{m.group(0)}': the wing's end")
    near = next((name for rx, name in BUILDING_ALIASES if name != self_name and re.search(rx, side)), None) if "link" in side else None
    if near:
        rule.append(f"the link toward {near}")
    inner_corner = bool(re.search(r"inner corner|inside corner|in the recess between", txt))
    if inner_corner:
        rule.append("at the inner corner")
    of_doors = re.search(CRX + r"\s+of the (?:overhead |other )?doors", where)
    pos = _position(where, facing or "", part)
    return {"facing": facing, "part": part, "near": near, "pos": pos or MIDDLE, "words_had_place": pos is not None,
            "inner_corner": inner_corner, "wing_of": wing.group(1) if wing else None,
            "upper": bool(re.search(r"upper level|outside steel stair", txt)),
            "canopy": "porch" if "porch" in txt else "canopy" if "canopy" in txt else None, "rule": rule,
            "open_floor": bool(re.search(r"open floor|covered floor|(?:end|back wall|end wall) of the walkway", where)),
            "of_doors": of_doors.group(1) if of_doors else None, "piers": bool(re.search(r"\bpiers?\b", where)),
            "back_wall": "back wall" in where}


def _facing(e: dict, side: str, where: str, rule: list) -> str | None:
    m = (re.search(r"facing\s+" + CRX, where) or re.search(CRX + r"-facing wall", where)
         or re.search(r"on the\s+" + CRX + r"\s+side", where))
    if m:
        rule.append(f"faces {m.group(1)} ('{m.group(0)}')")
        return m.group(1)
    m = (re.search(CRX + r"\s+face", side) or re.match(r"\s*" + CRX + r"\s+(?:end|side)\b", side) or re.match(r"\s*" + CRX, side)
         or re.search(CRX, side))
    if m:
        rule.append(f"faces {m.group(1)} (side '{e.get('side')}')")
    return m.group(1) if m else None


def _part(side: str, where: str, rule: list) -> str | None:
    m = re.search(CRX + r"\s+(?:part|half)\b", side)
    if m:
        rule.append(f"the {m.group(0)}")
        return m.group(1)
    m = (re.match(r"\s*" + CRX + r"\s+end\b", side) or re.search(CRX + r"\s+end wall", where)
         or re.search(r"(?:one|first) bay in from the\s+" + CRX, where))
    if m:
        rule.append(f"'{m.group(0)}': the wall furthest {m.group(1)}")
    return m.group(1) if m else None


# ---- where along the wall: (what kind of place, which way, how far or how many) ----------------------------------------

Place = tuple[str, "str | None", "float | None"]
MIDDLE: Place = ("middle", None, 0.5)
LAST_WORD = [(r"more easterly", ("frac_toward", "east", 0.88)), (r"more westerly", ("frac_toward", "east", 0.62))]
COUNTED = [(r"between the first and the second bay counted from the\s+" + CRX + r"\s+end", "bay_boundary", 1),
           (r"a third of the way from the\s+" + CRX, "frac_from", 1.0 / 3.0)]
NEAR_AN_END = re.compile(
    r"(?:right|left)?\s*\(?" + CRX + r"\)?\s+end\b|close to the\s+" + CRX + r"|beside the\s+" + CRX + r"|at the\s+" + CRX
    + r"\s+corner|" + CRX + r"\s+corner\b|near the\s+" + CRX + r"\s+end|end of the\s+" + CRX)


def _position(where: str, facing: str, part: str | None) -> Place | None:
    """The first reading that fits, the most exact words first; None when the words name no place."""
    for rx, place in LAST_WORD:
        if re.search(rx, where):
            return place
    for rx, kind, value in COUNTED:
        m = re.search(rx, where)
        if m:
            return kind, m.group(1), value
    return _bay(where) or _around_the_middle(where) or _at_a_corner(where, facing) or _at_an_end(where, facing) or _in_a_part(where, part)


def _bay(where: str) -> Place | None:
    m = re.search(r"(?:one|first) bay in from the\s+" + CRX + r"|" + CRX + r"most bay|first bay", where)
    if not m:
        return None
    end = m if any(m.groups()) else re.search(r"\b" + CRX + r"\s+end\b|open\s+" + CRX + r"\s+end", where)
    return ("bay_from", end.group(1) or end.group(2), 1) if end else MIDDLE


def _around_the_middle(where: str) -> Place | None:
    m = re.search(r"a little\s+" + CRX + r"(?:-" + CRX + r")?\s+of the (?:middle|camera)", where)
    if m:
        return "frac_toward", m.group(1), 0.6
    if re.search(r"\b(?:about the |the )?middle\b|\bcentre\b|middle part", where) and "end of the middle" not in where:
        return MIDDLE
    m = re.search(r"toward the\s+" + CRX + r"\s+end", where)
    return ("frac_toward", m.group(1), 0.8) if m else None


def _at_a_corner(where: str, facing: str) -> Place | None:
    m = (re.search(r"(?:base of the|corner area|corner of the)\s*" + CRX + r"[- ](?:stair tower|corner)?", where)
         or re.search(CRX + r"\s+(?:stair tower|corner area)", where))
    along = [c for c in m.group(1).split("-") if c and c != facing.split("-")[0]] if m else []
    return ("end", along[0], None) if along else None


def _at_an_end(where: str, facing: str) -> Place | None:
    m = NEAR_AN_END.search(where)
    if not m:
        return None
    ways = next(g for g in m.groups() if g).split("-")
    return "end", ways[-1] if ways[0] == facing else ways[0], None


def _in_a_part(where: str, part: str | None) -> Place | None:
    m = re.search(r"\b" + CRX + r"\s+(?:half|part)\b", where)
    if m:
        return "frac_toward", m.group(1), 0.75
    if part in ("north", "south", "east", "west"):
        return "part", part, None
    return ("inner_corner", None, None) if re.search(r"inner corner|inside corner|recess between", where) else None
