"""What one wall of one building is made of and which windows it has, from its style and the survey."""
from __future__ import annotations

import hashlib
import json

from building_parts.notes import survey_overrides
from building_parts.styles import STYLES

ROOF_DEFAULTS = ["roof_membrane", "roof_gravel", "roof_membrane", "roof_membrane_dark"]


def resolve_style(name: str, notes: dict) -> dict:
    st = json.loads(json.dumps(STYLES[name]))           # deep copy
    if not st.get("roof"):
        k = int(hashlib.md5(name.encode()).hexdigest(), 16) % len(ROOF_DEFAULTS)
        st["roof"] = ROOF_DEFAULTS[k]
        st["roof_src"] = "default, not seen (no note on any roof): picked per building so neighbours differ"
    else:
        st["roof_src"] = "chosen for the kind of building (not seen)"
    info = notes["info"].get(name, {})
    st.setdefault("src", {})
    if info.get("levels") and not st.get("levels"):
        st["levels"] = int(info["levels"])
    st["survey"] = survey_overrides(notes["survey"].get(name))
    for e in notes["survey"].get(name) or []:
        if e.get("storeys"):
            st["levels"] = e["storeys"]
            st["src"]["levels"] = st["src"].get("levels", "") + f" | {e['file']}: {e['storeys']} storeys"
    for side, o in st["survey"].items():
        sd = (st.get("sides") or {}).get(side)
        if o.get("material") and not sd:
            st.setdefault("sides", {}).setdefault(side, {})["wall"] = o["material"]
            st["src"][f"wall_{side}"] = f"{o['src']}: materials words name {o['material']}"
    return st


def wall_spec(st: dict, side: str, storey: int):
    sv = (st.get("survey") or {}).get(side, {})
    nn = sv.get("none") or set()
    if storey in nn or "all" in nn or (storey > 0 and "upper" in nn):
        return dict(kind="none", why=f"{sv['src']}: no windows")
    sd = (st.get("sides") or {}).get(side, {})
    for src in (sd, st):
        if storey == 0 and src.get("ground") is not None:
            return src["ground"]
        if storey > 0 and src.get("upper") is not None:
            u = src["upper"]
            if isinstance(u, dict) and "kind" not in u:
                key = str(storey)
                if key in u:
                    return u[key]
                if storey in u:
                    return u[storey]
                continue
            return u
        if src.get("win") is not None:
            return src["win"]
    return dict(kind="punched")


def wall_material(st: dict, side: str, storey: int, z: float):
    sd = (st.get("sides") or {}).get(side, {})
    for zs in (sd.get("zones") or []) + (st.get("zones") or []):
        if zs[0] == "below" and z < zs[1]:
            return zs[2]
        if zs[0] == "above" and z >= zs[1]:
            return zs[2]
        if isinstance(zs[0], int) and zs[0] == storey:
            return zs[1]
    return base_material(st, side)


def base_material(st: dict, side: str) -> str:
    """The wall material of a side, whatever its zones say."""
    return (st.get("sides") or {}).get(side, {}).get("wall") or st["wall"]
