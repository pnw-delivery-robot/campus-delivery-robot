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
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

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
    PAVE_UP = 0.012              # a part's own paving over the ground layer's (m), 4 mm over its lawn too (chosen)

    def __init__(self, truth: dict, ground, quick=False):
        self.truth, self._ground = truth, ground
        self.mats = bld.Materials(quick)
        self.nodes, self.replaced, self.motions, self.notes = [], [], [], []
        self.open_fronts = []                 # places inside a truth outline that are open to the outdoors (open_front)
        self.eaves = {}                       # building id -> how far its walls stand inside the truth outline, and the walls
        self.ramps = []                       # ramps a part builds itself, top and foot: tests/campus_ways_check.py rolls down them
        self.open_airs = []                              # outdoor places under a roof: open_air()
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

    def flight(self, meshes, mat, a, b, w, za, zb, base):
        """A solid ramp, w wide, from the middle of its one end a (top at za) to b (zb), down to `base`, in each of `meshes`.
        za = zb: a level landing."""
        self.ramps.append({"part": self.part, "top": [*a, za], "foot": [*b, zb], "width_m": w})
        L = math.dist(a, b)
        nx, ny = -(b[1] - a[1]) / L * w / 2, (b[0] - a[0]) / L * w / 2
        ring = [(a[0] + nx, a[1] + ny, za), (a[0] - nx, a[1] - ny, za), (b[0] - nx, b[1] - ny, zb), (b[0] + nx, b[1] + ny, zb)]
        mt = self.mat(mat)
        tw, th = self.tile(mt)
        up = v3(((a[0] - b[0]) * (zb - za) / L, (a[1] - b[1]) * (zb - za) / L, L))
        for m in meshes:
            m.quad(mt, *ring, up / np.linalg.norm(up), [(0, 0), (w / tw, 0), (w / tw, L / th), (0, L / th)])
            for p, q in zip(ring, ring[1:] + ring[:1]):
                d = math.dist(p[:2], q[:2])
                m.quad(mt, (p[0], p[1], base), (q[0], q[1], base), q, p, ((q[1] - p[1]) / d, (p[0] - q[0]) / d, 0),
                       [(0, base / th), (d / tw, base / th), (d / tw, q[2] / th), (0, p[2] / th)])

    def way(self, meshes, mat, pts, w, base, ramp=True):
        """A solid ramp that bends: w wide along pts (x, y, height), from its top down to its foot, mitred at the bends.
        ramp False: a wall with a sloping top, nothing to roll on. Returns its left and right edges."""
        P, n = np.array(pts, float), len(pts)
        d = np.diff(P[:, :2], axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None]
        t = np.array([d[max(i - 1, 0)] + d[min(i, n - 2)] for i in range(n)])
        t /= np.linalg.norm(t, axis=1)[:, None]
        out = np.c_[-t[:, 1], t[:, 0], np.zeros(n)] * (w / 2 / np.array([t[i] @ d[min(i, n - 2)] for i in range(n)]))[:, None]
        left, right = P + out, P - out
        self.ramps += [{"part": self.part, "top": p.tolist(), "foot": q.tolist(), "width_m": w} for p, q in zip(P, P[1:]) if ramp]
        self.ruled(meshes, mat, left, right)
        for e, f in ((right, 1), (left, -1)):
            foot = e * (1, 1, 0) + (0, 0, base)
            self.ruled(meshes, mat, *((e, foot) if f > 0 else (foot, e)))
        for i, j in ((0, 1), (-1, -2)):                       # its two ends
            p, q = (left[i], right[i]) if i == 0 else (right[i], left[i])
            u = P[i, :2] - P[j, :2]
            for m in meshes:
                m.quad(self.mat(mat), (*p[:2], base), (*q[:2], base), tuple(q), tuple(p), (*(u / np.linalg.norm(u)), 0.0))
        return left, right

    def ruled(self, meshes, mat, A, B):
        """The strip between two lines of as many points (x, y, height) each: B is on the right of A, seen from the face's front."""
        mt = self.mat(mat)
        tw, th = self.tile(mt)
        A, B = np.array(A, float), np.array(B, float)
        s = 0.0
        for i in range(len(A) - 1):
            a, b, c, d = A[i], B[i], B[i + 1], A[i + 1]
            e = s + float(np.linalg.norm((c + d - a - b) / 2))
            wa, wb = np.linalg.norm(b - a) / tw, np.linalg.norm(c - d) / tw
            for T, uv in (((a, b, c), ((0, s / th), (wa, s / th), (wb, e / th))), ((a, c, d), ((0, s / th), (wb, e / th), (0, e / th)))):
                nn = np.cross(T[1] - T[0], T[2] - T[0])
                if np.linalg.norm(nn) > 1e-6:
                    for m in meshes:
                        m.tri(mt, T, tuple(nn / np.linalg.norm(nn)), uv)
            s = e

    def pipe_rail(self, m, pts, mat="steel_dark"):
        """A pipe railing over the points (x, y, height of the floor there): two rails and a post at least every 1.5 m."""
        for p, q in zip(pts, pts[1:]):
            for h in (0.5, 0.92):
                self.beam(m, mat, (p[0], p[1], p[2] + h), (q[0], q[1], q[2] + h), 0.045, 0.045)
            k = max(1, math.ceil(math.dist(p[:2], q[:2]) / 1.5))
            for i in range(k + 1):
                x, y, z = (p[j] + (q[j] - p[j]) * i / k for j in range(3))
                self.beam(m, mat, (x, y, z - 0.03), (x, y, z + 0.92), 0.045, 0.045)

    def slab(self, m, mat, ring, z0, z1, soffit=None):
        self.prism(m, mat, ring, z0, z1, bottom=soffit or mat)

    # -- walls --------------------------------------------------------------------------------------------------
    def facade(self, m, mat, p0, p1, z0, z1, openings=(), s_uv=0.0, back=0.0, zones=()):
        """A wall face from p0 to p1 (outside on the right), z0..z1, with openings cut into it.

        Each opening: dict(s0, s1, z0, z1) in metres along the wall and height, plus
          fill    'glass' (default) | 'door' | 'blank' | 'hole'   material of the pane: glass_dark / door_dark / mat
          recess  depth of the pane behind the face (0.12); 0 with 'hole': no reveals either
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
        if q.get("fill") == "hole" and r <= 0:         # the wall is just not there (another block stands against it)
            return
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
            self.cap(hit, "steel_grey", ring, z0, False)          # closed below too (z0 is under the ground): a solid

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
                if overhang > 0:                    # the eave past the gable is a box: its lid, or one looks in over the fascia
                    e = s * lx / 2
                    m.quad(self.mat(mat), Q(gx, -ly / 2, t), Q(e, -ly / 2, t), Q(e, ly / 2, t), Q(gx, ly / 2, t), (0, 0, 1))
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
             swing="out", reach=None, back=None):
        """An entrance the part draws itself (its frame, its surround) on the wall p0 -> p1 (outside on the right):
        leaves fill s0..s1 (metres along the wall), z0..z1, their outer face `depth` behind the wall face. The part
        leaves that span open (no pane, a hole in its wall). glass: framed glass leaves (frame), else solid (mat).
        leaves 1 or 2 (by width when None); swing 'out', 'in' or 'up'; reach: metres out of the wall the collision
        gap goes (1.6), for a collision wall standing in front of the door (a porch); back: metres into the wall it goes
        (0.8), for a door across a corner with the corner's walls behind it."""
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
        if back:
            q["back"] = back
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
                rings = [[(p["e"], p["n"]) for p in o] for o in       # its outline, and its low parts outside it
                         [blds[bid]["footprint"]] + [q_["outline"] for q_ in blds[bid].get("low_parts") or []]]
                dist = min(0.0 if inside(mid, ring) else edge_dist(mid, ring) for ring in rings)
                if dist < 8.0 and (best is None or dist < best[0]):
                    best = (dist, bid)
            if best is None:
                if pd["fb"] is not None:
                    pd["m"].add(pd["fb"])
                continue
            k = count[pd["part"]] = count.get(pd["part"], 0) + 1
            gaps += self._make_door(pd, best[1], k)
        self._open_joins()
        self._hollow_colliders()
        self._cut_gaps(gaps)
        self._cut_doubles()
        self._compare_doors(blds)

    def _open_joins(self):
        """Blocks that touch are one hollow volume. Where two blocks are joined side by side, each draws its own end
        wall on the join, back to back: from inside, a wall where the blocks open into each other; from outside it is
        never seen. A seen wall standing on a collision wall (within JOIN_PLANE of its plane) is taken out where the
        collision solid lies on both its sides (HOLLOW_AT out in front, JOIN_BACK behind; the same solid the hollow
        rule reads before it runs) and the block in front is drawn round (enclosed), so a block that is only a
        collision box (under a canopy, say) never opens a seen wall to the open air."""
        coll = [nd["mesh"].t for nd in self.nodes if nd["category"] == "landmark_collision"]
        if not coll:
            return
        merged = {}
        for t in coll:
            for mt, tris in t.items():
                merged.setdefault(mt, []).extend(tris)
        flat = [(p, nn, None) for tris in merged.values() for p, nn, _ in tris if abs(nn[2]) >= 0.05]
        if not flat:
            return
        FLO = np.array([p[:, :2].min(0) for p, _, _ in flat])
        FHI = np.array([p[:, :2].max(0) for p, _, _ in flat])
        import shapely
        planes = [(np.array([nn[0], nn[1]]) / math.hypot(nn[0], nn[1]), p) for tris in merged.values()
                  for p, nn, _ in tris if abs(nn[2]) < 0.05 and math.hypot(nn[0], nn[1]) > 1e-9]
        if not planes:
            return
        PN = np.array([h for h, _ in planes])
        PO = np.array([h @ p[0, :2] for h, p in planes])
        tree = shapely.STRtree([_trace(p) for _, p in planes])
        CUP = np.array([p for _, p in planes])           # the collision's walls: where a ray may leave its solid
        CLO, CHI = CUP.min(1), CUP.max(1)
        ctree = shapely.STRtree(shapely.box(CLO[:, 0], CLO[:, 1], CHI[:, 0] + 1e-6, CHI[:, 1] + 1e-6))

        def _ray_tris(O, D, t_max, P_, LO, HI, tr):
            """(ray index, triangle index, t) of every level ray O + t D (t up to t_max) meeting a triangle of P_."""
            li, k = tr.query(shapely.linestrings(np.stack([O[:, :2], (O + D * t_max[:, None])[:, :2]], 1)))
            z_ = O[li, 2]
            keep = (LO[k, 2] <= z_) & (HI[k, 2] >= z_)
            li, k = li[keep], k[keep]
            T = P_[k]
            Dl = D[li]
            e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
            pv = np.cross(Dl, e2)
            det = (e1 * pv).sum(1)
            ok = np.abs(det) > 1e-12
            inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
            tv = O[li] - T[:, 0]
            u = (tv * pv).sum(1) * inv
            qv = np.cross(tv, e1)
            v = (qv * Dl).sum(1) * inv
            t = (e2 * qv).sum(1) * inv
            hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 0) & (t <= t_max[li])
            return li[hit], k[hit], t[hit]
        # the seen faces: what a join's other block must close the view with
        seen_ = [(p, nn) for nd in self.nodes if nd["category"] not in ("landmark_collision", "door_leaf") and "local" not in nd
                 for tris in nd["mesh"].t.values() for p, nn, _ in tris if math.hypot(nn[0], nn[1]) > 1e-9]
        # the seen floors and roofs: where a join's cut may end in height (a lower block's roof below its parapet)
        VZ = np.array([p[:, 2].mean() for nd in self.nodes if nd["category"] not in ("landmark_collision", "door_leaf")
                       and "local" not in nd for tris in nd["mesh"].t.values() for p, nn, _ in tris
                       if nn[2] > 0.95 and np.ptp(p[:, 2]) < 0.005 and _area(p) > JOIN_ROOF])
        VB = np.array([np.r_[p[:, :2].min(0), p[:, :2].max(0)] for nd in self.nodes
                       if nd["category"] not in ("landmark_collision", "door_leaf") and "local" not in nd
                       for tris in nd["mesh"].t.values() for p, nn, _ in tris
                       if nn[2] > 0.95 and np.ptp(p[:, 2]) < 0.005 and _area(p) > JOIN_ROOF]).reshape(-1, 4)
        VT = [shapely.Polygon(p[:, :2]) for nd in self.nodes if nd["category"] not in ("landmark_collision", "door_leaf")
              and "local" not in nd for tris in nd["mesh"].t.values() for p, nn, _ in tris
              if nn[2] > 0.95 and np.ptp(p[:, 2]) < 0.005 and _area(p) > JOIN_ROOF]
        STP = np.array([p for p, _ in seen_])
        STN = np.array([nn for _, nn in seen_], float)
        # which seen faces stand on a collision wall (a join's wall stands on the walls of both blocks' boxes; an outer
        # wall set back inside a larger collision, under an overhang, does not)
        STH = STN[:, :2] / np.linalg.norm(STN[:, :2], axis=1, keepdims=True)
        vi, ci = tree.query([_trace(p) for p in STP], predicate="dwithin", distance=JOIN_PLANE)
        ok_ = (np.abs(np.abs((PN[ci] * STH[vi]).sum(1)) - 1.0) < 0.01) & \
            (np.abs((PN[ci] * STP[vi, :, :2].mean(1)).sum(1) - PO[ci]) < JOIN_PLANE)
        SONP = np.zeros(len(STP), bool)
        SONP[vi[ok_]] = True
        SLO, SHI = STP.min(1), STP.max(1)
        stree = shapely.STRtree(shapely.box(SLO[:, 0], SLO[:, 1], SHI[:, 0] + 1e-6, SHI[:, 1] + 1e-6))
        memo = {}

        def enclosed(F, solid, h):
            """For each point of F (inside a join's other block): level rays every 45 degrees meet a seen face before
            they leave that block's solid (0.2 m past it), all but JOIN_OPEN of them (out through a door's opening,
            whose leaves are nodes of their own), and the nearest face each meets is seen from its back or is a
            join's wall (this one or another: inside the solid and standing on a collision wall): the point is inside
            a drawn volume, not in a collision box alone, beside a thin panel or under an overhang the collision
            shuts. Kept for each JOIN_CELL cell."""
            F = np.asarray(F, float).reshape(-1, 3)
            hk = round(math.degrees(math.atan2(h[1], h[0])))
            keys = [(*c, hk) for c in np.round(F / JOIN_CELL).astype(int).tolist()]
            new_ = [i for i, k_ in enumerate(keys) if k_ not in memo]
            if new_:
                for i, r_ in zip(new_, _enclosed(F[new_], solid, h)):
                    memo[keys[i]] = r_
            return np.array([memo[k_] for k_ in keys], bool)

        def _enclosed(Q, solid, h):
            n = len(Q)
            A = np.radians(np.arange(0, 360, 45) + 7.0)
            DD = np.c_[np.cos(A), np.sin(A), np.zeros(len(A))]
            O = np.repeat(Q, len(A), 0)                   # every point's eight rays at once
            D = np.tile(DD, (n, 1))
            m = len(O)
            # where each ray leaves the solid: the nearest collision wall it crosses with the solid ending past it
            li, _, t = _ray_tris(O, D, np.full(m, JOIN_REACH), CUP, CLO, CHI, ctree)
            out_ = ~solid(O[li] + D[li] * (t + 0.02)[:, None])
            t_exit = np.full(m, JOIN_REACH)
            np.minimum.at(t_exit, li[out_], t[out_])
            t_max = t_exit + 0.2
            li, k, t = _ray_tris(O, D, t_max, STP, SLO, SHI, stree)
            Dl = D[li]
            # a seen wall with the solid on both its sides (the one being opened, another join's) closes that way too
            inner_ = solid(O[li] + Dl * (t - 0.05)[:, None]) & solid(O[li] + Dl * (t + 0.05)[:, None])
            t0 = np.full(m, np.inf)
            np.minimum.at(t0, li, t)
            good = (t < t0[li] + 0.01) & (((STN[k] * Dl).sum(1) > 0.0) | (inner_ & SONP[k]))
            closed = np.zeros(m, bool)
            closed[li[good]] = True
            # a parapet drawn on both sides of one plane: just over a roof (JOIN_OVER), looked at from its inner side
            over = np.array([any(shapely.contains_xy(VT[r], x, y) for r in np.flatnonzero(
                (VZ > max(z - JOIN_OVER, JOIN_LOW)) & (VZ < z) & np.all(VB[:, :2] <= (x, y), 1) & np.all(VB[:, 2:] >= (x, y), 1)))
                for x, y, z in Q])
            back = (t < t0[li] + 0.01) & ((STN[k] * Dl).sum(1) < 0.0) & ~(inner_ & SONP[k]) & over[li // len(A)]
            closed[li[back]] = False                      # (and there no ray at all may leave: in a corner few can)
            return (~closed).reshape(n, len(A)).sum(1) <= np.where(over, 0, JOIN_OPEN)

        for nd in self.nodes:
            if nd["category"] in ("landmark_collision", "door_leaf") or "local" in nd:
                continue
            out = {}
            for mt, tris in nd["mesh"].t.items():
                up = [i for i, (p, nn, _) in enumerate(tris) if abs(nn[2]) < 0.05 and math.hypot(nn[0], nn[1]) > 1e-9]
                on = set()
                if up:
                    vi, ci = tree.query([_trace(tris[i][0]) for i in up], predicate="dwithin", distance=JOIN_PLANE)
                    for a, b in zip(vi, ci):
                        p, nn, _ = tris[up[a]]
                        h2 = np.array([nn[0], nn[1]]) / math.hypot(nn[0], nn[1])
                        if abs(abs(PN[b] @ h2) - 1.0) < 0.01 and abs(PN[b] @ p[:, :2].mean(0) - PO[b]) < JOIN_PLANE:
                            on.add(up[a])
                if on:                                  # a quick look first: solid on both sides anywhere on it?
                    on = sorted(on)
                    # the solid read from the collision near these walls only (1.1 m round them: the farthest test)
                    P_ = np.concatenate([tris[i][0] for i in on])
                    lo_, hi_ = P_[:, :2].min(0) - 1.1, P_[:, :2].max(0) + 1.1
                    near_ = np.flatnonzero(np.all(FHI >= lo_, 1) & np.all(FLO <= hi_, 1))
                    solid, levels = _solid_of({"m": [flat[k] for k in near_]})
                    vk = np.flatnonzero(np.all(VB[:, 2:] >= lo_, 1) & np.all(VB[:, :2] <= hi_, 1)) if len(VB) else []
                    if solid is not None and len(vk):
                        levels = sorted(set(np.round(levels, 3).tolist()) | set(np.round(VZ[vk], 3).tolist()))
                    Q, own = [], []
                    for i in (on if solid is not None else ()):
                        p, nn, _ = tris[i]
                        h = np.array([nn[0], nn[1], 0.0]) / math.hypot(nn[0], nn[1])
                        pts = _bary(max(1, int(math.ceil(max(np.linalg.norm(p[k] - p[k - 1]) for k in range(3)) / 0.5)))) @ p
                        Q += [pts + h * 0.01, pts - h * 0.01]
                        own += [i] * len(pts)
                    rep = {}
                    if Q:
                        QF = np.concatenate(Q[::2])
                        both = solid(QF) & solid(np.concatenate(Q[1::2]))
                        for j in np.flatnonzero(both):
                            rep.setdefault(own[j], QF[j])
                    on = set(rep)

                    def drawn(F, h, solid=solid):        # the block in front is drawn round (seen walls close it)
                        r = enclosed(F, solid, h)
                        for q in self.open_airs:          # and no place a part says is outdoors
                            r = r & ~shapely.contains_xy(q, F[:, 0], F[:, 1])
                        return r
                res = []
                for i, (p, nn, uv) in enumerate(tris):
                    res += _outer_part(p, nn, uv, solid, levels, back=JOIN_BACK, also=drawn) if i in on else [(p, nn, uv)]
                out[mt] = res
            nd["mesh"].t = out

    def _cut_doubles(self):
        """No place is drawn twice. Where two seen faces of different nodes or materials lie on one plane and look the
        same way (a stone band on the wall's own face, two blocks whose walls run on in one line), Unity picks one or
        the other pixel by pixel: it flickers. The one with less area on that plane, the band, the panel, stays; the
        larger is cut out behind it. Lettering with a see-through ground (a mask) neither cuts nor is cut."""
        faces = []                                        # (node, material, index in its list, corners, normal)
        for ni, nd in enumerate(self.nodes):
            if nd["category"] in ("landmark_collision", "door_leaf") or "local" in nd or not nd["static"] or nd["pivot"]:
                continue
            for mt, tris in nd["mesh"].t.items():
                if not self.mats.defs[mt].get("mask"):
                    faces += [(ni, mt, i, p) for i, (p, nn, _) in enumerate(tris)]
        if not faces:
            return
        P = np.array([f[3] for f in faces])
        given = np.array([self.nodes[ni]["mesh"].t[mt][i][1] for ni, mt, i, _ in faces])
        cut = doubles(P, given, [(ni, mt) for ni, mt, _, _ in faces])
        new = {}
        for k, pieces in cut.items():
            ni, mt, i, _ = faces[k]
            _, nn, uv = self.nodes[ni]["mesh"].t[mt][i]
            new.setdefault((ni, mt), {})[i] = [(w @ P[k], nn, w @ uv) for w in pieces]
        for (ni, mt), by in new.items():
            t = self.nodes[ni]["mesh"].t
            t[mt] = [q for i, tri in enumerate(t[mt]) for q in by.get(i, [tri])]

    def _hollow_colliders(self):
        """A landmark's collision is the outer envelope of its solids: where a collision wall's outside (HOLLOW_OUT out
        of it) lies inside the same node's solid, as where blocks are joined side by side or one overlaps another,
        that part of the wall is taken out, so the joined blocks are one hollow shell. Seen or driven from outside
        nothing changes (those faces are inside the building); what stands inside the outline is open for a layer
        that furnishes it."""
        coll = [nd for nd in self.nodes if nd["category"] == "landmark_collision"]
        box = []
        for nd in coll:
            P_ = [p for tris in nd["mesh"].t.values() for p, _, _ in tris]
            box.append(np.r_[np.min([p.min(0) for p in P_], 0), np.max([p.max(0) for p in P_], 0)] if P_ else None)
        within = {}
        for i, nd in enumerate(coll):                      # blocks of one building in two colliders that touch (a
            if box[i] is None:                             # hall and its entrance block) are one volume too; two
                continue                                   # buildings side by side keep their walls
            bid = nd.get("building_id", "")
            grp = tuple(j for j in range(len(coll)) if box[j] is not None and
                        (j == i or (bid and coll[j].get("building_id", "") == bid)) and
                        np.all(box[j][:3] <= box[i][3:] + HOLLOW_OUT) and np.all(box[i][:3] <= box[j][3:] + HOLLOW_OUT))
            if grp not in within:
                every = {}
                for j in grp:
                    for mt, tris in coll[j]["mesh"].t.items():
                        every.setdefault(mt, []).extend(tris)
                within[grp] = _solid_of(every)
            nd["mesh"].t = hollow(nd["mesh"].t, within[grp])

    def _door_stop(self, m, mat, P, gap, yaw):
        """A solid door closes against a stop on its inner side: without one the light came in all round the leaf (Nelson's
        east door, seen in Unity on 25 Dec 2026)."""
        lo, hi, a, top, r = gap
        for s in (lo + STOP_W / 2 + 0.001, hi - STOP_W / 2 - 0.001):
            self.box(m, mat, P(s, (a + top) / 2, r + STOP_D / 2), (STOP_W, STOP_D, top - a), yaw)
        self.box(m, mat, P((lo + hi) / 2, top - STOP_W / 2, r + STOP_D / 2), (hi - lo - 2 * STOP_W - 0.002, STOP_D, STOP_W), yaw)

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
        if fr and not glass and not up and q.get("swing", "out") == "out" and not fixed:
            self._door_stop(m, fr, P, (lo, hi, a, top, r), yaw)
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
            # a door on an upper floor (its sill UPPER_SILL or more over the ground) opens into the next building: its
            # gap starts at the sill, not under the ground, and goes through every part's collision walls facing it
            # (the building it opens into is another part's), not only its own
            upper = a - self.ground(c[0], c[1]) >= UPPER_SILL
            gaps.append(dict(part=part, P0=np.array(P(0, 0, dep)[:2]), d=np.array(d), n=np.array(n), s0=u[0][0] + 0.05,
                             s1=u[-1][1] - 0.05, z0=a - 0.05 if upper else a - 3.0, z1=max(top - 0.005, a + WALK_HEAD),
                             reach=q.get("reach", 1.6), back=q.get("back", 0.8), any_part=upper))
        return gaps

    def _cut_gaps(self, gaps):
        """Take every collision wall facing a door out of the door's box: a gap the leaves stand in."""
        for nd in self.nodes:
            if nd["category"] != "landmark_collision":
                continue
            mine = [gp for gp in gaps if gp["part"] == nd["part"] or gp.get("any_part")]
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

    def open_air(self, pts):
        """An outdoor place under a roof (a canopy, a porch) that walls close on most sides: the join rule
        (_open_joins) takes no wall out towards it."""
        import shapely
        self.open_airs.append(shapely.Polygon(pts).buffer(0))

    def open_front(self, building_id: str, pts, why: str):
        """An outdoor place at the ground under a building's upper floor or canopy, inside its truth outline, that the cart
        can roll into: the collision walls stand behind it, not along the outline. The landmarks check then holds
        the collision to the outline less this place. why: what shows that it is open."""
        self.open_fronts.append({"building_id": building_id, "why": why,
                                 "outline": [{"e": round(float(x), 3), "n": round(float(y), 3)} for x, y in pts]})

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
STOP_W, STOP_D = 0.025, 0.016                    # a solid door's stop: over the leaf's edge, and deep (chosen)
LEAF_CLEAR = 0.004                               # leaf to frame and leaf to leaf, each side
# The collision gap of a door reaches at least this high over its sill, above a low head too: Unity's walk-around
# camera (a 1.8 m CharacterController with 0.08 m skin) rises by its 0.35 m step offset as it moves and would catch
# the head's collision. The head is still drawn; only its collision band goes.
WALK_HEAD = 2.45
# A door whose sill is this high over the ground is on an upper floor: a door between two buildings (a link into its
# neighbour), whose collision gap goes through both buildings' walls (kit._make_door).
UPPER_SILL = 1.5


HOLLOW_OUT = 0.3                                 # how far out of a collision wall its outside is tested (m)
HOLLOW_AT = (0.01, 0.1, 0.2, HOLLOW_OUT)         # tested at each: a slot between two solids keeps both faces
HOLLOW_KEEP = 0.01                               # a cut wall kept this far past the corner it meets (m)
HOLLOW_STEP = 0.1                                # sample spacing along a wall (m); edges found to 1 mm by bisection
JOIN_PLANE = 0.06                                # a seen wall this near a collision wall's plane stands on it (m)
JOIN_BACK = (0.01, 0.1, 0.3, 0.6, 1.0)           # behind a joined end wall: its own block, solid this far in (m)
JOIN_ROOF = 1.0                                  # a seen roof or floor this large (m2) bounds a join's cut in height
JOIN_OVER = 0.6                                  # over a roof, up to this height, parapets close no view (m)
JOIN_LOW = 2.3                                   # lower than this it is a floor, not a roof (campus height, m: it is flat)
JOIN_CELL = 0.05                                 # the enclosure test's answer is kept for each cell this size (m)
JOIN_OPEN = 2                                    # of the 8 rays, this many may leave through an opening
JOIN_REACH = 80.0                                # how far a ray looks for the seen walls round a join's other block (m)
DOUBLE_TOL = 0.0055                               # two faces nearer than this to one plane flicker (the check: 4 mm)
DOUBLE_AREA = 0.0005                             # an overlap smaller than this is left (m2)
_BARY = {}


def _bary(n):
    """Points over a triangle, n to an edge (0.5 m apart for the join rule's quick look), corners just inside."""
    if n not in _BARY:
        g = [(a / n, b / n) for a in range(n + 1) for b in range(n + 1 - a)]
        _BARY[n] = np.array([(1 - a - b, a, b) for a, b in g]) * 0.98 + 0.02 / 3
    return _BARY[n]


def doubles(P, given, keys, tol=DOUBLE_TOL, rank=None, least=0.0, skew=1e-5):
    """{index of a triangle to cut: [the pieces left of it, each (3, 3) weights on its corners]} for triangles P
    (n, 3, 3) with normals `given` (they say which side is the front) and a key each: of two triangles of different
    keys that lie within `tol` of one another facing the same way, the one whose key has more area there loses (there:
    among all the faces that overlap one another in a chain). rank, a number each: the lower one loses, whatever its
    area (the private interiors use it: a room's paint gives way to the building's own face).
    least: two keys that share less than this in all (m2) are left alone.
    skew: 1 - the cosine up to which two faces count as facing the same way. Planes a little apart in angle (a plan laid
    on the walls by a fit) are within `tol` in a strip only, and only that strip is cut."""
    import shapely
    N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    A2 = np.linalg.norm(N, axis=1)
    ok = np.flatnonzero(A2 > 2e-5)
    T, N, A2 = P[ok], N[ok] / A2[ok, None], A2[ok]
    N *= np.where((N * given[ok]).sum(1) < 0, -1.0, 1.0)[:, None]
    ids = {k: i for i, k in enumerate(dict.fromkeys(keys))}
    K = np.array([ids[k] for k in keys])[ok]
    lo, hi = T.min(1), T.max(1)
    i, j = shapely.STRtree(shapely.box(lo[:, 0], lo[:, 1], hi[:, 0] + tol, hi[:, 1] + tol)).query(
        shapely.box(lo[:, 0], lo[:, 1], hi[:, 0] + tol, hi[:, 1] + tol))
    keep = (K[i] != K[j]) & (lo[i, 2] < hi[j, 2] + tol) & (lo[j, 2] < hi[i, 2] + tol)
    i, j = i[keep], j[keep]
    keep = (N[i] * N[j]).sum(1) > 1 - skew
    i, j = i[keep], j[keep]
    h = np.einsum("ikj,ij->ik", T[j] - T[i, :1], N[i])
    keep = (h.min(1) < tol) & (h.max(1) > -tol)
    i, j = i[keep], j[keep]
    if not len(i):
        return {}

    def axes(n):                                     # two directions in each face's plane
        x = np.cross(n, np.where(np.abs(n[:, 2:]) < 0.9, (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)))
        x /= np.linalg.norm(x, axis=1)[:, None]
        return x, np.cross(n, x)

    def flat(k, at, x, y):                           # the faces k in the plane of the faces `at`
        Q = T[k] - T[at, :1]
        return np.stack([np.einsum("ikj,ij->ik", Q, x), np.einsum("ikj,ij->ik", Q, y)], -1)
    x, y = axes(N[i])
    mine, other = shapely.polygons(flat(i, i, x, y)), shapely.polygons(flat(j, i, x, y))
    g = np.c_[(x * N[j]).sum(1), (y * N[j]).sum(1)]                      # how fast the other's plane leaves this one's
    G = np.linalg.norm(g, axis=1)
    t = np.flatnonzero(G > 1e-4) if skew > 1e-5 else []      # (by default too near to parallel to matter)
    if len(t):
        u = g[t] / G[t, None]
        c = u * (((T[j[t], 0] - T[i[t], 0]) * N[j[t]]).sum(1) / G[t])[:, None]
        w, v = u * (tol / G[t])[:, None], np.c_[-u[:, 1], u[:, 0]] * 1e3
        other[t] = shapely.intersection(other[t], shapely.polygons(np.stack([c - w - v, c + w - v, c + w + v, c - w + v], 1)))
    both = shapely.intersection(mine, other)
    keep = np.flatnonzero(shapely.area(both) > DOUBLE_AREA / 10)
    c = shapely.get_coordinates(shapely.point_on_surface(both[keep]))
    at = T[i[keep], 0] + c[:, :1] * x[keep] + c[:, 1:] * y[keep]
    keep = keep[np.abs(((T[j[keep], 0] - at) * N[j[keep]]).sum(1)) < tol]
    i, j, other = i[keep], j[keep], other[keep]
    if least and len(i):                             # (each pair is met twice, from either side)
        _, pair = np.unique(np.sort(np.c_[K[i], K[j]], 1), axis=0, return_inverse=True)
        shared = shapely.area(both[keep]) / 2
        some = np.bincount(pair.ravel(), shared)[pair.ravel()] >= least
        i, j, other = i[some], j[some], other[some]
        if not len(i):
            return {}
    _, comp = connected_components(coo_matrix((np.ones(len(i)), (i, j)), (len(T), len(T))), False)
    _, grp = np.unique(np.c_[comp, K], axis=0, return_inverse=True)
    area = np.bincount(grp.ravel(), A2)[grp.ravel()]
    R = (np.zeros(len(P)) if rank is None else np.asarray(rank, float))[ok]
    lose = (R[i] < R[j]) | ((R[i] == R[j]) & ((area[i] > area[j]) | ((area[i] == area[j]) & (K[i] > K[j]))))
    i, j, other = i[lose], j[lose], other[lose]
    order = np.argsort(i, kind="stable")
    out = {}
    for run in np.split(order, np.flatnonzero(np.diff(i[order])) + 1) if len(order) else ():
        a = i[run[0]]
        x, y = axes(N[a:a + 1])
        Q = flat(np.array([a]), np.array([a]), x, y)[0]
        mine, over = shapely.Polygon(Q), shapely.union_all(other[run])
        if shapely.area(shapely.intersection(mine, over)) < DOUBLE_AREA:
            continue
        left = shapely.set_precision(shapely.difference(mine, over), 1e-5)
        W = np.linalg.inv(np.c_[Q, np.ones(3)])
        res = []
        for part in shapely.get_parts(left):
            if part.geom_type != "Polygon" or part.area < 1e-6:
                continue
            for tri in shapely.get_parts(shapely.constrained_delaunay_triangles(part)):
                if tri.area > 1e-7:
                    res.append(np.c_[np.array(tri.exterior.coords)[:3], np.ones(3)] @ W)
        out[int(ok[a])] = res
    return out


def _trace(p):
    """An upright triangle's trace on the ground: the segment between its two farthest-apart corners."""
    import shapely
    q = p[:, :2]
    i, j = max(((0, 1), (0, 2), (1, 2)), key=lambda ij: float(np.sum((q[ij[0]] - q[ij[1]]) ** 2)))
    return shapely.LineString([q[i], q[j]]) if np.sum((q[i] - q[j]) ** 2) > 1e-12 else shapely.Point(q[0])


def _solid_of(t: dict):
    """solid(Q) for a mesh {material: [(P, N, UV)]}: is each point inside? (see hollow) and the levels of its flat
    faces; (None, None) for a mesh with no flat face."""
    import shapely
    flat = [(p, nn) for v in t.values() for p, nn, _ in v if abs(nn[2]) >= 0.05]
    if not flat:
        return None, None
    FP = np.array([p for p, _ in flat])
    FS = np.sign([nn[2] for _, nn in flat])
    tree = shapely.STRtree(shapely.polygons(FP[:, :, :2]))
    A = FP[:, 1, :2] - FP[:, 0, :2]
    B = FP[:, 2, :2] - FP[:, 0, :2]
    det = A[:, 0] * B[:, 1] - A[:, 1] * B[:, 0]
    levels = np.unique(np.round(FP[:, :, 2].ravel(), 3))

    def solid(Q):
        Q = np.asarray(Q, float).reshape(-1, 3)
        pi, ti = tree.query(shapely.points(Q[:, :2]), predicate="intersects")
        w, wd = np.zeros(len(Q)), np.zeros(len(Q))
        if len(pi):
            ok = np.abs(det[ti]) > 1e-12
            pi, ti = pi[ok], ti[ok]
            d = Q[pi, :2] - FP[ti, 0, :2]
            u = (d[:, 0] * B[ti, 1] - d[:, 1] * B[ti, 0]) / det[ti]
            v = (A[ti, 0] * d[:, 1] - A[ti, 1] * d[:, 0]) / det[ti]
            z = FP[ti, 0, 2] + u * (FP[ti, 1, 2] - FP[ti, 0, 2]) + v * (FP[ti, 2, 2] - FP[ti, 0, 2])
            np.add.at(w, pi, np.where(z > Q[pi, 2], FS[ti], 0.0))
            np.add.at(wd, pi, np.where(z < Q[pi, 2], -FS[ti], 0.0))
        return (w > 0.5) & (wd > 0.5)
    solid.over = lambda g: len(tree.query(g, predicate="intersects")) > 0   # may any point of g be inside?
    return solid, levels


def hollow(t: dict, within=None) -> dict:
    """The triangles of a collision mesh {material: [(P, N, UV)]} without the parts of upright faces whose outside is
    inside the mesh's own solid (or the solid `within`, _solid_of of a larger mesh, such as all of a landmark's
    colliders). Inside: the winding count up a vertical ray (each non-upright face above the point,
    +1 facing up, -1 facing down) is positive, and so is the count down one (below the point, +1 facing down), so
    overlapping solids count once and a shape open above or below (a bank of earth, a box with no bottom) is never
    taken for a solid."""
    import shapely
    solid, levels = within if within is not None else _solid_of(t)
    if solid is None:
        return t
    out = {}
    for mt, tris in t.items():
        res = []
        for p, nn, uv in tris:
            if abs(nn[2]) >= 0.05 or np.hypot(nn[0], nn[1]) < 1e-9:
                res.append((p, nn, uv))
                continue
            h = np.asarray(nn[:2], float) / np.hypot(nn[0], nn[1])
            strip = shapely.MultiPoint(np.r_[p[:, :2] + h * HOLLOW_AT[0], p[:, :2] + h * HOLLOW_OUT]).convex_hull
            if not solid.over(strip):                      # no solid at all in front of it: kept whole
                res.append((p, nn, uv))
                continue
            res += _outer_part(p, nn, uv, solid, levels)
        out[mt] = res
    return out


def _area(p):
    """A triangle's area."""
    return 0.5 * float(np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])))


def _outer_part(p, nn, uv, solid, levels, back=(), also=None):
    """One upright triangle cut to where its outside is not solid (see hollow); with back, only where it is solid
    behind it too, at each of those distances; with also(points, h), only where it holds for the points HOLLOW_OUT
    out in front (h: the face's outward direction)."""
    h = np.array([nn[0], nn[1], 0.0]) / math.hypot(nn[0], nn[1])
    d = np.array([-h[1], h[0], 0.0])
    o = p[0]
    S = (p - o) @ d
    Z = p[:, 2]
    s0, s1, z0, z1 = S.min(), S.max(), Z.min(), Z.max()
    if s1 - s0 < 1e-6 or z1 - z0 < 1e-6:
        return [(p, nn, uv)]
    zb = [z0] + [float(z) for z in levels if z0 + 1e-3 < z < z1 - 1e-3] + [z1]
    ns = max(1, int(math.ceil((s1 - s0) / HOLLOW_STEP)))
    ss = s0 + (np.arange(ns) + 0.5) * (s1 - s0) / ns

    offs = np.array(HOLLOW_AT + tuple(-b for b in back))

    def inner(s, zs):                             # solid right against the face and on out to HOLLOW_OUT (no slot),
        s = np.atleast_1d(np.asarray(s, float))   # at every height in zs: one query for all of them
        zs = np.atleast_1d(np.asarray(zs, float))
        S_, Z_, O_ = np.meshgrid(s, zs, offs, indexing="ij")
        Q = o + S_.ravel()[:, None] * d + O_.ravel()[:, None] * h
        Q[:, 2] = Z_.ravel()
        r = solid(Q).reshape(len(s), -1).all(1)
        if also is not None and r.any():
            S2, Z2 = np.meshgrid(s[r], zs, indexing="ij")
            F = o + S2.ravel()[:, None] * d + HOLLOW_OUT * h
            F[:, 2] = Z2.ravel()
            r[np.flatnonzero(r)] = also(F, h).reshape(int(r.sum()), -1).all(1)
        return r

    cut = []                                      # (sa, sb, za, zb) rectangles to drop
    for za, zb_ in zip(zb, zb[1:]):
        e = min(0.01, (zb_ - za) / 4)
        ins = inner(ss, (za + e, zb_ - e))
        if not ins.any():
            continue
        i = 0
        while i < ns:
            if not ins[i]:
                i += 1
                continue
            j = i
            while j + 1 < ns and ins[j + 1]:
                j += 1

            def edge(a, b):                      # a inside, b outside (or the end): bisect to 1 mm
                for _ in range(7):
                    m_ = (a + b) / 2
                    if inner([m_], (za + e, zb_ - e))[0]:
                        a = m_
                    else:
                        b = m_
                return (a + b) / 2
            # a run that reaches an end of the face: the end itself tested too (a sliver past the last sample)
            sa = (s0 if inner([s0 + 1e-3], (za + e, zb_ - e))[0] else edge(ss[i], s0)) if i == 0 else edge(ss[i], ss[i - 1])
            sb = (s1 if inner([s1 - 1e-3], (za + e, zb_ - e))[0] else edge(ss[j], s1)) if j == ns - 1 else edge(ss[j], ss[j + 1])
            # where the cut ends at an edge found by bisection, HOLLOW_KEEP of the wall is kept inside the solid,
            # so the face it meets there overlaps it and no seam opens along the corner
            if sa > s0 + 1e-6:
                sa = min(sa + HOLLOW_KEEP, (sa + sb) / 2)
            if sb < s1 - 1e-6:
                sb = max(sb - HOLLOW_KEEP, (sa + sb) / 2)
            cut.append((sa, sb, za, zb_))
            i = j + 1
    if not cut:
        return [(p, nn, uv)]
    polys = [([*p], [*uv])]
    for sa, sb, za, zb_ in cut:
        nxt = []
        for P_, U_ in polys:
            nxt += _minus_rect(P_, U_, o, d, sa, sb, za, zb_)
        polys = nxt
    res = []
    for P_, U_ in polys:
        for k in range(1, len(P_) - 1):
            res.append((np.array([P_[0], P_[k], P_[k + 1]]), nn, np.array([U_[0], U_[k], U_[k + 1]])))
    return res


def _minus_rect(P_, U_, o, d, sa, sb, za, zb_):
    """A convex polygon (points, uvs) in an upright plane less the rectangle sa..sb along d, za..zb_ up: up to four
    convex pieces."""
    def coord(x, ax):
        return float((x - o) @ d) if ax == 0 else float(x[2])

    def clip(P, U, ax, v, keep_below):
        outP, outU = [], []
        for i in range(len(P)):
            j = (i + 1) % len(P)
            fi, fj = coord(P[i], ax) - v, coord(P[j], ax) - v
            ini, inj = (fi <= 1e-9) if keep_below else (fi >= -1e-9), (fj <= 1e-9) if keep_below else (fj >= -1e-9)
            if ini:
                outP.append(P[i])
                outU.append(U[i])
            if ini != inj and abs(fi - fj) > 1e-12:
                t_ = fi / (fi - fj)
                outP.append(P[i] + t_ * (P[j] - P[i]))
                outU.append(U[i] + t_ * (U[j] - U[i]))
        if len(outP) < 3 or area3(outP) <= 1e-8:
            return None
        return outP, outU
    pieces, rest = [], (P_, U_)
    for ax, v, below in ((0, sa, True), (0, sb, False), (1, za, True), (1, zb_, False)):
        piece = clip(*rest, ax, v, below)          # the part outside this side of the rectangle
        if piece:
            pieces.append(piece)
        rest = clip(*rest, ax, v, not below)       # the rest, inside this side
        if rest is None:
            return pieces
    return pieces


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
