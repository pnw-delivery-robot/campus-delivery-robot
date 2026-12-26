"""The triangles of a window: the reveal round it, the glass, the spandrels, the frame and the sill."""
from __future__ import annotations

import hashlib

from building_parts.defaults import D
from building_parts.mesh import box_mesh
from building_parts.site import Building
from building_parts.style import wall_material
from building_parts.walls import Wall
from building_parts.windows import GLASS, Window


def mesh_window(b: Building, w: Wall, h: Window) -> None:
    _reveal(b, w, h)
    spandrels = sorted((max(z0, h.z0), min(z1, h.z1), m) for z0, z1, m in h.spandrels if z1 > h.z0 and z0 < h.z1)
    spans = _spandrels(b, w, h, spandrels) if spandrels else [(h.z0, h.z1)]
    rows = 1 if spandrels else h.panes[1]
    for z0, z1 in spans:
        _panes(b, w, h, z0, z1, rows)
        if h.mat == GLASS:
            _frame(b, w, h, z0, z1, rows)
    if h.sill and h.mat == GLASS:
        _sill(b, w, h)


def _reveal(b: Building, w: Wall, h: Window) -> None:
    """The four sides of the recess."""
    if h.mat in ("screen_mesh", "deck_shadow"):
        mat = b.site.mat(b.style["wall"], b.tint)
    elif h.surround:
        mat = b.site.mat(h.surround)
    else:
        mat = b.site.mat(wall_material(b.style, w.side, 0, (h.z0 + h.z1) / 2), b.tint)
    tw, th = b.site.mats.tile(mat)
    s0, s1, z0, z1, d, P = h.s0, h.s1, h.z0, h.z1, h.depth, w.P
    jamb = [(0, z0 / th), (d / tw, z0 / th), (d / tw, z1 / th), (0, z1 / th)]
    b.shell.quad(mat, P(s0, z0, 0), P(s0, z0, d), P(s0, z1, d), P(s0, z1, 0), w.along, jamb)
    b.shell.quad(mat, P(s1, z0, d), P(s1, z0, 0), P(s1, z1, 0), P(s1, z1, d), -w.along, jamb)
    b.shell.quad(mat, P(s0, z0, d), P(s0, z0, 0), P(s1, z0, 0), P(s1, z0, d), (0, 0, 1),
                 [(s0 / tw, d / th), (s0 / tw, 0), (s1 / tw, 0), (s1 / tw, d / th)])
    b.shell.quad(mat, P(s0, z1, 0), P(s0, z1, d), P(s1, z1, d), P(s1, z1, 0), (0, 0, -1),
                 [(s0 / tw, 0), (s0 / tw, d / th), (s1 / tw, d / th), (s1 / tw, 0)])


def _spandrels(b: Building, w: Wall, h: Window, spandrels: list) -> list:
    """Panels across the strip, 4 cm in front of the glass. Returns the glazed heights left between them."""
    s0, s1, back, front, P = h.s0, h.s1, h.depth, h.depth - 0.04, w.P
    spans, cur = [], h.z0
    for z0, z1, m in spandrels:
        if z0 > cur:
            spans.append((cur, z0))
        mat = b.site.mat(m)
        tw, th = b.site.mats.tile(mat)
        b.shell.quad(mat, P(s0, z0, front), P(s1, z0, front), P(s1, z1, front), P(s0, z1, front), w.out,
                     [(s0 / tw, z0 / th), (s1 / tw, z0 / th), (s1 / tw, z1 / th), (s0 / tw, z1 / th)])
        b.shell.quad(mat, P(s0, z0, back), P(s1, z0, back), P(s1, z0, front), P(s0, z0, front), (0, 0, -1))
        b.shell.quad(mat, P(s0, z1, front), P(s1, z1, front), P(s1, z1, back), P(s0, z1, back), (0, 0, 1))
        cur = z1
    if cur < h.z1:
        spans.append((cur, h.z1))
    for z0, z1, _ in spandrels:                 # behind the spandrels the glass plane continues: keep the wall closed
        b.shell.quad(b.site.mat("interior"), P(s0, z0, back), P(s1, z0, back), P(s1, z1, back), P(s0, z1, back), w.out)
    return spans


def _panes(b: Building, w: Wall, h: Window, low: float, high: float, rows: int) -> None:
    """Glass, or a screen or a deck's shadow. A pane of glass gets one of the four pictures of the glass texture."""
    mat, cols, width, height = b.site.mat(h.mat), h.panes[0], h.s1 - h.s0, high - low
    for i in range(cols):
        for j in range(rows):
            s0, s1 = h.s0 + width * i / cols, h.s0 + width * (i + 1) / cols
            z0, z1 = low + height * j / rows, low + height * (j + 1) / rows
            if h.mat == GLASS:
                k = int(hashlib.md5(f"{w.bid}{s0:.2f}{z0:.2f}".encode()).hexdigest(), 16) % 4
                u, v, e = (k % 2) * 0.5, (k // 2) * 0.5, 0.01
                uv = [(u + e, v + 0.5 - e), (u + 0.5 - e, v + 0.5 - e), (u + 0.5 - e, v + e), (u + e, v + e)]
            else:
                tw, th = b.site.mats.tile(mat)
                uv = [(s0 / tw, z0 / th), (s1 / tw, z0 / th), (s1 / tw, z1 / th), (s0 / tw, z1 / th)]
            b.shell.quad(mat, w.P(s0, z0, h.depth), w.P(s1, z0, h.depth), w.P(s1, z1, h.depth), w.P(s0, z1, h.depth), w.out, uv)


def _frame(b: Building, w: Wall, h: Window, low: float, high: float, rows: int) -> None:
    """A flat ring in front of the glass, mullions between the panes, and fins where the style has them."""
    mat, fw, cols, depth = b.site.mat("frame_" + h.frame), D("frame_w_m"), h.panes[0], h.depth - 0.03
    s0, s1 = h.s0, h.s1
    bars = [(s0, s0 + fw, low, high), (s1 - fw, s1, low, high), (s0, s1, low, low + fw), (s0, s1, high - fw, high)]
    for i in range(1, cols):
        c = s0 + (s1 - s0) * i / cols
        bars.append((c - fw * 0.6, c + fw * 0.6, low, high))
    for j in range(1, rows):
        c = low + (high - low) * j / rows
        bars.append((s0, s1, c - fw * 0.5, c + fw * 0.5))
    for a0, a1, z0, z1 in bars:
        b.trim.quad(mat, w.P(a0, z0, depth), w.P(a1, z0, depth), w.P(a1, z1, depth), w.P(a0, z1, depth), w.out)
    if not h.fins:
        return
    fin = b.site.mat(wall_material(b.style, w.side, 1, (h.z0 + h.z1) / 2))
    for i in range(cols + 1):
        c = min(max(s0 + (s1 - s0) * i / cols, s0 + 0.06), s1 - 0.06)
        box_mesh(b.trim, fin, w.P(c, (low + high) / 2, 0.03), (0.06, 0.06, (high - low) / 2), R=w.turn(),
                 faces=[(1, 0, 0), (-1, 0, 0), (0, -1, 0)])


def _sill(b: Building, w: Wall, h: Window) -> None:
    mat, out, s0, s1 = b.site.mat("stone_pale"), D("sill_project_m"), h.s0 - 0.05, h.s1 + 0.05
    top, low, P = h.z0, h.z0 - 0.06, w.P
    b.trim.quad(mat, P(s0, low, -out), P(s1, low, -out), P(s1, top, -out), P(s0, top, -out), w.out)
    b.trim.quad(mat, P(s0, top, -out), P(s1, top, -out), P(s1, top, 0), P(s0, top, 0), (0, 0, 1))
    b.trim.quad(mat, P(s0, low, 0), P(s1, low, 0), P(s1, low, -out), P(s0, low, -out), (0, 0, -1))
