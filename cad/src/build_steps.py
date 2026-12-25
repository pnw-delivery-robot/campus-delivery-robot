# /// script
# dependencies = ["pyyaml"]
# ///
"""Pictures for the build guide (docs/reports/2026-12-24-cad-sensor-mounts/build.md): one per step, new parts in orange, the rest grey.
Steps 2 and 3 are drawn upside down, which is how they are easiest to do on a table.

    cd cad && cad run src/build_steps.py [folder]        # default: the report's steps/ folder
"""
import sys
from pathlib import Path

import build123d as bd
from cad import model

import frame
from cart import place_links

DONE, NEW = "#C4C8CE", "#F08A24"
UPSIDE_DOWN = (2, 3)
SMALL_FOR = {"plate": 2, "drive": 2, "motor": 2, "block": 2, "blockin": 2, "blockout": 2, "brake": 2, "res": 2, "collar": 2, "switch": 8, "tie": 2, "caster": 3, "end": 5, "angle": 5, "brfront": 6, "post": 6, "tee": 6, "stop": 4, "gps": 6, "teepost": 6,
             "l2plate": 7, "l2": 7, "cheek": 7, "cam": 7, "camplate": 7, "estop": 6, "light": 7, "bucket": 9, "c1": 7, "c1top": 7, "tof": 7, "tofm2": 7, "antitip": 10, "bar": 10}
STEPS = {  # step: (camera, how the names of its parts begin)
    1: ("35:35", ("lower_", "lidar_rail", "caster_rail", "br_low", "br_lidar", "br_caster")),
    2: ("50:40", ("drive_plate", "motor_plate", "brake", "outer_plate", "pillow_", "gearmotor", "axle", "collar", "tie_rail")),
    3: ("50:30", ("caster_", "wheel_")),
    4: ("35:35", ("floor", "battery_stop")),
    5: ("35:25", ("upright", "top_", "br_up", "br_under", "br_top", "br_foot", "foot_tube", "angle_end", "bucket_angle")),
    6: ("215:20", ("mast", "plate_mast", "post", "foot_corner", "br_post", "plate_foot", "gnss", "plate_estop", "estop_box", "estop")),
    7: ("35:20", ("sensor_", "asa_", "plate_l2", "plate_camera", "l2_head", "headlight")),
    8: ("150:35", ("tray", "battery", "pi5", "jetson", "roboclaw", "dcdc", "fuse", "estop_contactor", "bno", "relay_", "board_", "plate_switches", "main_switch", "panel_")),
    9: ("35:20", ("bucket",)),
    10: ("35:12", ("plate_antitip", "antitip_", "bumper")),
}


def step_of(name):
    if name.startswith(frame.GROUPS["5_small_hardware"]):
        return 3 if name.startswith("ring_") else 8 if name.startswith("standoff_") else SMALL_FOR[name.split("_")[1]]
    if name in ("estop", "estop_box"):
        return 6
    if name == "estop_contactor":
        return 8
    return next(k for k, (_, starts) in STEPS.items() if name.startswith(starts))


def at_step(k):
    parts, _ = frame.build_parts()
    parts = {k: s for k, s in parts.items() if not k.startswith("electronics_cover")}
    parts.update(place_links())
    kids = []
    for name, shape in parts.items():
        s = step_of(name)
        if s > k:
            continue
        shape = shape.moved(bd.Location((0, 0, 0), (180, 0, 0) if k in UPSIDE_DOWN else (0, 0, 0)))
        for leaf in [shape, *shape.children]:
            leaf.color = bd.Color(DONE if s < k else NEW)
        shape.label = name
        kids.append(shape)
    return bd.Compound(children=kids, label=f"step_{k}")


@model
def step_1():
    return at_step(1)


@model
def step_2():
    return at_step(2)


@model
def step_3():
    return at_step(3)


@model
def step_4():
    return at_step(4)


@model
def step_5():
    return at_step(5)


@model
def step_6():
    return at_step(6)


@model
def step_7():
    return at_step(7)


@model
def step_8():
    return at_step(8)


@model
def step_9():
    return at_step(9)


@model
def step_10():
    return at_step(10)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    out = Path(args[0]) if args else Path(__file__).resolve().parents[2] / "docs/reports/2026-12-24-cad-sensor-mounts/steps"
    out.mkdir(parents=True, exist_ok=True)
    for k, m in enumerate((step_1, step_2, step_3, step_4, step_5, step_6, step_7, step_8, step_9, step_10), 1):
        m().snapshot(out / f"step_{k}.png", preview=True, camera=STEPS[k][0], size_profile="simple")
    print("steps:", out)
