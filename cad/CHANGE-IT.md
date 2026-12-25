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
| **put in the brake's real length** | `params/components.yaml` | `brake:` `size`, second number | over 32.7 also change `brake_spacer` (goBILDA sells 38) and `track_width` in `cart.yaml`, 4 mm more for 2 mm of brake. The check says no when it is too long |
| use another shaft collar | `params/components.yaml` | `drive_axle:` `collar` | outside, width, shim |
| move the main switch or a button | `params/components.yaml` | `switch_panel:` | on the right side, outside the lid |
| another floor thickness | `cad/src/hybrid_frame.py` | `FLOOR_T` | screw lengths follow by hand: `make_files.py` |
| move the battery, Jetson, Pi, RoboClaw... | `params/components.yaml` | `layout:` | millimetres, middle of the part |
| swap an electronics part | `params/components.yaml` | its `size` and `mass` | |
| corner brackets of another size | `cad/src/hybrid_frame.py` | `BRACKET_LEG` | measure a real one first; 20 to 30 mm fit today |
| another lid thickness | `cad/src/frame.py` | `LID_T` | the converters stand close under it: the check says |
| bucket on another angle | `cad/src/hybrid_frame.py` | `BUCKET_ANGLE` | leg and thickness; also `bucket:` `z_min` and `z_max` in `cart.yaml` |
| the brake's screw holes | `cad/src/drive_mount.py` | `BRAKE_AT` | turning them moves which corner of the bearing block stays empty (`BLOCK_LEFT_OUT`) |
| a lower or higher electronics lid | `cad/src/frame.py` | `COVER` | last number; the check says whether it still comes off |
| a thicker bumper | `params/cart.yaml` | `bumper:` | it is on the bar between the anti-tip arms; its face is `footprint` `x_max`, and the bar moves back to make room. 15 mm fills the allowed length |
| move, lift or lower the anti-tip wheels | `params/cart.yaml` | `anti_tip:` `axle_x`, `clearance` | the arm, its window, the bar and the cut file follow. `axle_y` is set by the nuts and washers on the bolt: the check says what it must be |
| another anti-tip wheel | `params/cart.yaml` | `anti_tip:` `wheel:` | then `anti_tip:` `axle` in `params/components.yaml`: bolt diameter and the hub's length |
| a stronger or lighter anti-tip arm | `params/components.yaml` | `anti_tip:` `arm:` | `leg` is the width beside the window (0: no window), `screws_x` the screws on the rail. `cad run src/anti_tip.py` prints the hand sum and the weight |
| move the drive axle along the frame | `params/cart.yaml` | `frame:` `x_min`, `x_max`, then everything on the frame | done once, 25 Dec: 30 mm. `uprights_x`, `bucket`, `mast`, `caster` `pin_x`, every sensor pose, `footprint`; `layout:` in `components.yaml`; in `cad/src`: `MID_RAIL_X`, `STRAP_X`, `TRAY_X`, `MOTOR_LEADS_X`, `tray_screws`, `COVER`, `FAN`, `RAIL_SCREWS`. Then `tools/placement_search.py` for the mass |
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
| brake 34 mm long, 38 mm spacers, wheels 4 mm further apart | fits; 558 of 560 mm wide |
| brake 36 mm long, nothing else changed | refused: it runs into the collar |
| goBILDA's 9 mm collar beside the 32 mm brake | refused: it runs into the brake |
| floor 1/4 in with brakes and relays | fits, but about 22.3 kg: over the 22 kg limit. 3/16 in gave 21.97 |
| lighter lid, main switch, fuse block, K4 and GPS plate; bucket on angles, not rails | fits, 21.13 kg |
| heartbeat relay K8, coil sensors, the 3D LiDAR's converter; K4 moved | fits, 21.20 kg. K4 had stood under no strap |
| flat bars under the bucket | refused by hand sum: 8 mm of sag, nearly bends at a 3 g bump |
| windows in the floor | not done: 0.12 kg saved, but softer under the tray and no longer a splash guard |

## Tried, 25 Dec 2026

| Change | Result |
| --- | --- |
| frame 30 mm forward on the drive axle, with all that is on it | fits; the drive plates' notch and screws had to move, the switch panel stayed behind the tyre |
| switch panel 30 mm forward with the frame | not done: its lower edge would stand 1.8 mm beside the top of the right tyre |
| anti-tip wheel at y 170, as the review asked | does not fit a flat arm on the rail: 182 is the nearest |
| anti-tip arms with 16 mm legs | 21.94 kg; 14 mm gives 21.93 of 22.0 |
| one anti-tip arm alone, pushed sideways with 252 N | by the strength study it reaches about yield: the bar between the arms must stay on |
| foam 2 mm ahead of the wheels (front at 257), wheels at x 230 | 760.2 mm long: the envelope is 760. At 256.5 the foam led by 1.1 mm |
| anti-tip wheels 14 mm back, x 216, foam where it was | fits; the foam leads by 15 mm, 14.2 mm of air at the ramp foot, 86 N instead of 91 to push the cart over |
| the 330 lb wheel (Zoro 40L516, 5/16 in bore, hub 1-3/8 in) | not drawn: it fits beside the arm (wheel at y 176, a 2-1/2 in bolt), but at a guessed 0.15 kg each the cart would weigh about 22.1 of 22.0 kg |

## In Onshape

Import `cad/make/whole_cart.step`. The parts are in five folders: `1_frame`, `2_drive_and_casters`, `3_electronics`, `4_sensors_and_lights`, `5_small_hardware`
(hide this one first), and the wheels and casters beside them. You can move, measure and add parts there. An import has no history, so a change made in Onshape does not
come back by itself: tell the number to whoever edits this repo, or put it in the params yourself, so the cut files follow.
