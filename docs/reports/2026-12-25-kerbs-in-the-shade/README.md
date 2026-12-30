# Kerbs in the shade, a council, and the route map (25 Dec 2026, round 6)

SIMULATION ONLY: this is about the model's shape, not about the cart. Follows
`docs/reports/2026-12-25-streets-and-rules/` (round 5); where the two differ, this one holds.

## What was wrong
Round 5 passed every check. Then its Unity pictures and three people who built none of it (one against the 2023 aerial, one against
Indiana's rules, one asking whether the cart gets through) found about 70 faults the checks missed: curb ramps standing in the lane or
cut into each other, ramps the photo shows and the model lacked, a kerb that jumped 1 m sideways on a straight block of 173rd Street,
walk edges like saw teeth, a route graph in 13 pieces, houses round the campus without walls or roofs, streets that stopped short at the
model's edge.

## What is done
- **Kerbs in the shade.** Every half metre of kerb now has a source: the photo with its shadows lifted, the 2018 lidar, or a straight run
  between two shown stretches. What has none is a guess, 2.3 % of 18.5 km, most of it on Schneider Avenue under trees.
- **Outlines.** 54 read again by hand after the council, 32 more where a kerb stepped sideways, about 25 after the two later looks, all on
  the photo at 30 to 80 px/m.
- **Curb ramps.** 162 (round 5: 166). A ramp read off the photo keeps its foot where it was read (`foot: photo`); two ramps no longer
  share a corner they do not share in the photo; a warning strip is as wide as its ramp and stands only where the walk meets a street.
- **Route map.** Walkway lines that cross get a node, loose ends are joined, and `graph_paths` adds what the graph lacked: the sidewalks of
  169th, 171st and 173rd Street, Woodmar, Wicker and Ontario Avenue, 17 painted crossings. 403 outdoor links; 4 short walks stay apart,
  because their only way on is car park asphalt. Points and ids changed again: tell Andre.
- **Unity.** Streets go on from the model's very edge; the stand-in houses have all their walls and both roof sides (their corners ran the
  wrong way round, so only the gables showed); a solid outside door closes against a stop, so no light comes in round it. Written in the
  cloud, NOT yet seen in Unity.

## Two more looks
Two others who built none of it looked again after the corrections. The first found 13 of 41 places still off and 15 new ones, among them a
walk cut by 2.8 m of lawn that every check had passed (now a check). The second found 15 of 20 corrected places right, 4 off by 0.4 to
0.6 m, and two faults the corrections had made. What the photo can settle was corrected, but for differences under half a metre; the rest
is in the list for a visit.

## New checks (all in CI)
| check | finds | before | now |
|---|---|---|---|
| `tests/campus_kerb_evidence_check.py` | a kerb no source shows | no check | 2.3 % a guess (limit 2.6 %) |
| `tests/campus_ramps_check.py` | a ramp in the lane, two in one another, one with a drop at its top, one that faces past its crossing | 45 faults | 0 of 162 |
| `tests/campus_graph_check.py` | a graph in pieces, a line that ends in a street, a post in the cart's way, over 1 m of lawn on a line | 13 pieces; 8 lines over lawn | 4 pieces (limit 4), no other fault |
| `tests/campus_kerb_jogs_check.py` | a straight kerb that steps sideways by 0.45 m or more | 14 places | 0; 5 read on the photo and right |

Each check plants its own fault first and fails if it does not find it.

## Results (cloud build, no Unity)
Every check of `build_all.py` and every check named in `CLAUDE.md` passes. Paths (rules frozen, v1.0): Student Union to Calumet Hall 0 model
faults; the campus 29, as in round 5 (one is the pad of the fenced substation, an island in earnest), 104 of 120 doors reached. Rules: all ramps rise 8.3 % or less, 137 of 162 have a full turning space,
all 104 ends of the 52 crosswalks have a ramp or level ground; what the campus itself does not meet, the check lists. The Woodmar Avenue
walk between 169th and 171st Street has no passing place 5 ft wide over 87 m.

## Left as it is, for a visit
- The main walk's planting strip (x -64, y -246 to -190): the photo shows its kerb line on the bays' side; the 2018 lidar has the strip
  level with the asphalt and the walk 10 cm above it. Built as the lidar has it. Which edge is the step?
- Ontario and Wicker Avenue: the east sidewalks stop at 172nd Street; no curb ramp could be seen there.
- Accessible bays with no ramp near them on the photo: (-130.4, -91.6), (-130.4, -99.7), (-107.4, -99.7), (109, -449), (178, -445).
- Founder's Plaza: the walk's bollards leave 1.06 m, 6 cm on each side of the 0.94 m cart. Measured on the photo, so +/- 0.1 m.
- Under leaves or shade, not to be read: the old drive's east edge (64, -331), the kerb at (255, -495), the plaza (-158, 47), the court
  (-49, 130), lawn or asphalt at (64, 117.5), ramps on the island at (-11, 355), the ground before Peregrine Hall's doors at
  (135.3, -434.4) and in the recess (121.5, -411; paved there by choice).
- The accessible bays at (70, -62) have blue paint on the photo, not drawn: the model paints asphalt only and these bays are concrete.
- The drain inlet behind the kerb at (-95, -369) is not drawn.
- The walk north of the Student Union, 1.5 m further south on the photo than on the map.
- INDOT's standard drawing E 605 (kerbs) is still unread; heights, slopes and landings need a tape and a level.

## In Unity, 27 December (simulation only)

The first Unity run of this round failed all three campus drives. The curb ramp at the bus lane, (-73.4, -31), had been moved to its kerb and
stood square to it, but the kerb runs askew across the walk: the ramp's side cut the walk off with a ledge of 21 to 56 mm, and the cart stopped there,
55.5 m into the Union to Calumet route. The ramp's sides now follow the walk (`along:` in `ground.curb_ramps`). `tests/campus_graph_check.py` has
a new finding for it, `ledge`: 0 allowed on the route; 42 elsewhere are left, walk lines that pass beside the real ramp, mostly at street corners.
The grass drive fails for another reason: the cart is 22.51 kg now (`log/BLOCKERS.md`, the lawn's row).
Run again the same day with the correction: the route is driven in 536.8 s, 0.00 m on lawn, at most 0.34 m off the line, and both ramps are climbed.
