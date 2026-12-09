#!/usr/bin/env python3
"""Pictures of the campus world from Gazebo itself (headless rendering, no GUI needed).

    source install/setup.bash
    python tools/campus_snapshot.py --world install/cart_gazebo/share/cart_gazebo/worlds/pnw_hammond.sdf \
        --out docs/img
Writes campus_aerial.png, campus_route.png, campus_calumet.png, campus_walkway.png, campus_curb_ramp.png,
campus_trees.png and campus_onboard.png.
Viewpoints are in the campus frame (x east, y north, origin SULB centroid).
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
VIEWS = {  # name: (x y z roll pitch yaw, horizontal fov)
    "campus_aerial": ("-40 200 160 0 0.75 -1.57", 1.2),      # high north of campus, looking south
    "campus_route": ("-30 40 45 0 0.6 -2.0", 1.1),          # above SULB, looking down the route to Calumet Hall
    "campus_calumet": ("-99 -251 5.5 0 0.32 -1.95", 1.2),     # the drive crossing in front of Calumet Hall's courtyard
    "campus_walkway": ("-68 4 2.0 0 0.08 -1.65", 1.2),       # eye level near the start of the route
    "campus_curb_ramp": ("-62.5 9.5 1.6 0 0.28 -2.75", 1.1),  # the first drive crossing: ramp down, asphalt, ramp up
    "campus_south_lot": ("-40 -120 30 0 0.55 -2.2", 1.2),      # Lawshe Hall, the south parking lot and its curbs
    "campus_trees": ("-66 -52 1.7 0 0.0 2.5", 1.2),          # eye level across the lawn west of the walkway
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", required=True)
    ap.add_argument("--out", default=str(ROOT / "docs/img"))
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--settle", type=float, default=20.0, help="wall seconds before grabbing frames")
    ap.add_argument("--views-json", default=None,
                    help='take these views instead of the standard ones: {"name": ["x y z roll pitch yaw", fov], ...}')
    a = ap.parse_args()
    if a.views_json:
        import json
        VIEWS.clear()
        VIEWS.update({k: tuple(v) for k, v in json.loads(Path(a.views_json).read_text()).items()})
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    cams = "".join(f"""
    <model name="{n}"><static>true</static><pose>{pose}</pose><link name="l">
      <sensor name="{n}_cam" type="camera"><always_on>1</always_on><update_rate>2</update_rate><topic>{n}/image</topic>
        <camera><horizontal_fov>{fov}</horizontal_fov><image><width>{a.width}</width><height>{a.height}</height></image>
        <clip><near>0.1</near><far>1500</far></clip></camera></sensor></link></model>""" for n, (pose, fov) in VIEWS.items())
    world = Path(a.world).read_text()
    (tmp / "world.sdf").write_text(world.replace("<model name=\"ground\">", cams + "\n    <model name=\"ground\">", 1))
    env = dict(os.environ, GZ_PARTITION=f"csnap{os.getpid()}")
    os.environ["GZ_PARTITION"] = env["GZ_PARTITION"]
    srv = subprocess.Popen(["gz", "sim", "-s", "-r", "--headless-rendering", "-v", "1", str(tmp / "world.sdf")],
                           env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=os.setsid)
    got = {}
    node = Node()
    for n in VIEWS:
        node.subscribe(Image, f"/{n}/image", lambda m, n=n: got.__setitem__(n, m))
    node.subscribe(Image, "/camera/image", lambda m: got.__setitem__("campus_onboard", m))
    try:
        time.sleep(a.settle)
        got.clear()
        t0 = time.time()
        want = len(VIEWS) + (1 if "<name>cart</name>" in world else 0)     # plus the cart's own camera
        while len(got) < want and time.time() - t0 < 300:
            time.sleep(0.5)
    finally:
        os.killpg(os.getpgid(srv.pid), signal.SIGTERM)
    if not got:      # the simulator never sent a picture: almost always a world file it could not read
        print("no pictures: the simulator did not render. Run `gz sim -s -r --headless-rendering -v 3 <world>` "
              "and read its first error.", file=sys.stderr)
        os._exit(1)
    from PIL import Image as PILImage
    for name, msg in got.items():
        mode = "RGB" if len(msg.data) == msg.width * msg.height * 3 else "RGBA"
        PILImage.frombytes(mode, (msg.width, msg.height), msg.data).convert("RGB").save(out / f"{name}.png")
        print("wrote", out / f"{name}.png")
    os._exit(0)


if __name__ == "__main__":
    main()
