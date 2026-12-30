# Change the cart

Nothing is drawn by hand. The cart is a list of numbers; change one, run two commands, and every drawing, cut file and parts count follows.

```bash
cd cad
cad run src/check_all.py     # about two minutes: EVERY check. Does it fit, are the cut files sound, can each screw be reached, do the lists and the guide agree
python ../tools/check_cart.py  # the whole cart: this check, the wiring, lists, weight, tipping, power, program tests. --quick without the CAD
cad run src/make_files.py    # everything the workshop and Onshape need, in cad/make/
cad run src/docs.py --write  # the tables of the build guide, counted again from the model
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
| another floor thickness | `cad/src/hybrid_frame.py` | `FLOOR_T` | screw lengths follow by hand: `FLOOR_SCREW`, `TRAY_SCREW`, `STOP_SCREW` beside it. The check says when one stands too deep or too shallow in its slot (3.5 to 5.5 mm) |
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
| **another caster** | `params/cart.yaml` | `caster:`, the line `<<: *caster_bought` (rubber decided, D-032) | `*caster_nylon` is 0.4 kg lighter for the pair and grips less: one line. Wheel width, mass and friction follow. Same plate and holes, so no part changes. The weight limit is not changed by this: `tools/gen_model.py` says if the cart is over it |
| a caster with another plate | `cad/src/hybrid_frame.py` | `CASTER_BOLTS` | and `CASTER_PLATE` in `drive_mount.py`; a new block under `caster_options:` in `cart.yaml` |
| move the tray's four screws | `cad/src/hybrid_frame.py` | `TRAY_SCREW_X` | they are in tabs on the 600 rails, outside the lid. Not under a part: the check draws each screw and tests it against every part |
| holes for a board or box on the tray | `params/components.yaml` | its `hole_pattern`; a circuit board: `holes`, measured from its top left corner | the tray's holes and the floor's room for the screw heads follow |
| move a mast clip | `cad/src/frame.py` | `MAST_CLIPS_Z` | |
| **put the lights back** | `params/components.yaml` | `headlights`, `rear_light`: `first_build: true` | they, their screws, plate and switch are drawn and listed again. Then add their price to `docs/parts-list.csv` |
| buy other sheet sizes | `cad/src/sheets.py` | `BUY` | the check lays the pieces out with 3 mm between them and says if they no longer fit |
| change the build order | `cad/src/build_steps.py` | `STEPS`, `ORDER`, `PACKETS` | the check fails if a part put on earlier covers a screw put in later |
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
| floor 1/4 in with brakes and relays | fits, but about 22.3 kg: over the limit of that day, 22 kg (23 since D-032). 3/16 in gave 21.97 |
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
| the 330 lb wheel (Zoro 40L516, 5/16 in bore, hub 1-3/8 in) | not drawn: no weight published; its twin Blickle VSTH 50/8K is 0.2 kg. The nylon Blickle PO 50/8G (0.1 kg, 190 kg standing) is drawn since the ninth round |
| ninth round: web tabs through slots in the arm | refused by the strength study: the slots weaken the arm (about 300 MPa of 275). A bolted angle cleat instead |
| ninth round: 3/4 in angle as the cleat | 218 MPa in the arm at the cleat's corner (factor 1.26). The 1-1/4 in angle, 84 mm long: 168 MPa (1.64) |
| ninth round: one arm with no web | about yield at the rail's end at 800 N up with 480 N sideways: the web and the cleat must be on |
| ninth round: rubber-tyred casters (Blickle LKPA-VPA 150G, 1.0 kg each) | 22.28 kg on paper, over the 22.0 limit of that day. Drawn then with the nylon-wheel LKPA-POA 150G (0.8 kg, same plate and height): 21.88. **Decided 26 Dec: rubber, limit 23.0 (D-032)** |
| ninth round: Electrical's minus bar at y -154 | 0.5 mm inside the lid's wall: it and D1 stand 2 mm further in |
| ninth round: bucket angles 1/16 in with the M5 x 8 as before | the screw stands 6.4 mm in the slot (most 6.0): a 1 mm washer under its head |

## Tried, 26 Dec 2026 (tenth round)

| Change | Result |
| --- | --- |
| tray screws under the lid at (-290, -115) and (-195, 115) | refused now: the first stood under D1, the second ran into a Jetson strap slot. They are in four tabs on the 600 rails |
| GPS antenna before its plate | refused by the order check: the antenna covers the plate's one screw |
| M5 x 14 on the drive plates and arms, M5 x 12 with two washers on the casters | 5.6 to 5.9 mm in a 6 mm slot: refused at the new limit of 5.5. M5 x 12, and M5 x 10 with one washer |
| a round relief in the floor beside a window's corner | refused by the cut-file check: 0.3 mm of plastic left. It is a bay of the window now |
| all 1/8 in aluminium on two 12 x 12 in sheets, or one 12 x 24 in | does not fit with 3 mm gaps: three 12 x 12 in |
| battery further back (asked: up to x -75) | not done: the front stops' washers land on the cross rail at the drive axle from about x -73, and 25 mm gives 2.5 mm of centre of mass |
| rubber casters, in a copy: the one line | everything runs; 22.51 kg (nylon: 22.11). Both were over the limit of 22.0. **Decided the same day: rubber, limit 23.0 (D-032)** |

## Tried, 30 Dec 2026 (the cart for 3,500 USD)

| Change | Result |
| --- | --- |
| front post through the frame, held by four M5 straight through it; no square tube, no foot plates | 0.9 kg and about 60 USD less; about 30 swings a second by hand, as before |
| rear mast alone on two screws | a hard slap on the E-stop comes within 1.1 of bending it: a 235 mm rail stood beside it for a day; then the button was turned to face up, and the rail went (0.12 kg) |
| stop button facing left | a slap of 200 N for 0.1 s tips the empty cart (simulated): it faces up now |
| Sterilite 25 qt box, 17 USD cheaper | not drawn: 222 mm wide inside at the floor, 75 mm taller, 0.23 kg heavier; the brakes fall under 2 |
| battery out over the Jetson's cover, lifted 58 mm | runs into the cover: 66 mm |
| Jetson's straps through slots of their own beside the battery's | refused by the cut-file check: the slots run together. They share one, made wider |
| 1-1/2 in hole saw for the motor | 1.3 mm left to a screw hole: 1-7/16 in |

## In Onshape

Import `cad/make/whole_cart.step`. The parts are in five folders: `1_frame`, `2_drive_and_casters`, `3_electronics`, `4_sensors_and_lights`, `5_small_hardware`
(hide this one first), and the wheels and casters beside them. You can move, measure and add parts there. An import has no history, so a change made in Onshape does not
come back by itself: tell the number to whoever edits this repo, or put it in the params yourself, so the cut files follow.
