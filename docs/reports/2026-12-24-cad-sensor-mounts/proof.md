# What is proven, on the computer only

Models: `cad/src/sensor_mounts.py`, `cad/src/hybrid_frame.py`. Strength: `proof/fea_models.py`, `proof/run_fea.py` (CalculiX, static, linear, automatic mesh).

## Strength, 50 N (11 lb) at the sensor

Lowest of three directions. Goal chosen for this load: 2. Yield used: ASA 9 MPa (across the layers), 6061-T6 241, rail 205, 6063-T52 tube 110 MPa.

| Part | Peak, MPa | Safety factor | |
| --- | --- | --- | --- |
| 2D LiDAR stand, print | 3.1 | 2.9 | ok |
| Curb-sensor block, print | 3.8 | 2.4 | ok |
| Camera plate | 41 | 5.9 | ok |
| 3D LiDAR plate and cheeks, foot tee | under 30 | over 8 | ok |
| Post, 20 x 40 | 45 | 4.6 | ok |
| Square tube | 37 | 3.0 | ok |
| Side corner brackets | 81 | 1.8 (145 MPa assumed) | under 2 in one corner, only when the post's end is left loose |
| **Front corner brackets** | 89 to 124 | **1.2 to 1.6** | **open**: a peak in a sharp corner of a simplified wedge, so not a number to trust either way |

By hand, the front brackets: 50 N x 0.427 m = 21 N.m; over about 25 mm that is 850 N, 425 N each, against 1,176 N MISUMI allows for the HBLFSN5. The
one-sided-tab version has no load on the page we read. Earlier versions: printed 3D LiDAR holder 0.6, printed curb block 1.2, post on a 20 x 20 rail 0.9
at the front bracket.

At 5 g (R7) the loads are 5 N on the 2D LiDAR, 3 N on the camera and about 30 N at the 3D LiDAR, so about 60 % of the table or less. Prints pass 4.

## Movement (R6): just met on the computer

2.1 mm at 50 N fore and aft, 0.6 mm sideways. With about 0.6 kg moving at the top: 0.25 mm of sag, 32 Hz. Asked: at most 0.28 mm, about 30 Hz. The model
glues joints that are bolts in reality, so the real one is softer and may miss. Hand sum on the model's numbers; no vibration analysis was run.
By hand, 2.5 of the 3.1 mm of the version before were the 20 x 20 post itself bending, so a stiffer foot would not have helped much.

## Checked by the model each time it runs

- No two parts overlap, screws in their threads excepted; the check is first shown a deliberate clash and must catch it.
- Nothing in the 2D LiDAR's plane, the camera's picture or the curb sensors' cones. The 2D LiDAR stand and the curb blocks are inside the 3D LiDAR's
  view, but they hide only ground the cart itself already hides (up to 5 mm beyond its edge).
- Screw depths in the sensors: 3.5 of 4 mm, 4.0 to 4.8 of 6.5 mm, 4.8 of 6 mm.
- Prints 159 g (limit 300). Highest point 868 mm (limit 875). Front 129 mm (the frame's edge is 130).
- `cad model dfm`: thinnest printed wall 3.0 mm; both prints fit 250 mm.

## Requirements that are not met or not shown

| | |
| --- | --- |
| R6 stays still | met by a little, with glued joints; test 5 |
| R8 nothing comes loose | front brackets open; bolts slipping was not modelled |
| R19 rounded 2 mm | plates are 3.2 mm thick: file the edges instead |
| R20 cheap (a wish) | about $189 read so far, with floor, tube and sheet |
| R11, R12, R15 heat, plugs, loosening | only by trying: `tests.md` 6 to 8. A right-angle USB-C cable is likely needed under the camera |
