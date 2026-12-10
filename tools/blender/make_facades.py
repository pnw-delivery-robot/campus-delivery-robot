#!/usr/bin/env python3
"""Bake the building-front pictures (one "atlas" per kind of wall) with Blender. Looks only.

    /opt/blender/venv/bin/python tools/blender/make_facades.py            # all of them
    /opt/blender/venv/bin/python tools/blender/make_facades.py brick_brown --samples 16

Needs Blender as a Python module (`pip install bpy` in its own environment: see tools/blender/README.md).
The simulator does not need Blender: the pictures are committed in worlds_src/assets/facades/.

Each picture is one bay of wall (3.6 m wide), modelled as real geometry with procedural materials and rendered
straight on with soft sky light, so recesses come out shaded. From the bottom: a ground floor, a typical floor,
a blank wall, a bay with a double door, and the parapet. tools/campus_looks.py repeats the bays along every wall.
Nothing here is copied from a photo: the kinds (brown brick, cream concrete with ribbon windows ...) are what
was seen or stated for a building (worlds_src/pnw_hammond_extra.yaml `facade:`), the sizes are generic.
"""
import argparse
import math
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "worlds_src/assets/facades"
BAY, STOREY, PARAPET = 3.6, 3.6, 0.9
PX = 512                                    # pixels per bay width
ROWS = ("ground", "typical", "blank", "door", "parapet")     # bottom to top in the picture

def lin(rgb):
    """sRGB (the colour as one sees it) to the linear values Blender works in."""
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)


# colours as one sees them (sRGB): two brick tones and the mortar; concrete; frames
BRICK = {"brown": (lin((0.36, 0.21, 0.16)), lin((0.44, 0.27, 0.20)), lin((0.50, 0.45, 0.40))),
         "red": (lin((0.55, 0.29, 0.22)), lin((0.63, 0.35, 0.26)), lin((0.66, 0.62, 0.56))),
         "buff": (lin((0.69, 0.58, 0.42)), lin((0.76, 0.65, 0.48)), lin((0.80, 0.77, 0.70)))}
CONCRETE = {"cream": lin((0.80, 0.75, 0.64)), "grey": lin((0.68, 0.67, 0.64)), "silver": lin((0.72, 0.74, 0.76))}
# sheet and siding walls (10 Dec 2026): one tone and the shadow line between laps or ribs
SHEET = {"tan": (lin((0.78, 0.70, 0.54)), lin((0.55, 0.48, 0.36))),             # lap siding
         "metal_tan": (lin((0.72, 0.64, 0.50)), lin((0.52, 0.45, 0.34))),       # ribbed metal
         "metal_tan_light": (lin((0.81, 0.75, 0.63)), lin((0.60, 0.55, 0.45))),
         "greygreen": (lin((0.33, 0.38, 0.36)), lin((0.20, 0.24, 0.23)))}
FRAME = lin((0.20, 0.19, 0.18))             # dark bronze window frames
WHITE = lin((0.88, 0.88, 0.86))             # white window frames (the residence halls)

# kind of wall -> what each row is made of
STYLES = {
    "brick_brown": dict(wall=("brick", "brown"), windows="punched", ground=("brick", "brown"), cap=CONCRETE["grey"]),
    "brick_red": dict(wall=("brick", "red"), windows="punched", ground=("brick", "red"), cap=CONCRETE["grey"]),
    "concrete_cream": dict(wall=("concrete", "cream"), windows="ribbon", ground=("brick", "brown"), cap=CONCRETE["cream"]),
    "concrete_grey": dict(wall=("concrete", "grey"), windows="ribbon", ground=("concrete", "grey"), cap=CONCRETE["grey"]),
    "panel_silver": dict(wall=("panel", "silver"), windows="ribbon", ground=("panel", "silver"), cap=CONCRETE["silver"]),
    "garage_brick": dict(wall=("brick", "brown"), windows="deck", ground=("brick", "brown"), cap=CONCRETE["grey"]),
    # added 10 Dec 2026 after the Street View walk in worlds_src/street_view/fronts_2026-12-10.yaml (kinds only)
    "brick_buff": dict(wall=("brick", "buff"), windows="punched", ground=("brick", "buff"), cap=CONCRETE["grey"]),
    # red-brown brick, a ribbon of windows on each floor over a pale concrete band
    "brick_red_ribbon": dict(wall=("brick", "red"), windows="ribbon", ground=("brick", "red"), cap=CONCRETE["cream"],
                             band=CONCRETE["cream"]),
    # red-brown brick at the ground floor with small windows, dark grey-green ribbed metal above
    "brick_red_metal": dict(wall=("ribbed", "greygreen"), windows="none", ground=("brick", "red"), cap=SHEET["greygreen"][1],
                            ground_hole=(1.2, 1.3, 1.2, 1.2)),
    # tan lap siding over a red-brown brick ground floor, tall white-framed windows
    "siding_tan": dict(wall=("siding", "tan"), windows="punched", ground=("brick", "red"), cap=SHEET["greygreen"][1],
                       frame=WHITE, hole=(0.95, 0.85, 1.7, 1.9), ground_hole=(0.95, 0.85, 1.7, 1.9)),
    # tan ribbed metal sheeting, no windows, a lighter band at the top
    "metal_tan": dict(wall=("ribbed", "metal_tan"), windows="none", ground=("ribbed", "metal_tan"),
                      cap=SHEET["metal_tan_light"][0], parapet=("ribbed", "metal_tan_light")),
}


def sock(node, ident, out=False):
    for s in (node.outputs if out else node.inputs):
        if s.identifier == ident or s.name == ident:
            return s
    raise KeyError(f"{node.bl_idname}: no socket {ident}: {[s.identifier for s in (node.outputs if out else node.inputs)]}")


def material(name):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    return m, nt, bsdf


def wall_coords(nt):
    """Texture coordinates in metres on the wall: x across, y up."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    return comb.outputs[0]


def mottle(nt, colour_socket_or_rgb, coords, scale, amount):
    """Multiply a colour by slow noise so that a wall is not one flat tone."""
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(coords, noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.3, 0.7
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 1.0 - amount, 1.0 + amount
    nt.links.new(noise.outputs["Fac"] if "Fac" in noise.outputs else noise.outputs[0], ramp.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    if isinstance(colour_socket_or_rgb, tuple):
        mul.inputs[0].default_value = colour_socket_or_rgb
    else:
        nt.links.new(colour_socket_or_rgb, mul.inputs[0])
    nt.links.new(ramp.outputs[0], sock(mul, "Scale"))
    return mul.outputs[0]


def brick_material(tone):
    c1, c2, mortar = BRICK[tone]
    m, nt, bsdf = material(f"brick_{tone}")
    co = wall_coords(nt)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset, br.offset_frequency, br.squash = 0.5, 2, 1.0
    br.inputs["Color1"].default_value = (*c1, 1)
    br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (*mortar, 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.006
    br.inputs["Mortar Smooth"].default_value = 0.1
    br.inputs["Bias"].default_value = 0.0
    br.inputs["Brick Width"].default_value = 0.2          # 18 bricks to a bay: the bay repeats without a seam
    br.inputs["Row Height"].default_value = 0.075         # 48 courses to a storey
    nt.links.new(co, br.inputs["Vector"])
    nt.links.new(mottle(nt, br.outputs["Color"], co, 1.3, 0.16), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    return m


def sheet_material(kind, tone):
    """Lap siding (horizontal laps 0.18 m) or ribbed metal (vertical ribs every 0.3 m): the brick pattern with
    one brick as wide as the wall, its mortar as the shadow line; for ribs the coordinates are turned."""
    face, line = SHEET[tone]
    m, nt, bsdf = material(f"{kind}_{tone}")
    co = wall_coords(nt)
    if kind == "ribbed":
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(co, sep.inputs[0])
        nt.links.new(sep.outputs["X"], comb.inputs["Y"])
        nt.links.new(sep.outputs["Y"], comb.inputs["X"])
        co = comb.outputs[0]
    away = nt.nodes.new("ShaderNodeVectorMath")         # the one joint of the 100 m "brick" falls far outside the bay
    away.operation = "ADD"
    away.inputs[1].default_value = (50.0, 0.0, 0.0)
    nt.links.new(co, away.inputs[0])
    co = away.outputs[0]
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset, br.offset_frequency, br.squash = 0.0, 1, 1.0
    br.inputs["Color1"].default_value = (*face, 1)
    br.inputs["Color2"].default_value = (*face, 1)
    br.inputs["Mortar"].default_value = (*line, 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.012 if kind == "siding" else 0.03
    br.inputs["Mortar Smooth"].default_value = 0.6
    br.inputs["Bias"].default_value = 0.0
    br.inputs["Brick Width"].default_value = 100.0
    br.inputs["Row Height"].default_value = 0.18 if kind == "siding" else 0.3
    nt.links.new(co, br.inputs["Vector"])
    nt.links.new(mottle(nt, br.outputs["Color"], co, 1.1, 0.05), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.8 if kind == "siding" else 0.55
    return m


def flat_material(name, rgb, rough=0.85, mott=0.07, scale=2.5):
    m, nt, bsdf = material(name)
    nt.links.new(mottle(nt, rgb, wall_coords(nt), scale, mott), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    return m


def glass_material():
    m, nt, bsdf = material("glass")
    co = wall_coords(nt)
    # a dark pane that is a little lighter towards the top (sky in the glass) and differs from pane to pane
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(co, sep.inputs[0])
    wave = nt.nodes.new("ShaderNodeMath")
    wave.operation = "FRACT"
    scale = nt.nodes.new("ShaderNodeMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = 1.0 / STOREY
    nt.links.new(sep.outputs["Y"], scale.inputs[0])
    nt.links.new(scale.outputs[0], wave.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.20, (*lin((0.13, 0.17, 0.21)), 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.85, (*lin((0.30, 0.39, 0.46)), 1)
    nt.links.new(wave.outputs[0], ramp.inputs[0])
    nt.links.new(mottle(nt, ramp.outputs["Color"], co, 0.9, 0.22), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.08
    return m


def box(name, x0, x1, z0, z1, y0, y1, mat):
    """A box whose corners are written in metres, the object staying at the origin: Object texture coordinates
    are then metres on the wall for every box, so brick courses line up from one box to the next."""
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def wall_material(kind, tone, mats):
    key = (kind, tone)
    if key not in mats:
        if kind == "brick":
            mats[key] = brick_material(tone)
        elif kind in ("siding", "ribbed"):
            mats[key] = sheet_material(kind, tone)
        elif kind == "panel":
            mats[key] = flat_material(f"panel_{tone}", CONCRETE[tone], rough=0.45, mott=0.03, scale=0.6)
        else:
            mats[key] = flat_material(f"concrete_{tone}", CONCRETE[tone])
    return mats[key]


def opening(x, z, w, h, depth, mats, mullions, x_off, name):
    """Glass set back in a hole w wide and h high whose lower left corner is at x, z; frame and mullions."""
    g, f = mats["glass"], mats["frame"]
    box(f"{name}_glass", x_off + x, x_off + x + w, z, z + h, depth + 0.021, depth + 0.04, g)
    t = 0.06
    for k, (a, b, c, d) in enumerate([(x, x + w, z, z + t), (x, x + w, z + h - t, z + h), (x, x + t, z + t, z + h - t),
                                      (x + w - t, x + w, z + t, z + h - t)]):
        box(f"{name}_f{k}", x_off + a, x_off + b, c, d, depth - 0.05, depth + 0.02, f)
    for k in range(1, mullions + 1):
        mx = x + w * k / (mullions + 1)
        box(f"{name}_m{k}", x_off + mx - t / 2, x_off + mx + t / 2, z + t, z + h - t, depth - 0.05, depth + 0.02, f)


def solid_around(x_off, z0, hole, mat, name, thick=0.3):
    """A wall one bay wide and one storey high with one rectangular hole (x, z, w, h relative to the bay)."""
    x, z, w, h = hole
    if x > 0.001:
        box(f"{name}_l", x_off, x_off + x, z0, z0 + STOREY, 0.0, thick, mat)
    if x + w < BAY - 0.001:
        box(f"{name}_r", x_off + x + w, x_off + BAY, z0, z0 + STOREY, 0.0, thick, mat)
    if z > 0.001:
        box(f"{name}_b", x_off + x, x_off + x + w, z0, z0 + z, 0.0, thick, mat)
    if z + h < STOREY - 0.001:
        box(f"{name}_t", x_off + x, x_off + x + w, z0 + z + h, z0 + STOREY, 0.0, thick, mat)


def build(style):
    s = STYLES[style]
    mats = {"glass": glass_material(), "frame": flat_material("frame", s.get("frame", FRAME), rough=0.5, mott=0.0),
            "sill": flat_material("sill", CONCRETE["grey"], mott=0.05),
            "dark": flat_material("dark", lin((0.08, 0.08, 0.09)), mott=0.0),
            "cap": flat_material("cap", s["cap"], mott=0.05)}
    wall = wall_material(*s["wall"], mats)
    ground = wall_material(*s["ground"], mats)
    top = wall_material(*s["parapet"], mats) if "parapet" in s else wall
    band = flat_material("band", s["band"], mott=0.05) if "band" in s else None
    z_of = {r: i * STOREY for i, r in enumerate(ROWS)}
    for b in (-1, 0, 1):                       # the bay and a copy on each side, so shading runs across the seam
        xo = b * BAY - BAY / 2
        n = f"b{b}"
        # ---- blank wall and parapet
        box(f"{n}_blank", xo, xo + BAY, z_of["blank"], z_of["blank"] + STOREY, 0.0, 0.3, wall)
        zp = z_of["parapet"]
        box(f"{n}_par", xo, xo + BAY, zp, zp + PARAPET - 0.12, 0.0, 0.3, top)
        box(f"{n}_cap", xo, xo + BAY, zp + PARAPET - 0.12, zp + PARAPET, -0.05, 0.3, mats["cap"])
        # ---- typical floor
        z0 = z_of["typical"]
        if s["windows"] == "none":                # sheeting or blank wall, no window
            box(f"{n}_typ", xo, xo + BAY, z0, z0 + STOREY, 0.0, 0.3, wall)
        elif s["windows"] == "punched":
            hole = s.get("hole", (0.75, 0.95, 2.1, 1.75))
            solid_around(xo, z0, hole, wall, f"{n}_typ")
            opening(hole[0], z0 + hole[1], hole[2], hole[3], 0.14, mats, 1, xo, f"{n}_typ")
            box(f"{n}_sill", xo + hole[0] - 0.06, xo + hole[0] + hole[2] + 0.06, z0 + hole[1] - 0.09, z0 + hole[1], -0.04, 0.14, mats["sill"])
            box(f"{n}_lintel", xo + hole[0] - 0.1, xo + hole[0] + hole[2] + 0.1, z0 + hole[1] + hole[3], z0 + hole[1] + hole[3] + 0.15, -0.005, 0.02, mats["sill"])
        elif s["windows"] == "ribbon":
            hole = (0.0, 1.0, BAY, 1.55)
            solid_around(xo, z0, hole, wall, f"{n}_typ")
            opening(0.0, z0 + 1.0, BAY, 1.55, 0.22, mats, 2, xo, f"{n}_typ")
            box(f"{n}_shade", xo, xo + BAY, z0 + 2.55, z0 + 2.75, -0.22, 0.3, band or wall)     # the ledge over the windows
            if band:                           # a pale band under the windows, at sill level
                box(f"{n}_band", xo, xo + BAY, z0 + 0.62, z0 + 1.0, -0.03, 0.3, band)
            if s["wall"][0] == "panel":
                for k in range(1, 3):          # panel joints
                    box(f"{n}_j{k}", xo + BAY * k / 3 - 0.006, xo + BAY * k / 3 + 0.006, z0, z0 + 1.0, -0.002, 0.01, mats["dark"])
            else:
                box(f"{n}_joint", xo - 0.006, xo + 0.006, z0, z0 + STOREY, -0.002, 0.012, mats["frame"])
        else:                                    # a parking deck: piers, a waist-high rail, the dark deck behind
            box(f"{n}_pier", xo, xo + 0.6, z0, z0 + STOREY, 0.0, 0.3, wall)
            box(f"{n}_rail", xo + 0.6, xo + BAY, z0, z0 + 1.1, 0.03, 0.3, mats["sill"])
            box(f"{n}_beam", xo + 0.6, xo + BAY, z0 + STOREY - 0.6, z0 + STOREY, 0.03, 0.3, mats["sill"])
            box(f"{n}_void", xo + 0.6, xo + BAY, z0 + 1.1, z0 + STOREY - 0.6, 1.2, 1.25, mats["dark"])
        # ---- ground floor: a plinth, and the same windows a little taller
        z0 = z_of["ground"]
        if s["windows"] == "deck":
            box(f"{n}_gpier", xo, xo + 0.6, z0, z0 + STOREY, 0.0, 0.3, ground)
            box(f"{n}_grail", xo + 0.6, xo + BAY, z0, z0 + 1.1, 0.03, 0.3, mats["sill"])
            box(f"{n}_gbeam", xo + 0.6, xo + BAY, z0 + STOREY - 0.6, z0 + STOREY, 0.03, 0.3, mats["sill"])
            box(f"{n}_gvoid", xo + 0.6, xo + BAY, z0 + 1.1, z0 + STOREY - 0.6, 1.2, 1.25, mats["dark"])
        elif s["windows"] == "none" and "ground_hole" not in s:
            box(f"{n}_gnd", xo, xo + BAY, z0, z0 + STOREY, 0.0, 0.3, ground)
        else:
            hole = s.get("ground_hole") or ((0.75, 0.9, 2.1, 1.9) if s["windows"] == "punched" or s["ground"][0] == "brick"
                                            else (0.0, 0.9, BAY, 1.75))
            solid_around(xo, z0, hole, ground, f"{n}_gnd")
            opening(hole[0], z0 + hole[1], hole[2], hole[3], 0.16, mats, 1 if hole[2] < BAY else 2, xo, f"{n}_gnd")
            box(f"{n}_gsill", xo + hole[0] - 0.06, xo + hole[0] + hole[2] + 0.06, z0 + hole[1] - 0.09, z0 + hole[1], -0.04, 0.14, mats["sill"])
        box(f"{n}_plinth", xo, xo + BAY, z0, z0 + 0.35, -0.03, 0.3, mats["sill"])
        # ---- a bay with a double glass door and a light over it
        z0 = z_of["door"]
        hole = (0.7, 0.0, 2.2, 2.75)
        solid_around(xo, z0, hole, ground, f"{n}_door")
        opening(hole[0], z0 + 0.0, hole[2], 2.2, 0.25, mats, 1, xo, f"{n}_door")
        opening(hole[0], z0 + 2.2, hole[2], 0.55, 0.25, mats, 0, xo, f"{n}_door_top")
        for k in (-1, 1):                         # pull handles
            box(f"{n}_h{k}", xo + 1.8 + k * 0.09 - 0.015, xo + 1.8 + k * 0.09 + 0.015, z0 + 0.9, z0 + 1.25, 0.17, 0.2, mats["sill"])
        box(f"{n}_step", xo + hole[0] - 0.1, xo + hole[0] + hole[2] + 0.1, z0, z0 + 0.03, -0.1, 0.3, mats["sill"])
        box(f"{n}_dplinth_l", xo, xo + hole[0], z0, z0 + 0.35, -0.03, 0.3, mats["sill"])
        box(f"{n}_dplinth_r", xo + hole[0] + hole[2], xo + BAY, z0, z0 + 0.35, -0.03, 0.3, mats["sill"])
    # a dark back wall so that nothing shows through
    box("back", -2 * BAY, 2 * BAY, -1, len(ROWS) * STOREY + 1, 0.9, 0.95, mats["dark"])


def render(style, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    build(style)
    height = (len(ROWS) - 1) * STOREY + PARAPET
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type, cam_data.ortho_scale = "ORTHO", height
    cam = bpy.data.objects.new("cam", cam_data)
    cam.location, cam.rotation_euler = (0.0, -20.0, height / 2), (math.radians(90), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    world = bpy.data.worlds.new("sky")
    if not world.node_tree:
        world.use_nodes = True
    nt = world.node_tree
    bg = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")            # dim below the horizon, bright overcast above
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.40, (0.30, 0.30, 0.30, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.62, (1.0, 1.0, 1.0, 1)
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["From Min"].default_value, mp.inputs["From Max"].default_value = -1.0, 1.0
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mp.inputs["Value"])
    nt.links.new(mp.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.25
    sc.world = world
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.resolution_x, sc.render.resolution_y = PX, round(PX * height / BAY)
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    sc.render.filepath = str(OUT / f"{style}.jpg")
    bpy.ops.render.render(write_still=True)
    return sc.render.resolution_x, sc.render.resolution_y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("styles", nargs="*", default=list(STYLES))
    ap.add_argument("--samples", type=int, default=96)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    OUT.mkdir(parents=True, exist_ok=True)
    size = None
    for st in a.styles:
        size = render(st, a.samples)
        print("wrote", OUT / f"{st}.jpg", size)
    rows, z = {}, 0.0
    total = (len(ROWS) - 1) * STOREY + PARAPET
    for r in ROWS:                               # where each row sits in the picture, 0 = bottom, 1 = top
        h = PARAPET if r == "parapet" else STOREY
        rows[r] = [round(z / total, 6), round((z + h) / total, 6)]
        z += h
    import json
    (OUT / "atlas.json").write_text(json.dumps({
        "note": "GENERATED by tools/blender/make_facades.py: where each row sits in every facade picture (v from the bottom)",
        "bay_m": BAY, "storey_m": STOREY, "parapet_m": PARAPET, "rows": rows, "styles": sorted(STYLES)}, indent=1))


if __name__ == "__main__":
    main()
