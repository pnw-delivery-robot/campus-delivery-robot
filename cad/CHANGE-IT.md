# Change the cart

Nothing is drawn by hand. The cart is a list of numbers; change one, run two commands, and every drawing, cut file and parts count follows.

```bash
cd cad
cad run src/checks.py        # about a minute: does it still fit? It names the two parts that touch
cad run src/make_files.py    # everything the workshop and Onshape need, in cad/make/
```

First time on a computer: `uv tool install cad`, then `cad telemetry off` and `cad server start`.

## What to change where

| I want to... | File | Line to look for | Note |
| --- | --- | --- | --- |
| tilt or lift the 3D LiDAR | `params/cart.yaml` | `lidar3d:` `pose` | last tilt number in radians; 1.8326 is 15 degrees down |
| make the bucket lower or higher | `params/cart.yaml` | `bucket:` `z_max` | also `cargo:` `size` |
| make the nose longer | `params/cart.yaml` | `frame:` `x_max` | move `lidar` and both `tof` poses by the same amount; `envelope` is the limit |
| use another drive wheel | `params/cart.yaml` | `wheel:` and `track_width` | then `drive_axle` `wheel_web` and `hub` in `params/components.yaml`, from the maker's drawing |
| move the battery, Jetson, Pi, RoboClaw... | `params/components.yaml` | `layout:` | millimetres, middle of the part |
| swap an electronics part | `params/components.yaml` | its `size` and `mass` | |
| corner brackets of another size | `cad/src/hybrid_frame.py` | `BRACKET_LEG` | measure a real one first; 20 to 30 mm fit today |
| a lower or higher electronics lid | `cad/src/frame.py` | `COVER` | last number; the check says whether it still comes off |
| a thicker bumper | `params/cart.yaml` | `bumper:` | also `footprint` `x_max`; 15 mm fills the allowed length |
| another caster | `cad/src/hybrid_frame.py` | `CASTER_BOLTS` | and `CASTER_PLATE` in `drive_mount.py` |
| a longer or shorter LiDAR post | `cad/src/sensor_mounts.py` | `POST_TOP` | |
| another plate thickness | `cad/src/sensor_mounts.py` | `T` | then check the screw lengths |
| move the holes of a motor or RoboClaw | `drive_mount.py`, `hybrid_frame.py` | `MOTOR_SCREWS`, `ROBOCLAW_HOLES` | |

Lengths in `cart.yaml` are metres, everywhere else millimetres. X is forward, Y left, Z up, from the ground under the drive wheels.

## When the check says no

It is doing its job. For example, moving the wheels 6 mm closer together gives `CAD CHECKS FAILED: caster_sweep, drive_axle`, and the lines above it say the
wheel's hub runs into the bearing block. Move it back, or make room. Do not switch the check off.

## Tried, 24 Dec 2026

| Change | Result |
| --- | --- |
| bucket 50 mm lower, 3D LiDAR 5 degrees higher, post 10 mm shorter, tie rails 5 mm higher, nose 10 mm longer | fits, everything followed |
| wheels 6 mm closer each side | refused, and says why |
| nose longer without moving its sensors | refused, and names the parts |

## In Onshape

Import `cad/make/whole_cart.step`. The parts are in five folders: `1_frame`, `2_drive_and_casters`, `3_electronics`, `4_sensors_and_lights`, `5_small_hardware`
(hide this one first), and the wheels and casters beside them. You can move, measure and add parts there. An import has no history, so a change made in Onshape does not
come back by itself: tell the number to whoever edits this repo, or put it in the params yourself, so the cut files follow.
