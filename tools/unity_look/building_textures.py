#!/usr/bin/env python3
"""Procedural textures for the campus buildings layer (tools/unity_look/buildings.py). Made here, in numpy and
Pillow: no photograph, no downloaded or Google imagery, nothing traced.

Every material gives three pictures that tile seamlessly:
    base   sRGB base colour (JPEG)
    normal tangent-space normal map, OpenGL / glTF convention (+Y up in the picture), (JPEG)
    mr     glTF metallicRoughness: G = roughness, B = metallic, R = 255 (unused), (JPEG)
and `tile_m` (width, height in metres of one tile). The buildings layer writes UVs = metres / tile_m, so a
brick is a brick's size on every wall. Materials whose tile is one panel (precast, metal panels) get their tile
from the wall they are on: see `tile_m` "per wall".

    python tools/unity_look/building_textures.py --out /tmp/tex      # write every texture as files, to look at

Sizes used (all chosen here; none measured on campus):
  * brick: US modular, 7 5/8 x 2 1/4 x 3 5/8 in (194 x 57 x 92 mm), 3/8 in (9.5 mm) head joints, three
    courses to 8 in; a module of 203.2 x 67.7 mm, running bond (half-brick offset). One tile = 6 bricks x 18 courses = 48 x 48 in, 1.2192 m.
  * ribbed metal siding: ribs 12 in (0.3048 m) apart, tile 4 ribs.  Lap siding: 6 in (0.1524 m) exposure.
  * roof membrane: 10 ft (3.048 m) rolls with welded seams.  Paving: 1.524 m (5 ft) control joints.
Simulation only: these are looks, not evidence about the real buildings.
"""
from __future__ import annotations

import argparse
import io
import math
from pathlib import Path

import numpy as np
from PIL import Image

IN = 0.0254
BRICK_L, BRICK_H, JOINT = 7.625 * IN, 2.25 * IN, 0.375 * IN          # US modular brick and joint, metres
BRICK_MOD_X, BRICK_MOD_Y = BRICK_L + JOINT, 8.0 / 3.0 * IN            # 203.2 mm x 67.7 mm: 3 courses = 8 in (bed joint 10.6 mm)
BRICK_TILE = (6 * BRICK_MOD_X, 18 * BRICK_MOD_Y)                       # 1.2192 m x 1.2192 m


# ---- noise ----------------------------------------------------------------------------------------------

def fbm(h, w, beta=2.0, seed=0, lo=1.0):
    """Tileable fractal noise in [0, 1]: white noise shaped by 1/f^beta in the Fourier domain (periodic)."""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.fftfreq(w)[None, :] * w
    r = np.sqrt(fx ** 2 + fy ** 2)
    r[0, 0] = 1.0
    f *= 1.0 / np.maximum(r, lo) ** (beta / 2.0)
    f[0, 0] = 0
    n = np.real(np.fft.ifft2(f))
    n = (n - n.min()) / (np.ptp(n) + 1e-12)
    return n


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def normal_from_height(hmap, strength, px_per_m):
    """Tangent-space normal map (OpenGL convention) from a height field in metres; periodic differences."""
    dx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * px_per_m / 2.0
    dy = (np.roll(hmap, 1, axis=0) - np.roll(hmap, -1, axis=0)) * px_per_m / 2.0   # picture row 0 is the top (+v)
    nx, ny, nz = -dx * strength, -dy * strength, np.ones_like(hmap)
    L = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    n = np.stack([nx / L, ny / L, nz / L], axis=-1)
    return ((n * 0.5 + 0.5) * 255).round().clip(0, 255).astype(np.uint8)


def to_srgb8(lin_or_srgb):
    return (np.clip(lin_or_srgb, 0, 1) * 255).round().astype(np.uint8)


def mr_image(rough, metal=None):
    h, w = rough.shape
    out = np.zeros((h, w, 3), np.uint8)
    out[..., 0] = 255
    out[..., 1] = to_srgb8(rough)
    out[..., 2] = 0 if metal is None else to_srgb8(metal)
    return out


class Tex:
    def __init__(self, name, base, normal, mr, tile_m, note, size_note=""):
        self.name, self.base, self.normal, self.mr, self.tile_m, self.note = name, base, normal, mr, tile_m, note
        self.size_note = size_note

    def jpeg(self, which, quality=88) -> bytes:
        arr = {"base": self.base, "normal": self.normal, "mr": self.mr}[which]
        b = io.BytesIO()
        Image.fromarray(arr).save(b, "JPEG", quality=quality, optimize=True, subsampling=0 if which == "normal" else 2)
        return b.getvalue()


# ---- brick ----------------------------------------------------------------------------------------------

BRICK_PALETTES = {
    # (mean sRGB of a brick face, spread, darker "flashed" bricks share, mortar sRGB)
    "brick_red_brown": ((0.48, 0.26, 0.19), 0.08, 0.20, (0.60, 0.58, 0.54)),
    "brick_dark_brown": ((0.34, 0.21, 0.16), 0.07, 0.22, (0.50, 0.48, 0.45)),
    "brick_buff": ((0.72, 0.61, 0.45), 0.06, 0.14, (0.70, 0.68, 0.62)),
}


def brick(name, px=1024, seed=1):
    mean, spread, flashed, mortar = BRICK_PALETTES[name]
    rng = np.random.default_rng(seed)
    W = H = px
    ppm = px / BRICK_TILE[0]
    y, x = np.mgrid[0:H, 0:W].astype(np.float64)
    xm, ym = x / ppm, (H - 1 - y) / ppm                    # metres in the tile, v up
    course = np.floor(ym / BRICK_MOD_Y).astype(int)
    off = (course % 2) * (BRICK_MOD_X / 2)
    xs = (xm + off) % BRICK_TILE[0]
    col = np.floor(xs / BRICK_MOD_X).astype(int)
    lx, ly = xs - col * BRICK_MOD_X, ym - course * BRICK_MOD_Y           # local position in the module
    # distance into the brick from its nearest edge (joint half on each side)
    hj = JOINT / 2
    dx = np.minimum(lx - hj, BRICK_MOD_X - hj - lx)
    dy = np.minimum(ly - hj, BRICK_MOD_Y - hj - ly)
    d = np.minimum(dx, dy)
    face = smoothstep(-0.0006, 0.0012, d)                                 # 1 on the brick face, 0 in the joint
    nb = (18, 6)
    bid = (course % nb[0]) * nb[1] + (col % nb[1])
    light = 1.0 + rng.normal(0, spread, nb[0] * nb[1])
    dark = rng.random(nb[0] * nb[1]) < flashed
    light[dark] *= 0.80
    hue = rng.normal(0, 0.02, (nb[0] * nb[1], 3))
    grain = fbm(H, W, beta=1.2, seed=seed + 1)
    speck = fbm(H, W, beta=0.3, seed=seed + 2)
    cloud = fbm(H, W, beta=2.6, seed=seed + 3)
    bcol = np.array(mean)[None, None, :] * light[bid][..., None] * (1 + hue[bid])
    fine = fbm(H, W, beta=0.0, seed=seed + 5)
    bcol = bcol * (0.86 + 0.26 * grain[..., None]) * (0.93 + 0.14 * cloud[..., None]) * (0.94 + 0.12 * fine[..., None])
    bcol = bcol * np.where(speck[..., None] > 0.93, 0.78, 1.0)
    edge = smoothstep(0.0, 0.004, d)                                      # slightly darker, worn arrises
    bcol = bcol * (0.88 + 0.12 * edge[..., None])
    mcol = np.array(mortar)[None, None, :] * (0.88 + 0.18 * fbm(H, W, beta=0.8, seed=seed + 4)[..., None])
    base = bcol * face[..., None] + mcol * (1 - face[..., None])
    height = face * 0.004 + (1 - face) * (0.0 + 0.0008 * grain) + face * 0.0012 * (grain - 0.5) + face * 0.0004 * (fine - 0.5)
    rough = 0.84 + 0.08 * grain * face + (1 - face) * 0.10
    return Tex(name, to_srgb8(base), normal_from_height(height, 1.0, ppm), mr_image(rough), BRICK_TILE,
               "procedural brick, US modular 194 x 57 mm with 9.5 mm joints, running bond",
               "one tile = 6 bricks x 18 courses (1.2192 m square)")


# ---- concrete, precast, stone -------------------------------------------------------------------------

def precast(name, rgb, px=512, seed=11, joint_px=6, aggregate=True):
    """One precast panel per tile, exposed aggregate, a recessed sealant joint along the tile's left and bottom
    edges (so a wall of tiles has a joint on every panel line)."""
    rng = np.random.default_rng(seed)
    H = W = px
    a = fbm(H, W, beta=2.4, seed=seed)
    b = fbm(H, W, beta=0.2, seed=seed + 1)
    base = np.array(rgb)[None, None, :] * (0.93 + 0.10 * a[..., None])
    if aggregate:
        stones = (b > 0.80).astype(float)
        tone = fbm(H, W, beta=0.0, seed=seed + 2)
        base = base * (1 - 0.18 * stones[..., None] * (tone[..., None] - 0.3))
    # weathering streaks running down from the top
    streak = fbm(1, W, beta=1.5, seed=seed + 3)[0]
    yy = np.linspace(0, 1, H)[:, None]
    wet = (streak[None, :] > 0.6) * (1 - yy) ** 2
    base = base * (1 - 0.06 * wet)[..., None]
    y, x = np.mgrid[0:H, 0:W]
    jx = (x < joint_px)
    jy = (y >= H - joint_px)
    joint = (jx | jy).astype(float)
    base = base * (1 - joint[..., None]) + np.array((0.32, 0.31, 0.30))[None, None, :] * joint[..., None]
    height = 0.004 * (1 - joint) + 0.0006 * b * (1 - joint)
    rough = 0.80 + 0.10 * a
    rough = rough * (1 - joint) + 0.6 * joint
    return Tex(name, to_srgb8(base), normal_from_height(height, 1.0, px / 1.5), mr_image(rough), None,
               "procedural precast concrete panel, exposed aggregate, sealant joints at the panel edges",
               "one tile = one panel (sized per wall: one bay wide, one storey high)")


def concrete(name, rgb, tile=2.0, px=512, seed=21, rough_mean=0.86):
    a = fbm(px, px, beta=2.8, seed=seed)
    b = fbm(px, px, beta=0.6, seed=seed + 1)
    pores = (fbm(px, px, beta=0.0, seed=seed + 2) > 0.985).astype(float)
    base = np.array(rgb)[None, None, :] * (0.90 + 0.14 * a[..., None]) * (0.97 + 0.05 * b[..., None])
    base = base * (1 - 0.25 * pores[..., None])
    height = 0.0008 * b - 0.0015 * pores
    rough = rough_mean + 0.08 * (a - 0.5)
    return Tex(name, to_srgb8(base), normal_from_height(height, 1.0, px / tile), mr_image(rough), (tile, tile),
               "procedural cast concrete", f"one tile = {tile} m square")


def paving(name, rgb, tile=1.524, px=512, seed=31):
    a = fbm(px, px, beta=2.6, seed=seed)
    b = fbm(px, px, beta=0.4, seed=seed + 1)
    base = np.array(rgb)[None, None, :] * (0.90 + 0.14 * a[..., None]) * (0.96 + 0.06 * b[..., None])
    y, x = np.mgrid[0:px, 0:px]
    j = ((x < 3) | (y >= px - 3)).astype(float)                         # tooled control joints
    base = base * (1 - 0.35 * j[..., None])
    # broom finish: fine lines across
    broom = fbm(px, 8, beta=0.3, seed=seed + 2)
    broom = np.repeat(broom, px // 8, axis=1)
    base = base * (0.97 + 0.05 * broom[..., None])
    height = 0.0008 * (1 - j) + 0.0003 * broom
    rough = 0.9 - 0.05 * a
    return Tex(name, to_srgb8(base), normal_from_height(height, 1.0, px / tile), mr_image(rough), (tile, tile),
               "procedural broom-finished concrete paving with control joints", f"one tile = {tile} m square (5 ft joints)")


# ---- metal and siding -----------------------------------------------------------------------------------

def ribbed_metal(name, rgb, px=512, seed=41, rib_m=0.3048, ribs=4, vertical=True, metal=0.35, rough=0.5):
    """Trapezoidal ribbed sheet: ribs run vertically (siding) or are standing seams."""
    tile = rib_m * ribs
    t = (np.arange(px) + 0.5) / px * ribs                     # rib phase across the tile
    ph = t - np.floor(t)
    prof = smoothstep(0.0, 0.08, ph) * (1 - smoothstep(0.22, 0.30, ph))   # a raised rib in each period
    seam = (ph > 0.45) & (ph < 0.47)
    h1 = prof * 0.02 + seam * 0.002
    hmap = np.tile(h1[None, :], (px, 1)) if vertical else np.tile(h1[:, None], (1, px))
    a = fbm(px, px, beta=2.5, seed=seed)
    shade = np.tile((0.97 + 0.04 * prof)[None, :], (px, 1)) if vertical else np.tile((0.97 + 0.04 * prof)[:, None], (1, px))
    base = np.array(rgb)[None, None, :] * shade[..., None] * (0.94 + 0.09 * a[..., None])
    r = rough + 0.1 * (a - 0.5)
    return Tex(name, to_srgb8(base), normal_from_height(hmap, 1.0, px / tile), mr_image(r, np.full_like(r, metal)),
               (tile, tile), "procedural trapezoidal ribbed metal sheet", f"ribs {rib_m} m apart, one tile = {ribs} ribs")


def lap_siding(name, rgb, px=512, seed=51, exposure=0.1524, courses=8):
    tile = exposure * courses
    y = (np.arange(px) + 0.5) / px * courses
    ph = y - np.floor(y)                                       # 0 at the top of a board's exposure, picture down
    hm = (0.012 * ph) - 0.012 * (ph > 0.97)                   # each board thickens down to its butt edge
    shadow = 1.0 - 0.28 * smoothstep(0.92, 1.0, ph)
    a = fbm(px, px, beta=2.2, seed=seed)
    grain = fbm(px, 16, beta=0.5, seed=seed + 1)
    grain = np.repeat(grain, px // 16, axis=1)
    base = np.array(rgb)[None, None, :] * shadow[:, None, None] * (0.95 + 0.06 * a[..., None]) * (0.98 + 0.03 * grain[..., None])
    hmap = np.tile(hm[:, None], (1, px))
    return Tex(name, to_srgb8(base), normal_from_height(hmap, 1.0, px / tile), mr_image(0.6 + 0.1 * a),
               (tile, tile), "procedural horizontal lap siding", f"6 in (0.1524 m) exposure, one tile = {courses} boards")


def metal_panel(name, rgb, px=512, seed=61):
    a = fbm(px, px, beta=2.6, seed=seed)
    y, x = np.mgrid[0:px, 0:px]
    j = ((x < 5) | (y >= px - 5)).astype(float)
    base = np.array(rgb)[None, None, :] * (0.95 + 0.07 * a[..., None])
    base = base * (1 - j[..., None]) + np.array((0.12, 0.12, 0.13))[None, None, :] * j[..., None]
    height = 0.003 * (1 - j)
    rough = 0.35 + 0.1 * a
    rough = rough * (1 - j) + 0.7 * j
    return Tex(name, to_srgb8(base), normal_from_height(height, 1.0, px / 1.2), mr_image(rough, 0.55 * (1 - j)), None,
               "procedural aluminium composite panel with reveal joints", "one tile = one panel (sized per wall)")


# ---- roofs ----------------------------------------------------------------------------------------------

def membrane(name, rgb, px=512, seed=71, roll=3.048):
    a = fbm(px, px, beta=2.8, seed=seed)
    b = fbm(px, px, beta=1.0, seed=seed + 1)
    x = np.arange(px)
    seam = ((x % px) < 4).astype(float)
    base = np.array(rgb)[None, None, :] * (0.88 + 0.16 * a[..., None]) * (0.97 + 0.04 * b[..., None])
    base = base * (1 - 0.10 * seam[None, :, None])
    height = 0.002 * np.tile(seam[None, :], (px, 1)) + 0.0004 * b
    rough = 0.75 + 0.1 * a
    return Tex(name, to_srgb8(base), normal_from_height(height, 1.0, px / roll), mr_image(rough), (roll, roll),
               "procedural single-ply roof membrane with welded seams", "10 ft (3.048 m) rolls")


def gravel(name, rgb, px=512, seed=81, tile=1.0):
    rng = np.random.default_rng(seed)
    hmap = np.zeros((px, px))
    col = np.zeros((px, px, 3)) + np.array(rgb) * 0.6
    n = 5200
    cx, cy = rng.random(n) * px, rng.random(n) * px
    rad = rng.uniform(4, 9, n)
    tone = rng.uniform(0.75, 1.25, n)
    y, x = np.mgrid[0:px, 0:px]
    for i in np.argsort(rad):                     # paint stones as domes, wrapping round the edges
        r = int(rad[i]) + 1
        xi, yi = int(cx[i]), int(cy[i])
        ys = (np.arange(yi - r, yi + r + 1)) % px
        xs = (np.arange(xi - r, xi + r + 1)) % px
        dy = (np.arange(yi - r, yi + r + 1) - cy[i])[:, None]
        dx = (np.arange(xi - r, xi + r + 1) - cx[i])[None, :]
        d2 = (dx ** 2 + dy ** 2) / rad[i] ** 2
        m = d2 < 1
        h = np.sqrt(np.clip(1 - d2, 0, 1)) * rad[i] / px * tile
        sub = hmap[np.ix_(ys, xs)]
        upd = m & (h > sub)
        sub[upd] = h[upd]
        hmap[np.ix_(ys, xs)] = sub
        cs = col[np.ix_(ys, xs)]
        cs[upd] = np.clip(np.array(rgb) * tone[i], 0, 1)
        col[np.ix_(ys, xs)] = cs
    shade = 0.75 + 0.25 * (hmap / (hmap.max() + 1e-9))
    base = col * shade[..., None]
    return Tex(name, to_srgb8(base), normal_from_height(hmap, 1.0, px / tile), mr_image(np.full((px, px), 0.9)),
               (tile, tile), "procedural roof gravel ballast", f"one tile = {tile} m")


# ---- glass, screens ---------------------------------------------------------------------------------------

def glass_atlas(name="glass_dark", px=512, seed=91):
    """2 x 2 atlas of glass panes (UVs per pane, one quadrant each): dark tinted glass with a soft reflection of
    sky and ground, and in two of the four a blind or a ceiling line seen through it, so a facade of panes is not
    one flat colour."""
    rng = np.random.default_rng(seed)
    q = px // 2
    out = np.zeros((px, px, 3))
    rough = np.zeros((px, px))
    for k in range(4):
        y, x = np.mgrid[0:q, 0:q] / q
        sky = np.array((0.36, 0.44, 0.52)) * (1 - y[..., None]) ** 1.6
        gnd = np.array((0.10, 0.11, 0.10)) * (y[..., None]) ** 2
        base = np.array((0.06, 0.08, 0.10)) + 0.55 * sky + gnd
        diag = (0.05 * np.clip(1 - np.abs((x + 0.6 * y) - (0.4 + 0.3 * rng.random())) * 6, 0, 1))[..., None]
        base = base + diag
        if k == 1:                                   # a blind pulled a third of the way down
            base = np.where((y < 0.33)[..., None], np.array((0.42, 0.42, 0.40)) * (0.9 + 0.1 * (np.sin(y * 180) > 0))[..., None], base)
        if k == 2:                                   # a ceiling and a light line behind the glass
            base = base + (np.abs(y - 0.18) < 0.012)[..., None] * 0.18
        if k == 3:
            base = base * 0.8
        r0, c0 = (k // 2) * q, (k % 2) * q
        out[r0:r0 + q, c0:c0 + q] = base
        rough[r0:r0 + q, c0:c0 + q] = 0.06
    flat = np.zeros((px, px, 3), np.uint8)
    flat[...] = (128, 128, 255)
    return Tex(name, to_srgb8(out), flat, mr_image(rough), None,
               "procedural dark tinted glass, reflection baked as a soft gradient; 2 x 2 atlas, UVs per pane",
               "per pane (not a repeating tile)")


def screen_mesh(name="screen_mesh", px=256, seed=95, tile=0.6):
    """Perforated dark metal screen over a dark opening (the garage's ground-level bays)."""
    y, x = np.mgrid[0:px, 0:px]
    pitch = 8
    holes = (((x % pitch) - pitch / 2) ** 2 + ((y % pitch) - pitch / 2) ** 2) < (pitch * 0.3) ** 2
    base = np.where(holes[..., None], np.array((0.05, 0.05, 0.05)), np.array((0.28, 0.29, 0.30)))
    hm = np.where(holes, -0.002, 0.0)
    return Tex(name, to_srgb8(base), normal_from_height(hm, 1.0, px / tile), mr_image(np.where(holes, 0.9, 0.5), np.where(holes, 0.0, 0.6)),
               (tile, tile), "procedural perforated metal screen", f"one tile = {tile} m")


# ---- the set ----------------------------------------------------------------------------------------------

def all_textures(quick=False) -> dict:
    px_b = 512 if quick else 1024
    px = 256 if quick else 512
    t = {}
    for k, name in enumerate(BRICK_PALETTES):
        t[name] = brick(name, px_b, seed=1 + 10 * k)
    t["precast_cream"] = precast("precast_cream", (0.80, 0.76, 0.66), px, seed=11)
    t["precast_pale"] = precast("precast_pale", (0.78, 0.77, 0.74), px, seed=12)
    t["stone_pale"] = concrete("stone_pale", (0.80, 0.78, 0.72), tile=1.0, px=px, seed=13, rough_mean=0.7)
    t["concrete_grey"] = concrete("concrete_grey", (0.62, 0.62, 0.60), tile=2.0, px=px, seed=21)
    t["concrete_light"] = concrete("concrete_light", (0.74, 0.73, 0.70), tile=2.0, px=px, seed=22)
    t["paving"] = paving("paving", (0.70, 0.69, 0.66), px=px, seed=31)
    t["metal_ribbed_tan"] = ribbed_metal("metal_ribbed_tan", (0.70, 0.62, 0.48), px, seed=41)
    t["metal_ribbed_greygreen"] = ribbed_metal("metal_ribbed_greygreen", (0.28, 0.33, 0.30), px, seed=42, metal=0.4)
    t["metal_ribbed_pale"] = ribbed_metal("metal_ribbed_pale", (0.78, 0.78, 0.75), px, seed=43, metal=0.3)
    t["siding_tan"] = lap_siding("siding_tan", (0.74, 0.66, 0.52), px, seed=51)
    t["metal_panel_silver"] = metal_panel("metal_panel_silver", (0.72, 0.74, 0.76), px, seed=61)
    t["roof_membrane"] = membrane("roof_membrane", (0.74, 0.74, 0.72), px, seed=71)
    t["roof_membrane_dark"] = membrane("roof_membrane_dark", (0.24, 0.24, 0.25), px, seed=72)
    t["roof_gravel"] = gravel("roof_gravel", (0.58, 0.55, 0.50), 256 if quick else 512, seed=81)
    t["glass_dark"] = glass_atlas("glass_dark", px)
    t["screen_mesh"] = screen_mesh("screen_mesh", 256)
    return t


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for name, tex in all_textures(a.quick).items():
        for which in ("base", "normal", "mr"):
            (a.out / f"{name}_{which}.jpg").write_bytes(tex.jpeg(which))
        print(name, tex.tile_m, tex.size_note)


if __name__ == "__main__":
    main()
