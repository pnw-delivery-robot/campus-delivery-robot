# /// script
# dependencies = ["pyyaml"]
# ///
"""Pictures for the build guide (docs/reports/2026-12-24-cad-sensor-mounts/build.md): one per step, new parts in orange, the rest grey.
Steps 2 and 3 are drawn upside down, which is how they are easiest to do on a table.

    cd cad && cad run src/build_steps.py [folder]        # default: the report's steps/ folder
"""
import hashlib
import json
import sys
from pathlib import Path

import build123d as bd
from cad import model  # pyright: ignore[reportAttributeAccessIssue] - this is the installed cad tool; pyright takes it for this repo's cad/ folder

import frame
from cart import place_links

DONE, NEW = "#C4C8CE", "#F08A24"
UPSIDE_DOWN = (2, 3)
SMALL_FOR = {"plate": 2, "drive": 2, "motor": 2, "block": 2, "blockin": 2, "blockout": 2, "brake": 2, "res": 2, "collar": 2, "switch": 8, "tie": 2, "caster": 3, "angle": 5, "foot": 6, "mast": 6, "stop": 4, "gps": 6, "blockstop": 9, "standoff": 8,
             "l2plate": 7, "l2": 7, "cheek": 7, "estop": 6, "estoppost": 6, "light": 7, "bucket": 9, "c1": 7, "c1top": 7, "tof": 7, "tofm2": 7, "near": 6, "nearear": 6, "floor": 4, "tray": 8, "rc": 8, "rearlight": 6, "antitip": 10, "bar": 10, "atlug": 10, "atca": 10, "atcw": 10, "atweb": 10, "atwebend": 10}
STEPS = {  # step: (camera, how the names of its parts begin)
    1: ("35:35", ("lower_", "caster_rail", "br_low", "br_caster")),
    2: ("50:40", ("drive_plate", "motor_plate", "brake", "outer_plate", "pillow_", "gearmotor", "axle", "collar", "tie_rail")),
    3: ("50:30", ("caster_", "wheel_", "tyre_guard")),
    4: ("35:35", ("floor", "battery_stop")),
    5: ("35:25", ("upright", "top_", "br_up", "br_under", "br_top", "br_foot", "bucket_angle")),
    6: ("215:20", ("mast", "post", "gnss_", "plate_estop", "estop_box", "estop", "plate_rear_light", "rear_light", "clip_mast", "sensor_near", "asa_near")),
    7: ("35:20", ("sensor_", "asa_", "plate_l2", "l2_head", "headlight")),
    8: ("150:35", ("tray", "battery", "pi5", "jetson", "roboclaw", "dcdc", "fuse", "estop_contactor", "bno", "relay_", "board_", "gnss", "radio_stop", "d1", "near_link", "plate_switches", "main_switch", "panel_", "light_switch", "cover_")),
    9: ("35:20", ("bucket",)),
    10: ("35:12", ("plate_antitip", "antitip_", "bumper")),
}


def step_of(name):
    if name.startswith(frame.GROUPS["5_small_hardware"]):
        return 3 if name.startswith("ring_") else 8 if name.startswith("standoff_") else 6 if name.startswith("clip_mast") else SMALL_FOR[name.split("_")[1]]
    if name in ("estop", "estop_box"):
        return 6
    if name == "estop_contactor" or name.startswith("electronics_cover"):
        return 8
    return next(k for k, (_, starts) in STEPS.items() if name.startswith(starts))


# The order INSIDE a step, where it matters for reaching a screw: a part with a larger number goes on later. Everything else in a step counts as put on
# together. check_all.py (reach and order) holds every screw to this; the words of build.md must say the same.
ORDER = {"gnss_antenna": 0.5, "estop_box": 0.5, "estop": 0.6,            # step 6: the plate's one screw is under the antenna, so the plate goes on the mast FIRST
         "electronics_cover": 0.9, "cover_": 0.9,      # step 8: lids last
         "bucket_block": 0.7,            # step 9: the foam block goes in when the box's four screws are tight, then its stops
         "bucket": 0.5}                  # step 9: after its screws' holes are drilled; the angles came in step 5
# Parts that are screwed together on the desk before they go on the cart: their screws only need to be reachable within the packet.
PACKETS = {"drive side (make/README.md, one drive side)": ("drive_plate", "motor_plate", "brake", "outer_plate", "pillow_", "gearmotor", "axle", "collar", "shim_collar", "spacer_", "screw_drive",
                                                            "nut_drive", "screw_blockin", "washer_blockin", "screw_blockout", "nut_blockout", "screw_motor", "screw_brake", "screw_res", "nut_res"),
           "floor with its battery stops": ("floor_sheet", "battery_stop", "screw_stop", "washer_stop"),
           "sensor on its plate or print": ("l2_head_rail", "screw_l2plate", "screw_l2_", "sensor_l2", "plate_l2", "screw_c1top", "washer_c1top", "sleeve_c1top", "sensor_c1",
                                            "asa_c1_stool", "screw_tofm2", "sensor_tof", "asa_tof_block", "screw_nearear", "sensor_near", "asa_near"),
           "anti-tip arm on the desk": ("screw_atca", "nut_atca", "screw_atcw", "nut_atcw", "antitip_cleat", "plate_antitip", "antitip_axle", "antitip_wheel",
                                        "nut_antitip", "washer_antitip_axle")}


def order_of(name):
    return step_of(name) + next((v for k, v in ORDER.items() if name.startswith(k)), 0.0)


def packet_of(name):
    return next((k for k, starts in PACKETS.items() if name.startswith(starts)), None)


def at_step(k):
    parts, _ = frame.build_parts()
    parts = {k: s for k, s in parts.items() if not k.startswith(frame.LIDS)}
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


def stamp(parts):
    """A fingerprint per step of what its picture shows: each part's name and the corners of its box. check_all.py compares it with the one written beside the pictures."""
    told = {}
    for name, s in sorted((k, v) for k, v in parts.items() if not k.startswith(frame.LIDS)):
        b = s.bounding_box()
        told.setdefault(step_of(name), []).append((name, *(round(v, 1) + 0.0 for v in (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z))))
    return {str(k): hashlib.sha256(json.dumps(v).encode()).hexdigest()[:16] for k, v in sorted(told.items())}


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
    (out / "drawn_from.json").write_text(json.dumps(stamp(frame.build_parts()[0]), indent=1) + "\n")
    print("steps:", out)
