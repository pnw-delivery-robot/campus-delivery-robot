# Do the building outlines share the walk lines' shift? (10 Dec 2026)

Simulation only: this measures the campus model's inputs against public survey data, and nothing here says
anything about the real cart. The outlines were measured first with nothing moved (everything down to "Not
done"). Later on 10 Dec Jih chose option 1 and they were moved: see [Moved onto the lidar](#moved-onto-the-lidar-10-dec-option-1).

## Answer

**Yes in direction, not in size.** The OpenStreetMap building outlines lie about **1.55 m west and 0.3 m north**
of the roofs in the 2018 lidar. The walk lines lie 0.83 m west and 0.70 m north of their concrete on the 2023
photo, and the photo and the lidar agree with each other to 0.2 m. So the buildings are off the same way as the
walks, but twice as far east-west, and less far north-south.

| What must move, and by how much, to sit on the 2023 photo / 2018 lidar | east (m) | north (m) |
|---|---|---|
| OSM building outlines onto the lidar roofs: median of the buildings (6 east-west, 7 north-south) | **+1.55** (quartiles +1.50 to +1.65) | **-0.30** (quartiles -0.66 to -0.26) |
| the same, one shift fitted to all 39 walls at once (each building its own grow and turn) | +1.64 ± 0.16 | -0.61 ± 0.14 |
| OSM walk lines onto their concrete (`docs/reports/2026-12-10-campus-walk-lines/`) | +0.83 (+0.58 to +0.98) | -0.70 (-0.97 to -0.53) |
| the lidar onto the photo, ground brightness, 27 squares of 60 m (50 cm export) | -0.05 (-0.19 to +0.04) | +0.21 (+0.14 to +0.23) |
| the same on the 15 cm route picture, 10 squares of 30 m | -0.16 (-0.21 to +0.16) | +0.13 (+0.04 to +0.48) |
| for comparison: a WGS 84 (ITRF2008) position onto NAD83(2011) at this place, epoch 2018 | +0.84 | -0.88 |

![summary](summary.png)

## Per building

`east`, `north`: how far the outline must move to sit on the roof. `grow`: how far the roof edge reaches
beyond the outline on every side (eaves, the laser's spot, an outline drawn on the walls). `*`: only walls
facing one way along that axis could be read, so the number rests on the other axis's grow and is left out of
the median. Second reading: the last roof point along each wall instead of the step (independent of the
ground points).

| Building (lidar roof height) | walls read | east (m) | north (m) | grow (m) | rms (m) | second reading E, N |
|---|---|---|---|---|---|---|
| Purdue University Police (7.0 m) | 4 of 4 | +1.50 ± 0.33 | -0.79 ± 0.38 | +0.21 | 0.26 | +1.41, -0.77 |
| Gene Stratton Porter Hall (8.5 m) | 8 of 12 | +1.51 ± 0.18 | -0.27 ± 0.13 | +0.29 | 0.19 | +1.25, -0.35 |
| Donald S. Powers (8.7 m) | 8 of 11 | +2.00 ± 0.12 | -0.53 ± 0.10 | -0.02 | 0.06 | +2.33, -0.48 |
| 169th St. Parking Garage (10.2 m) | 4 of 4 | +1.44 ± 0.97 | -0.25 ± 0.99 | -0.52 | 0.70 | +0.56, +0.00 |
| C.H. Lawshe Hall (12.9 m) | 5 of 7 | +1.67 ± 0.22 | -0.30 ± 0.32 | -0.14 | 0.26 | +1.64, -0.76 |
| Student Union and Library (13.3 m) | 4 of 8 | (+3.31*) | -1.75 ± 0.10 | -0.91 | 0.04 | +2.74, -1.87 |
| Classroom Office Building (14.2 m) | 6 of 16 | +1.59 ± 0.46 | -0.10 ± 0.49 | +0.10 | 0.41 | +2.08, -0.45 |
| Millard E. Gyte (not OSM: traced on this lidar on 3 Dec) | 5 of 6 | (+0.35*) | +0.15 ± 0.18 | +0.25 | 0.24 | +0.16, +0.07 |

Not measured: Fitness & Recreation Center, Peregrine Hall, Griffin Hall, Anderson, University Services (outside
the 12 lidar tiles), Nils K. Nelson and Calumet Hall (built after 2018), Potter and Gyte Annex (their long walls
are shared with Powers and Gyte). Gyte, traced on this lidar, comes out within 0.15 m north-south: the method
reads the lidar back where it should.

Notes:
- The east shift is the same, 1.4 to 2.0 m, on buildings 7 m and 14 m tall. A lean in the imagery the outlines
  were drawn on would grow with height; this does not, so it is an offset of the outlines' source, not a lean.
- The garage fits badly (rms 0.70 m): its west face reads 2.6 m inside the outline (no deck between the outline
  and x = 130.5, only two corner towers), its east face 0.25 m outside. The Student Union's west face gives no
  clear step (the roof stops about 3 m inside the outline, a low structure in between), and its north face reads
  2.6 m inside: the details file already puts the covered walkway's north edge at the lidar roof edge, y = 18.7,
  while the OSM wall stands at y = 21.0.
- The points lie about 0.4 m apart along each scan line and the lines about 1 m apart. The lines run east-west
  here, so north and south walls, parallel to them, are read less well than east and west walls (see the
  standard errors).

## Eaves

Every reading is of the roof edge, which can stand beyond the wall. The fit takes the building's shift from
OPPOSITE walls: an eave of the same depth on every side widens the building and goes into `grow`, not into the
shift. The grows are small (median -0.02 m; -0.5 to +0.3 m apart from the Student Union): these are flat roofs
with parapets, and the OSM outlines are about the size of the roofs. What can leak into the shift is an eave or
a canopy on one side only, at half its depth. The fit drops a wall that disagrees with the rest: a canopy about
3.5 m high along Lawshe Hall's west wing (OSM's wall runs through it; the light strip in the photo), a short
south wall of Gene Stratton Porter that reads 0.5 m inside, and two short walls of the Student Union. The second
reading, which ignores the ground points, agrees with the first within 0.5 m except at the garage.

## The 2023 photo at the walls

The photo cannot settle where a building stands: its roofs lean away from the camera, here up to a third of the
building's height, and differently across the campus. At Lawshe Hall (13 m) the roof edges in the 15 cm picture
lie 4.4 to 4.9 m south of the lidar roof edges on the north and south walls and 1.9 m east on the east wall; the
Student Union's north face shows as a 5.5 m strip; at Gene Stratton Porter and the Police building the roofs lean
west. Where a wall's foot or a low roof can be read:
- Lawshe Hall's west wing (`tools/campus_photo_profile.py x -131,-121 --over -166,-144`): the wing's roof edge is
  at x = -125.3, 0.5 m east of the lidar edge (a little lean) and 2.2 m east of OSM's wall at -127.5. OSM's wall
  runs through the canopy beside it.
- Student Union, north face (50 cm export, shaded): the facade's foot at about y = 19.5, the lidar roof edge at
  18.4, OSM's wall at 21.0.
Both put the real wall on the lidar's side of OSM's line, within about 1 m of the lidar.

![Lawshe Hall on the 15 cm photo](photo_lawshe_hall.jpg)

Red: the outline in the model. Blue: the same moved by the lidar fit. The 2023 photo (IndianaMap, CC0): the roof
leans south-east, the north face shows, and the shadow falls north.

## Pictures

| | |
|---|---|
| ![Police](lidar_purdue_university_police.png) | ![Gene Stratton Porter Hall](lidar_gene_stratton_porter_hall.png) |
| ![Lawshe Hall](lidar_lawshe_hall.png) | ![Police on the photo](photo_purdue_university_police.jpg) ![Gene Stratton Porter on the photo](photo_gene_stratton_porter_hall.jpg) |

Lidar pictures: grey points are ground, lawn, cars and walls; coloured points are roof, by height. The numbers
are each wall's reading (roof edge outside + or inside - the outline, metres).

## Why the walks and the buildings differ (not settled)

The walk lines' shift is, to 0.2 m, the difference between the NAD83(2011) and WGS 84 datums at this place
(0.84 m west and 0.88 m north for 2018). IndianaMap's photo and the USGS lidar are NAD83 survey products that
the repo reads as latitude and longitude; OpenStreetMap is drawn over imagery placed in WGS 84. A datum
difference handed through without a transformation would look exactly like this. Not proven: it would need a
surveyed mark, or the services' own statement of the transformation they apply.

Compared with the walks, the OSM buildings sit another 0.7 m further west and 0.4 to 0.6 m further south, the
same on low and tall buildings. Most likely they were drawn from a different imagery layer or a different
source than the walks. The OSM extract in the repo keeps no way ids for buildings, and the public Overpass
server was busy, so the buildings' history (which imagery, which import) was not checked.

A consequence beyond the buildings: the model's frame is tied to latitude and longitude through OSM's
Student Union centroid, but most of its ground (photo, lidar, curbs, trees) sits about 1.2 m from where WGS 84
puts it. A GPS fix in WGS 84 lands about 0.8 m west and 0.9 m north of where the model has that spot; an RTK fix
from a network that works in NAD83(2011) would land on it (INDOT's InCORS, the one in `log/BLOCKERS.md`,
publishes NAD83(2011) positions as far as known: to be checked). Which datum the campus frame claims is for
the team.

## What a move would touch

The committed route graph's walk lines (links not marked indoor) against the 7 measured OSM outlines, as they
are and each moved by its own fit (an axis read from one side takes the median):

| | as now | moved |
|---|---|---|
| walk line inside an outline | 45.9 m | 46.2 m |
| walk line within 1 m outside a wall | 52.8 m | 76.0 m |
| indoor links inside Powers | 19.9 m | 4.1 m |
| indoor links inside the Classroom Office Building | 141.8 m | 102.6 m |

Most of the "inside" metres are walks under Lawshe Hall's west covered walk, which is open. Moved 2.0 m east,
Powers' east-facing wall would stand 0.4 m from the walk at x = -87.8 (y = 205 to 232), now 2.4 m: that walk
was not moved on 10 Dec (no point within 2 m of a building was), so it still carries OSM's own 0.8 m. The
indoor links are marked by how much of them lies inside a building, so a move can change which links the
route may use.

Also moving with the outlines, or not: the doors and details placed on OSM's walls (Unity's 76 doors "from
words on the measured wall", D-020 (2)); the details already taken from the lidar (the Student Union's covered
walkway, Gyte, Gyte Annex), which are in the right place now and must not move; Calumet Hall, traced on the 2023
photo (+/- 5 m).

## Open question for the team (written to `log/BLOCKERS.md` and `log/DECISIONS.md`)

Opened as issue #50 (label `needs-human`) with Jih's OK. The text:

> **Building outlines are about 1.5 m west of where the 2018 lidar puts them: move them?**
>
> `tools/campus_building_fit.py` measured 7 of the 14 OpenStreetMap building outlines against the roofs in the
> 2018 USGS lidar (`docs/reports/2026-12-10-building-offsets/`). They lie 1.55 m west (quartiles 1.50 to 1.65)
> and 0.30 m north (0.26 to 0.66) of the roofs, the same on 7 m and 14 m buildings. The 2023 aerial agrees
> with the lidar to 0.2 m. The walk lines lie 0.83 m west and 0.70 m north of the same photo, and on 9 and 10 Dec
> about 80 of their points were moved onto it: walks west of a building now run about 1.5 m closer to its model wall
> than in reality, and walks east of it about 1.5 m further.
>
> Options:
> 1. Move each measured building by its own fit, and the other seven (outside the lidar, or newer) by the
>    median. Re-run the indoor-link marking, re-fit the walks within 2 m of a wall, keep the details already
>    taken from the lidar where they are, move the doors placed on OSM walls with their wall.
> 2. Trace the measured buildings' outlines on the lidar, as Gyte was on 3 Dec (shape and position both).
> 3. Leave them, and write the 1.5 m into `docs/campus-accuracy.md`.
>
> Also to settle: the campus frame mixes WGS 84 (OSM) and NAD83 (photo, lidar), about 1.2 m apart here. Which
> one does the frame claim, for GPS and RTK later?
>
> Simulation only. Nothing has been moved.

## Reproduce

```bash
python tools/campus_building_fit.py --json building_fit.json --look <folder>
```

About 10 s; numpy, scipy, laspy[lazrs], pillow, pyyaml, shapely, matplotlib (the venv with CI's list was used:
the `cart-sim` env lacks scipy and shapely). No built campus needed. `building_fit.json` here is the run that
made this page: every wall's reading, its spread and its profile.

## Not done

- The seven buildings the lidar does not cover or that are newer than it.
- The OSM history of the building outlines (source, imagery).
- A surveyed mark to settle the datum question.
- Nothing was moved, rebuilt or driven: no Unity build, no route drive (Gazebo is frozen, D-018).

## Moved onto the lidar (10 Dec, option 1)

Jih, 10 Dec: "fix the issue, move it and check". `building_moves` in `worlds_src/pnw_hammond_extra.yaml`, applied
by `tools/campus_buildings.py` `load_osm()` before anything builds or checks the campus (the generator, the
painter, the accuracy table, the checks). Buildings that share a wall in OSM move as one group; translation only
(the fitted turns, 0.4 to 0.6 degrees, are under 1.6 standard errors).

| Group | east (m) | north (m) | From |
|---|---|---|---|
| Gene Stratton Porter Hall, the garage | +1.51 | -0.27 | Gene Stratton Porter's fit (the garage, rms 0.70 m, agrees) |
| C.H. Lawshe Hall | +1.67 | -0.30 | its fit, 5 walls |
| Powers, Classroom Office Building, Anderson | +1.97 | -0.51 | Powers' fit (8 walls) and the Classroom Office Building's; Anderson is joined to them |
| Andrey A. Potter Laboratory | +3.17 | +0.30 | read in two steps: moved with its neighbours, its walls read a further +1.20 east, +0.81 north. Moved apart from them, two of its corners reached into them (0.95 and 1.07 m2): its outline is cut back to their walls (`tools/campus_building_fit.py --cut`) |
| Purdue University Police | +1.50 | -0.79 | its fit, 4 walls |
| Fitness & Recreation, Peregrine, Griffin, University Services, Nils K. Nelson | +1.55 | -0.30 | not measurable: the median |
| Student Union and Library | kept | | `building_info` already gives it an outline traced on this lidar |

Calumet Hall (traced on the 2023 photo, +/- 5 m) and Gyte (traced on this lidar) are not OSM buildings and stay.

**Re-measured** (`--model`, `moved/building_fit_moved.json`): the 7 measured OSM buildings now sit +0.04 m east
(quartiles +0.02 to +0.10) and -0.03 m north (-0.07 to +0.03) of their roofs; one shift for all 44 walls
+0.10 ± 0.13 east, +0.02 ± 0.12 north. Powers reads +0.44 ± 0.22: its east wall's reading takes in a low canopy
(3.2 to 3.9 m up, x = -88.0 to -86.5) that is not built.

What moved with the outlines:
- **Doors and indoor ways.** A walkway point OSM put on a building's wall (a door) or inside it (Peregrine Path
  indoors) moves with its building, within 0.5 m of OSM's own wall (`follow_buildings`): 47 points. Points that
  `path_corrections` placed on the photo stay where they are; two of those were door ends on Lawshe Hall's east
  wall, now set at the moved wall. Without this, walks ended 1.7 to 4.5 m inside the moved buildings, and two
  Peregrine Path links moved partly out of their building and lost their `indoor` mark.
- **Lawshe Hall's west front**, rebuilt from the lidar. OSM's west wall ran through the covered walk. Now the
  wing's wall is the moved OSM wall (x = -125.9 to -125.7; the wing's 9 m roof ends at -126.2 in the lidar), its
  ground floor is open behind it (4.25 m deep), and the covered walk's own roof is a canopy 3.8 to 4.0 m up from x = -129.0 to the wall,
  with the six brick piers under its outer edge.
- **Tree crowns** stay out of walls: a crown is no wider than its distance to the nearest building it stands
  outside of (`tools/campus_ground.py` `crown_room`). With the move one crown reached 1.3 m into the Classroom
  Office Building. 5 of 1,135 crowns are narrower (4.5 to 2.9 m beside that building, 5.5 to 4.65 m, 4.3 to 4.06 m;
  and two beside Gyte, which did not move, 5.5 and 5.0 to 4.6 m, that reached into it already); trunks and
  collisions do not change.

![moved](moved/moved_lawshe_powers.png)

| Lidar on the moved outlines | | |
|---|---|---|
| ![Lawshe](moved/lidar_lawshe_hall.png) | ![Powers](moved/lidar_donald_powers_computer_education_buildin.png) | ![Potter](moved/lidar_andrey_potter_laboratory_building.png) |

### Checks (simulation only, no simulator run)

On main as of PR #56 (PR #51, which measured the outlines, was merged before the move; the move came after main's
door links, `indoor_links`, and its third round of walk lines): "before" is that main, built in a scratch folder.

| | before the move | after |
|---|---|---|
| route graph | 279 nodes, 666 edges, 18 indoor edges (9 links) | the same ids; the same 18 indoor edges (two read 57.5 m indoors, were 57.6) |
| route SULB to Calumet Hall | 356.2 m | 356.2 m, the same waypoints and edges |
| `tests/campus_walk_lines_check.py` | all pass | all pass; walk line inside a building, links not indoor: 13.5 m before, 14.0 m now (limit 25); over lawn on the route picture 0.0 to 0.5 m, campus-wide 34 m both |
| `tests/campus_buildings_check.py` (with the built route) | pass | pass: 1,433 route points against the walls, columns and placed things |
| `tests/campus_ground_look_check.py` | all pass | all pass (road level 96.3 to 96.4 % dark on the route picture) |
| `tests/campus_looks_check.py` | pass | pass, 17 buildings, 1,135 trees |
| `tools/unity_look/build_all.py` into a scratch folder | every layer check passes (log, 10 Dec) | every layer check passes: truth (the export check) 57/57, ground 30/30, buildings 14/14, props. The first build after the move failed three: Potter's two overlaps, the tree crown in the Classroom Office Building, and Lawshe's canopy 8 cm into its slanted west wall (now a box that stops at the wall) |

The committed graph and map (`cart_navigation/graphs/pnw_hammond.geojson`, `docs/img/pnw_hammond_map.png`) are
regenerated, and the walk-line check confirms the committed graph is the built one. The Unity project itself was
not rebuilt, and no route drive was run (Gazebo is frozen, D-018).

### Left as it is

- The walk east of Powers at x = -87.9 to -87.8 (y = 202 to 229) now runs 0.40 to 0.45 m from Powers' moved wall,
  under the low canopy the lidar shows there (not built): a cart on the line would pass 0.15 m from the wall. Not on the
  route. The photo cannot see under the canopy, so the walk was not moved.
- Roof heights (`worlds_src/indiana/building_heights_2018.json`) were not re-measured into the committed file:
  inside the moved outlines the garage reads 0.1 m lower and Anderson would get a height from 3 % of its roof.
- The lidar and photo tracers (`tools/campus_lidar.py`, `tools/campus_roads.py`) read OSM's own outlines, only
  to keep roofs out of the ground, grown by 3 m or more; their committed outputs were not re-run.
- The datum question (WGS 84 or NAD83 for the campus frame) is still open.

Reproduce:

```bash
python tools/gen_campus.py --world <scratch>/campus.sdf    # rewrites the committed graph and map
python tools/campus_building_fit.py --model --json moved/building_fit_moved.json --look moved \
    --buildings "C.H. Lawshe Hall,Donald S. Powers Computer Education Building,Andrey A. Potter Laboratory Building"
python tools/campus_building_fit.py --cut "Andrey A. Potter Laboratory Building"
```
