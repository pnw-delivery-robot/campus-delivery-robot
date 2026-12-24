# Sensor mounts: what they must do (gate 1 passed)

Round `sensor-mounts`, steps 1 and 2 of the `cad-orchestrator` playbook. Written 2026-12-24. **Approved by Jih on 2026-12-24 (gate 1).**
Nothing here is designed, built or tested. "Assumed" marks a number we chose, with no source behind it.

## What it is for

Five brackets hold the sensors already chosen, where `params/cart.yaml` puts them, on the open 2020 aluminium frame:
the 2D LiDAR (RPLIDAR C1), the camera (OAK-D Lite), two curb sensors (Pololu VL53L1X) and the 3D LiDAR (Unitree L2). The
round also covers the upright post that carries the camera and the 3D LiDAR, and how its foot is fixed to the frame.

It touches: the front and top rails, the deck, the sensors' own screw holes, and their cables.
Out of scope: the frame itself, headlights, IMU, GPS mast, E-stop, electronics box, and any change to a sensor's place.

## Requirements

| ID | Must | Demand or wish | Target / limit | Why, and source | Proof | Result |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | hold each sensor at its place in the params | demand | within 2 mm | `params/cart.yaml` `sensors`; the 2 mm is **assumed**, approved by Jih at gate 1 | inspection of the model, then of the part | |
| R2 | hold the 2D LiDAR level | demand | bracket within 0.5 deg; bracket and sensor together within 1 deg after adjusting | 1 deg: `component-placement` rule set 2. The sensor's own scan may be up to 1.5 deg off (Slamtec datasheet), so the mount must be adjustable. The 0.5 is **assumed**, approved by Jih at gate 1 | inspection; test on a flat floor | |
| R3 | hold each curb sensor at its angle | demand | 28 deg down, within 1 deg | params. 1 deg moves the reading about 18 mm; a drop to catch is 45 mm. The 1 deg is **assumed**, approved by Jih at gate 1 | inspection; test against a real curb | |
| R4 | hold the camera and the 3D LiDAR at their angles | demand | camera 0 deg, 3D LiDAR 15 deg below level, each within 1 deg | params; the 1 deg is **assumed**, approved by Jih at gate 1 | inspection | |
| R5 | keep the brackets out of every sensor's view | demand | 2D LiDAR 230 deg clear; nothing in the camera picture; no bracket inside the 3D LiDAR's 96 deg or a curb sensor's 27 deg cone | params; Luxonis, Unitree and ST pages. The post is behind the 3D LiDAR and the cart itself takes about 6 % of its rays today | analysis: geometry | |
| R6 | stay still under the sensor's own weight | demand | sags at most 0.28 mm; wish 0.10 mm | **our estimate** (playbook), approved by Jih at gate 1: about 30 Hz and 50 Hz, above the LiDAR's 10 turns a second | analysis: hand sum and FEA | |
| R7 | survive bumps | demand | 5 g in any direction, safety factor 2 for metal, 4 for printed plastic | 5 g is **assumed**, approved by Jih at gate 1; nobody has measured this cart. A hard stop is only 0.26 g (2.5 m/s2) | analysis; test on the cart | |
| R8 | survive a knock or a hand | demand | 50 N at the sensor from any side: nothing breaks or comes loose | 50 N (about 11 lb) is **assumed**, approved by Jih at gate 1 | analysis; test with a luggage scale | |
| R9 | fix the post's foot with metal, not printed parts | demand | 50 N at 0.80 m is about 21 N.m at the foot | worked out: 50 N x 0.415 m. Printed plastic there would be the weakest point | inspection; analysis | |
| R10 | keep every screw within the sensor's limit | demand | 2D LiDAR: 4 x M2.5, at most 4 mm deep. 3D LiDAR: 4 x M3, holes 6 mm. Camera: 2 x M4 75 mm apart, holes 6.5 mm. Curb sensor: 2 x M2, 12.7 mm apart | makers' datasheets (below). A longer LiDAR screw damages it | inspection of the parts list | |
| R11 | let the sensors cool | demand | camera's rear fins uncovered except at its two screws; open air on all four sides of the 3D LiDAR; no closed pocket | camera is rated to about 40 C in air, and its case reached 78 C in the maker's test at 40 C; L2 manual asks for space on four sides | inspection | |
| R12 | leave every plug reachable and hold its cable | demand | plug goes in with the sensor mounted; a tie point within 100 mm of each plug | the camera's USB port is on its **underside**, where today's placeholder bracket sits. 100 mm is **assumed**, approved by Jih at gate 1 | inspection; demonstration | |
| R13 | come off for repair | demand | each sensor off with one hex key set, without removing another sensor | **assumed**, approved by Jih at gate 1 | demonstration | |
| R14 | fit the frame rail | demand | M5 screws into the rail; no feature that only fits one slot width | rail not chosen: 5 or 6 mm slot. **Adrian names it by gate 3** | inspection | |
| R15 | not shake loose | demand | wedge-lock washers or metal on metal; no thread glue near printed plastic | Vention; Henkel: Loctite 243 can crack plastics | inspection | |
| R16 | be printable by us | demand | ASA, at most 250 x 250 x 250 mm, no wall under 3 mm | ASA is on the order list; the size (a common printer) and wall are **assumed**, approved by Jih at gate 1 | analysis: `cad model dfm` | |
| R17 | stay light | demand | all printed parts together at most 0.30 kg | **assumed**, Adrian, gate 3: he approves mass | inspection of the model | |
| R18 | stay inside the cart's limits | demand | 680 x 560 x 875 mm | `params/cart.yaml` `envelope` | analysis: `checks.py` | |
| R19 | not hurt anyone | demand | outside edges rounded at least 2 mm; no gap between 4 and 25 mm beside a moving wheel | finger gaps: BG ETEM, ISO 13854 sample. The 2 mm is **assumed**, approved by Jih at gate 1 | inspection | |
| R20 | be cheap | wish | one 1 kg spool ($30) plus at most $25 of screws and metal brackets | order list; the $25 is **assumed**, approved by Jih at gate 1 | inspection of the parts list | |

Quantity: one set for the cart plus one spare of each printed part. No date is set.

## Found while writing this

1. **Which point of the sensor does the params position mean?** `cad/src/frame.py` puts the *middle* of the 2D LiDAR's body at 0.300 m;
   `tools/placement_eval.py` treats 0.300 m as the height of its laser. On the real unit the laser is higher than the middle.
   For the camera, the lenses are 19 mm above its bottom, not 14 mm (the middle). Settle at gate 3: the position means the laser and the lens.
2. **The post is about as stiff as the limit allows, no stiffer.** A bare 2020 post up to the 3D LiDAR comes out at roughly 44 Hz by
   hand, with a typical rail stiffness and a perfectly rigid foot; a real foot makes it lower. R6 asks for 30 Hz at least. Concepts must compare a brace.
3. **Cold and sun are the sensors' limits, not the bracket's.** The 2D and 3D LiDAR are rated from -10 C, the 2D LiDAR and the
   camera to about 40 C. No bracket fixes a Hammond winter morning below that.

## What could go wrong

| Part | How it fails | What happens | Why | How we would notice | Priority | Action | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2D LiDAR mount | tilts or comes loose | cart misjudges people ahead | screws shake out | level check before each drive | H | R2, R15 | lead |
| 2D LiDAR | screw too long | LiDAR destroyed | wrong screw in the bag | none until it is dead | H | R10; screw length on the drawing | lead |
| Curb sensor bracket | knocked to another angle | cart misses a curb or drop | it is the front-most part | reading on flat ground changes | H | R3, R8; set behind the rail's front face | lead |
| Post foot | bends or slips | camera and 3D LiDAR aim wrong, or fall on someone | long lever arm | visible lean; paint mark on the joint | H | R9, second fixing | lead, Adrian |
| Any mount | blocks its sensor | cart stops for itself, or is blind | bracket in the view | geometry check | M | R5 | lead |
| Camera bracket | covers the fins | camera overheats and stops | plate across the back | camera's own temperature reading | M | R11 | lead |
| Printed parts | creep or crack in sun | slow tilt | ASA under steady load | level check | M | R7, R11 | lead |
| Cables | pull on a plug | sensor drops out | no tie point | lost data | M | R12 | lead |

## Sources

- RPLIDAR C1: [Slamtec datasheet v1.0](https://files.waveshare.com/wiki/RPLIDAR-C1/SLAMTEC_rplidar_datasheet_C1_v1.0_en.pdf) (text read; the drawing with the hole spacing **not read yet**)
- OAK-D Lite: [Luxonis datasheet, figure 2](https://github.com/luxonis/depthai-hardware/tree/master/DM9095_OAK-D-LITE_DepthAI_USB3C/Datasheet) (drawing read);
  [operating temperature](https://docs.luxonis.com/hardware/platform/environmental-specifications/operating-temperature.md). The datasheet's own table says 50 C; the lower figure is used
- Unitree L2: user manual on `oss-global-cdn.unitree.com` (text read; hole spacing in the drawing **not read yet**)
- VL53L1X carrier: [Pololu 3415](https://www.pololu.com/product/3415) (text read; the dimension drawing **not read yet**)
