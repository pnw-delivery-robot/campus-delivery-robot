#!/usr/bin/env python3
"""Building blocks for the landmarks layer (tools/unity_look/landmarks.py, docs/unity/layers.md).

A part (one file in tools/unity_look/landmark_parts/) gets a Kit and draws with it. Everything is in the campus
frame: metres, (e, n, u) = east, north, up; ground is kit.ground(e, n). Directions of a wall: p0 -> p1 with the
outside on the RIGHT hand when walking from p0 to p1 (a counter-clockwise outline, seen from above).

    m = kit.mesh()
    kit.box(m, "steel_dark", centre, size, yaw_deg)          # a box, turned about the vertical
    kit.beam(m, mat, p0, p1, w, d, section="I")              # a straight member between two points
    kit.cyl(m, mat, centre_bottom, r, h)                     # an upright cylinder
    kit.prism(m, mat, ring, z0, z1)                          # an outline pulled up, with top and bottom
    kit.slab(m, mat, ring, z0, z1, soffit="..")              # the same with another underside
    kit.facade(m, mat, p0, p1, z0, z1, openings)             # a wall with real window and door openings
    kit.hip_roof(m, mat, centre, (lx, ly), yaw, z, rise)     # hipped roof over a rectangle
    kit.gable_roof(m, mat, centre, (lx, ly), yaw, z, rise)
    kit.sign(m, "TEXT", p0, p1, z0, z1, ...)                 # lettering as a cut-out picture, our own drawing
    kit.node("lmk_x", m, category=, collider=, surface=, building_id=)
    kit.replaces("bldg_b13_walls")                           # the buildings / props node this stands in for
    kit.door(m, p0, p1, s0, s1, z0, z1, depth, glass=True)   # an entrance drawn by the part itself: leaves only

Doors that open: an opening of kit.facade becomes an entrance with leaves of their own (separate nodes, hinge at
the origin, opened in Unity by DoorController) when it is a 'door' fill standing on the ground, or when the part
marks it leaf=True (a glazed entrance drawn as glass); leaf=False keeps a 'door' fill a shut pane. The frame stays
in the wall. kit.finish_doors() (landmarks.py) gives each door to the building the part replaces, cuts a gap in the
part's collision walls at each one (0.05 m inside each side of the leaves, up to the leaves' top) and writes the
manifest's doors list, with the same keys as the buildings layer's.

Looks and shapes are ours, from our own notes in words. Never a photo, a Google picture or a traced drawing as a
texture or a mesh. Simulation only.
"""
from __future__ import annotations

import io
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/unity_look"))
import buildings as bld                        # noqa: E402  (its Mesh, Materials and GLB writer)
import unity_export as ue                      # noqa: E402

Mesh = bld.Mesh
v3 = bld.v3

# flat PBR colours: name -> (rgb linear 0..1, metallic, roughness, note)
FLAT = {
    "steel_grey": ((0.42, 0.43, 0.44), 0.7, 0.42, "painted or galvanised steel"),
    "steel_dark": ((0.055, 0.055, 0.06), 0.4, 0.45, "black painted steel"),
    "steel_rust": ((0.20, 0.085, 0.04), 0.2, 0.85, "weathering steel"),
    "steel_silver": ((0.62, 0.63, 0.65), 0.85, 0.3, "bright metal"),
    "bronze_bell": ((0.46, 0.33, 0.14), 0.9, 0.35, "cast bell metal"),
    "aluminium": ((0.70, 0.71, 0.72), 0.85, 0.35, "cast aluminium"),
    "stone_lion": ((0.62, 0.58, 0.50), 0.0, 0.85, "pale cut stone"),
    "concrete_pale": ((0.56, 0.55, 0.52), 0.0, 0.9, "pale concrete"),
    "concrete_dark": ((0.27, 0.27, 0.27), 0.0, 0.9, "dark ribbed concrete"),
    "roof_green_seam": ((0.07, 0.19, 0.16), 0.3, 0.5, "green standing-seam metal roof"),
    "panel_silver": ((0.50, 0.52, 0.54), 0.75, 0.34, "silver metal wall panel"),
    "panel_silver_lit": ((0.60, 0.62, 0.64), 0.75, 0.30, "silver metal wall panel, the face turned to the light"),
    "panel_silver_dim": ((0.40, 0.42, 0.44), 0.75, 0.38, "silver metal wall panel, the face turned away"),
    "glass_dark": ((0.035, 0.05, 0.06), 0.1, 0.08, "dark window glass, opaque: buildings are empty shells"),
    "frame_black": ((0.03, 0.03, 0.03), 0.3, 0.45, "black frame"),
    "sign_black": ((0.02, 0.02, 0.02), 0.1, 0.5, "black sign"),
    "sign_gold": ((0.58, 0.42, 0.16), 0.2, 0.5, "old-gold sign panel"),
    "sign_cream": ((0.80, 0.74, 0.60), 0.0, 0.6, "cream sign panel"),
    "emergency_red": ((0.55, 0.03, 0.03), 0.1, 0.45, "red emergency post"),
    "wood_totem": ((0.17, 0.085, 0.04), 0.0, 0.85, "carved wood"),
    "mulch": ((0.07, 0.045, 0.03), 0.0, 1.0, "bark mulch"),
    "shrub_green": ((0.07, 0.15, 0.045), 0.0, 0.95, "clipped shrub"),
    "flower_pink": ((0.50, 0.16, 0.28), 0.0, 0.9, "coneflowers"),
    "lamp_glass": ((0.85, 0.84, 0.78), 0.0, 0.4, "lamp lens, unlit"),
}


def flat_name(rgb):
    return "rgb_" + "_".join(f"{c:.3f}" for c in rgb)


class Kit:
    def __init__(self, truth: dict, ground, quick=False):
        self.truth, self._ground = truth, ground
        self.mats = bld.Materials(quick)
        self.nodes, self.replaced, self.motions, self.notes = [], [], [], []
        self.part = ""
        self._signs = {}
        self.doors, self.door_report = [], []    # manifest door entries; how they compare with the buildings layer's
        self.buildings_doors = []                # the buildings layer's doors (landmarks.py sets them), for the report
        self._pending = []                       # door openings waiting for finish_doors()
        self._leaf_meshes = {}

    # -- frame --------------------------------------------------------------------------------------------------
    def ground(self, e, n) -> float:
        """Height of the truth layer's ground (the surface one stands on) at a point."""
        return float(self._ground(e, n))

    def building(self, name) -> dict:
        """A building of campus_manifest.json by its name, else by a piece of its name."""
        hit = [b for b in self.truth["buildings"] if name.lower() == b["name"].lower()]
        hit = hit or [b for b in self.truth["buildings"] if name.lower() in b["name"].lower()]
        if len(hit) != 1:
            raise KeyError(f"{name}: {len(hit)} buildings match")
        return hit[0]

    # -- materials ----------------------------------------------------------------------------------------------
    def mat(self, name) -> str:
        """A material name: FLAT above, a texture of building_textures.py, 'base@r,g,b' tinted, or rgb:(r, g, b)."""
        if isinstance(name, tuple):
            nm = flat_name(name)
            if nm not in self.mats.defs:
                self.mats.defs[nm] = dict(tex=None, rgba=[*name, 1.0], metal=0.0, rough=0.7, tile=None, source="flat colour", size="")
            return nm
        if name in self.mats.defs:
            return name
        if name in FLAT:
            rgb, metal, rough, note = FLAT[name]
            self.mats.defs[name] = dict(tex=None, rgba=[*rgb, 1.0], metal=metal, rough=rough, tile=None,
                                        source="flat PBR colour: " + note, size="")
            return name
        return self.mats.get(name)

    def tile(self, name):
        t = self.mats.defs[self.mat(name)]["tile"]
        return t if t else (1.0, 1.0)

    # -- solids --------------------------------------------------------------------------------------------------
    @staticmethod
    def mesh() -> Mesh:
        return Mesh()

    def box(self, m, mat, c, size, yaw_deg=0.0, R=None, faces="all"):
        mat = self.mat(mat)
        if R is None:
            a = math.radians(yaw_deg)
            R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
        bld.box_mesh(m, mat, c, [s / 2 for s in size], R, self.tile(mat), faces)

    def beam(self, m, mat, p0, p1, w, d=None, section="box", up=(0, 0, 1), tw=None, tf=None):
        """A member from p0 to p1. w across, d deep (toward `up`). section 'box' or 'I' (flanges w wide, web d deep)."""
        d = d or w
        p0, p1 = v3(p0), v3(p1)
        L = float(np.linalg.norm(p1 - p0))
        x = (p1 - p0) / L
        u = v3(up)
        if abs(float(x @ (u / np.linalg.norm(u)))) > 0.98:
            u = v3((0, 1, 0)) if abs(x[1]) < 0.9 else v3((1, 0, 0))
        y = np.cross(u, x)
        y /= np.linalg.norm(y)
        z = np.cross(x, y)
        R = np.stack([x, y, z], axis=1)
        c = (p0 + p1) / 2
        if section == "box":
            return self.box(m, mat, c, (L, w, d), R=R)
        tw, tf = tw or 0.06 * d, tf or 0.09 * d
        self.box(m, mat, c, (L, tw, d - 2 * tf), R=R)
        for s in (-1, 1):
            self.box(m, mat, c + s * z * (d - tf) / 2, (L, w, tf), R=R)

    def cyl(self, m, mat, base, r, h, seg=20, r_top=None):
        """Upright cylinder (or cone piece) standing on `base`, closed at the top."""
        mat, b = self.mat(mat), v3(base)
        rt = r if r_top is None else r_top
        tw, th = self.tile(mat)
        slope = (r - rt) / max(h, 1e-6)
        for i in range(seg):
            a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
            am = (a0 + a1) / 2
            q = [b + v3((r * math.cos(a0), r * math.sin(a0), 0)), b + v3((r * math.cos(a1), r * math.sin(a1), 0)),
                 b + v3((rt * math.cos(a1), rt * math.sin(a1), h)), b + v3((rt * math.cos(a0), rt * math.sin(a0), h))]
            n = v3((math.cos(am), math.sin(am), slope))
            n /= np.linalg.norm(n)
            m.quad(mat, *q, n, [(r * a0 / tw, 0), (r * a1 / tw, 0), (r * a1 / tw, h / th), (r * a0 / tw, h / th)])
            if rt > 1e-6:
                m.tri(mat, (b + v3((0, 0, h)), q[3], q[2]), (0, 0, 1), ((0, 0),) * 3)

    def lathe(self, m, mat, base, profile, seg=24):
        """Turn a profile [(radius, height), ...] about the vertical through `base` (a bell, a bollard)."""
        for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
            self._ring(m, self.mat(mat), v3(base), r0, z0, r1, z1, seg)

    @staticmethod
    def _ring(m, mat, b, r0, z0, r1, z1, seg):
        dz, dr = z1 - z0, r1 - r0
        for i in range(seg):
            a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
            am = (a0 + a1) / 2
            n = v3((dz * math.cos(am), dz * math.sin(am), -dr))
            if np.linalg.norm(n) < 1e-9:
                continue
            n = n / np.linalg.norm(n)
            q = [b + v3((r * math.cos(a), r * math.sin(a), z)) for r, a, z in ((r0, a0, z0), (r0, a1, z0), (r1, a1, z1), (r1, a0, z1))]
            if r0 < 1e-6:
                m.tri(mat, (q[0], q[2], q[3]), n, ((0, 0),) * 3)
            elif r1 < 1e-6:
                m.tri(mat, (q[0], q[1], q[2]), n, ((0, 0),) * 3)
            else:
                m.quad(mat, *q, n)

    def cap(self, m, mat, ring, z, up=True):
        mat = self.mat(mat)
        ring = ccw(ring)
        tw, th = self.tile(mat)
        n = (0, 0, 1 if up else -1)
        for tri in ue.triangulate(ring):
            pts = [ring[i] if isinstance(i, (int, np.integer)) else i for i in tri]
            m.tri(mat, [(p[0], p[1], z) for p in pts], n, [(p[0] / tw, p[1] / th) for p in pts])

    def prism(self, m, mat, ring, z0, z1, top=None, bottom=None, sides=True):
        ring = ccw(ring)
        mt = self.mat(mat)
        tw, th = self.tile(mt)
        s = 0.0
        if sides:
            for a, b in zip(ring, ring[1:] + ring[:1]):
                L = math.dist(a, b)
                if L < 1e-6:
                    continue
                n = ((b[1] - a[1]) / L, -(b[0] - a[0]) / L, 0)
                m.quad(mt, (*a, z0), (*b, z0), (*b, z1), (*a, z1), n,
                       [(s / tw, z0 / th), ((s + L) / tw, z0 / th), ((s + L) / tw, z1 / th), (s / tw, z1 / th)])
                s += L
        self.cap(m, top or mat, ring, z1, True)
        self.cap(m, bottom or mat, ring, z0, False)

    def slab(self, m, mat, ring, z0, z1, soffit=None):
        self.prism(m, mat, ring, z0, z1, bottom=soffit or mat)

    # -- walls --------------------------------------------------------------------------------------------------
    def facade(self, m, mat, p0, p1, z0, z1, openings=(), s_uv=0.0, back=0.0, zones=()):
        """A wall face from p0 to p1 (outside on the right), z0..z1, with openings cut into it.

        Each opening: dict(s0, s1, z0, z1) in metres along the wall and height, plus
          fill    'glass' (default) | 'door' | 'blank' | 'hole'   material of the pane: glass_dark / door_dark / mat
          recess  depth of the pane behind the face (0.12)
          frame   frame material or None ('frame_black'); fw its width (0.05)
          cols, rows   panes across and up (1, 1): mullions between them
          sill, head   material of a projecting sill / head course, or None
        zones: [(z0, z1, material)] bands of another material across the whole wall.
        """
        p0, p1 = (float(p0[0]), float(p0[1])), (float(p1[0]), float(p1[1]))
        L = math.dist(p0, p1)
        d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
        n = (d[1], -d[0])

        def P(s, z, depth=0.0):
            return (p0[0] + s * d[0] - depth * n[0], p0[1] + s * d[1] - depth * n[1], z)
        ops = []
        for o in openings:
            q = dict(o)
            q["s0"], q["s1"] = max(0.0, q["s0"]), min(L, q["s1"])
            q["z0"], q["z1"] = max(z0, q["z0"]), min(z1, q["z1"])
            if q["s1"] - q["s0"] > 0.02 and q["z1"] - q["z0"] > 0.02:
                ops.append(q)
        zs = sorted({z0, z1, *(q[k] for q in ops for k in ("z0", "z1")), *(max(z0, min(z1, v)) for zn in zones for v in zn[:2])})
        for za, zb in zip(zs, zs[1:]):
            if zb - za < 1e-6:
                continue
            zm = (za + zb) / 2
            mt = self.mat(next((zn[2] for zn in zones if zn[0] <= zm <= zn[1]), mat))
            tw, th = self.tile(mt)
            cut = sorted((q["s0"], q["s1"]) for q in ops if q["z0"] < zm < q["z1"])
            s = 0.0
            for a, b in cut + [(L, L)]:
                if a - s > 1e-6:
                    m.quad(mt, P(s, za), P(a, za), P(a, zb), P(s, zb), (*n, 0),
                           [((s_uv + s) / tw, za / th), ((s_uv + a) / tw, za / th), ((s_uv + a) / tw, zb / th), ((s_uv + s) / tw, zb / th)])
                s = max(s, b)
        for q in ops:
            self._opening(m, mat, P, d, n, q)
        if back > 0:                                   # a plain inner face, so the wall is not see-through from behind
            mt = self.mat("interior")
            m.quad(mt, P(0, z0, back), P(L, z0, back), P(L, z1, back), P(0, z1, back), (-n[0], -n[1], 0))

    def _opening(self, m, wall_mat, P, d, n, q):
        s0, s1, a, b = q["s0"], q["s1"], q["z0"], q["z1"]
        r = q.get("recess", 0.12)
        rev = self.mat(q.get("reveal") or wall_mat)
        m.quad(rev, P(s0, a), P(s0, b), P(s0, b, r), P(s0, a, r), (d[0], d[1], 0))
        m.quad(rev, P(s1, a), P(s1, b), P(s1, b, r), P(s1, a, r), (-d[0], -d[1], 0))
        m.quad(rev, P(s0, b), P(s1, b), P(s1, b, r), P(s0, b, r), (0, 0, -1))
        m.quad(rev, P(s0, a), P(s1, a), P(s1, a, r), P(s0, a, r), (0, 0, 1))
        fill = q.get("fill", "glass")
        if fill == "hole":
            return
        pane = self.mat({"glass": q.get("glass", "glass_dark"), "door": q.get("door", "door_dark"), "blank": q.get("blank", wall_mat)}[fill])
        pm = m
        if fill in ("glass", "door") and self._door_like(q, P):
            pm = Mesh()                           # the shut pane, drawn only if no building takes the door
            self._pending.append(dict(part=self.part, m=m, fb=pm, P=P, d=d, n=n, q=dict(q), pane=pane))
        pm.quad(pane, P(s0, a, r), P(s1, a, r), P(s1, b, r), P(s0, b, r), (*n, 0), [(s0, a), (s1, a), (s1, b), (s0, b)])
        fr, fw = q.get("frame", "frame_black"), q.get("fw", 0.05)
        if fr:
            cols, rows = int(q.get("cols", 1)), int(q.get("rows", 1))
            fd = min(0.06, r)
            yaw = math.degrees(math.atan2(d[1], d[0]))
            for i in range(cols + 1):
                s = s0 + fw / 2 + (s1 - s0 - fw) * i / cols
                c = P(s, (a + b) / 2, r - fd / 2)
                self.box(pm, fr, c, (fw, fd, b - a), yaw)
            for j in range(rows + 1):
                z = a + fw / 2 + (b - a - fw) * j / rows
                self.box(pm, fr, P((s0 + s1) / 2, z, r - fd / 2), (s1 - s0, fd, fw), yaw)
        for key, z, h in (("sill", a, 0.10), ("head", b, 0.20)):
            if q.get(key):
                hh = q.get(key + "_h", h)
                zc = z - hh / 2 if key == "sill" else z + hh / 2
                yaw = math.degrees(math.atan2(d[1], d[0]))
                self.box(m, q[key], P((s0 + s1) / 2, zc, -0.02), (s1 - s0 + 0.16, 0.08, hh), yaw)

    def shell(self, m, hit, ring, z0, z1, mat, edges=None, parapet=0.0, roof="roof_membrane", coping="aluminium", open_edges=(), zones=()):
        """A block of building: walls round `ring` (counter-clockwise, see ccw), a flat roof at z1 - parapet, a coping.

        edges: {i: dict(openings=[...], mat=..., zones=[...])} for the wall from ring[i] to ring[i + 1].
        open_edges: walls left out (where another block joins). hit: a second mesh that gets the plain collision shell."""
        edges, n = edges or {}, len(ring)
        s = 0.0
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            L = math.dist(a, b)
            if i not in open_edges and L > 1e-6:
                e = edges.get(i, {})
                self.facade(m, e.get("mat", mat), a, b, z0, z1, e.get("openings", ()), s_uv=s, zones=e.get("zones", zones))
                if hit is not None:
                    self.facade(hit, "steel_grey", a, b, z0, z1)
                if coping:
                    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
                    self.box(m, coping, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z1 + 0.02), (L + 0.06, 0.36, 0.08), yaw)
                if parapet > 0:
                    self.facade(m, mat, b, a, z1 - parapet, z1)
            s += L
        self.cap(m, roof, ring, z1 - parapet, True)
        if hit is not None:
            self.cap(hit, "steel_grey", ring, z1 - parapet, True)

    @staticmethod
    def row(L, count, w, z0, z1, margin=0.0, **kw):
        """`count` equal openings w wide, evenly spread over a wall L long."""
        span = L - 2 * margin
        return [dict(s0=margin + span * (i + 0.5) / count - w / 2, s1=margin + span * (i + 0.5) / count + w / 2, z0=z0, z1=z1, **kw)
                for i in range(count)]

    # -- roofs ---------------------------------------------------------------------------------------------------
    def hip_roof(self, m, mat, c, size, yaw_deg, z, rise, overhang=0.4, fascia=0.2, soffit="siding_tan", ridge=None):
        """Hipped roof over a rectangle (lx by ly centred at c): a pyramid when square, else a ridge along the long side."""
        lx, ly = size[0] + 2 * overhang, size[1] + 2 * overhang
        a = math.radians(yaw_deg)
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])

        def Q(x, y, zz):
            p = R @ np.array([x, y]) + np.array(c[:2])
            return (p[0], p[1], zz)
        rl = max(0.0, lx - ly) if ridge is None else ridge
        along_x = lx >= ly
        if not along_x and ridge is None:
            rl = ly - lx
        r0, r1 = ((-rl / 2, 0), (rl / 2, 0)) if along_x else ((0, -rl / 2), (0, rl / 2))
        cs = [(-lx / 2, -ly / 2), (lx / 2, -ly / 2), (lx / 2, ly / 2), (-lx / 2, ly / 2)]
        ends = [(r0, r1), (r1, r1), (r1, r0), (r0, r0)] if along_x else [(r0, r0), (r0, r1), (r1, r1), (r1, r0)]
        for i in range(4):
            A, B = cs[i], cs[(i + 1) % 4]
            ra, rb = ends[i]
            self._slope(m, mat, [Q(*A, z + fascia), Q(*B, z + fascia), Q(*rb, z + fascia + rise), Q(*ra, z + fascia + rise)])
        ring = [Q(x, y, 0)[:2] for x, y in cs]
        self._band(m, mat, ring, z, z + fascia)
        self.cap(m, soffit, ring, z, False)

    def gable_roof(self, m, mat, c, size, yaw_deg, z, rise, overhang=0.4, fascia=0.2, gable=None, soffit="siding_tan"):
        """Two slopes with the ridge along the rectangle's first side (lx); `gable` fills the two triangles."""
        lx, ly = size[0] + 2 * overhang, size[1] + 2 * overhang
        a = math.radians(yaw_deg)
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])

        def Q(x, y, zz):
            p = R @ np.array([x, y]) + np.array(c[:2])
            return (p[0], p[1], zz)
        t = z + fascia
        for s in (-1, 1):
            self._slope(m, mat, [Q(-s * -lx / 2, s * ly / 2, t), Q(-s * lx / 2, s * ly / 2, t), Q(-s * lx / 2, 0, t + rise), Q(-s * -lx / 2, 0, t + rise)])
            if gable:
                gx = s * (lx / 2 - overhang)
                g = [Q(gx, -size[1] / 2, t), Q(gx, size[1] / 2, t), Q(gx, 0, t + rise * size[1] / ly)]
                nn = R @ np.array([s, 0.0])
                tw, th = self.tile(gable)
                m.tri(self.mat(gable), g, (nn[0], nn[1], 0), [(0, 0), (size[1] / tw, 0), (size[1] / 2 / tw, rise / th)])
        ring = [Q(x, y, 0)[:2] for x, y in ((-lx / 2, -ly / 2), (lx / 2, -ly / 2), (lx / 2, ly / 2), (-lx / 2, ly / 2))]
        self._band(m, mat, ring, z, t)
        self.cap(m, soffit, ring, z, False)

    def _slope(self, m, mat, q):
        mt = self.mat(mat)
        tw, th = self.tile(mt)
        q = [v3(p) for p in q]
        if np.linalg.norm(q[2] - q[3]) < 1e-6:
            q = q[:3]
        n = np.cross(q[1] - q[0], q[2] - q[0])
        n = n / np.linalg.norm(n)
        if n[2] < 0:
            n = -n
        x = (q[1] - q[0]) / np.linalg.norm(q[1] - q[0])
        y = np.cross(n, x)
        uv = [(float((p - q[0]) @ x) / tw, float((p - q[0]) @ y) / th) for p in q]
        m.tri(mt, (q[0], q[1], q[2]), n, (uv[0], uv[1], uv[2]))
        if len(q) == 4:
            m.tri(mt, (q[0], q[2], q[3]), n, (uv[0], uv[2], uv[3]))

    def _band(self, m, mat, ring, z0, z1):
        ring = ccw([tuple(p[:2]) for p in ring])
        mt = self.mat(mat)
        for a, b in zip(ring, ring[1:] + ring[:1]):
            L = math.dist(a, b)
            m.quad(mt, (*a, z0), (*b, z0), (*b, z1), (*a, z1), ((b[1] - a[1]) / L, -(b[0] - a[0]) / L, 0))

    # -- lettering -------------------------------------------------------------------------------------------------
    def sign(self, m, text, p0, p1, z0, z1, rgb=(0.02, 0.02, 0.02), back=None, proud=0.03, align="center", px_per_m=90, spacing=1.1):
        """Lettering on a wall from p0 to p1 (outside on the right), drawn with Pillow's built-in open font.

        back=None: cut-out letters (alpha mask) standing `proud` of the wall. back=(r, g, b): a painted board."""
        L = math.dist(p0[:2], p1[:2])
        H = z1 - z0
        key = (text, tuple(rgb), tuple(back) if back else None, round(L, 2), round(H, 2), align)
        if key not in self._signs:
            name = f"sign_{self.part}_{len(self._signs):02d}"
            png = draw_text(text, L, H, rgb, back, align, px_per_m, spacing)
            self._signs[key] = name
            self.mats.defs[name] = dict(tex=None, png=png, rgba=[1, 1, 1, 1], metal=0.0, rough=0.5, tile=None, mask=back is None,
                                        source="lettering drawn by " + __file__.split("/")[-1], size="")
        d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
        n = (d[1], -d[0])
        a = (p0[0] + proud * n[0], p0[1] + proud * n[1])
        b = (p1[0] + proud * n[0], p1[1] + proud * n[1])
        m.quad(self._signs[key], (*a, z0), (*b, z0), (*b, z1), (*a, z1), (*n, 0), [(0, 1), (1, 1), (1, 0), (0, 0)])

    # -- doors that open --------------------------------------------------------------------------------------------
    def _door_like(self, q, P):
        """An entrance: the part says so (leaf=...), or a 'door' fill at least 1.9 m tall standing on the ground."""
        if "leaf" in q:
            return bool(q["leaf"])
        if q.get("fill", "glass") != "door" or q["z1"] - q["z0"] < 1.9 or q["s1"] - q["s0"] < 0.7:
            return False
        out = P((q["s0"] + q["s1"]) / 2, q["z0"], -1.0)
        return q["z0"] - self.ground(out[0], out[1]) < 0.45

    def door_like(self, q, p0, p1) -> bool:
        """Will this opening of a wall p0 -> p1 become a door with leaves? A part that draws its own window frames
        (flat bars) skips them for such an opening and hands the kit its frame: the kit draws the door's."""
        if q.get("fill", "glass") not in ("glass", "door"):
            return False
        L = math.dist(p0[:2], p1[:2])
        d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
        return self._door_like(q, lambda s, z, dep=0.0: (p0[0] + s * d[0] - dep * d[1], p0[1] + s * d[1] + dep * d[0], z))

    def door(self, m, p0, p1, s0, s1, z0, z1, depth=0.1, glass=True, mat=None, frame="frame_black", leaves=None,
             swing="out", reach=None):
        """An entrance the part draws itself (its frame, its surround) on the wall p0 -> p1 (outside on the right):
        leaves fill s0..s1 (metres along the wall), z0..z1, their outer face `depth` behind the wall face. The part
        leaves that span open (no pane, a hole in its wall). glass: framed glass leaves (frame), else solid (mat).
        leaves 1 or 2 (by width when None); swing 'out', 'in' or 'up'; reach: metres out of the wall the collision
        gap goes (1.6), for a collision wall standing in front of the door (a porch)."""
        p0, p1 = (float(p0[0]), float(p0[1])), (float(p1[0]), float(p1[1]))
        L = math.dist(p0, p1)
        d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
        n = (d[1], -d[0])

        def P(s, z, dep=0.0):
            return (p0[0] + s * d[0] - dep * n[0], p0[1] + s * d[1] - dep * n[1], z)
        q = dict(s0=s0, s1=s1, z0=z0, z1=z1, recess=depth + LEAF_T, fill="glass" if glass else "door",
                 door=mat or "door_dark", frame=frame, fw=0.0, own_frame=True, swing=swing)
        if leaves:
            q["leaves"] = leaves
        if reach:
            q["reach"] = reach
        self._pending.append(dict(part=self.part, m=m, fb=None, P=P, d=d, n=n, q=q, pane=self.mat("glass_dark" if glass else q["door"])))

    def _leaf_local(self, kind, w, h, mat, frame):
        """One leaf in its own frame: hinge at the origin, x across to the free edge (or down, for an overhead door),
        y through it (thickness LEAF_T, centred), z up (or along the head). Shared by every leaf of the same size."""
        key = (kind, round(w, 3), round(h, 3), mat, frame)
        if key in self._leaf_meshes:
            return self._leaf_meshes[key], "lf_" + "_".join(str(k) for k in key)
        lm, t = Mesh(), LEAF_T
        if kind == "up":                                  # a panel door hanging from its head: x down, z along
            self.box(lm, mat, (h / 2, 0, w / 2), (h, t, w))
            for zz in np.arange(0.5, h - 0.2, 0.5):       # its panel joints, both faces
                for sy in (-1, 1):
                    self.box(lm, "frame_black", (zz, sy * (t / 2 + 0.004), w / 2), (0.02, 0.008, w - 0.05))
        elif kind == "glass":
            st, rail = 0.09, 0.22
            for c, sz in (((st / 2, 0, h / 2), (st, t, h)), ((w - st / 2, 0, h / 2), (st, t, h)),
                          ((w / 2, 0, rail / 2), (w - 2 * st, t, rail)), ((w / 2, 0, h - st / 2), (w - 2 * st, t, st))):
                self.box(lm, frame, c, sz)
            gm = self.mat("glass_dark")
            x0, x1, z0, z1 = st, w - st, rail, h - st
            for sy in (-1, 1):
                y = sy * 0.006
                q = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
                lm.quad(gm, *(q if sy < 0 else q[::-1]), (0, sy, 0))
                self.box(lm, "steel_silver", (w - 0.17, sy * (t / 2 + 0.035), 1.05), (0.03, 0.03, 0.7))
        else:
            self.box(lm, mat, (w / 2, 0, h / 2), (w, t, h))
            for sy in (-1, 1):
                self.box(lm, "steel_silver", (w - 0.12, sy * (t / 2 + 0.03), 1.0), (0.03, 0.05, 0.16))
        self._leaf_meshes[key] = lm
        return lm, "lf_" + "_".join(str(k) for k in key)

    def finish_doors(self):
        """Turn every pending door into leaves, frames and a collision gap; the rest back into shut panes."""
        by_part = {}
        for r in self.replaced:
            if "building_id" in r:
                by_part.setdefault(r["part"], []).append(r["building_id"])
        blds = {b["id"]: b for b in self.truth["buildings"]}
        count, gaps = {}, []
        for pd in self._pending:
            q, P = pd["q"], pd["P"]
            mid = P((q["s0"] + q["s1"]) / 2, q["z0"])
            best = None
            for bid in by_part.get(pd["part"], ()):
                ring = [(p["e"], p["n"]) for p in blds[bid]["footprint"]]
                dist = 0.0 if inside(mid, ring) else edge_dist(mid, ring)
                if dist < 8.0 and (best is None or dist < best[0]):
                    best = (dist, bid)
            if best is None:
                if pd["fb"] is not None:
                    pd["m"].add(pd["fb"])
                continue
            k = count[pd["part"]] = count.get(pd["part"], 0) + 1
            gaps += self._make_door(pd, best[1], k)
        self._cut_gaps(gaps)
        self._compare_doors(blds)

    def _make_door(self, pd, bid, k):
        """Frame pieces into the wall mesh, leaf nodes, the manifest entries. Returns the collision gaps to cut."""
        q, P, d, n, m, part = pd["q"], pd["P"], pd["d"], pd["n"], pd["m"], pd["part"]
        s0, s1, a, b = q["s0"], q["s1"], q["z0"], q["z1"]
        r = q.get("recess", 0.12)
        fr = None if q.get("own_frame") else q.get("frame", "frame_black")
        fw = q.get("fw", 0.05) if fr else 0.0
        fd = min(0.06, r)
        yaw = math.degrees(math.atan2(d[1], d[0]))
        glass = "glass" in pd["pane"] or (q.get("fill", "glass") == "glass")
        lo, hi = s0 + fw, s1 - fw
        cols = int(q.get("cols", 1))
        up = q.get("swing") == "up" or ("swing" not in q and not glass and hi - lo >= 2.4 and cols == 1)   # an overhead door
        top = b - fw if up or b - a <= 2.75 else a + 2.2   # a tall opening keeps a fixed light over the door
        if up:
            units = [[(lo, hi)]]
        else:
            nl, W = q.get("leaves"), hi - lo
            if nl is None:
                nl = 1 if W <= 1.35 else 2 if W <= 2.9 else cols if cols >= 3 and 0.7 <= W / cols <= 1.4 else 2
            lw = min(W / nl, 1.4 if nl > 1 else max(W, 0.6))
            c0 = (lo + hi) / 2 - lw * nl / 2
            spans = [(c0 + i * lw, c0 + (i + 1) * lw) for i in range(nl)]
            units = [spans[i:i + 2] for i in range(0, nl, 2)]
        # what stays in the wall: jambs, head, a transom bar and light, side lights, mullions between doors
        pane = pd["pane"] if glass else self.mat("glass_dark")
        fixed = []
        edge = lo
        for u in units:
            if u[0][0] - edge > 0.02:
                fixed.append((edge, u[0][0]))
            edge = u[-1][1]
        if hi - edge > 0.02:
            fixed.append((edge, hi))
        if top < b - fw - 0.05:
            pd_m = pane if glass else self.mat(q.get("door", "door_dark"))
            m.quad(pd_m, P(lo, top, r), P(hi, top, r), P(hi, b - fw, r), P(lo, b - fw, r), (*n, 0))
            if fr or q.get("own_frame"):
                self.box(m, q.get("frame") or "frame_black", P((lo + hi) / 2, top + 0.03, r - fd / 2), (hi - lo, fd, 0.06), yaw)
        for f0, f1 in fixed:
            m.quad(pane, P(f0, a, r), P(f1, a, r), P(f1, top, r), P(f0, top, r), (*n, 0))
        if fr:
            for s in [s0 + fw / 2, s1 - fw / 2] + [x for f in fixed for x in f if lo + 0.02 < x < hi - 0.02]:
                self.box(m, fr, P(s, (a + b) / 2, r - fd / 2), (fw, fd, b - a), yaw)
            self.box(m, fr, P((s0 + s1) / 2, b - fw / 2, r - fd / 2), (s1 - s0, fd, fw), yaw)
        # the leaves: outer face on the old pane's plane less LEAF_T, hinge at the jamb, a few mm clear all round
        dep = r - LEAF_T / 2 - 0.002
        kind = "up" if up else "glass" if glass else "solid"
        lmat = self.mat(q.get("door", "door_dark")) if kind != "glass" else None
        lfr = self.mat(q.get("frame") or "frame_black") if kind == "glass" else None
        gaps = []
        for j, u in enumerate(units):
            did = f"lmk_{part}_door{k:02d}" + (chr(ord("a") + j) if len(units) > 1 else "")
            names, hinges = [], []
            for i, (u0, u1) in enumerate(u):
                w = u1 - u0 - 2 * LEAF_CLEAR
                if up:
                    hinge = P(u0 + LEAF_CLEAR, top - LEAF_CLEAR, dep)
                    R = np.stack([np.array((0.0, 0, -1)), np.cross((d[0], d[1], 0), (0, 0, -1.0)), np.array((d[0], d[1], 0))], 1)
                    h = top - a - 0.01 - LEAF_CLEAR
                    name = did + "_leaf"
                else:
                    right = len(u) == 2 and i == 1
                    hinge = P(u1 - LEAF_CLEAR if right else u0 + LEAF_CLEAR, a + 0.01, dep)
                    x = np.array((-d[0], -d[1], 0)) if right else np.array((d[0], d[1], 0))
                    R = np.stack([x, np.cross((0, 0, 1.0), x), np.array((0, 0, 1.0))], 1)
                    h = top - a - 0.01 - LEAF_CLEAR
                    name = did + ("_leaf" if len(u) == 1 else "_r" if right else "_l")
                local, share = self._leaf_local(kind, w, h, lmat, lfr)
                world = Mesh()
                for mt, tris in local.t.items():
                    for p, nn, uv in tris:
                        world.tri(mt, p @ R.T + np.array(hinge), nn @ R.T, uv)
                self.nodes.append(dict(name=name, mesh=world, local=local, R=R, share=share, category="door_leaf", collider="box",
                                       surface="door", building_id=bid, static=False, pivot=tuple(float(v) for v in hinge),
                                       part=part))
                names.append(name)
                hinges.append({"e": round(float(hinge[0]), 4), "n": round(float(hinge[1]), 4), "u": round(float(hinge[2]), 4)})
            c = P((u[0][0] + u[-1][1]) / 2, a, dep)
            self.doors.append({"id": did, "building_id": bid, "leaf_nodes": names, "hinge_l": hinges[0], "hinge_r": hinges[-1],
                               "open_deg": 90, "swing": "up" if up else q.get("swing", "out"),
                               "width_m": round(u[-1][1] - u[0][0], 3), "height_m": round(top - a, 3), "approximate": True,
                               "source": f"landmark part {part}: the entrance it draws (landmark_parts/{part}.py notes)",
                               "kind": "overhead" if up else kind, "leaves": len(u), "part": part,
                               "centre": {"e": round(c[0], 4), "n": round(c[1], 4), "u": round(c[2], 4)},
                               "normal_e": round(n[0], 4), "normal_n": round(n[1], 4)})
            gaps.append(dict(part=part, P0=np.array(P(0, 0, dep)[:2]), d=np.array(d), n=np.array(n), s0=u[0][0] + 0.05,
                             s1=u[-1][1] - 0.05, z0=a - 3.0, z1=max(top - 0.005, a + WALK_HEAD), reach=q.get("reach", 1.6), back=0.8))
        return gaps

    def _cut_gaps(self, gaps):
        """Take every collision wall facing a door out of the door's box: a gap the leaves stand in."""
        for nd in self.nodes:
            if nd["category"] != "landmark_collision":
                continue
            mine = [gp for gp in gaps if gp["part"] == nd["part"]]
            if not mine:
                continue
            m = nd["mesh"]
            for mt in list(m.t):
                out = []
                for p, nn, uv in m.t[mt]:
                    polys = [(p, uv)]
                    for gp in mine:
                        if abs(nn[0] * gp["n"][0] + nn[1] * gp["n"][1]) < 0.7:
                            continue
                        polys = [r for pl in polys for r in cut_box(pl, gp)]
                    for pts, uvs in polys:
                        for i in range(1, len(pts) - 1):
                            out.append((np.array([pts[0], pts[i], pts[i + 1]]), nn, np.array([uvs[0], uvs[i], uvs[i + 1]])))
                m.t[mt] = out

    def _compare_doors(self, blds):
        """For the report: each buildings-layer door of a replaced building and the nearest landmark door facing its way."""
        for bd in self.buildings_doors:
            if not any(r.get("building_id") == bd["building_id"] for r in self.replaced):
                continue
            c = np.array((bd["centre"]["e"], bd["centre"]["n"]))
            best = None
            for ld in self.doors:
                if ld["building_id"] != bd["building_id"] or ld["normal_e"] * bd["normal_e"] + ld["normal_n"] * bd["normal_n"] < 0.5:
                    continue
                dist = float(np.linalg.norm(c - (ld["centre"]["e"], ld["centre"]["n"])))
                if best is None or dist < best[0]:
                    best = (dist, ld["id"])
            if best:
                for ld in self.doors:
                    if ld["id"] == best[1] and (not ld.get("buildings_door") or ld["buildings_door_m"] > best[0]):
                        ld["buildings_door"], ld["buildings_door_m"] = bd["id"], round(best[0], 2)
            self.door_report.append({"buildings_door": bd["id"], "building_id": bd["building_id"], "kind": bd.get("kind", ""),
                                     "nearest_landmark_door": best[1] if best else "", "metres": round(best[0], 2) if best else -1.0})
        for ld in self.doors:
            ld.setdefault("buildings_door", "")
            ld.setdefault("buildings_door_m", -1.0)

    # -- output ----------------------------------------------------------------------------------------------------
    def node(self, name, mesh, category="landmark", collider="none", surface="none", building_id="", static=True, pivot=None):
        """One scene object. pivot=(e, n, u): the node's own origin (for something that moves, with static=False)."""
        if not name.startswith("lmk_"):
            raise ValueError(f"{name}: landmark nodes start with lmk_")
        if mesh.ntri():
            self.nodes.append(dict(name=name, mesh=mesh, category=category, collider=collider, surface=surface,
                                   building_id=building_id, static=static, pivot=pivot, part=self.part))

    def collider(self, name, mesh, surface="structure", building_id=""):
        """An unseen, simpler collision mesh (for LiDAR and the cart) beside detailed looks."""
        self.node(name, mesh, category="landmark_collision", collider="mesh", surface=surface, building_id=building_id)
        if self.nodes and self.nodes[-1]["name"] == name:
            self.nodes[-1]["render"] = False

    def replaces(self, *names):
        """Nodes of the buildings or props layer this part stands in for: Unity hides them and drops their colliders."""
        self.replaced += [dict(name=n, part=self.part) for n in names]

    def replaces_building(self, b: dict):
        """Every node of one building in the buildings layer, its doors included."""
        self.replaced.append(dict(building_id=b["id"], part=self.part))

    def motion(self, node, kind, axis, degrees, seconds, note=""):
        """Something that moves in Unity (LandmarkMotion.cs): kind 'swing' (to and fro) or 'spin'. axis: (e, n, u)."""
        self.motions.append(dict(node=node, kind=kind, axis_e=float(axis[0]), axis_n=float(axis[1]), axis_u=float(axis[2]),
                                 degrees=float(degrees), seconds=float(seconds), note=note))

    def note(self, what, source, confidence):
        """Where a choice came from. Every part notes its sizes: confidence 'measured' | 'stated' | 'seen' | 'guess'."""
        if confidence not in ("measured", "stated", "seen", "guess"):
            raise ValueError(confidence)
        self.notes.append(dict(part=self.part, what=what, source=source, confidence=confidence))


LEAF_T = 0.045                                   # door leaf thickness
LEAF_CLEAR = 0.004                               # leaf to frame and leaf to leaf, each side
# The collision gap of a door reaches at least this high over its sill, above a low head too: Unity's walk-around
# camera (a 1.8 m CharacterController with 0.08 m skin) rises by its 0.35 m step offset as it moves and would catch
# the head's collision. The head is still drawn; only its collision band goes.
WALK_HEAD = 2.45


def inside(pt, ring) -> bool:
    """Even-odd point in polygon on the ground plan."""
    x, y, ins = pt[0], pt[1], False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            ins = not ins
    return ins


def edge_dist(pt, ring) -> float:
    best = 1e9
    for a, b in zip(ring, ring[1:] + ring[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((pt[0] - a[0]) * dx + (pt[1] - a[1]) * dy) / max(dx * dx + dy * dy, 1e-12)))
        best = min(best, math.hypot(pt[0] - a[0] - t * dx, pt[1] - a[1] - t * dy))
    return best


def cut_box(poly, gp):
    """The parts of a polygon (points, uvs) outside a door's gap box: s along the wall s0..s1, o out of it -back..reach,
    z0..z1. Clipped plane by plane; what is inside all six planes is dropped."""
    pts, uvs = [np.asarray(p, float) for p in poly[0]], [np.asarray(u, float) for u in poly[1]]

    def f(p, ax, v, sg):
        q = p[:2] - gp["P0"]
        c = (float(q @ gp["d"]), float(q @ gp["n"]), float(p[2]))[ax]
        return sg * (c - v)
    planes = [(0, gp["s0"], 1), (0, gp["s1"], -1), (1, -gp["back"], 1), (1, gp["reach"], -1), (2, gp["z0"], 1), (2, gp["z1"], -1)]
    for pl in planes:
        if all(f(p, *pl) <= 1e-9 for p in pts):
            return [(pts, uvs)]
    keep, rest = [], (pts, uvs)
    for pl in planes:
        P, U = rest
        fs = [f(p, *pl) for p in P]
        inn, out = ([], []), ([], [])
        for i in range(len(P)):
            j = (i + 1) % len(P)
            here = [(P[i], U[i])]
            if fs[i] * fs[j] < 0 and abs(fs[i]) > 1e-9 and abs(fs[j]) > 1e-9:
                t = fs[i] / (fs[i] - fs[j])
                here.append((P[i] + t * (P[j] - P[i]), U[i] + t * (U[j] - U[i])))
            for k, (x, u) in enumerate(here):
                for side, ok in ((inn, k > 0 or fs[i] >= -1e-9), (out, k > 0 or fs[i] <= 1e-9)):
                    if ok:
                        side[0].append(x)
                        side[1].append(u)
        if len(out[0]) >= 3 and area3(out[0]) > 1e-8:
            keep.append(out)
        if len(inn[0]) < 3 or area3(inn[0]) <= 1e-8:
            return keep
        rest = inn
    return keep


def area3(pts):
    s = np.zeros(3)
    for i in range(1, len(pts) - 1):
        s += np.cross(pts[i] - pts[0], pts[i + 1] - pts[0])
    return float(np.linalg.norm(s)) / 2


def ccw(ring):
    ring = [(float(p[0]), float(p[1])) for p in ring]
    if math.dist(ring[0], ring[-1]) < 1e-9:
        ring = ring[:-1]
    return ring if ue.area2d(ring) > 0 else ring[::-1]


def rect(c, size, yaw_deg=0.0):
    """The four corners of a rectangle centred at c, counter-clockwise."""
    a = math.radians(yaw_deg)
    return [(c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))
            for x, y in ((-size[0] / 2, -size[1] / 2), (size[0] / 2, -size[1] / 2), (size[0] / 2, size[1] / 2), (-size[0] / 2, size[1] / 2))]


def draw_text(text, w_m, h_m, rgb, back, align, px_per_m, spacing) -> bytes:
    W, H = max(8, int(w_m * px_per_m)), max(8, int(h_m * px_per_m))
    k = min(1.0, 1024 / max(W, H))
    W, H = int(W * k), int(H * k)
    to8 = [int(round(255 * (c ** (1 / 2.2)))) for c in rgb]
    bg = tuple(int(round(255 * (c ** (1 / 2.2)))) for c in back) + (255,) if back else (*to8, 0)
    im = Image.new("RGBA", (W, H), bg)
    dr = ImageDraw.Draw(im)
    lines = text.split("\n")
    size = int(H / (len(lines) * spacing))
    pad = 0 if back is None else 0.06 * H
    while size > 4:
        f = ImageFont.load_default(size)
        if max(dr.textlength(t, font=f) for t in lines) <= W - 2 * pad and size * spacing * len(lines) <= H - 2 * pad + 1:
            break
        size -= 1
    step = size * spacing
    y = (H - step * len(lines)) / 2 + step / 2
    for t in lines:
        x, anchor = {"center": (W / 2, "mm"), "left": (pad, "lm"), "right": (W - pad, "rm")}[align]
        dr.text((x, y), t, font=f, fill=(*to8, 255), anchor=anchor, stroke_width=max(1, size // 28), stroke_fill=(*to8, 255))
        y += step
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return b.getvalue()
