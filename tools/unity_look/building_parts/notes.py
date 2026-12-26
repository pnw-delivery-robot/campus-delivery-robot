"""Read our notes on the buildings (worlds_src/), and the per-wall counts of the facades surveys."""
from __future__ import annotations

import glob
import re
import sys
from pathlib import Path

import yaml
from building_parts.walls import CRX

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "worlds_src"


def load_notes() -> dict:
    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    info = dict(extra.get("building_info") or {})
    for b in extra.get("buildings") or []:
        info.setdefault(b["name"], {}).update({k: v for k, v in b.items() if k != "pts"})
    survey = {}
    files = sorted(glob.glob(str(SRC / "street_view" / "facades_*.yaml")))
    for f in files:
        if f.endswith("facades_2026-12-08.yaml"):
            continue                                  # words only, no per-wall counts (already in STYLES)
        try:
            d = yaml.safe_load(Path(f).read_text()) or {}
        except (OSError, yaml.YAMLError) as ex:       # a file being written right now: skip it this run
            print(f"note: could not read {f}: {ex}", file=sys.stderr)
            continue
        for b in survey_buildings(d):
            survey.setdefault(b["name"], []).append(dict(b, file=str(Path(f).relative_to(ROOT))))
    return {"info": info, "survey": survey, "survey_files": [str(Path(f).relative_to(ROOT)) for f in files]}


def survey_buildings(d) -> list:
    """Per-wall entries of a facades survey file, in whatever of a few shapes it has: [{name, walls: [{...}]}]."""
    bl = d.get("buildings") if isinstance(d, dict) else d
    out = []
    if isinstance(bl, dict):
        bl = [dict(v, name=k) if isinstance(v, dict) else {"name": k} for k, v in bl.items()]
    for b in bl or []:
        if not isinstance(b, dict) or not b.get("name"):
            continue
        walls = b.get("walls") or b.get("facades") or b.get("sides") or []
        if isinstance(walls, dict):
            walls = [dict(v, side=k) if isinstance(v, dict) else {"side": k} for k, v in walls.items()]
        out.append({"name": b["name"], "walls": [w for w in walls if isinstance(w, dict)], "building": b,
                    "storeys": _int_or_none(b.get("storeys"))})
    return out


def _int_or_none(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return int(round(v))
    if isinstance(v, str):
        m = re.search(r"\d+", v)
        if m and not re.search(r"\bnot\b|unclear|unknown", v):
            return int(m.group())
    return None


STOREY_WORDS = [(r"^\s*(?:all|each of|ground to)", "all"), (r"upper|above", "upper"), (r"^\s*ground", 0),
                (r"first floor", 1), (r"second floor", 2), (r"third floor", 3)]


def bays_words(v):
    """(n, exact) from a survey's bays words: 'about 5 in view' -> (5, False): at least 5; '11' -> (11, True);
    'none'/'0' -> (0, True); unreadable -> None."""
    if v is None:
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return int(v), True
    t = str(v).lower()
    if re.match(r"\s*(none|0\b|no )", t):
        return 0, True
    m = re.search(r"\d+", t)
    if not m:
        return None
    exact = not re.search(r"about|in view|hidden|cut|at least|or \d|part|left|right|\bper\b|each|groups?|columns?|fields?", t)
    return int(m.group()), exact


MAT_WORDS = [(r"buff|tan brick", "brick_buff"), (r"dark brown brick|dark red-brown brick", "brick_dark_brown"),
             (r"brick", "brick_red_brown"), (r"aluminium composite|silver", "metal_panel_silver"),
             (r"precast|exposed aggregate|cream concrete|pale concrete", "precast_cream"),
             (r"siding", "siding_tan"), (r"ribbed metal|metal siding|metal sheeting", "metal_ribbed_tan"),
             (r"concrete", "concrete_light")]


def survey_overrides(entries: list) -> dict:
    """Per side, from facades survey files: {side: {"bays": {storey: (n, exact)}, "none": {storey}, "material": mat or None,
    "words": [...], "roof_edge": words, "src": file}}. storey keys: 0, 1, 2, "upper", "all"."""
    out = {}
    for e in entries or []:
        for w in e["walls"]:
            m = re.match(r"\s*" + CRX, str(w.get("side") or w.get("wall") or w.get("face") or "").lower())
            if not m or "-" in m.group(1):
                continue
            o = out.setdefault(m.group(1), {"bays": {}, "none": set(), "src": e["file"], "words": [], "material": None})
            for win in w.get("windows") or []:
                if isinstance(win, dict):
                    _read_windows(o, win)
            o["material"] = _material(str(w.get("materials") or w.get("material") or "").lower())
            if isinstance(w.get("roof_edge"), str):
                o["roof_edge"] = w["roof_edge"]
    return out


def _read_windows(o: dict, win: dict) -> None:
    lab = str(win.get("storey", "all")).lower()
    key = next((k for rx, k in STOREY_WORDS if re.search(rx, lab)), None)
    if key is None:
        return
    kind, bays = str(win.get("kind") or "").lower(), bays_words(win.get("bays"))
    if kind.startswith("none") or (bays and bays[0] == 0):
        o["none"].add(key)
    elif bays:
        o["bays"][key] = bays
    o["words"].append(f"{lab}: {win.get('bays')} ({kind[:40]})")


def _material(words: str) -> str | None:
    """The one wall material the words name, or None when they name several."""
    named = {material for rx, material in MAT_WORDS if re.search(rx, words)}
    if len(named) > 1:
        named.discard("concrete_light")
    return named.pop() if len(named) == 1 else None
