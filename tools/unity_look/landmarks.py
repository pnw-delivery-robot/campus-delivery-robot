#!/usr/bin/env python3
"""The landmarks layer of the PNW Hammond campus for Unity 6: hand-modelled buildings, the bell tower, signs.

    python tools/unity_look/landmarks.py --truth unity/com.pnw.campus-sim/Campus --from build/campus \
        --out unity/com.pnw.campus-sim/Campus [--only bell_tower,nelson]

Writes campus_landmarks.glb and campus_landmarks_manifest.json (docs/unity/layers.md). The buildings layer draws
every building by the same rules (one height, bays per side); what a person on campus would know at a glance and
those rules cannot draw is a *part* here: one file in tools/unity_look/landmark_parts/ with `build(kit)`
(tools/unity_look/landmark_kit.py). A part says which nodes of the buildings or props layer it stands in for
(`kit.replaces`); Unity hides those and drops their colliders. Every part notes its sizes with a source and a
confidence (`kit.note`), which land in the manifest.

Simulation only: nothing here is measured on site.
"""
from __future__ import annotations

import argparse
import datetime
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/unity_look"))
import buildings as bld                        # noqa: E402
import props                                   # noqa: E402
import unity_export as ue                      # noqa: E402
from landmark_kit import Kit                   # noqa: E402

PARTS = Path(__file__).resolve().parent / "landmark_parts"
GEN = "tools/unity_look/landmarks.py"
LIMIT = 15_000_000


def material(glb: bld.Glb, name: str, d: dict) -> int:
    """A material; lettering (a PNG, perhaps with an alpha mask) is the only kind the buildings writer does not know."""
    if "png" not in d:
        return glb.pbr_material(name, d)
    if name not in glb._pbr:
        glb.j["images"].append({"name": name, "mimeType": "image/png", "bufferView": glb._view(d["png"])})
        glb.j["textures"].append({"name": name, "sampler": 0, "source": len(glb.j["images"]) - 1})
        m = {"name": name, "pbrMetallicRoughness": {"baseColorTexture": {"index": len(glb.j["textures"]) - 1},
                                                    "metallicFactor": d["metal"], "roughnessFactor": d["rough"]}}
        if d.get("mask"):
            m.update(alphaMode="MASK", alphaCutoff=0.5)
        glb.j["materials"].append(m)
        glb._pbr[name] = len(glb.j["materials"]) - 1
    return glb._pbr[name]


def build(truth_dir: Path, out: Path, only=None, quick=False) -> dict:
    truth = json.loads((truth_dir / "campus_manifest.json").read_text())
    g = props.Ground(truth_dir / "campus.glb")
    kit = Kit(truth, g.height, quick)
    bman = truth_dir / "campus_buildings_manifest.json"
    if bman.exists():
        kit.buildings_doors = json.loads(bman.read_text()).get("doors", [])
    parts = []
    for f in sorted(PARTS.glob("[a-z]*.py")):
        if only and f.stem not in only:
            continue
        spec = importlib.util.spec_from_file_location("landmark_parts_" + f.stem, f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        kit.part = f.stem
        mod.build(kit)
        parts.append(f.stem)
    kit.finish_doors()

    glb = bld.Glb(GEN + " (pnw-delivery-robot)", "Our own geometry and lettering, from our notes in words; no Google or "
                  "PNW picture is a texture or a mesh in this file; simulation only")
    children = [glb.node_full("anchor_origin", translation=(0.0, 0.0, 0.0), extras={"e": 0.0, "n": 0.0, "u": 0.0})]
    nodes, tris, seen, shared = [], 0, set(), {}
    for nd in kit.nodes:
        if nd["name"] in seen:
            raise ValueError(f"two landmark nodes are called {nd['name']}")
        seen.add(nd["name"])
        pv = np.array(nd["pivot"] or (0.0, 0.0, 0.0), float)
        rot = None
        if nd.get("local") is not None:            # a door leaf: its own frame (turned), one mesh for every leaf alike
            if nd["share"] not in shared:
                prims = [(s, material(glb, k, kit.mats.defs[k])) for k, s in sorted(nd["local"].soups().items())]
                shared[nd["share"]] = glb.mesh(nd["share"], prims)
            mi, nt, _ = shared[nd["share"]]
            rot = bld.quat_of(bld.C_GL @ nd["R"] @ bld.C_GL.T)
        else:
            prims = [(ue.Soup(s.P - pv, s.N, s.UV), material(glb, k, kit.mats.defs[k])) for k, s in sorted(nd["mesh"].soups().items())]
            mi, nt, _ = glb.mesh(nd["name"], prims)
        children.append(glb.node_full(nd["name"], mesh=mi, translation=bld.to_gl(pv) if nd["pivot"] else None, rotation=rot,
                                      extras={"category": nd["category"], "part": nd["part"]}))
        tris += nt
        lo = min(float(s.P[..., 2].min()) for s in nd["mesh"].soups().values())
        hi = max(float(s.P[..., 2].max()) for s in nd["mesh"].soups().values())
        nodes.append({"name": nd["name"], "category": nd["category"], "render": nd.get("render", True), "collider": nd["collider"],
                      "surface": nd["surface"], "static": nd["static"], "building_id": nd["building_id"], "part": nd["part"],
                      "triangles": nt, "bottom_u": round(lo, 3), "top_u": round(hi, 3)})
    root = glb.node_full("CampusLandmarks", children=children)
    out.mkdir(parents=True, exist_ok=True)
    size = glb.write(out / "campus_landmarks.glb", root)

    # what this layer stands in for, as node names of the other layers
    other = {}
    for layer in ("buildings", "props"):
        p = truth_dir / f"campus_{layer}_manifest.json"
        if p.exists():
            for q in json.loads(p.read_text())["nodes"]:
                other[q["name"]] = q.get("building_id", "")
    hidden = {}
    for r in kit.replaced:
        names = [n for n, b in other.items() if b == r["building_id"]] if "building_id" in r else [r["name"]]
        if not names or any(n not in other for n in names):
            raise ValueError(f"{r['part']} replaces {r.get('name') or r.get('building_id')}, which no layer has")
        hidden.update({n: r["part"] for n in names})
    used = {m["name"] for m in glb.j["materials"]}
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() or "unknown"
    man = {"schema": 1, "layer": "landmarks", "units": "metres", "generator": GEN,
           "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source_commit": sha,
           "simulation_only": True, "hides_render_groups": [], "replaces_collider_groups": [],
           "replaces_nodes": sorted(hidden), "replaced_by": [{"node": n, "part": p} for n, p in sorted(hidden.items())],
           "frame": "same as campus.glb; root CampusLandmarks at identity; anchor_origin at (0, 0, 0)",
           "parts": parts, "nodes": nodes, "doors": kit.doors, "door_report": kit.door_report, "animations": [], "motions": kit.motions,
           "ramps": [{**r, "top": [round(v, 3) for v in r["top"]], "foot": [round(v, 3) for v in r["foot"]]} for r in kit.ramps],
           "materials": [{"name": n, "source": d["source"]} for n, d in sorted(kit.mats.defs.items()) if n in used],
           "open_fronts": kit.open_fronts,                 # open porches and arcades inside a truth outline
           "eaves": list(kit.eaves.values()),              # buildings whose walls stand inside the truth outline, the roofs' drip line
           "notes": kit.notes, "budget": {"glb_bytes": size, "limit_bytes": LIMIT, "triangles": tris}}
    (out / "campus_landmarks_manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    return {"parts": parts, "nodes": len(nodes), "doors": len(kit.doors), "triangles": tris, "glb_mb": round(size / 1e6, 2), "replaces": len(hidden), "motions": len(kit.motions)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--truth", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus")
    ap.add_argument("--from", dest="work", type=Path, default=None, help="not read; kept so build_all.py calls every layer alike")
    ap.add_argument("--out", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus")
    ap.add_argument("--only", default="", help="comma-separated parts (for a quick look)")
    ap.add_argument("--quick", action="store_true", help="smaller textures")
    a = ap.parse_args()
    print(json.dumps(build(a.truth, a.out, [s for s in a.only.split(",") if s] or None, a.quick), indent=1))


if __name__ == "__main__":
    main()
