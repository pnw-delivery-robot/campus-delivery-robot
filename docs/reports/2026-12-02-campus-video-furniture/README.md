# Two shapes from Jih's campus videos: does the cart stop for them?

2026-12-02, Claude for Jih. **Simulation only. The shapes are from three night videos; every size is an
estimate, none is measured** (`docs/survey/video-notes-2026-12-02.md`). The 3D LiDAR is approved (D-017) but
not bought: its simulated results say nothing about the real unit.

## Why

The videos show furniture the simulator did not have: rows of concrete slab benches on brick bases, and round
pedestal tables whose seats stick out from a centre base. Both have a seat at the height of the cart's bucket
(385 to 635 mm) that reaches further out than whatever holds it up. The 2D LiDAR sees one slice 0.30 m above
the ground, so it sees the base or the leg, not the seat.

## Result

`python tests/furniture_detection_test.py --kinds slab_bench,round_table,round_table_diagonal`: each thing 6 m
ahead on flat ground, the cart driving at it at 0.6 m/s, then once more past it 1.3 m to the side.
The cart is meant to stop about 1.3 m before a thing.

| Thing | With the 3D LiDAR | Without it (`--lidar3d false`) | Passing 1.3 m beside, with / without |
| --- | --- | --- | --- |
| Slab bench, long side across the path | stopped 1.34 m before the slab | stopped 1.23 m before it | no slowing / no slowing |
| Round table, a seat towards the cart | stopped 1.26 m before the seat | stopped 0.98 m before it | slows to a crawl and waits / passes at full speed |
| Round table, the gap between two seats towards the cart | stopped 1.35 m before the seats | stopped 0.90 m before them | slows to a crawl and waits / passes at full speed |

- **Nothing was hit or driven under**, with or without the 3D LiDAR. Unlike the wooden bench and the picnic
  table of `docs/reports/2026-12-04-front-3d-lidar/`, these two have something solid at 0.30 m.
- **Without the 3D LiDAR the cart stops late for the round table:** 0.90 to 0.98 m before the seat where it
  aims for 1.3 m. The 2D LiDAR measures to the leg; the seat is 0.26 m nearer in this model. When the cart
  stopped it reported 1.23 m clear with the seat 0.98 m away. A third of the stopping margin is gone before
  the cart knows. How much depends on one number that is a guess: how far the seat sticks out past its leg
  at 0.30 m.
- **Passing beside is the case that matters in a walkway full of these tables.** At 1.3 m from the table's
  centre the seat's edge is 5 cm from the tyres. Without the 3D LiDAR the cart passes at full speed and
  reports a clear path. With it the cart slows to a crawl about 1.1 m before the table and waits there,
  because the seat is inside its 15 cm side margin and nothing on the cart plans a way round.
- At 1.6 m to the side (seat edge 35 cm from the tyres) the cart passes all three without slowing
  (`furniture_beside_1p6m.json`).
- From the monitor's margin: the cart needs **0.84 m between solid edges** to pass without slowing (its
  0.54 m width plus 15 cm each side). The survey row "narrowest clear gap in the covered walkway" is
  measured against that.

## What this does not show

- The real tables and benches. The seat overhang, the seat height and the leg shape are guesses.
- The covered walkway: the shapes stood alone on open flat ground, not in rows between piers.
- Anything about the real 3D LiDAR, wet floors, or night light.
- A cart that steers round things. It only stops or slows.

## Files

`furniture_with_3d.json`, `furniture_without_3d.json`, `furniture_beside_1p6m.json`.
`tests/furniture_detection_test.py` now measures the nearest solid part for things set at an angle too; for
the 14 earlier kinds it gives the same numbers as before (checked kind by kind).
