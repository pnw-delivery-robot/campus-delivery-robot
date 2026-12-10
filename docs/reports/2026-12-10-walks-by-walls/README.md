# Walks by the moved walls (10 Dec 2026)

Simulation inputs only. Nothing here was checked on site.

On 10 Dec the building outlines moved about 1.5 m east onto the 2018 lidar roofs (D-021). This report covers
the walks that then sat wrong against them, plus three open walk issues. Picture: `before_after.jpg`.

## What changed

- **Walk ends in doorways** (`path_corrections`, 10 Dec later): Lawshe Hall's two south doors, the Potter-CLO
  link's two doors (plus one extra corner so the indoor line keeps its place) and Griffin Hall's south notch now
  end on the moved wall's face.
- **Powers' corridor wing is out of its outline.** It was a one-storey corridor running south from the low
  connecting block to the Gyte Annex (x -72.33 to -69.05, y 176.89 to 192.69 after the move). The 2018 lidar
  still has its roof. The 2023 aerial shows lawn and a 2.5 m walk there. PNW planned the Gyte Annex demolition for
  May to August 2020 (sources below). Street View rows: `worlds_src/street_view/walls_2026-12-10.yaml` (wbw-02,
  wbw-03).
  - Powers now has its own outline in `building_info` (`pts`): OSM's outline as moved on 10 Dec, minus the wing.
    The new corner is where the wing's slanted east wall met the block's south face, (-69.05, 192.69). The `pts`
    are in the moved frame and are not moved again: the generator applies `building_info` after
    `building_moves`, as for the Student Union. Powers stays in its `building_moves` group, so OSM's own outline
    (moved, with the wing) still steers the door nodes.
  - Edges 337/338 (Peregrine Path from node 55 to node 56, 7.5 m) are outdoors. Edges 339/340 (the indoor stretch
    north of node 56) now have 44.5 m inside a building, not 46.0.
  - Two site patches put the ground back where the wing stood. One raises it to lawn level: the lidar had no
    ground under the wing, so the strip was filled from the drive east of it as a road-level strip 1 m into the
    walk. The other paints the walk and the walk across it as concrete: OSM's outline, which still has the wing,
    keeps the photo from painting them. The walk's edges are read on the 50 cm aerial: x -72.25 to -69.8, and
    y 177.9 to 180.5 for the walk across it.
  - A first try cut the wing out with a `courtyards` entry in `pnw_hammond_building_details.yaml`. Any details
    entry rebuilds a building from rectangles, which squared the two 45-degree corners of Powers' tower, so the
    Unity export check failed (area off by 1.23 %, walls far off the outline). Powers has no entry there now,
    only a comment saying why.
  - **No courtyard is lost.** The 2018 lidar has 3,361 returns more than 1 m inside Powers' outline and none at
    ground level, so the outline holds no open courtyard that a `pts` outline would roof over. The only
    "courtyard" was the cut-out above, and the wing's strip is now outside the building.
- **Powers' east lean-to roof is built**, as a `structures` thing (a 1.88 x 36.35 x 0.6 m box, 3.0 to 3.6 m up).
  The lidar shows a roof sloping from 4.1 m to 3.1 m, from the wall to x = -86.4, y 197.4 to 233.8. Street View
  Jul 2011 (wbw-01) shows a grey metal lean-to, open underneath. Its west face is 2 cm off the moved wall. It is
  not a Powers `canopies` entry, for the reason above. The walk at x = -87.8 stays: 0.4 m from the wall, which
  the roof hides from above.
- **Calumet Hall site patch** redrawn on the 2023 lot's kerbs: x -150.5 to -71, y -331 to -268. Before, it was
  x -158 to -66, y -343 to -268.
- **Walks within 3 m of a moved wall**: one walk west of Griffin Hall moved 0.74 m east onto its concrete (both
  ends). The others failed a rule:
  - (272.8, -440.8/-449.9): the photo shows no walk-wide strip.
  - (131.8, -484.0): the fit and the photo profile disagree on direction.
  - (213.5, -413.5): it would slide off the line of another walk at the joint.
  - (213.5, -416.7), (154.7, -430.0), (-34.7, -80.8): within 2 m of a building.

Sources for the wing: The PNW Pioneer, "Gyte Annex to be demolished"
(https://pnwpioneer.com/5189/news/gyte-annex-to-be-demolished), and the PNW Facilities Renewal Plan
(https://www.pnw.edu/facilities/space-management-planning-and-design/facilities-renewal-plan/), which plans the
demolition for May to August 2020.

## The walks at nodes 55 and 56, against Powers' outline

Every link that meets node 55 (the junction at the wing's old south end) or node 56 (the walk along the block's
south face), measured against Powers' outline in the scratch builds: metres inside it, and how close it comes to
its walls.

| edge | link | before: inside, nearest wall, indoor | after: inside, nearest wall, indoor |
| --- | --- | --- | --- |
| 337/338 | Peregrine Path, node 55 to node 56 (7.5 m) | 7.5 m, 1.5 m, **indoor** | 0.0 m, 5.1 m, outdoor |
| 335/336 | Peregrine Path, node 54 to node 55 | 3.2 m, 0.0 m, outdoor | 0.0 m, 12.6 m, outdoor |
| 737/738 | east-west walk, node 55 to node 184 (east) | 1.8 m, 0.0 m, outdoor | 0.0 m, 12.2 m, outdoor |
| 771/772 | east-west walk, node 55 to node 222 (west) | 1.5 m, 0.0 m, outdoor | 0.0 m, 9.1 m, outdoor |
| 777/778 | walk along the block, node 56 to node 223 | 1.5 m, 0.0 m, outdoor | 0.0 m, 1.5 m, outdoor |
| 339/340 | Peregrine Path north of node 56, through the block and the CLO | 12.7 m, 0.0 m, indoor | 7.6 m, 0.0 m, indoor (unchanged) |

Indoor links: 9 before (418.2 m, 18 edge ids), 8 after (418.1 m, 16 edge ids). The one that opened is 337/338.
The route between SULB and Calumet Hall uses none of these links.

## Powers' outline against the lidar roof

`tools/campus_building_fit.py --model`: how far the outline must move to sit on the 2018 roof.

| Powers | walls read | east | north | grow | rms |
| --- | --- | --- | --- | --- | --- |
| before: OSM's outline, moved +1.97 -0.51 | 10 | +0.44 ± 0.22 m | +0.04 ± 0.18 m | 0.00 m | 0.39 m |
| after: `building_info` `pts`, without the wing | 9 | +0.58 ± 0.27 m | -0.09 ± 0.20 m | +0.13 m | 0.36 m |

The walls that read off do so for known reasons:

- The east wall reads +1.5 m in both: the lean-to roof (now built) is lidar roof beyond it.
- The block's south face (y = 192.69), now 19.9 m long, reads +0.75 ± 0.42 m. In 2018 the wing's roof was still
  outside part of it.

The other walls are unchanged, within 0.25 m. Nothing was moved because of this.

## The Gyte Annex in the model: probably misnamed, not stale

`buildings:` in `pnw_hammond_extra.yaml` has a "Gyte Annex" at x -22 to -6, y 85 to 127, east of Gyte. That
building still stands: the 2023 aerial shows its roof and the 2018 lidar a roof 5.3 m up. The building PNW took
down in 2020 stood north of Gyte, where the 2018 lidar has a 5 to 6 m roof (x -108 to -47, y 138 to 175). The
2023 aerial shows lawn and walks there, and the model has no building there. The corridor wing with the
"Gyte Annex" door (wbw-02) ran south to it, and Google's map labels that lawn "Gyte Annex" (wbw-03). So the
model's "Gyte Annex" entry is probably another building under the wrong name. PR #60 looked at its east wall
(`worlds_src/street_view/fronts_2026-12-10.yaml` fr-11): brick, reached through Gyte, no door of its own. That
fits a part of Gyte more than a separate annex. Nothing was changed: renaming it is a follow-up.

## Results (scratch build, simulation only)

| | before (main cf5054b) | after |
| --- | --- | --- |
| walk line inside a solid building, off indoor links (sampled) | 14.0 m | 0.0 m |
| same with shapely (boundary counts) | 14.8 m on 9 pieces | 0.8 m on 2 (lines along a face) |
| lawn under walk lines, whole campus | 34.0 m | 6.5 m |
| indoor links | 9 links, 418.2 m, 18 edge ids | 8 links, 418.1 m, 16 edge ids (337/338 open) |
| SULB to Calumet Hall route | 356.2 m, 11 edges | 356.2 m, same edges |
| graph | 279 nodes, 666 edges | same ids; 7 nodes moved, 0.3 to 2.5 m |
| lidar trees | 1,087 | 1,104 (the old patch dropped the trees west and south of the lot) |
| Powers' outline | 28 corners, 1,980.9 m2 | 25 corners, 1,929.8 m2 |

Checks run on the final build, all passing:

- `tools/unity_look/build_all.py`: generator, truth layer and its check (Unity export, Powers included), the
  ground layer check (30 of 30), the buildings layer check (14 of 14) and the props layer check
- `tests/campus_walk_lines_check.py` (8 indoor links, 418.1 m; 0.0 m inside buildings off them)
- `tests/campus_buildings_check.py` (route checked: 1,433 points)
- `tests/campus_ground_look_check.py`
- `tests/campus_looks_check.py`

Not run: Unity itself (`CampusBatch.BuildAll`, `CampusBatch.Report`, the EditMode tests, the screenshots).

## Limits

- The lean-to is one box at the slope's mean height. Like every `structures` thing, it adds one known-obstacle
  circle to the truth's `clutter`, here 18.2 m in radius. Only the finalized Gazebo perception evaluation reads
  that list.
- What closes the block's south face where the wing met it (a wall or a door) has not been seen since 2011.
- The walk under the lean-to keeps OSM's line, 0.4 m from the wall. Where it really runs cannot be read from above.
- The three dark metres of the walk next to the block (y 189.8 to 192.69) are drawn as walk on the satellite
  view's word. On the aerial they are shaded.
- PR #60 measured Powers' roof height inside OSM's outline, which still has the wing: 8.7 m
  (`worlds_src/indiana/building_heights_2018.json`). It reads points 2 m inside the outline, and the wing is
  3.3 m wide, so the wing gave no points and the height holds without it.
