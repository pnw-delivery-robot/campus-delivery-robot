#!/usr/bin/env python3
"""Render campus layer GLBs from a viewpoint with headless Blender, to compare a model with its references.

    <blender-venv>/bin/python tools/blender/look.py --glb out/campus_landmarks.glb [more.glb ...] \
        --view bell:-72,-95,1.6:-84.6,-65.1,7 --view plan:-84.6,-65.1,40:-84.6,-65.1,0 --out /tmp/look [--hide bldg_b13_]

A view is name:eye:target[:fov_deg], campus metres (east, north, up). Quick and plain: sun, sky, no grass or trees
unless a layer brings them. Pictures are ours; simulation only. Set-up: tools/blender/README.md.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--glb", nargs="+", required=True)
    ap.add_argument("--view", action="append", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--hide", action="append", default=[], help="leave out nodes whose name starts with this")
    ap.add_argument("--sun", default="215,48", help="sun azimuth (from north, clockwise) and elevation, degrees")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hide = set()
    for g in a.glb:
        man = Path(g).with_name(Path(g).stem + "_manifest.json")
        if man.exists():
            m = json.loads(man.read_text())
            hide |= set(m.get("replaces_nodes", [])) | {n["name"] for n in m.get("nodes", []) if isinstance(n, dict) and not n.get("render", True)}
        bpy.ops.import_scene.gltf(filepath=str(Path(g).resolve()))
    for o in list(bpy.data.objects):
        base = o.name.split(".")[0]
        if base in hide or any(base.startswith(h) for h in a.hide):
            o.hide_render = True
    # glTF X = -east, Y = up, Z = north becomes Blender X = -east, Y = -north, Z = up on import: turn half a circle about up
    top = [o for o in bpy.data.objects if o.parent is None]
    piv = bpy.data.objects.new("campus", None)
    bpy.context.scene.collection.objects.link(piv)
    for o in top:
        o.parent = piv
    piv.rotation_euler = (0, 0, math.pi)
    sc = bpy.context.scene
    az, el = (math.radians(float(v)) for v in a.sun.split(","))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.2, 0.01
    to = Vector((-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), -math.sin(el)))
    sun.rotation_euler = to.to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.50, 0.66, 0.90, 1), 0.75
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = a.samples, True
    sc.view_settings.view_transform = "AgX"
    sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in a.size.split("x"))
    sc.render.image_settings.file_format = "PNG"
    cam.data.clip_end = 3000
    a.out.mkdir(parents=True, exist_ok=True)
    for v in a.view:
        name, eye, at, *fov = v.split(":")
        eye, at = (Vector([float(q) for q in s.split(",")]) for s in (eye, at))
        cam.location = eye
        cam.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler()
        cam.data.angle = math.radians(float(fov[0]) if fov else 60)
        sc.render.filepath = str((a.out / f"{name}.png").resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
