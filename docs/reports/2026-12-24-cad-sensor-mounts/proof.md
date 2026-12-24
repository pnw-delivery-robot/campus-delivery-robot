# What is proven, on the computer only

Models: `cad/src/sensor_mounts.py`, `cad/src/hybrid_frame.py`. Strength: `proof/fea_models.py`, `proof/run_fea.py` (CalculiX, static, linear, automatic mesh).

## Strength, 50 N (11 lb) at the sensor

Lowest of three directions. Goal chosen for this load: 2. Yield used: ASA 9 MPa (across the layers), 6061-T6 241, rail 205, 6063-T52 tube 110 MPa.

| Part | Peak, MPa | Safety factor | |
| --- | --- | --- | --- |
| 2D LiDAR stand, print | 3.1 | 2.9 | ok |
| Curb-sensor block, print | 3.8 | 2.4 | ok |
| Camera plate | 50 | 4.8 | ok |
| 3D LiDAR plate and cheeks | 22 | over 8 | ok |
| Foot tee | 44 | 5.5 | ok |
| Post | 59 | 3.5 | ok |
| Square tube | 42 | 2.6 | ok |
| Side corner brackets | 87 | 1.7 (145 MPa assumed) | under 2 in one corner, only when the post's end is left loose |
| **Front corner bracket** | 110 to 163 | **0.9 to 1.3** | **open**: a peak in a sharp corner of a simplified wedge; it did not settle with a finer mesh |

By hand, the front bracket: 50 N x 0.427 m = 21 N.m; over about 25 mm that is 850 N, against 1,176 N MISUMI allows for the HBLFSN5. The one-sided-tab
version has no load on the page we read. The first version's results, before the redesign: printed 3D LiDAR holder 0.6, curb block 1.2.

At 5 g (R7) the loads are 5 N on the 2D LiDAR, 3 N on the camera and about 25 N at the 3D LiDAR, so half of the table or less. Prints pass 4.

## Movement (R6): just missed

3.06 mm at 50 N fore and aft, 2.28 mm sideways. With about 0.5 kg moving at the top: 0.30 mm of sag, 29 Hz. Asked: at most 0.28 mm, about 30 Hz. The model
glues joints that are bolts in reality, so the real one is softer. Hand sum on the same numbers; no vibration analysis was run.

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
| R6 stays still | just missed, above |
| R8 nothing comes loose | front bracket open; bolts slipping was not modelled |
| R19 rounded 2 mm | plates are 3.2 mm thick: file the edges instead |
| R20 cheap (a wish) | about $189 read so far, with floor, tube and sheet |
| R11, R12, R15 heat, plugs, loosening | only by trying: `tests.md` 6 to 8. A right-angle USB-C cable is likely needed under the camera |
