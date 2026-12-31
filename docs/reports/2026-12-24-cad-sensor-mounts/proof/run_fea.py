"""50 N on each sensor, one direction at a time. Standard library only.

First: cad run fea_models.py, then cad model export <id> <folder>/<name>.step for each of the five.
python run_fea.py <folder> [name] [mesh_mm, or 0 for automatic] [direction]   -> one row per case: each part's peak MPa and safety factor, and movement
Printed mounts and the camera plate are held at their screw holes. The mast is held at the ends of its two crossbars, and
the post's end does not touch the rail under it, so its plates carry the whole push; fea_mast_clamped is
the other extreme, the end held down by its screw. The real joint is between the two.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HOLD = {"fea_mast": [], "fea_mast_clamped": [], "fea_camera": [(-18.4, y, z) for y in (-10, 10) for z in (466, 492)],
        "fea_c1": [(120, 38, 212), (120, -38, 212), (52, 0, 212)], "fea_tof": [(150, 126.5, 211), (150, 173.5, 211)]}
ASA = {"name": "ASA, across the layers", "E_MPa": 2000, "nu": 0.38, "yield_MPa": 9.0}
A6061 = {"name": "6061-T6, least yield", "E_MPa": 69000, "nu": 0.33, "yield_MPa": 241}
A6063 = {"name": "cast or 6063 aluminium", "E_MPa": 69000, "nu": 0.33, "yield_MPa": 145}      # brackets: judge by the maker's load
RAIL = {"name": "MISUMI rail", "E_MPa": 69972, "nu": 0.33, "yield_MPa": 205}
T52 = {"name": "6063-T52, least yield", "E_MPa": 69000, "nu": 0.33, "yield_MPa": 110}
MAST = {"sensor": A6063, "head": RAIL, "post": RAIL, "cross": RAIL, "tube": T52, "bracket_l": A6063,
        "bracket_r": A6063, "plate": A6061, "cheek_l": A6061, "cheek_r": A6061, "tee": A6061, "bracket_f": A6063, "bracket_g": A6063}
PUSH = {"fore_aft": (50, 0, 0), "sideways": (0, 50, 0), "down": (0, 0, -50)}


def faces(step, part):
    out = subprocess.run(["cad", "step", "solve", str(step), "--occurrence", part], capture_output=True, text=True).stdout
    row = re.compile(r"^\s+(" + part + r"/\S+)\s+([\d.]+) mm\^2\s+at \(([^)]*)\)\s+(.*)$", re.M)
    return [(m[1], float(m[2]), tuple(float(v) for v in m[3].split(",")), m[4]) for m in row.finditer(out)]


def main(folder, only=None, mesh=None, one_case=None):
    for name, holes in HOLD.items():
        if only and name != only:
            continue
        step = Path(folder) / f"{name}.step"
        if name.startswith("fea_mast"):
            held = [f[0] for part, y in (("cross", 180), ("tube", 200)) for f in faces(step, part)
                    if f[3].startswith("plane") and abs(abs(f[2][1]) - y) < 0.3]
            assert len(held) == 4, held
            materials = MAST
        else:
            held = [f[0] for f in faces(step, "mount") if f[3].startswith("cylinder")
                    and any(max(abs(a - b) for a, b in zip(f[2], h)) < 0.3 for h in holes)]
            assert len(held) == len(holes), (name, held)
            materials = {"mount": A6061 if name == "fea_camera" else ASA, "sensor": A6063}
        axis = 2 if name == "fea_c1" else 0
        target = max((f for f in faces(step, "sensor") if f[3].startswith("plane")), key=lambda f: f[2][axis])[0]
        for case, vec in PUSH.items():
            if one_case and case != one_case:
                continue
            study = {"fixtures": [{"faces": held, "type": "fixed"}],
                     "loads": [{"faces": [target], "type": "force", "vector_N": list(vec)}],
                     "parts": {k: {"material": v} for k, v in materials.items()}, "margin": 2}
            if mesh and float(mesh):
                study["mesh"] = {"size_mm": float(mesh)}
            out = Path(folder) / f"{name}_{case}_{mesh or 'auto'}"
            sj = Path(folder) / f"{name}_{case}.json"
            sj.write_text(json.dumps(study))
            r = subprocess.run(["cad", "step", "solve", str(step), "--study", str(sj), "--out", str(out), "--json"],
                               capture_output=True, text=True)
            try:
                res = json.loads((out / "result.json").read_text())
            except FileNotFoundError:
                print(name, case, "NOT SOLVED", (r.stdout + r.stderr)[-600:])
                continue
            print(json.dumps({"case": f"{name} {case}", "parts": {q["name"]: [round(q["peak_MPa"], 1), round(q["safety_factor"], 2)] for q in res["measurements"]["parts"]},
                              "move_mm": round(res["measurements"]["max_displacement_mm"], 2),
                              "findings": [f.get("code", f.get("type")) for f in res["findings"]]}))


if __name__ == "__main__":
    main(*sys.argv[1:])
