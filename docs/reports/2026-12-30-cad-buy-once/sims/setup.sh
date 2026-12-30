#!/bin/sh
# Puts the 24 Dec MuJoCo model, with the two small front wheels added, into a new folder where edges.py and pushes.py can run.
#   sh setup.sh /some/new/folder        needs: python with mujoco, numpy, yaml
set -e
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../../../.." && pwd); OLD="$ROOT/docs/reports/2026-12-24-whole-cart-check/sims"
mkdir "$1"; cd "$1"
cp "$OLD/mujoco/cartsim.py" "$OLD/final/imp.py" "$OLD/final/run.py" "$OLD/imperfections.yaml" "$OLD/ranges.yaml" "$HERE"/*.py "$HERE/parts.json" .
ln -s "$ROOT/params" params; mkdir sw; ln -s "$ROOT/cart_perception" sw/cart_perception
python3 - <<'P'
s = open("cartsim.py").read()                       # the weights of the new sheets, the foam and the battery
a = '"hdpe":950,"asa":1070}'; assert a in s
s = s.replace(a, '"hdpe":950,"asa":1070,"bucket_block":30,"floor_sheet":187.5,"tray_sheet":187.5,"cover":187.5}').replace("        if m is None:", '        if n=="battery": m=1.9\n        if m is None:', 1)
open("cartsim.py", "w").write(s)
s = open("imp.py").read()                           # the anti-tip wheels, as spheres that slide easily: they roll forwards freely
a = "def build_xml("; b = "{wheel(-1)}{rear}</body>"; assert a in s and b in s
s = s.replace(a, '''AT = P["anti_tip"]
ANTI = "".join(f'<geom name="at{k}" type="sphere" size="{AT["wheel"]["radius"]}" pos="{AT["axle_x"]} {sy*AT["axle_y"]} {AT["clearance"]+AT["wheel"]["radius"]}" class="w" friction="0.05 .004 .0001"/>' for k, sy in enumerate((1, -1)))
if os.environ.get("NO_ANTI"): ANTI = ""


def build_xml(''', 1).replace(b, "{wheel(-1)}{rear}{ANTI}</body>")
open("imp.py", "w").write(s)
P
echo "ready: cd $1; python edges.py 400 drawn; python pushes.py; python run.py ..."
