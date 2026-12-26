"""Put each door on a wall: at its written position, or where the words of a Street View note say.

Words are read by door_words.py. Here they pick a wall (_choose_wall), a place along it (_place_along) and the nearest
free spot to that place (_fit); every record says how it got there ("placement")."""
from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

import numpy as np
import unity_export as ue
from building_parts.defaults import D
from building_parts.door_words import door_units, words_rules
from building_parts.site import ROOF_T, Building
from building_parts.walls import COMPASS, CRX, OPPOSITE, Wall, end_of, out_toward, reflex_end


class NotPlacedError(Exception):
    """A door the sources name that is not drawn, with the reason for the manifest."""


@dataclass
class Want:
    """A door from words, on its way to a place."""
    entrance: dict              # the note's entry
    units: dict                 # door_words.door_units
    rules: dict                 # door_words.words_rules
    source: str
    name: str
    unit_w: float
    unit_h: float
    sill: float

    @property
    def width(self) -> float:
        return self.units["units"] * self.unit_w + (self.units["units"] - 1) * D("door_gap_m")


def unit_size(u: dict) -> tuple:
    if u["style"] == "overhead":
        return D("overhead_w_m"), D("overhead_h_m")
    w = D("door_double_w_m") if u["leaves"] == 2 else D("door_single_w_m")
    w += u["sidelights"] * D("door_sidelight_m")
    h = D("door_h_m") + (D("door_transom_m") if u["transom"] else 0.0)
    return w + 2 * D("frame_w_m"), h + D("frame_w_m")


def place_doors(b: Building) -> tuple[list, list]:
    """(the doors of one building, those not placed with the reason): written positions first, then the notes' words."""
    placed, missing = [], []
    wanted = [(d["name"], partial(_at_position, b, d)) for d in b.plan["man"]["doors"]]
    wanted += [(f"{e['side']} | {e['where']}", partial(_from_words, b, i, e, placed)) for i, e in enumerate(b.plan["man"]["entrances_noted"])]
    for name, place in wanted:
        doors, why_not = _try(place)
        placed += doors
        if why_not:
            missing.append({"building_id": b.id, "name": name, "reason": why_not})
    return placed, missing


def _try(place: Callable[[], list]) -> tuple[list, str]:
    try:
        return place(), ""
    except NotPlacedError as why:
        return [], str(why)


def _record(b: Building, w: Wall, s0: float, z0: float, size: tuple, **more) -> dict:
    slug = re.sub(r"[^a-z0-9]+", "_", more["name"].lower()).strip("_")
    unit = more.pop("unit", None)
    s1 = s0 + size[0]
    return {"id": f"door_{b.id}_{slug}" + (f"_{'abcd'[unit]}" if unit is not None else ""), "building_id": b.id, "wall": w,
            "s": (s0 + s1) / 2, "s0": s0, "s1": s1, "z0": z0, "z1": z0 + size[1], "approximate": True,
            "frame": b.style.get("frame", "dark"), **more}


def _at_position(b: Building, d: dict) -> list:
    u = dict(door_units({"kind": d["kind"], "leaves": "", "where": ""}), units=1)
    if u["style"] == "overhead":
        u["style"] = "solid"
    best = None
    for w in b.ground_walls:
        dist, s, _ = ue.seg_dist(w.a, w.b, (d["e"], d["n"]))
        if dist < 0.01 and out_toward(w.n_out, (d["normal_e"], d["normal_n"])) > 0.9:
            best = (w, s)
    if not best:
        raise NotPlacedError("no ground-floor wall at the truth layer's door position")
    w, s = best
    door = _record(b, w, s - d["width_m"] / 2, b.floor_u, (d["width_m"], d["height_m"]), units=u, name=d["name"], source=d["source"],
                   placement="the truth layer's opening (position from the details file)", shift=0.0, canopy=None, **{"from": "position"})
    door["s1"] = s + d["width_m"] / 2
    door["s"] = (door["s0"] + door["s1"]) / 2
    return [door]


def _from_words(b: Building, i: int, e: dict, placed: list) -> list:
    """Put one Street View entrance on the measured wall its words describe: one record per door unit."""
    u, r = door_units(e), words_rules(e, b.plan["name"])
    if not u["is_door"]:
        raise NotPlacedError(u["why_not"])
    if not r["facing"]:
        raise NotPlacedError("the words name no side of the building")
    facing = re.match(r"\s*" + CRX, (e.get("side") or "").lower())
    unit_w, unit_h = unit_size(u)
    sill = b.storeys[1][0] if r["upper"] and len(b.storeys) > 1 else b.floor_u
    want = Want(e, u, r, f"{e['source_file']}: {e['side']} | {e['where']} | {e['kind']}",
                f"sv{i:02d}_{(facing.group(1) if facing else 'x').replace('-', '')}", unit_w, unit_h, sill)
    if sill + unit_h + 0.15 > b.h - ROOF_T:
        raise NotPlacedError("the building is too low for this door under its roof")

    w, why = _choose_wall(b, want, _candidates(b, want))
    lo, hi = w.plain(0.15)
    plat = b.site.platform_at(w)
    if plat and r.get("back_wall") and plat[1] - plat[0] > want.width + 0.3:
        lo, hi = max(lo, plat[0] + 0.15), min(hi, plat[1] - 0.15)
        why += "; 'the back wall': the stretch behind the generator's loading platform"
    s_want, how = _place_along(b, want, w, lo, hi, placed)
    _merge_with_position(want, w, s_want, placed)
    s = _fit(b, want, w, lo, hi, s_want, placed)
    extra = ""
    if plat and plat[0] - 0.05 <= s <= plat[1] + 0.05 and plat[2] > sill + 0.3:
        sill, extra = plat[2], "; sill on the generator's loading platform"
    shift = abs(s - s_want)
    placement = f"{why}; {how}" + (f"; moved {shift:.2f} m to fit" if shift > 0.01 else "") + extra
    x0 = s - want.width / 2
    return [_record(b, w, x0 + k * (unit_w + D("door_gap_m")), sill, (unit_w, unit_h), units=u, name=want.name, source=want.source,
                    placement=placement, shift=shift, canopy=r["canopy"], unit=k if u["units"] > 1 else None, **{"from": "words"})
            for k in range(u["units"])]


# ---- which wall --------------------------------------------------------------------------------------------------

def _candidates(b: Building, want: Want) -> list:
    """The walls that face the stated way, are long enough and stand free. Clears the open-floor rule when none is beside it."""
    r = want.rules
    fv, cos_lim = COMPASS[r["facing"]], 0.60 if "-" in r["facing"] else 0.80
    top = want.sill + want.unit_h
    walls = [w for w in b.walls if w.z0 <= want.sill + 0.01 and w.z1 >= top + 0.1] if r["upper"] else b.ground_walls
    opens = [[(q["e"], q["n"]) for q in o["outline"]] for o in b.plan["man"]["open_ground_floor"]]
    fit, by_open_floor = [], []
    for w in walls:
        if out_toward(w.n_out, fv) < cos_lim or w.inner is None:
            continue
        lo, hi = w.plain(0.15)
        mx, my = w.mid()
        ox, oy = mx + 0.2 * w.n_out[0], my + 0.2 * w.n_out[1]
        if hi - lo < want.width or b.buried(ox, oy, want.sill + 1.0):
            continue
        fit.append(w)
        if any(ue.point_in_ring(ox, oy, o) for o in opens):
            by_open_floor.append(w)
    if not fit:
        raise NotPlacedError(f"no plain wall facing {r['facing']} long enough for {want.width:.2f} m of door")
    if r["open_floor"] and opens:
        if by_open_floor:
            return by_open_floor
        want.rules = dict(r, open_floor=False)
    return fit


def _choose_wall(b: Building, want: Want, cands: list) -> tuple[Wall, str]:
    r = want.rules
    found = None
    if r["near"]:
        found = _nearest_to(b, r, cands)
    elif r["wing_of"]:
        found = _beside_the_wing(b, r, cands)
    elif r["part"] and r["part"] in COMPASS:
        proj = [out_toward(w.mid(), COMPASS[r["part"]]) for w in cands]
        if max(proj) - min(proj) > 2.0:
            found = cands[int(np.argmax(proj))], f"the {r['facing']}-facing wall furthest {r['part']}"
    elif "-" in r["facing"]:
        found = max(cands, key=lambda w: out_toward(w.mid(), COMPASS[r["facing"]])), f"the wall furthest {r['facing']} that faces that way"
    if found is None:
        longest = max(cands, key=lambda w: w.L)
        found = longest, f"the longest {r['facing']}-facing wall ({longest.L:.1f} m)"
    return found[0], found[1] + (" beside the open floor" if r["open_floor"] else "")


def _nearest_to(b: Building, r: dict, cands: list) -> tuple:
    ring = next(q for q in b.site.plans if q["name"] == r["near"])["regions"][-1].loops()[0]
    edges = list(zip(ring, ring[1:] + ring[:1], strict=True))
    return (min(cands, key=lambda w: min(ue.seg_dist(p, q, w.mid())[0] for p, q in edges)),
            f"the {r['facing']}-facing wall nearest {r['near']}")


def _beside_the_wing(b: Building, r: dict, cands: list) -> tuple | None:
    """'west of the wing': the wing is the wall furthest out that way; the door is on a wall set back beside it."""
    fv, dv = COMPASS[r["facing"]], COMPASS[r["wing_of"]]
    cos_lim = 0.60 if "-" in r["facing"] else 0.80
    wing = max((w for w in b.ground_walls if out_toward(w.n_out, fv) >= cos_lim), key=lambda w: out_toward(w.mid(), fv))
    wm = wing.mid()

    def beside(w: Wall) -> float:
        return (w.mid()[0] - wm[0]) * dv[0] + (w.mid()[1] - wm[1]) * dv[1]
    side = [w for w in cands if w is not wing and beside(w) > 0]
    if not side:
        return None
    least_out = min(out_toward(w.mid(), fv) for w in side)          # the bar's side: the walls least far out
    side = [w for w in side if out_toward(w.mid(), fv) <= least_out + 6.0]
    if r["inner_corner"]:
        corner = [w for w in side if w.L >= 4.0 and (reflex_end(b.ground_walls, w, "a") or reflex_end(b.ground_walls, w, "b"))]
        if corner:
            return min(corner, key=beside), f"the {r['facing']}-facing wall {r['wing_of']} of the wing nearest it with an inner corner"
    return max(side, key=lambda w: w.L), f"the longest {r['facing']}-facing wall {r['wing_of']} of the wing"


# ---- where along it ----------------------------------------------------------------------------------------------

def _place_along(b: Building, want: Want, w: Wall, lo: float, hi: float, placed: list) -> tuple[float, str]:
    """(metres along the wall of the door's middle, how that was read from the words)."""
    r = want.rules
    kind, dname, _ = r["pos"]
    middle = (lo + hi) / 2
    beside = (_by_the_corner(b, want, w, lo, hi) if r["inner_corner"] or kind == "inner_corner" else None) or _next_to_doors(want, w, placed)
    if beside:
        return beside
    if kind == "middle":
        return middle, "the middle of the wall" if r["words_had_place"] else "the words give no place along the wall: its middle (default)"
    if kind == "inner_corner":
        return middle, "the middle of the wall"
    end = end_of(w, dname) if dname else None
    return _from_end(b, want, w, lo, hi, end) if end else (middle, f"'{dname}' runs across this wall: its middle")


def _by_the_corner(b: Building, want: Want, w: Wall, lo: float, hi: float) -> tuple[float, str] | None:
    ends = [end for end in ("a", "b") if reflex_end(b.ground_walls, w, end)]
    if not ends:
        return None
    end, wing = ends[0], want.rules["wing_of"]
    if len(ends) == 2 and wing:
        end = end_of(w, OPPOSITE[wing]) or end
    uw, off, half = want.unit_w, D("door_end_offset_m"), want.width / 2
    return lo + uw + off + half if end == "a" else hi - uw - off - half, "at the inner corner of the wall: one door width + 0.3 m from it"


def _next_to_doors(want: Want, w: Wall, placed: list) -> tuple[float, str] | None:
    side = want.rules["of_doors"]
    mine, end = [q for q in placed if q["wall"] is w], end_of(w, side) if side else None
    if not mine or not end:
        return None
    edge, way = (max(q["s1"] for q in mine), 1) if end == "b" else (min(q["s0"] for q in mine), -1)
    return edge + (D("door_gap_m") + want.width / 2) * way, f"next to the doors already placed, on their {side} side"


def _from_end(b: Building, want: Want, w: Wall, lo: float, hi: float, end: str) -> tuple[float, str]:
    kind, dname, val = want.rules["pos"]
    uw, off, bay = want.unit_w, D("door_end_offset_m"), b.bay_width(w)
    k = int(val or 1)

    def in_from_end(dist: float) -> float:
        return lo + dist if end == "a" else hi - dist
    if kind == "bay_from" or (kind == "end" and want.rules["piers"]):
        piers = [c for c in b.site.column_lines(b.id, w) if lo <= c <= hi]
        if len(piers) >= k + 1:
            seq = piers if end == "a" else piers[::-1]
            return (seq[k - 1] + seq[k]) / 2, f"bay {k} from the {dname} end, between the generator's piers"
        return in_from_end(bay * (k - 0.5) + D("end_margin_m")), f"bay {k} from the {dname} end (bay {bay:.2f} m)"
    if kind == "end":
        return (in_from_end(uw + off + want.width / 2),
                f"the {dname} end: {uw:.2f} m (one door width) + {off} m from the corner to the near jamb")
    if kind == "part":
        return in_from_end((hi - lo) * 0.25), f"the {dname} part of the wall (a quarter in from its {dname} end)"
    if kind == "frac_toward":
        return lo + (hi - lo) * (val if end == "b" else 1 - val), f"{val:.2f} of the way toward the {dname} end"
    if kind == "frac_from":
        return in_from_end((hi - lo) * val), f"a third of the way from the {dname} end"
    return in_from_end(bay * k + D("end_margin_m")), f"the pier {k} bay from the {dname} end (bay {bay:.2f} m)"      # bay_boundary


# ---- beside the others -------------------------------------------------------------------------------------------

def _merge_with_position(want: Want, w: Wall, s: float, placed: list) -> None:
    """The same door as one placed from a written position? Then that one takes this note's source, and this one is not drawn."""
    e, u = want.entrance, want.units
    for q in placed:
        if q["from"] != "position":
            continue
        same_tag = len(q["name"]) <= 4 and re.search(r"\b" + re.escape(q["name"]) + r"\b", (e.get("kind", "") + " " + e.get("where", "")))
        if not same_tag and not (q["wall"] is w and math.dist(w.at(s), w.at(q["s"])) < 6.0):
            continue
        q["source"] += f" | the same door in the Street View notes: {want.source}"
        if u["style"] in ("glass", "vision") and q["units"]["style"] == "solid":
            q["units"] = dict(q["units"], style=u["style"])
            q["placement"] += f"; look from the Street View words ({u['style']})"
        raise NotPlacedError(f"the same door as '{q['name']}' (placed from the details file's position; "
                             + ("its sign is in the words)" if same_tag else "within 6 m on the same wall)"))


def _without(free: list, b0: float, b1: float) -> list:
    """The free stretches less the one from b0 to b1."""
    out = []
    for f0, f1 in free:
        if b1 <= f0 or b0 >= f1:
            out.append((f0, f1))
            continue
        if b0 > f0:
            out.append((f0, b0))
        if b1 < f1:
            out.append((b1, f1))
    return out


def _fit(b: Building, want: Want, w: Wall, lo: float, hi: float, s: float, placed: list) -> float:
    """The free spot on the plain wall nearest to s, clear of the doors already there and of abutting buildings."""
    half = want.width / 2
    free = [(lo + half, hi - half)]
    for q in placed:
        if q["wall"] is w:
            free = _without(free, q["s0"] - D("door_gap_m") - half, q["s1"] + D("door_gap_m") + half)
    for x in np.arange(lo, hi + 1e-9, 0.25):
        if b.buried(*w.before(x, 0.3), want.sill + 1.0):
            free = _without(free, x - 0.25 - half, x + 0.25 + half)
    free = [f for f in free if f[1] >= f[0] - 1e-9]
    if not free:
        raise NotPlacedError("no room left on the wall beside the other doors")
    return min((min(max(s, f0), f1) for f0, f1 in free), key=lambda x: abs(x - s))
