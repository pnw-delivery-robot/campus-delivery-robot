# Walks by the moved walls (10 Dec 2026)

Simulation inputs only. Nothing here was checked on site.

On 10 Dec the building outlines moved about 1.5 m east onto the 2018 lidar roofs (D-021). This report covers
the walks that then sat wrong against them, plus three open walk issues. Picture: `before_after.jpg`.

## What changed

- **Walk ends in doorways** (`path_corrections`, 10 Dec later): Lawshe Hall's two south doors, the Potter-CLO
  link's two doors (plus one extra corner so the indoor line keeps its place) and Griffin Hall's south notch now
  end on the moved wall's face.
- **Powers' corridor wing is gone** (`pnw_hammond_building_details.yaml`, Powers `courtyards`). The 2018 lidar
  has it. The 2023 aerial shows lawn and a 2.5 m walk there. PNW planned the Gyte Annex demolition for summer
  2020. Street View rows: `worlds_src/street_view/walls_2026-12-10.yaml` (wbw-02, wbw-03). The links at node 55
  stay open with this source. Edges 337/338 (Peregrine Path 55 to 56, 7.5 m) are outdoors now. Follow-up: take
  the wing out of the outline itself.
- **Powers' east lean-to roof is built** (Powers `canopies`): the lidar shows a roof sloping from 4.1 m to 3.1 m,
  from the wall to x = -86.4, y 197.4 to 233.8. Street View Jul 2011 (wbw-01) shows a grey metal lean-to, open
  underneath. The walk at x = -87.8 stays (0.4 m from the wall, which the roof hides from above).
- **Calumet Hall site patch** redrawn on the 2023 lot's kerbs: x -150.5 to -71, y -331 to -268. Before, it was
  x -158 to -66, y -343 to -268.
- **Walks within 3 m of a moved wall**: one walk west of Griffin Hall moved 0.74 m east onto its concrete (both
  ends). The others failed a rule:
  - (272.8, -440.8/-449.9): the photo shows no walk-wide strip.
  - (131.8, -484.0): the fit and the photo profile disagree on direction.
  - (213.5, -413.5): it would slide off the line of another walk at the joint.
  - (213.5, -416.7), (154.7, -430.0), (-34.7, -80.8): within 2 m of a building.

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

Checks run on the after build, all passing:

- `tests/campus_walk_lines_check.py`
- `tests/campus_buildings_check.py` (route checked)
- `tests/campus_ground_look_check.py`
- `tests/campus_looks_check.py`

Not finished: the `tools/unity_look/build_all.py` layer checks on the scratch build (started, result not read),
the log, STATUS and state.yaml updates, and the pull request.

**`build_all.py` FAILS on this build (truth layer check, bldg_06 Powers).** The ground, buildings and props
layers built, but the Unity export check fails on two counts:

- Powers' shell: area off by 1.23 %, walls up to 45 m off the outline, 4 rays that do not meet its own shell
  first. The wing's cut-out (x -72.4 to -69.0, y 176.8 to 192.69) reaches 0.07 to 0.13 m past the slanted
  outline.
- 2 points of the canopy lie inside the wall: its west edge at x = -88.3 is inside the wall where the wall is at
  x = -88.23.

To fix before merging: fit the cut-out inside the outline (or take the wing out of the outline) and start the
canopy at the wall's face.
