"""Loads for fea_drive.py. python run_fea_drive.py <folder> [name] [case]   -> one row per case, as run_fea.py.

Drive, at the ground under the tyre: 111 N is the most a drive wheel carries standing (D-030's estimate). A bump is taken as
three times that, straight up; a skid sideways as 0.9 times it; hard braking as 46 N (half the motor's stall torque).
Mast: a 50 N push at its top. The frame is held at the feet of the front uprights and at the battery rail's ends.
"""
import json
import subprocess
import sys
from pathlib import Path

from run_fea import A6061, A6063, RAIL, faces

STIFF = {"name": "steel, not judged here", "E_MPa": 210000, "nu": 0.3, "yield_MPa": 500}
POST = {"name": "M4 steel screw in a 6 mm aluminium tube, by stiffness", "E_MPa": 95000, "nu": 0.31, "yield_MPa": 300}
SHAFT = {"name": "motor shaft; steel unknown, soft 304 to compare", "E_MPa": 193000, "nu": 0.29, "yield_MPa": 205}
KIND = {"plate": A6061, "thin": A6061, "brakeplate": A6061, "outerplate": A6061, "block": A6061, "post": POST, "ipost": POST, "opost": POST, "shaft": SHAFT, "tie": RAIL, "rail": RAIL, "cross": RAIL,
        "foot": STIFF, "mast": RAIL, "bracket": A6063}
CASES = {"fea_drive": {"standing": ("lr", (0, 0, 111)), "bump_both": ("lr", (0, 0, 333)), "bump_one": ("l", (0, 0, 333)),
                       "skid_sideways": ("lr", (0, 100, 111)), "braking": ("lr", (-46, 0, 111))},
         "fea_rear_mast": {"fore_aft": ("", (50, 0, 0)), "sideways": ("", (0, 50, 0))}}


def pick(step, part, axis, value):
    hit = [f[0] for f in faces(step, part) if f[3].startswith("plane") and abs(f[2][axis] - value) < 0.3]
    assert hit, (part, axis, value)
    return hit


def main(folder, only=None, one=None):
    for name, cases in CASES.items():
        if only and name != only:
            continue
        step = Path(folder) / f"{name}.step"
        if name == "fea_drive":
            held = [f for t in "lr" for f in pick(step, f"foot_{t}", 2, 215)] + pick(step, "cross_back", 1, 200) + pick(step, "cross_back", 1, -200)
        else:
            held = [f for i in (0, 1) for y in (180, -180) for f in pick(step, f"cross_{i}", 1, y)]
        names = {f"{k}_{t}" for k in ("plate", "thin", "brakeplate", "outerplate", "block_i", "block_o", *(f"{g}post_{k}" for g in ("", "i", "o") for k in range(3 if g == "i" else 4)), "shaft", "rail", "foot") for t in "lr"} \
            | {"tie_0", "tie_1", "cross_back", "cross_front", "cross_mid"} if name == "fea_drive" else \
            {"mast", "cross_0", "cross_1", "plate_0", "plate_1"}
        for case, (sides, v) in cases.items():
            if one and case != one:
                continue
            loads = [{"faces": pick(step, f"shaft_{t}", 2, 0), "type": "force", "vector_N": list(v)} for t in sides] or \
                [{"faces": pick(step, "mast", 2, 825), "type": "force", "vector_N": list(v)}]
            study = {"fixtures": [{"faces": held, "type": "fixed"}], "loads": loads, "margin": 2,
                     "parts": {k: {"material": KIND[k.split("_")[0]]} for k in names}}
            sj, od = Path(folder) / f"{name}_{case}.json", Path(folder) / f"{name}_{case}"
            sj.write_text(json.dumps(study))
            r = subprocess.run(["cad", "step", "solve", str(step), "--study", str(sj), "--out", str(od), "--json"], capture_output=True, text=True)
            if not (od / "result.json").exists():
                print(name, case, "NOT SOLVED", (r.stdout + r.stderr)[-900:])
                continue
            res = json.loads((od / "result.json").read_text())
            worst = sorted((round(q["safety_factor"], 2), q["name"], round(q["peak_MPa"])) for q in res["measurements"]["parts"]
                           if not q["name"].startswith(("foot",)))
            print(json.dumps({"case": f"{name} {case}", "lowest": worst[:9], "move_mm": round(res["measurements"]["max_displacement_mm"], 2),
                              "findings": [f.get("code", f.get("type")) for f in res["findings"]]}), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
