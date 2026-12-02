#!/usr/bin/env python3
"""What does the cart's camera see at night, with and without its two headlights?

A dark, flat scene with five standing figures (light and dark clothes, 3 to 10 m ahead) and a bench. The cart
stands still; its own camera takes one frame with the headlights off and one with them on. For each figure the
test measures how bright it is in the picture and how much it stands out from the ground around it.
Simulation only, and only a rough guide: the renderer's lights and camera are not calibrated, there is no
sensor noise, no glare, no wet ground, and no real LED has this beam.

    python tests/night_lights_test.py --out docs/reports/<date>/night        # two PNGs + night_lights.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import campus_furniture as cf  # noqa: E402

# (label, x ahead, y left, clothes grey level)
FIGURES = [("light clothes, 3 m", 3.0, -0.9, 0.75), ("dark clothes, 4 m", 4.0, 0.9, 0.10), ("light clothes, 6 m", 6.0, 0.4, 0.75),
           ("dark clothes, 7 m", 7.0, -0.6, 0.10), ("light clothes, 10 m", 10.0, 0.0, 0.75)]
H, R = 1.7, 0.2


def world() -> str:
    figs = ""
    for i, (_, x, y, g) in enumerate(FIGURES):
        figs += (f'<visual name="fig{i}"><pose>{x} {y} {H / 2} 0 0 0</pose><geometry><cylinder><radius>{R}</radius><length>{H}</length></cylinder></geometry>'
                 f"<material><ambient>{g} {g} {g} 1</ambient><diffuse>{g} {g} {g} 1</diffuse></material></visual>")
    bench = cf.sdf("bench", "bench", 5.0, -2.0, 0.0, math.pi / 2, collide=False)
    return f"""<?xml version="1.0"?>
<sdf version="1.11">
  <world name="night">
    <physics name="1ms" type="ignored"><max_step_size>0.001</max_step_size><real_time_factor>0</real_time_factor></physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>
    <scene><ambient>0.03 0.03 0.04 1</ambient><background>0.0 0.0 0.01 1</background><shadows>false</shadows></scene>
    <light type="directional" name="moon"><cast_shadows>false</cast_shadows><pose>0 0 10 0 0 0</pose>
      <diffuse>0.04 0.04 0.05 1</diffuse><specular>0 0 0 1</specular><direction>-0.3 0.2 -0.9</direction></light>
    <model name="ground"><static>true</static><link name="link">
      <collision name="c"><geometry><plane><normal>0 0 1</normal><size>200 200</size></plane></geometry></collision>
      <visual name="v"><geometry><plane><normal>0 0 1</normal><size>200 200</size></plane></geometry>
        <material><ambient>0.35 0.35 0.35 1</ambient><diffuse>0.35 0.35 0.35 1</diffuse></material></visual>
    </link></model>
    <model name="scene"><static>true</static><link name="link">{figs}{bench}</link></model>
    <include><uri>model://cart</uri><name>cart</name><pose>0 0 0.02 0 0 0</pose></include>
  </world>
</sdf>
"""


def frame(lights: bool, out: Path, pitch: float | None = None):
    """Run the scene once and return the camera frame. pitch: aim the lights this far down (rad) instead of params."""
    from gz.msgs10.image_pb2 import Image
    from gz.transport13 import Node
    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"night_{os.getpid()}_{int(lights)}"
    (tmp / "models").mkdir(parents=True, exist_ok=True)
    params = ROOT / "params/cart.yaml"
    if pitch is not None:
        cart = yaml.safe_load(params.read_text())
        for pose in cart["sensors"]["lights"]["poses"]:
            pose[4] = pitch
        params = tmp / "cart.yaml"
        params.write_text(yaml.safe_dump(cart))
    subprocess.run([sys.executable, str(ROOT / "tools/gen_model.py"), "--sensors", "--params", str(params),
                    "--out", str(tmp / "models/cart"), *([] if lights else ["--no-lights"])], check=True, capture_output=True)
    (tmp / "w.sdf").write_text(world())
    part = f"night{os.getpid()}{int(lights)}"
    env = dict(os.environ, GZ_SIM_RESOURCE_PATH=str(tmp / "models"), GZ_PARTITION=part)
    os.environ["GZ_PARTITION"] = part
    srv = subprocess.Popen(["gz", "sim", "-s", "-r", "--headless-rendering", "-v", "1", str(tmp / "w.sdf")], env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=os.setsid)
    got = []
    node = Node()
    node.subscribe(Image, "/camera/image", lambda m: got.append(m))
    t0 = time.time()
    try:
        while len(got) < 8 and time.time() - t0 < 240:
            time.sleep(0.2)
    finally:
        os.killpg(os.getpgid(srv.pid), signal.SIGTERM)
        time.sleep(1.0)
    if not got:
        raise RuntimeError("no camera frame")
    m = got[-1]
    from PIL import Image as PILImage
    img = PILImage.frombytes("RGB", (m.width, m.height), bytes(m.data))
    img.save(out)
    return img


def measure(img, cam) -> list[dict]:
    w, h = img.size
    f = (w / 2) / math.tan(math.radians(cam["hfov_deg"]) / 2)
    cx, cz = cam["pose"][0], cam["pose"][2]
    lum = img.convert("L")
    px = lum.load()

    def mean(u0, v0, u1, v1):
        vals = [px[u, v] for u in range(max(0, u0), min(w, u1)) for v in range(max(0, v0), min(h, v1))]
        return sum(vals) / len(vals) if vals else None

    rows = []
    for label, x, y, g in FIGURES:
        d = x - cx
        u = w / 2 - f * y / d
        half = f * R / d
        top, bottom = h / 2 - f * (H - cz) / d, h / 2 + f * cz / d
        body = mean(int(u - half * 0.6), int(top + (bottom - top) * 0.05), int(u + half * 0.6) + 1, int(top + (bottom - top) * 0.95))
        upper = mean(int(u - half * 0.6), int(top + (bottom - top) * 0.05), int(u + half * 0.6) + 1, int(top + (bottom - top) * 0.5))
        beside = mean(int(u + half * 2), int(bottom - 6), int(u + half * 5) + 1, int(bottom + 6))      # the ground next to the feet
        rows.append({"figure": label, "brightness_0_255": None if body is None else round(body, 1),
                     "upper_half_brightness_0_255": None if upper is None else round(upper, 1),
                     "ground_beside_0_255": None if beside is None else round(beside, 1),
                     "stands_out_by": None if body is None or beside is None else round(abs(body - beside), 1)})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/night")
    ap.add_argument("--aims", default="0.26,0.09,0.0", help="headlight aims to compare, rad below level")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cam = yaml.safe_load((ROOT / "params/cart.yaml").read_text())["sensors"]["camera"]
    res = {"note": "simulation only: an uncalibrated renderer, no sensor noise, no glare; a rough guide, not a measurement",
           "figures_are": "plain cylinders 1.7 m tall; light clothes = grey 0.75, dark clothes = grey 0.10"}
    aims = [float(v) for v in a.aims.split(",")]
    runs = [("lights_off", False, None)] + [(f"lights_on_aimed_{math.degrees(p):.0f}_deg_down", True, p) for p in aims]
    for name, on, pitch in runs:
        img = frame(on, out / f"night_{name}.png", pitch)
        res[name] = {"mean_brightness_0_255": round(sum(img.convert("L").getdata()) / (img.size[0] * img.size[1]), 1),
                     "figures": measure(img, cam)}
    # how much brighter each figure is than with the lights off, whole body and upper half
    off = {f["figure"]: f for f in res["lights_off"]["figures"]}
    for name, on, _ in runs[1:]:
        for f in res[name]["figures"]:
            f["gain_whole_body"] = round(f["brightness_0_255"] - off[f["figure"]]["brightness_0_255"], 1)
            f["gain_upper_half"] = round(f["upper_half_brightness_0_255"] - off[f["figure"]]["upper_half_brightness_0_255"], 1)
    (out / "night_lights.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))
    os._exit(0)


if __name__ == "__main__":
    main()
