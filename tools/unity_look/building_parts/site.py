"""All the buildings of the campus together, and one building being drawn."""
from __future__ import annotations

import json
import re
from pathlib import Path

import unity_export as ue
from building_parts.defaults import D
from building_parts.materials import Materials
from building_parts.mesh import Mesh
from building_parts.notes import load_notes
from building_parts.plans import building_plans
from building_parts.style import resolve_style
from building_parts.walls import Wall

WALL_T = ue.WALL_T                             # 0.30 m, as the truth layer
ROOF_T = ue.ROOF_T                             # 0.30 m


class Site:
    def __init__(self, truth_dir: Path, work: Path, quick: bool = False):
        self.truth = json.loads((truth_dir / "campus_manifest.json").read_text())
        self.plans, self.structures = building_plans(work, self.truth)
        self.notes = load_notes()
        self.mats = Materials(quick)
        self.columns = {p["id"]: [s for s in p["solid"] if re.fullmatch(r"col\d+", s.name)] for p in self.plans}

    def buried(self, bid, x, y, z) -> bool:
        """Is (x, y, z) inside another building's storey outline (an abutting building)?"""
        for p in self.plans:
            if p["id"] == bid:
                continue
            for k, reg in enumerate(p["regions"]):
                if p["zb"][k] - 1e-6 <= z <= p["zb"][k + 1] + 1e-6 and reg.contains(x, y):
                    return True
        return False

    def mat(self, name, tint=None):
        if tint and any(abs(t - 1) > 1e-6 for t in tint):
            return self.mats.get(f"{name}@{tint[0]:.3f},{tint[1]:.3f},{tint[2]:.3f}")
        return self.mats.get(name)

    def column_lines(self, bid: str, w: Wall, behind: float = -9.0, before: float = 9.0) -> list:
        """Along-wall positions of the generator's columns and piers standing in front of (or just behind) this wall."""
        places = (w.place((c.T[0, 3], c.T[1, 3])) for c in self.columns.get(bid, []))
        return sorted(s for s, out in places if behind < out < before and 0.0 <= s <= w.L)

    def platform_at(self, w: Wall) -> tuple | None:
        """A generator platform standing against this wall: (s_lo, s_hi, top_u) or None."""
        for sh in self.structures:
            if not sh.name.startswith("plat") or sh.geom["type"] != "box":
                continue
            (cx, cy, cz), (sx, sy, sz) = sh.T[:3, 3], sh.geom["size"]
            ss, outs = zip(*[w.place((cx + a * sx / 2, cy + b * sy / 2)) for a in (-1, 1) for b in (-1, 1)], strict=True)
            if min(outs) < 0.6 and max(outs) > 0.3 and max(ss) > 0 and min(ss) < w.L:
                return (max(0.0, min(ss)), min(w.L, max(ss)), cz + sz / 2)
        return None


class Building:
    """One building being drawn: its plan, its style, its walls, and what was counted on the way for the manifest."""

    def __init__(self, site: Site, plan: dict):
        self.site, self.plan = site, plan
        self.id, self.floor_u, self.h, self.regions, self.zb = plan["id"], plan["floor_u"], plan["h"], plan["regions"], plan["zb"]
        self.style = resolve_style(plan["name"], site.notes)
        self.parapet = self.style.get("parapet") or (D("parapet_m") if self.h > 6.0 else D("parapet_low_m"))
        self.roof_top = self.h - self.parapet
        self.storeys = self._storeys()
        self.tint = tuple(self.style.get("tint") or (1, 1, 1))
        self.blocks = self._walls()
        self.doors: list = []
        self.windows = self.walls_counted = self.walls_default = 0
        self.defaults: set = set()
        # by kind of surface: the wall itself, what stands out of it (looks only), and the slabs
        self.shell, self.trim, self.roof, self.floor = Mesh(), Mesh(), Mesh(), Mesh()

    def _storeys(self) -> list:
        levels = max(1, int(self.style.get("levels") or 1))
        if len(self.zb) > 2:
            b = [self.floor_u, self.zb[1] + WALL_T]
            n = max(1, levels - 1)
            step = (self.roof_top - b[1]) / n
            b += [b[1] + step * (i + 1) for i in range(n)]
        else:
            step = (self.roof_top - self.floor_u) / levels
            b = [self.floor_u + step * i for i in range(levels + 1)]
        return [(b[i], b[i + 1]) for i in range(len(b) - 1)]

    def block_span(self, k: int) -> tuple:
        """(bottom, top) of the walls of block k."""
        lo = self.floor_u if k == 0 else self.zb[k] + WALL_T
        return lo, self.h if k == len(self.regions) - 1 else self.zb[k + 1] + WALL_T

    def _walls(self) -> list:
        blocks, perim = [], 0.0
        for k, reg in enumerate(self.regions):
            blocks.append([])
            z0, z1 = self.block_span(k)
            for w in ue.wall_edges(reg.loops(), WALL_T)[0]:
                blocks[-1].append(Wall(w, z0, z1, perim, k, self.id))
                perim += w["L"]
        return blocks

    @property
    def ground_walls(self) -> list:
        return self.blocks[0]

    @property
    def walls(self) -> list:
        return [w for block in self.blocks for w in block]

    def side(self, w: Wall) -> dict:
        """What the style says about the walls that face this way."""
        return (self.style.get("sides") or {}).get(w.side, {})

    def survey(self, w: Wall) -> dict:
        return (self.style.get("survey") or {}).get(w.side, {})

    def buried(self, x, y, z) -> bool:
        return self.site.buried(self.id, x, y, z)

    def bay_width(self, w: Wall) -> float:
        sd, st = self.side(w), self.style
        spec = sd.get("ground") or sd.get("win") or st.get("ground") or st.get("win") or {}
        return float(spec.get("bay") or D("bay_m")) if isinstance(spec, dict) else D("bay_m")
