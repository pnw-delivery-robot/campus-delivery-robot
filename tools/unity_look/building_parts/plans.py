"""The building plans: exactly the truth layer's, checked against its manifest."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import unity_export as ue
from truth_layer.buildings import read_block


def building_plans(work: Path, truth_manifest: dict) -> tuple:
    """([{id, name, model, regions, zb, h, floor_u, solid: [Shape], visual_only: [Shape], man}], structures)"""
    shapes, _ = ue.parse_world(work / "campus.sdf", work / "models")
    truth = json.loads((work / "truth.json").read_text())
    by_model = {}
    for s in shapes:
        by_model.setdefault(s.model, []).append(s)
    models = sorted((m for m in by_model if re.fullmatch(r"bldg_\d+", m)), key=lambda m: int(m[5:]))
    if len(models) != len(truth_manifest["buildings"]):
        raise SystemExit(f"{len(models)} buildings in the generator run, {len(truth_manifest['buildings'])} in the truth manifest")
    plans = [_plan(model, by_model[model], tb, man, truth)
             for model, tb, man in zip(models, truth["buildings"], truth_manifest["buildings"], strict=False)]
    return plans, [s for s in by_model.get("structures", []) if s.role == "visual"]


def _plan(model: str, shapes: list, tb: dict, man: dict, truth: dict) -> dict:
    if man["name"] != tb["name"]:
        raise SystemExit(f"{model}: {man['name']} in the manifest, {tb['name']} in truth.json: not the same run")
    block = read_block(model, shapes, tb, truth, roof_cover=())
    if abs(block.height - man["roof_u"]) > 1e-6:
        raise SystemExit(f"{man['name']}: height {block.height} in the generator run, {man['roof_u']} in the truth manifest")
    outline = block.regions[-1].loops()[0]
    fp = [(p["e"], p["n"]) for p in man["footprint"]]
    if len(outline) != len(fp) or max(min(math.dist(q, r) for r in fp) for q in outline) > 1e-6:
        raise SystemExit(f"{man['name']}: outline of the generator run is not the truth manifest's footprint")
    replaced = block.names | {"c"} | {n + "_c" for n in block.names}
    rest = [s for s in shapes if s.name not in replaced]
    col = {s.sig for s in rest if s.role == "collision"}
    return {"id": man["id"], "name": man["name"], "model": model, "regions": block.regions, "zb": block.zb, "h": block.height,
            "floor_u": man["floor_u"], "man": man,
            "solid": [s for s in rest if s.role == "visual" and s.sig in col],
            "visual_only": [s for s in rest if s.role == "visual" and s.sig not in col]}
