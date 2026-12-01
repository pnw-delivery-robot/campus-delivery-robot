#!/usr/bin/env python3
"""Save pictures of the cart from the simulation (no GUI needed).

    python tools/snapshot.py --out docs/img
Writes cart_three_quarter.png (a fixed viewing camera) and cart_onboard.png (the cart's own camera).
"""
import argparse
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from gz.msgs10.image_pb2 import Image
from gz.transport13 import Node

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs/img"))
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=800)
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    subprocess.run([sys.executable, str(ROOT / "tools/gen_model.py"), "--sensors", "--out", str(tmp / "models/cart")], check=True, capture_output=True)
    subprocess.run([sys.executable, str(ROOT / "tools/gen_world.py"), "--sensors", "--lip", "0.03", "--out", str(tmp / "world.sdf")], check=True, capture_output=True)
    world = (tmp / "world.sdf").read_text()
    viewer = f"""
    <model name="viewer"><static>true</static><pose>1.25 -1.15 0.75 0 0.38 2.35</pose><link name="l">
      <sensor name="viewer_cam" type="camera"><always_on>1</always_on><update_rate>5</update_rate><topic>viewer/image</topic>
        <camera><horizontal_fov>0.9</horizontal_fov><image><width>{args.width}</width><height>{args.height}</height></image>
        <clip><near>0.05</near><far>60</far></clip></camera></sensor></link></model>"""
    (tmp / "world.sdf").write_text(world.replace("<include>", viewer + "\n    <include>", 1))
    plug = str(ROOT / "cart_gazebo/plugins")
    env = dict(os.environ, GZ_SIM_RESOURCE_PATH=str(tmp / "models"), GZ_PARTITION=f"snap{os.getpid()}",
               GZ_SIM_SYSTEM_PLUGIN_PATH=plug, PYTHONPATH=plug + os.pathsep + os.environ.get("PYTHONPATH", ""))
    os.environ["GZ_PARTITION"] = env["GZ_PARTITION"]
    srv = subprocess.Popen(["gz", "sim", "-s", "-r", "--headless-rendering", "-v", "1", str(tmp / "world.sdf")],
                           env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=os.setsid)
    got = {}

    def keep(name):
        def cb(msg: Image):
            got[name] = msg
        return cb

    node = Node()
    node.subscribe(Image, "/viewer/image", keep("cart_three_quarter"))
    node.subscribe(Image, "/camera/image", keep("cart_onboard"))
    try:
        t0 = time.time()
        time.sleep(8)  # let the cart settle and the renderer warm up
        got.clear()
        while len(got) < 2 and time.time() - t0 < 120:
            time.sleep(0.5)
    finally:
        os.killpg(os.getpgid(srv.pid), signal.SIGTERM)
    from PIL import Image as PILImage
    for name, msg in got.items():
        mode = "RGB" if msg.pixel_format_type in (3,) or len(msg.data) == msg.width * msg.height * 3 else "RGBA"
        PILImage.frombytes(mode, (msg.width, msg.height), msg.data).convert("RGB").save(out / f"{name}.png")
        print("wrote", out / f"{name}.png")
    os._exit(0)


if __name__ == "__main__":
    main()
