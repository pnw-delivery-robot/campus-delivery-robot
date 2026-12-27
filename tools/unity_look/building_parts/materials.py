"""The materials: procedural textures and flat colours, by name."""
from __future__ import annotations

import building_textures as bt

FRAMES = {"dark": (0.11, 0.10, 0.09), "bronze": (0.20, 0.15, 0.10), "white": (0.86, 0.86, 0.84), "grey": (0.45, 0.46, 0.47)}


class Materials:
    def __init__(self, quick=False):
        self.tex = bt.all_textures(quick)
        self.defs = {}        # name -> dict(tex, rgba, metal, rough, tile, source)

    def get(self, name):
        if name in self.defs:
            return name
        base, _, tint = name.partition("@")
        if base in self.tex:
            t = self.tex[base]
            rgba = [1.0, 1.0, 1.0, 1.0]
            if tint:
                rgba = [float(v) for v in tint.split(",")] + [1.0]
            self.defs[name] = dict(tex=t, rgba=rgba, metal=1.0, rough=1.0, tile=t.tile_m,
                                   source="procedural, tools/unity_look/building_textures.py: " + t.note, size=t.size_note)
            return name
        flat = {"interior": ((0.58, 0.57, 0.54), 0.0, 0.9, "interior wall finish, flat colour (no texture)"),
                "ceiling": ((0.66, 0.66, 0.64), 0.0, 0.9, "ceiling, flat colour"),
                "floor_interior": ((0.62, 0.61, 0.58), 0.0, 0.8, "interior floor, flat colour"),
                "frame_dark": ((*FRAMES["dark"],), 0.4, 0.45, "dark anodised aluminium frame"),
                "frame_bronze": ((*FRAMES["bronze"],), 0.4, 0.45, "dark bronze anodised aluminium frame"),
                "frame_white": ((*FRAMES["white"],), 0.0, 0.5, "white painted frame"),
                "frame_grey": ((*FRAMES["grey"],), 0.3, 0.5, "grey metal frame"),
                "door_dark": ((0.16, 0.15, 0.14), 0.2, 0.55, "dark painted metal door leaf"),
                "door_grey": ((0.50, 0.51, 0.52), 0.2, 0.5, "grey painted metal door leaf"),
                "door_light": ((0.78, 0.77, 0.72), 0.1, 0.55, "light painted metal door leaf"),
                "door_overhead": ((0.62, 0.63, 0.63), 0.3, 0.5, "grey sectional overhead door"),
                "handle": ((0.70, 0.70, 0.68), 0.9, 0.3, "brushed steel handle"),
                "deck_shadow": ((0.13, 0.13, 0.13), 0.0, 0.95, "the dark under a parking deck, flat colour")}
        if name in flat:
            rgb, metal, rough, note = flat[name]
            self.defs[name] = dict(tex=None, rgba=[*rgb, 1.0], metal=metal, rough=rough, tile=None, source="flat PBR colour: " + note, size="")
            return name
        raise KeyError(name)

    def tile(self, name):
        t = self.defs[self.get(name)]["tile"]
        return t or (1.0, 1.0)
