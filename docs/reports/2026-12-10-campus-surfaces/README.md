# The rest of the unsure ground: street sidewalks, a trench under spruces, houses past Wicker (10 Dec 2026)

Simulation only: this changes what the campus model's ground is and looks like. It says nothing about the real
cart. It follows `docs/reports/2026-12-10-ground-survey/`, which left ragged paving edges, lawn islands, paving
islands, the street sidewalks OpenStreetMap does not map, and the houses north of 170th Street.

Rules kept: only `site_patches` and `house_blocks` in `worlds_src/pnw_hammond_extra.yaml` changed. No walk line,
`path_corrections`, `extra_paths` or route edge was touched; those belong to the walk-lines work. Every edge was
read off the 2023 IndianaMap aerial as brightness numbers. Street View was used only to say what a strip is
(`worlds_src/street_view/ground_2026-12-10_campus.yaml`, gv-06 to gv-12, nothing kept).

## How doubt was counted

The scan of the 10 Dec survey was run on a scratch build before and after. It works on the painted surface map
(`*_surface.png`: lawn, pavement, car surface, paving at road level). Its "ragged edge" measure is what a 1 m
opening and closing of the paving changes. That flags every strip narrower than about 2.2 m, so it counts every
kerb band, every narrow walk and every new sidewalk as ragged. A refined count (`scripts/doubt3.py`) leaves out
paving within 0.75 m of a car surface (the 0.4 m kerb band), within 3 m of a walk line, and inside a site patch.
What is left is paving drawn from the photo's outline, away from any mapped walk.

| Kind (campus-wide) | Before | After |
|---|---|---|
| paving islands on lawn (not touching a walk line, a car surface or a building) | 13 places, 172 m² | 8 places, 59 m² |
| ragged paving away from walks, kerbs and patches (refined) | 123 places, 1,667 m² | 102 places, 1,386 m² |
| lawn islands in paving where the photo is in shadow | 18 places, 758 m² | 15 places, 707 m² |
| lawn islands in paving, all (10 Dec measure) | 264 places, 11,382 m² | 268 places, 11,947 m² |
| ragged paving edges, all (10 Dec measure) | 319 places, 14,920 m² | 309 places, 18,286 m² |

The last two rows went up, and that is expected. The new sidewalks are 1.1 to 1.5 m wide, so the 10 Dec measure
counts them as ragged. The lawn strips between a new sidewalk and its curb are real lawn islands.

Shares of the painted map along each new sidewalk's middle line (`scripts/along.py`):

| Street side | Before | After |
|---|---|---|
| Ontario Avenue, west | 99 % lawn | 100 % pavement |
| Ontario Avenue, east | 96 % lawn | 97 % pavement |
| Woodmar Avenue, west | 87 % lawn | 98 % pavement |
| Wicker Avenue, east | 81 % lawn | 97 % pavement |
| 173rd Street, north | lawn | 91 to 100 % pavement |

## What changed

1. **Street sidewalks that OpenStreetMap does not map** were lawn. Gv-01 (May 2024) shows both sides of Ontario
   Avenue. Gv-06, gv-07 and gv-09 (May 2024) show Wicker's east side, Woodmar's west side and 173rd's north side.
   Each has a curb, a lawn strip, then a concrete sidewalk. The sidewalks are now 15 `concrete` site patches,
   2,426 m long and 3,128 m² in all.
   - **Where they are.** `scripts/sidewalk.py` reads the median brightness across the street side in 5 m
     stretches. The middle is the centroid of what is brighter than the lawn on either side. A straight line is
     fitted through it with outliers trimmed. Between 8 and 70 stretches were clear per side, and the lines are
     straight within 0.09 to 0.20 m rms.
   - **How wide they are.** The width is read only from sunlit stretches. At 50 cm a 1.3 m strip is a dim, wide
     bump, so the width comes from its area. A campus walk read the same way gave 2.28 m where the 15 cm picture
     shows 2.55 m, so the readings are scaled by 1.12. That gives Ontario 1.4 m, Woodmar 1.1 m, Wicker 1.3 m and
     173rd 1.4 to 1.5 m, each +/- 0.3 m.
   - **Where they stop.** `scripts/strips.py` cuts each strip 0.4 m short of every car surface (driveways, side
     streets), so no patch changes a level. The cut holds on today's ground and on the street-widths work's
     redrawn concrete streets (commit `d3fd382`: 171st about 1 m further south, 172nd narrower). Three north ends
     at 171st are 0.5 to 1 m shorter for it. Built both ways in scratch: no car cell under any piece, no level
     changed. Untrimmed, two of them would have covered 3 cells each of the moved 171st Street. A site patch drops the lidar trees inside it, as the generator does
     for trees on mapped walks: 10 trees in all.
   - Every value is in `measurements.json`.
2. **A road-level trench under the spruce row north of the Classroom Office Building** (gv-10, Jul 2011: lawn,
   tall spruces, a low hedge, the cars beyond it). The lidar has no ground point under the spruces, and
   `tools/campus_lidar.py` fills such cells from their neighbours, here the car park. That made a 7 m wide
   road-level strip with curbs through the lawn. A `grass` patch now covers it, from the drive's kerb
   (x = -80.9) to the car park's hatched aisle (x = -53.1), with ends read off the profiles. The patch leaves the
   row's two lidar trees outside it.
3. **A strip of "paving" along Lawshe Hall's east side** (gv-11, Jul 2011). The upper storeys overhang a
   recessed ground floor, with mulch and lawn up to the wall. On the 15 cm picture the roof is uniform out to a
   parapet line at x = -87.4. The paint read the parapet's lit edge as a 1 m strip of paving. A `grass` patch now
   covers it.
4. **A 28 m² paving island west of the diagonal walk at the Classroom Office Building** (gv-12, Jul 2011: lawn,
   a young tree, a shrub bed). It is the lit fringe of the building's shadow: lawn-coloured (red minus blue +10 to
   +17, brightness 90 to 105). The contrast test for shaded concrete misfires at such edges. A `grass` patch now
   covers it.
5. **Houses north of 170th Street, east of Wicker Avenue** (gv-06: single-storey houses with front lawns; the
   aerial: roofs, garages, back yards, an alley). That corner is not campus. Two new `house_blocks` now cover it,
   and inside them only streets and mapped walks are painted. They leave out the mapped car park (x 279 to 323,
   y 381 to 428), its walk, the service path at x = 327.8 and 169th Street's sidewalk.

`before_after.jpg` shows six places: the 2023 aerial, the model's ground before, and the model's ground after.

## Checks (simulation only)

- **Generator.** `tools/gen_campus.py --world <scratch>/campus.sdf` (and `--graph`, `--map`, `--route-json`,
  `--truth-json`, `--levels-out` into scratch) was run before and after.
  - The route graph and the map are byte-identical to the committed `cart_navigation/graphs/pnw_hammond.geojson`
    and `docs/img/pnw_hammond_map.png`.
  - The SULB to Calumet Hall route is byte-identical too.
  - Ground truth differs only in its clutter list: 436 to 431 solid trees.
  - Trees overall went from 1,100 to 1,090.
  - The 101 curb ramps are unchanged.
- **`tests/campus_ground_look_check.py`** on the scratch build: all pass. Road level on the 50 cm picture is
  0.885 dark (0.80 needed). The route stays on raised concrete at 0.929, unchanged.
- **`tests/campus_walk_lines_check.py`**: all pass, unchanged. Route walks are within 0.07 m; 40 m of line lies
  over lawn.
- **`tools/unity_look/build_all.py`** into a scratch folder (not the Unity project): every layer check passes
  (truth 57 checks, ground 26/26, buildings 14/14, props). On Unity's ground, a clean copy of `c7123d0` built the
  same way gives the before numbers: walks 48,643 to 50,931 m², lawn 395,719 to 393,577 m², car surfaces
  137,497 to 137,358 m² (the trench), curb faces 13,527 to 13,477 segments, trees 1,100 to 1,090. The open Unity
  project was not rebuilt.
- **Not run.** The Gazebo curb test and route drive were not run: the simulator is frozen (D-018), and no walk
  line, ramp or route edge moved. No new sidewalk touches the route.

## Not done, and why

- **No sidewalk on 172nd Street**, and gv-08 (May 2024) agrees. The lawn there is right. The model puts a 15 cm
  curb along every car surface, and here there seems to be none. This was not changed: the route never uses this
  street.
- **171st Street's south side east of Ontario, and 170th Street**: in tree shadow on the aerial, so they were
  not readable. Both are left as lawn.
- **170th Street between x of about 254 and 266** shows a gap in the car surface, at the edge of the lidar's
  coverage. 170th is not a concrete street, so the street-widths work left it too. It is passed on as a follow-up.
- **Once the street-widths work lands**, the sidewalks could run 1 to 2.5 m closer to the narrowed 172nd Street
  (Ontario east and Wicker east). Not done now: on today's ground that would cover car cells.
- **Woodmar Avenue's own width**: the model's street and the photo's disagree. About 400 m² of the refined
  ragged area lies along it. Left to the street-widths work.
- **Lawshe Hall's outline** is its ground floor. The photo's roof edge is about 3.6 m further east. The
  building-outlines work found OpenStreetMap outlines 1.5 m west of the 2018 lidar roofs
  (`docs/reports/2026-12-10-building-offsets/`, on its own branch), which may be part of this gap.
- **Two ragged spots in building shadow**, (-7.8, -404.8) at 67 m² and (-101.9, 136.5) at 35 m²: the photo
  cannot tell, so they were left.
- **41 m² of photo paving at (232.2, 387.2)**, just outside the new house block, beside the car park: left.
- Planting and mulch beds are lawn in the model, as before.

## Files

- `before_after.jpg`: six rows of 2023 aerial | before | after. Made with `scripts/ba.py`.
- `measurements.json`: every sidewalk reading (all stretches and sunlit ones), the calibration, the lines used
  and the 15 pieces.
- `scripts/`: the measuring scripts of this report. They are not part of the generator.
  - `prof.py`: brightness profiles on either picture.
  - `sidewalk.py`: a street side in stretches.
  - `strips.py`: lines to pieces that stop short of car surfaces.
  - `doubt3.py`: the doubt scan with the refined ragged count.
  - `along.py`: the surface shares along a line.
  - `ba.py`: the picture.
  - Each file's docstring gives its usage. They read a scratch build (its share folder or `levels.npz`), never
    the committed world.
