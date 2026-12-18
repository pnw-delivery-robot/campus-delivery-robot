#!/usr/bin/env python3
"""Procedural textures for the ground layer (tools/unity_look/ground.py): grass, walk and plaza concrete, asphalt,
curb concrete, tactile warning strips, road paint, bark, leaves and grass tufts.

Everything here is made from random numbers with numpy and Pillow (seeded, so the same seed gives the same bytes).
No photograph, scan or downloaded image of any kind goes in. Every texture tiles without a seam: the noise is
band-limited in the frequency domain over the tile, and strokes and shapes that cross an edge are drawn again on
the other side.

Each texture says how many metres one tile covers (`tile_m`); ground.py writes UVs in metres divided by that, so a
texture repeats at its true size. Colours are sRGB, picked to read as: an Indiana lawn in summer (cool-season
grass, mown, never one flat green), light grey weathered concrete, dark grey asphalt with lighter aggregate,
white and yellow traffic paint, brick-red truncated domes.

    python tools/unity_look/ground_textures.py --out /tmp/ground_tex      # writes every texture to look at

Simulation only: these are looks, nothing in them is measured.
"""
from __future__ import annotations

import argparse
import io
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

# ---- helpers ---------------------------------------------------------------------------------------------


def band_noise(n: int, lo: float, hi: float, rng: np.random.Generator, aniso: tuple = (1.0, 1.0)) -> np.ndarray:
    """Periodic noise on an n x n tile, about -1..1, keeping wavelengths between n/hi and n/lo pixels
    (lo, hi in cycles per tile). aniso stretches the spectrum (x, y): (1, 4) gives streaks along x."""
    fy, fx = np.meshgrid(np.fft.fftfreq(n) * n * aniso[1], np.fft.fftfreq(n) * n * aniso[0], indexing="ij")
    f = np.hypot(fx, fy)
    w = ((f >= lo) & (f <= hi)).astype(np.float64)
    w *= 1.0 / np.maximum(f, 1.0) ** 0.5                       # a little more weight on the long waves
    x = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * w))
    return np.clip(x / (2.5 * x.std() + 1e-12), -1.0, 1.0)


def fbm(n: int, rng: np.random.Generator, octaves=((1, 3, 0.5), (3, 9, 0.3), (9, 30, 0.2))) -> np.ndarray:
    out = np.zeros((n, n))
    for lo, hi, a in octaves:
        out += a * band_noise(n, lo, hi, rng)
    return out / sum(a for _, _, a in octaves)


def blur_wrap(a: np.ndarray, radius: float) -> np.ndarray:
    """Gaussian blur that wraps round the tile (so it stays seamless)."""
    if radius <= 0:
        return a
    n0, n1 = a.shape
    fy, fx = np.meshgrid(np.fft.fftfreq(n0), np.fft.fftfreq(n1), indexing="ij")
    g = np.exp(-2 * (math.pi * radius) ** 2 * (fx ** 2 + fy ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * g))


def normal_from_height(h: np.ndarray, strength: float) -> Image.Image:
    """Tangent-space normal map (OpenGL / glTF convention: green up) from a periodic height field in pixels."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    nx, ny, nz = -dx * strength, dy * strength, np.ones_like(h)
    L = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx / L, ny / L, nz / L], -1) * 0.5 + 0.5
    return Image.fromarray(np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8))


def to_img(rgb: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(rgb + 0.5, 0, 255).astype(np.uint8))


def wrapped_copies(x: float, y: float, n: int, reach: float):
    """The tile copies of a point that a shape of this reach drawn there would show in [0, n)."""
    xs = [x] + ([x + n] if x < reach else []) + ([x - n] if x > n - reach else [])
    ys = [y] + ([y + n] if y < reach else []) + ([y - n] if y > n - reach else [])
    return [(a, b) for a in xs for b in ys]


def encode(im: Image.Image, fmt: str, quality: int = 88) -> bytes:
    buf = io.BytesIO()
    if fmt == "jpeg":
        im.convert("RGB").save(buf, "JPEG", quality=quality, optimize=True, subsampling=0 if quality >= 90 else 2)
    else:
        im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


# ---- the textures ----------------------------------------------------------------------------------------


def grass(n: int = 1024, seed: int = 1) -> dict:
    """A mown cool-season lawn seen from above and at a walking person's angle: thousands of short blades in many
    greens over dark thatch, in clumps. 4.2 m a tile; large-scale patches come from the mesh's vertex colours."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGB", (n, n), (52, 60, 30))                   # thatch and soil between the blades
    hgt = Image.new("L", (n, n), 0)
    d, dh = ImageDraw.Draw(im), ImageDraw.Draw(hgt)
    clump = band_noise(n, 6, 24, rng)                              # 18-70 cm clumps
    dry = band_noise(n, 2, 8, rng)
    palette = np.array([(70, 104, 38), (84, 118, 44), (98, 128, 50), (60, 92, 34), (112, 136, 58),
                        (122, 134, 62), (52, 80, 30), (92, 112, 46)], float)
    count = int(n * n * 0.19)
    xs, ys = rng.uniform(0, n, count), rng.uniform(0, n, count)
    ang = rng.uniform(0, 2 * math.pi, count)
    ln = rng.gamma(4.0, 2.6, count) + 3.0                          # px; 1 px = 4.1 mm
    pick = rng.integers(0, len(palette), count)
    light = rng.normal(1.0, 0.13, count)
    for i in range(count):
        x, y = xs[i], ys[i]
        c = palette[pick[i]] * light[i] * (1 + 0.16 * clump[int(y), int(x)])
        c = c + np.array([10, 4, 2]) * max(0.0, dry[int(y), int(x)])   # drier, yellower patches
        col = tuple(int(v) for v in np.clip(c, 0, 255))
        hv = int(np.clip(110 + 120 * (light[i] - 1) + 60 * clump[int(y), int(x)] + rng.normal(0, 25), 0, 255))
        dx, dy = math.cos(ang[i]) * ln[i], math.sin(ang[i]) * ln[i]
        w = 2 if ln[i] > 13 else 1
        for (a, b) in wrapped_copies(x, y, n, ln[i] + 2):
            d.line([(a, b), (a + dx, b + dy)], fill=col, width=w)
            dh.line([(a, b), (a + dx, b + dy)], fill=hv, width=w)
    rgb = np.asarray(im, float)
    shade = 1 + 0.10 * band_noise(n, 30, 120, rng)                 # blade-scale light and shade
    rgb = rgb * shade[..., None]
    # mowing stripes: four bands a tile (1.05 m, a mower's width), lighter and darker by a few per cent
    x = np.arange(n) / n
    stripes = 1 + 0.035 * np.tanh(3.0 * np.sin(2 * math.pi * 2 * x + 0.3 * band_noise(n, 1, 3, rng)[:, :1]))
    rgb = rgb * stripes[..., None]
    h = blur_wrap(np.asarray(hgt, float) / 255.0, 0.7)
    return {"albedo": to_img(rgb), "normal": normal_from_height(h, 3.0), "tile_m": 4.2}


def _concrete_base(n, rng, base, grain_amp=0.045):
    """Light weathered concrete: fine sand grain, darker aggregate specks, soft blotches."""
    rgb = np.ones((n, n, 3)) * np.array(base, float)
    rgb *= (1 + grain_amp * band_noise(n, 120, 500, rng))[..., None]
    rgb *= (1 + 0.022 * fbm(n, rng, ((2, 6, 0.6), (6, 20, 0.4))))[..., None]
    specks = rng.random((n, n)) < 0.012
    rgb[specks] *= rng.uniform(0.72, 0.9, (specks.sum(), 1))
    lite = rng.random((n, n)) < 0.006
    rgb[lite] *= 1.08
    stains = blur_wrap(np.clip(band_noise(n, 1, 5, rng) - 0.2, 0, 1), n / 60)   # dirt and old water marks
    rgb *= (1 - 0.035 * stains / (stains.max() + 1e-9))[..., None]
    return rgb


def walk_concrete(n: int = 1024, seed: int = 2) -> dict:
    """A campus walk: 1.5 m panels with tooled control joints across the walk, a broom finish (fine grooves across
    the walk, i.e. along v), slightly different tone per panel. u runs along the walk; 3.0 m a tile, 2 panels."""
    rng = np.random.default_rng(seed)
    rgb = _concrete_base(n, rng, (176, 174, 167))
    u = np.arange(n)
    panel = (u // (n // 2)).astype(int)                            # 2 panels along u
    tone = np.array([1.0 + rng.normal(0, 0.025), 1.0 + rng.normal(0, 0.025)])
    rgb *= tone[panel][None, :, None]
    # broom: fine grooves running along v (across the walk): noise that changes fast along u, slowly along v
    h = band_noise(n, 90, 420, rng, aniso=(1.0, 14.0))
    rgb *= (1 + 0.03 * h)[..., None]
    # control joints across the walk at u = 0 and n/2 (every 1.5 m): 9 mm groove, tooled 25 mm margins
    px_m = n / 3.0
    for j0 in (0, n // 2):
        dist = np.minimum(np.abs(u - j0), n - np.abs(u - j0)).astype(float)
        groove = np.clip(1 - dist / (0.0045 * px_m + 0.7), 0, 1)
        margin = ((dist > 0.006 * px_m) & (dist < 0.03 * px_m)).astype(float)
        rgb *= (1 - 0.5 * groove)[None, :, None]
        rgb *= (1 + 0.03 * margin)[None, :, None]
        h = np.where(margin[None, :] > 0, h * 0.25, h) - 4.0 * groove[None, :]   # trowelled smooth beside it
        dirt = np.clip(1 - dist / (0.06 * px_m), 0, 1)[None, :] * np.clip(band_noise(n, 4, 16, rng) + 0.3, 0, 1)
        rgb *= (1 - 0.07 * dirt)[..., None]
    return {"albedo": to_img(rgb), "normal": normal_from_height(h, 1.2), "tile_m": 3.0}


def plaza_concrete(n: int = 1024, seed: int = 3) -> dict:
    """Wide paved places (plazas, aprons, open floors): 2.4 m square panels, a lighter float finish with no broom
    grooves, joints both ways. 4.8 m a tile, 2 x 2 panels."""
    rng = np.random.default_rng(seed)
    rgb = _concrete_base(n, rng, (184, 181, 173), grain_amp=0.035)
    idx = np.arange(n)
    pu, pv = idx // (n // 2), idx // (n // 2)
    tone = 1.0 + rng.normal(0, 0.02, (2, 2))
    rgb *= tone[pv[:, None], pu[None, :]][..., None]
    h = 0.4 * band_noise(n, 60, 300, rng)
    px_m = n / 4.8
    for axis in (0, 1):
        for j0 in (0, n // 2):
            dist = np.minimum(np.abs(idx - j0), n - np.abs(idx - j0)).astype(float)
            groove = np.clip(1 - dist / (0.0045 * px_m + 0.7), 0, 1)
            g2 = groove[None, :] if axis == 0 else groove[:, None]
            rgb *= (1 - 0.5 * g2)[..., None]
            h = h - 4.0 * g2
    return {"albedo": to_img(rgb), "normal": normal_from_height(h, 1.0), "tile_m": 4.8}


def brick_pavers(n: int = 1024, seed: int = 12) -> dict:
    """Grey-buff brick pavers in running bond: bricks 0.20 x 0.10 m laid across the walk (their length along v),
    every other course moved half a brick, 6 mm sanded joints, each brick its own tone between grey and buff.
    u runs along the walk; 1.6 m a tile, 16 courses of 8 bricks. The bond is a guess: only the kind and the
    colour were seen (pnw_hammond_extra.yaml ground.pavers)."""
    rng = np.random.default_rng(seed)
    px_m = n / 1.6
    cw, bl = n // 16, n // 8                                       # a course's width (along u), a brick's length (along v)
    u, v = np.meshgrid(np.arange(n), np.arange(n))
    course = u // cw
    vv = (v + (course % 2) * (bl // 2)) % n
    brick = vv // bl
    tone = rng.normal(0.0, 1.0, (16, 8))[course, brick]
    buff = rng.random((16, 8))[course, brick]
    base = np.array([150, 146, 138], float)[None, None, :] * (1 - buff[..., None]) \
        + np.array([178, 164, 142], float)[None, None, :] * buff[..., None]
    rgb = base * (1 + 0.05 * tone)[..., None]
    rgb *= (1 + 0.04 * band_noise(n, 100, 450, rng))[..., None]
    rgb *= (1 + 0.03 * fbm(n, rng, ((2, 6, 0.6), (6, 20, 0.4))))[..., None]
    j = max(1.5, 0.003 * px_m)                                     # half a joint
    du = np.minimum(u % cw, cw - u % cw).astype(float)
    dv = np.minimum(vv % bl, bl - vv % bl).astype(float)
    joint = np.clip(1 - np.minimum(du, dv) / (j + 0.7), 0, 1)
    rgb *= (1 - 0.38 * joint)[..., None]
    h = 0.5 * band_noise(n, 80, 400, rng) + 0.6 * tone - 4.0 * joint
    return {"albedo": to_img(rgb), "normal": normal_from_height(h, 1.1), "tile_m": 1.6}


def street_concrete(n: int = 1024, seed: int = 13) -> dict:
    """A jointed concrete street (Woodmar, 171st, 172nd, 170th, Ontario): panels 4.5 m long (u, along the street)
    and 3.0 m wide, sawn joints both ways, a coarser broom finish than a walk, greyer and dirtier, darker where
    the wheels run. 9.0 m a tile, 2 x 3 panels. Kind and colour seen (Street View May 2024); the panel sizes
    are guesses."""
    rng = np.random.default_rng(seed)
    rgb = _concrete_base(n, rng, (164, 162, 156), grain_amp=0.05)
    idx = np.arange(n)
    pu, pv = idx // (n // 2), np.minimum(idx // (n // 3), 2)
    tone = 1.0 + rng.normal(0, 0.03, (3, 2))
    rgb *= tone[pv[:, None], pu[None, :]][..., None]
    h = band_noise(n, 90, 420, rng, aniso=(1.0, 10.0))
    rgb *= (1 + 0.025 * h)[..., None]
    wheel = np.zeros(n)                                            # two worn tracks in each 3 m panel
    for c in (0.8, 2.2):
        for k in range(3):
            wheel += np.exp(-(((idx / n * 9.0) - (k * 3.0 + c)) / 0.35) ** 2)
    rgb *= (1 - 0.05 * np.clip(wheel, 0, 1))[:, None, None]
    px_m = n / 9.0
    for axis, joints in ((0, (0, n // 2)), (1, (0, n // 3, 2 * n // 3))):
        for j0 in joints:
            dist = np.minimum(np.abs(idx - j0), n - np.abs(idx - j0)).astype(float)
            groove = np.clip(1 - dist / (0.004 * px_m + 0.7), 0, 1)
            g2 = groove[None, :] if axis == 0 else groove[:, None]
            rgb *= (1 - 0.45 * g2)[..., None]
            h = h - 4.0 * g2
    return {"albedo": to_img(rgb), "normal": normal_from_height(h, 1.2), "tile_m": 9.0}


def asphalt(n: int = 1024, seed: int = 4) -> dict:
    """Dense-graded asphalt a few years old: dark grey binder, lighter stone aggregate showing through, faint
    patches. 4.0 m a tile (4 mm a pixel). The car park material tints it lighter (more weathered)."""
    rng = np.random.default_rng(seed)
    base = np.array((62, 62, 64), float)
    rgb = np.ones((n, n, 3)) * base
    rgb *= (1 + 0.06 * fbm(n, rng, ((1, 4, 0.5), (4, 14, 0.3), (14, 40, 0.2))))[..., None]
    h = band_noise(n, 80, 400, rng) * 0.6
    # aggregate: 2-9 mm stones, lighter grey, some with a warm tint
    count = int(n * n * 0.03)
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    hi = Image.fromarray(np.clip((h + 1) * 60, 0, 255).astype(np.uint8))
    d, dh = ImageDraw.Draw(im), ImageDraw.Draw(hi)
    for _ in range(count):
        x, y = rng.uniform(0, n), rng.uniform(0, n)
        r = rng.gamma(2.0, 0.45) + 0.35
        g = rng.uniform(72, 112)
        col = (int(g + rng.normal(0, 6)), int(g + rng.normal(0, 4)), int(g - 4 + rng.normal(0, 4)))
        for a, b in wrapped_copies(x, y, n, r + 1):
            d.ellipse([a - r, b - r * rng.uniform(0.6, 1.0), a + r, b + r], fill=col)
            dh.ellipse([a - r, b - r, a + r, b + r], fill=200)
    rgb = np.asarray(im, float)
    rgb *= (1 + 0.04 * band_noise(n, 150, 500, rng))[..., None]
    h = blur_wrap(np.asarray(hi, float) / 255.0, 0.8)
    return {"albedo": to_img(rgb), "normal": normal_from_height(h, 2.2), "tile_m": 4.0}


def curb_concrete(n: int = 512, seed: int = 5) -> dict:
    """Formed curb concrete: smoother and a touch lighter than the walk, faint horizontal formwork lines, road
    grime darker near the bottom of the face (v near 1 is the road end). 1.2 m a tile."""
    rng = np.random.default_rng(seed)
    rgb = _concrete_base(n, rng, (186, 184, 178), grain_amp=0.03)
    h = 0.3 * band_noise(n, 40, 200, rng)
    for k in range(3):
        y0 = rng.uniform(0, n)
        dist = np.minimum(np.abs(np.arange(n) - y0), n - np.abs(np.arange(n) - y0))
        h += -0.8 * np.clip(1 - dist / 1.5, 0, 1)[:, None]
    rgb *= (1 + 0.02 * h)[..., None]
    return {"albedo": to_img(rgb), "normal": normal_from_height(h, 0.8), "tile_m": 1.2}


def warning_domes(n: int = 512, seed: int = 6) -> dict:
    """Detectable warning surface: brick-red truncated domes in a square grid, 60 mm apart, 23 mm across the base,
    12 mm across the top (the US Access Board's ranges). 0.6 m a tile, 10 x 10 domes."""
    rng = np.random.default_rng(seed)
    base = np.array((146, 58, 42), float)
    rgb = np.ones((n, n, 3)) * base
    rgb *= (1 + 0.05 * band_noise(n, 10, 120, rng))[..., None]
    px = n / 0.6
    y, x = np.mgrid[0:n, 0:n].astype(float)
    pitch = 0.06 * px
    cx = (x % pitch) - pitch / 2
    cy = (y % pitch) - pitch / 2
    r = np.hypot(cx, cy) / px                                       # metres from the dome centre
    h = np.clip((0.0115 - r) / (0.0115 - 0.006), 0, 1)               # flat top 12 mm, base 23 mm
    rgb *= (1 + 0.10 * h)[..., None]                                # tops worn lighter
    rgb *= (1 - 0.18 * np.clip(1 - np.abs(r - 0.0125) / 0.002, 0, 1))[..., None]   # dirt ring at the foot
    return {"albedo": to_img(rgb), "normal": normal_from_height(h * 6.0, 1.0), "tile_m": 0.6}


def paint(n: int = 256, seed: int = 7) -> dict:
    """Worn traffic paint: mostly solid, the asphalt texture showing through in small specks. White; the yellow
    material tints it. 1.0 m a tile."""
    rng = np.random.default_rng(seed)
    rgb = np.ones((n, n, 3)) * 238.0
    wear = band_noise(n, 8, 60, rng) + 0.35 * band_noise(n, 60, 120, rng)
    rgb *= (1 - 0.35 * np.clip(wear - 0.75, 0, 1) / 0.25)[..., None]
    rgb *= (1 + 0.03 * band_noise(n, 30, 120, rng))[..., None]
    return {"albedo": to_img(rgb), "normal": None, "tile_m": 1.0}


def bark(n: int = 256, seed: int = 8) -> dict:
    """Bark of a street tree (ash, maple, honey locust): grey-brown with vertical furrows. u around the trunk
    (one tile), v up (1.2 m a tile, set by the trunk mesh)."""
    rng = np.random.default_rng(seed)
    w, hgt = n, 2 * n
    fur = np.zeros((hgt, w))
    for _ in range(14):
        x0 = rng.uniform(0, w)
        wav = 3.0 * band_noise(hgt, 1, 6, rng)[:, 0]
        xs = (x0 + wav) % w
        dist = np.abs(np.arange(w)[None, :] - xs[:, None])
        dist = np.minimum(dist, w - dist)
        fur -= np.clip(1 - dist / rng.uniform(2.5, 5.0), 0, 1)
    plates = band_noise(hgt, 4, 30, rng, aniso=(1.0, 0.35))[:, :w] if hgt == w else 0
    fur = fur + 0.3 * plates if np.ndim(plates) else fur
    rgb = np.ones((hgt, w, 3)) * np.array((104, 92, 80), float)
    rgb *= (1 + 0.25 * fur)[..., None]
    rgb *= (1 + 0.06 * rng.standard_normal((hgt, w)))[..., None]
    return {"albedo": to_img(rgb), "normal": normal_from_height(blur_wrap(fur, 0.8), 2.0), "tile_m": 1.2}


def leaves(n: int = 512, seed: int = 9) -> dict:
    """Broadleaf foliage seen from a few metres: overlapping leaf blades in several greens, darker gaps between.
    Opaque (the crown lobes); about 1.6 m a tile on the lobe surface."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGB", (n, n), (30, 46, 22))
    hi = Image.new("L", (n, n), 0)
    d, dh = ImageDraw.Draw(im), ImageDraw.Draw(hi)
    clump = band_noise(n, 3, 10, rng)
    pal = np.array([(58, 86, 36), (70, 100, 40), (84, 112, 46), (50, 76, 32), (96, 120, 52), (64, 92, 44)], float)
    for i in range(int(n * n / 30)):
        x, y = rng.uniform(0, n), rng.uniform(0, n)
        L, W = rng.uniform(7, 14), rng.uniform(3.5, 6)
        a = rng.uniform(0, math.pi)
        c = pal[rng.integers(len(pal))] * rng.normal(1.0, 0.12) * (1 + 0.22 * clump[int(y), int(x)])
        col = tuple(int(v) for v in np.clip(c, 0, 255))
        hv = int(np.clip(120 + 100 * clump[int(y), int(x)] + rng.normal(0, 30), 0, 255))
        ca, sa = math.cos(a), math.sin(a)
        pts = [(L * ca * t - W * sa * s, L * sa * t + W * ca * s) for t, s in ((-1, 0), (-0.2, 1), (1, 0), (-0.2, -1))]
        for bx, by in wrapped_copies(x, y, n, L + 1):
            poly = [(bx + px, by + py) for px, py in pts]
            d.polygon(poly, fill=col)
            dh.polygon(poly, fill=hv)
    rgb = np.asarray(im, float)
    h = blur_wrap(np.asarray(hi, float) / 255.0, 1.0)
    rgb *= (0.8 + 0.35 * h)[..., None]
    return {"albedo": to_img(rgb), "normal": normal_from_height(h, 4.0), "tile_m": 1.6}


def leaf_card(n: int = 256, seed: int = 10) -> dict:
    """A spray of leaves on transparent ground, for alpha-cut cards round the crown's outline (RGBA PNG): a few
    twigs, each with a dozen small leaves, so the outline is broken and light shows through it."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (n, n), (60, 90, 40, 0))
    d = ImageDraw.Draw(im)
    pal = [(58, 86, 36), (72, 102, 40), (86, 114, 48), (50, 76, 32), (98, 122, 54), (66, 96, 42)]
    for twig in range(7):
        a0 = rng.uniform(0, 2 * math.pi)
        x, y = n / 2 + rng.normal(0, n * 0.06), n / 2 + rng.normal(0, n * 0.06)
        for step in range(14):
            a0 += rng.normal(0, 0.35)
            x, y = x + math.cos(a0) * n * 0.028, y + math.sin(a0) * n * 0.028
            if not (n * 0.08 < x < n * 0.92 and n * 0.08 < y < n * 0.92):
                break
            for side in (-1, 1):
                L, W = rng.uniform(9, 15), rng.uniform(4, 6.5)
                a = a0 + side * rng.uniform(0.5, 1.2)
                cx, cy = x + math.cos(a) * L * 0.8, y + math.sin(a) * L * 0.8
                ca, sa = math.cos(a), math.sin(a)
                k = 0.75 + 0.35 * rng.random()
                c = tuple(int(min(255, v * k)) for v in pal[rng.integers(len(pal))]) + (255,)
                d.polygon([(cx + L * ca * tt - W * sa * s_, cy + L * sa * tt + W * ca * s_)
                           for tt, s_ in ((-1, 0), (-0.2, 1), (1, 0), (-0.2, -1))], fill=c)
    return {"albedo": im, "normal": None, "tile_m": 1.0, "alpha": True}


TUFT_TILE_M = 0.25    # m of card width the tuft texture covers; it repeats along a card (ground.py)


def tuft(w: int = 512, h: int = 256, seed: int = 11) -> dict:
    """Grass blades growing up from the bottom edge on transparent ground (RGBA PNG), for the tufts along the lawn's
    edges: TUFT_TILE_M wide (0.5 mm a pixel across) and as tall as the card it is put on (6 to 15 cm, so 0.25 to
    0.6 mm a pixel up); it repeats across.

    Blades come in fans of 5 to 11 from one root, the way a mown lawn's edge grows, so the coarser mip levels a
    camera a few metres away samples still hold a ragged fringe rather than a smear. The lawn's own palette
    (`grass`), a little darker at the root and lighter and yellower at the tips; on average the lawn's colour.
    The colour under the transparent pixels is the blades' own, spread outwards, so mip levels that mix the two
    do not darken the blades' edges."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pal = np.array([(70, 104, 38), (84, 118, 44), (98, 128, 50), (60, 92, 34), (112, 136, 58),
                    (122, 134, 62), (92, 112, 46)], float)

    def blade(x0, hgt, lean, base_w, col):
        pts = [(x0 + lean * t ** 1.5, h - 1 - hgt * t) for t in np.linspace(0, 1, 8)]
        for k, (p, q) in enumerate(zip(pts[:-1], pts[1:])):
            t = k / 7
            c = col * (0.78 + 0.42 * t) + np.array([10, 6, 0]) * t      # darker root, lighter, yellower tip
            c = tuple(int(v) for v in np.clip(c, 0, 255)) + (255,)
            wid = max(1, int(round(base_w * (1 - 0.8 * t))))
            for dx in (-w, 0, w):                                     # drawn again across the side edges
                d.line([(p[0] + dx, p[1]), (q[0] + dx, q[1])], fill=c, width=wid)

    # low thatch first (behind), then the fans; each fan leans a little its own way, its blades spread round that
    for i in range(int(w * 0.9)):
        blade(rng.uniform(0, w), h * rng.uniform(0.12, 0.3), rng.normal(0, 6), rng.uniform(2, 3.5),
              pal[rng.integers(len(pal))] * rng.normal(0.95, 0.08))
    for f in range(int(w / 9)):
        x0 = rng.uniform(0, w)
        fan_lean = rng.normal(0, 0.1)
        col0 = pal[rng.integers(len(pal))]
        for b in range(int(rng.integers(5, 12))):
            hgt = h * min(0.98, rng.uniform(0.5, 1.0))
            ang = fan_lean + rng.normal(0, 0.18)
            blade(x0 + rng.normal(0, 3), hgt, math.tan(ang) * hgt, rng.uniform(3, 5.5),
                  col0 * rng.normal(1.0, 0.09))
    rgba = np.asarray(im, float)
    a = rgba[..., 3] / 255.0
    # spread the blades' colour into the transparent pixels (blur weighted by alpha, wrapping across)
    rgb = rgba[..., :3] * a[..., None]
    num = np.stack([blur_rect(rgb[..., k], 12) for k in range(3)], -1)
    den = blur_rect(a, 12)[..., None]
    fill = np.where(den > 1e-4, num / np.maximum(den, 1e-4), pal.mean(0))
    out = np.where(a[..., None] > 0, rgba[..., :3], fill)
    return {"albedo": Image.fromarray(np.dstack([np.clip(out, 0, 255), rgba[..., 3]]).astype(np.uint8), "RGBA"),
            "normal": None, "tile_m": TUFT_TILE_M, "alpha": True}


def blur_rect(a: np.ndarray, r: int) -> np.ndarray:
    """A wide box blur that wraps across (axis 1) and clamps up and down (axis 0): for filling colour under alpha."""
    for _ in range(3):
        a = sum(np.roll(a, k, 1) for k in range(-r, r + 1)) / (2 * r + 1)
        p = np.pad(a, ((r, r), (0, 0)), mode="edge")
        a = sum(p[r + k:r + k + a.shape[0]] for k in range(-r, r + 1)) / (2 * r + 1)
    return a


MAKERS = {"grass": grass, "walk": walk_concrete, "plaza": plaza_concrete, "asphalt": asphalt, "curb": curb_concrete,
          "domes": warning_domes, "paint": paint, "bark": bark, "leaves": leaves, "leaf_card": leaf_card, "tuft": tuft,
          "pavers": brick_pavers, "street": street_concrete}
# new kinds go at the end: a kind's place in this list is in its seed


def make_all(seed: int = 0) -> dict:
    """{name: {"albedo": PIL image, "normal": PIL image or None, "tile_m": float, "alpha": bool}}"""
    out = {}
    for k, (name, fn) in enumerate(MAKERS.items()):
        t = fn(seed=1000 * seed + k + 1)
        t.setdefault("alpha", False)
        out[name] = t
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="/tmp/ground_tex")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in MAKERS.items():
        if a.only and name not in a.only:
            continue
        t = fn()
        t["albedo"].save(out / f"{name}_albedo.png")
        if t.get("normal") is not None:
            t["normal"].save(out / f"{name}_normal.png")
        # 3 x 3 tiled, to look for seams and repeats
        alb = t["albedo"].convert("RGB")
        big = Image.new("RGB", (alb.width * 3, alb.height * 3))
        for i in range(3):
            for j in range(3):
                big.paste(alb, (i * alb.width, j * alb.height))
        big.thumbnail((1200, 1200))
        big.save(out / f"{name}_tiled.jpg", quality=88)
        print(name, alb.size, t["tile_m"], "m")
