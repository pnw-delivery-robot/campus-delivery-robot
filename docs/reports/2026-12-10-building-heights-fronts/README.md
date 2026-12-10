# Roof heights inside the moved outlines, and the fronts of twelve buildings (10 Dec 2026)

Simulation only. The heights below are read from public survey data; the fronts are kinds of wall picked from
our own notes. Nothing here says anything about the real cart.

## Answer

- **Heights: no building changed by more than 0.3 m.** Inside the outlines moved onto the lidar roofs (D-021) the
  roof medians are the same as inside OSM's outlines, to the 0.1 m they are written in, except the parking
  garage: 10.2 to 10.1 m. The moved outlines fit better: the roof returns just outside each outline fell by a
  third to nine tenths (garage 433 to 27), and more of each outline has a roof under it (Potter 88 to 92 %,
  Student Union 92 to 100 %).
- **Fronts: 11 of the 12 buildings that still had a generic or estimated front were looked at and set.** Nine
  had the default grey concrete and get their own kind now: one plain brick, one brick with a window ribbon, one
  buff brick, two lap siding over brick, one brick and metal, one blank brick, one blank ribbed metal. Two were
  already brick and are now seen, one of them with a ribbon. Calumet Hall is newer than every picture we may use
  and stays estimated. **16 of 17 buildings now have a front of the right kind** (5 of 17 on 8 Dec).
- Five new kinds of front were baked with Blender (`tools/blender/make_facades.py`), and `windows: none` gives a
  blank wall. No Google picture is a texture or a shape: the pictures are ours, and a kind name is all that
  passes from the notes to the model.
- Looks only: no collider, height, door or trunk moved for the fronts. The garage's 0.1 m comes from the height
  measurement.

## Heights

`python tools/campus_accuracy.py` writes `worlds_src/indiana/building_heights_2018.json`, and
`--compare` also measures inside OSM's own outlines ([heights_compare.md](heights_compare.md)). The method:

- Read the 12 lidar tiles (USGS 2018, `worlds_src/indiana/lidar/*.laz`) as `tools/campus_lidar.py` does.
- Height above ground comes from the bare-earth grid `campus_dem_2018.npz`.
- Keep only roof returns: single returns (one echo, so not foliage) that are 2.5 to 60 m above ground and are not
  class 2 (ground) or class 7 (noise).
- Take those returns lying 2 m inside each outline. `tools/campus_buildings.load_osm` applies `building_moves`,
  so these are the moved outlines.
- For each building write the median roof height and its quartiles, the 90th percentile (the "top": roof plant
  and penthouses), the share of 1 m cells of the outline with a roof return, and the returns in a 2 m ring just
  outside the outline.
- A building is measured when it has at least 50 returns and more than half its outline has a roof under it.
  Anderson has 86 returns over 3 % of its roof, at the edge of the tiles, so it is not used.

Before is the committed file at `cf5054b`, written by the 2 Dec audit (`46191d8`) inside OSM's outlines and
before the moves. After is this branch.

| Building | returns | outline with a roof | returns just outside | roof median | quartiles (after) | top p90 | used by the model |
|---|---|---|---|---|---|---|---|
| 169th St. Parking Garage | 8163 → 8138 | 97 → 99 % | 433 → 27 | **10.2 → 10.1 m** | 9.5 to 11.2 | 12.3 → 12.3 | 10.1 m |
| C.H. Lawshe Hall | 3838 → 3902 | 96 → 97 % | 192 → 195 | 12.9 → 12.9 | 12.9 to 13.0 | 13.0 → 13.0 | 12.9 m |
| Student Union and Library | 9753 → 9847 | 92 → 100 % | 311 → 221 | 13.3 → 13.3 | 13.2 to 13.7 | 17.6 → 17.6 | 13.3 m |
| Donald S. Powers | 3183 → 3321 | 94 → 97 % | 369 → 195 | 8.7 → 8.7 | 8.7 to 8.7 | 9.6 → 9.0 | 8.7 m |
| Andrey A. Potter | 1589 → 1719 | 88 → 92 % | 197 → 86 | 11.7 → 11.7 | 11.7 to 11.8 | 11.8 → 11.8 | 11.7 m |
| Classroom Office Building | 7039 → 7173 | 95 → 97 % | 307 → 159 | 14.2 → 14.2 | 14.2 to 14.2 | 14.3 → 14.3 | 14.2 m |
| Gene Stratton Porter Hall | 3224 → 3258 | 96 → 97 % | 138 → 101 | 8.5 → 8.5 | 8.4 to 8.6 | 8.6 → 8.6 | 8.5 m |
| Purdue University Police | 2009 → 2011 | 99 → 99 % | 84 → 33 | 7.0 → 7.0 | 6.9 to 7.1 | 7.2 → 7.1 | 7.0 m |
| Millard E. Gyte | 8153 → 8200 | 87 → 86 % | 359 → 163 | 8.3 → 8.3 | 8.1 to 8.6 | 11.6 → 11.6 | 8.3 m |
| Gyte Annex | 1226 → 1093 | 94 → 98 % | 215 → 222 | 5.3 → 5.3 | 5.1 to 5.4 | 5.5 → 5.4 | 5.3 m |
| Edward D. Anderson | 44 → 86 | 2 → 3 % | 30 → 29 | not used (12.2 from 3 %) | 12.1 to 12.5 | | 12.0 m, estimate |
| Fitness Center, Peregrine, Griffin, University Services | 0 | 0 % | | outside the tiles | | | estimates |
| Nils K. Nelson, Calumet Hall | 0 to 1 | 0 % | | built after 2018 | | | estimates |

Notes:
- Gyte and the Gyte Annex were not moved: Gyte was traced on this lidar, and the Annex stands against it.
  - Their returns and cover come out the same with and without the moves (`heights_compare.md`).
  - The Annex's numbers differ from the 2 Dec file only because that file was written from an earlier outline.
  - The Annex's ring of returns just outside is most likely Gyte's roof, which the Annex stands against.
- The Student Union's outline was traced on the 2018 lidar (`building_info`) and is kept (`keep: true` in
  `building_moves`), so it is the same with and without the moves. The 2 Dec file was measured inside OSM's
  outline, before the traced one existed.
- The 2 Dec file still gave the Annex's height guess as 8.0 m. The model has guessed 4.0 m since the Annex was
  given one storey. With that, the guesses differ from the lidar by a median of -0.5 m and a mean absolute of
  1.7 m (+0.0 and 1.9 m in the old file). The worst is still +5.0 m: Gene Stratton Porter guessed at 12 m, the
  lidar says 8.5.
- Garage: the deck slopes, and its quartiles span 1.7 m. The median is the deck; the 90th percentile is the
  stair towers.

## Fronts

Recorded in `worlds_src/street_view/fronts_2026-12-10.yaml` (fr-01 to fr-12). Street View was looked at in one
tab, not signed in, with no settings or cookies touched. Our own sentences give only classes, never
measurements, with the capture month of every view. Each screenshot was deleted after it was looked at.

Most of the buildings were also checked on the 2023 IndianaMap aerial (CC0) for roof kind. Earlier walks' notes
on the same walls are named under `agrees_with`: where they and this walk agree, the kind rests on both.

| Building | captured | wall material | windows | entrance | colour class | `facade:` before → after |
|---|---|---|---|---|---|---|
| Fitness & Recreation Center | 2024-05 | brick ground floor, ribbed metal above | few, punched in the brick | recess under the metal overhang between brick piers | red-brown brick, grey-green metal | concrete_grey → **brick_red_metal** |
| Peregrine Hall | 2011-07 | lap siding over a brick lowest storey | punched, tall, white frames | round brick arch over a recessed porch | tan siding, red-brown brick, white trim | concrete_grey → **siding_tan** |
| Griffin Hall | 2024-05 | lap siding over a brick lowest storey | punched, tall, white frames | one-storey porch, hipped metal roof | pale tan, red-brown, white | concrete_grey → **siding_tan** |
| Donald S. Powers | 2024-05 | brick panels in a concrete frame | ribbon (upper floor) | doors in an end bay | red-brown brick, cream concrete | concrete_grey → **brick_red_ribbon** |
| Andrey A. Potter | 2011-07 | brick (pale panels on the east wall) | punched | through a glazed link with a green roof | red-brown brick | concrete_grey → **brick_red** |
| Classroom Office Building | 2011-07 | brick, pale stone bands | punched, even rows | pavilion on the east side (aerial) | red-brown brick | concrete_grey → **brick_red** |
| Gene Stratton Porter Hall | 2011-07 | brick | punched, wide | deep flat canopy on round columns | buff / tan brick | concrete_grey → **brick_buff** |
| Purdue University Police | 2011-07 | brick, one tall storey | none above door height | concrete frame flush in the wall | red-brown brick | concrete_grey → **brick_red, `windows: none`** |
| University Services | 2024-05 | ribbed metal sheeting | none on most of it | plain doors at the office end | tan / beige metal | concrete_grey → **metal_tan, `windows: none`** |
| Millard E. Gyte | 2011-07 | brick upper floor over an open ground floor | ribbon | glazed doors behind the covered walk | red-brown brick, pale stone | brick_red (estimated) → **brick_red_ribbon** |
| Gyte Annex | 2011-07 | brick | none on the east wall; tall windows elsewhere | through Gyte | red-brown brick | brick_red (estimated) → **brick_red** (seen) |
| Calumet Hall | none | not seen: the 2024-06 and 2011-07 views show the car park it was built on | | | | brick_red, estimated (unchanged) |

What changed in code:
- `tools/blender/make_facades.py` gained the buff brick tone and two sheet walls: lap siding (horizontal laps)
  and ribbed metal (vertical ribs). It also gained a pale band at the sill, a white window frame, and a ground
  storey of a different material from the floors above.
- Those make five new kinds, baked to `worlds_src/assets/facades/<kind>.jpg` (512 × 2176, the same rows as
  before; `atlas.json` lists 11). The six old pictures are byte-identical.
- `tools/campus_looks.py` knows the five kinds' wall colours (used where a wall is too short for a bay).

![the eleven kinds of front](facade_kinds.jpg)

### Our renders, before and after

Cycles renders of the truth layer's `campus.glb`: from `cf5054b`, and from this branch, built by
`tools/unity_look/build_all.py` into scratch. Same cameras; trees hidden so the walls show. Simulation only.

![Fitness Center](fronts/fitness_west.jpg)
![Peregrine Hall](fronts/peregrine_north.jpg)
![Powers](fronts/powers_west.jpg)
![Police](fronts/police_west.jpg)
![University Services](fronts/univ_services_south.jpg)

The others: [Griffin](fronts/griffin_north.jpg), [Potter](fronts/potter_east.jpg), [CLO](fronts/clo_west.jpg),
[Gene Stratton Porter](fronts/porter_north.jpg), [Gyte](fronts/gyte_south.jpg), and
[Gyte Annex](fronts/annex_east.jpg), whose kind is unchanged.

## What Unity shows

Unity's buildings layer (`tools/unity_look/buildings.py`) hides the truth layer's fronts
(`hides_render_groups: Buildings, Structures`). It draws each building in its own style, built from the earlier
Street View notes.
- Those styles already put every one of these buildings in the same kind as this walk: nothing here disagrees
  with them.
- So in Unity the `facade:` kinds show only where the buildings layer is missing.
- The garage's 0.1 m lower deck shows wherever the height is used.

Unity 6000.3.30f1 on this Mac, from the scratch build copied into the git-ignored `Campus/` folder:
- `CampusBatch.BuildAll`: exit 0, 17 buildings, anchors not mirrored, 75 doors with controllers.
- `CampusBatch.Report`: no errors and no warnings ([unity/campus_report.json](unity/campus_report.json)).
- EditMode tests: 44 of 44 passed.
- `CampusBatch.Screenshot`: three pictures, looked at, none pink or black.

![Unity overview](unity/overview.jpg)

[main walk, south](unity/main_walk_south.jpg), [Student Union west](unity/student_union_west.jpg).

## Checks

| Check | Result |
|---|---|
| `python tests/campus_buildings_check.py` | pass, no problems (before and after) |
| `python tests/campus_looks_check.py` | pass: 17 buildings, 11 kinds known, 1946 panels, 6 door bays, no door without a wall ([looks_check.json](looks_check.json)) |
| `python tools/unity_look/build_all.py --out <scratch> --work <scratch>` | every step and layer check ok: generator, truth, ground, buildings and props layers |
| committed route graph and map | unchanged after the scratch build (`git status`) |
| `python -m pytest unity_bridge/tests` | 63 passed (Python 3.10.12, mlagents-envs 1.1.0; on this arm64 Mac grpcio 1.48.2 would not build, and no test imports it) |
| Unity `BuildAll`, `Report`, EditMode tests, `Screenshot` | exit 0, no errors, 44 of 44, three pictures looked at |

## Limits

- Window rhythm, storey count and bay width are still generic within each kind. A kind says brick with punched
  windows; it does not say how many.
- Not drawn:
  - the pitched roofs of Peregrine and Griffin, and their bays stepping forward and back;
  - Powers' window hoods and Potter's pale panels;
  - the entrance frame of the Police building and the office doors of University Services (no door is written
    down for either);
  - the Annex's glass blocks.
- Calumet Hall's front is estimated: it opened in Aug 2026, after every picture we may use. Our own photos on the
  route survey (issue #14) are the way to see it.
- Seven buildings' heights are still estimates: four outside the 12 lidar tiles, Anderson at their edge, and two
  built after 2018.
- The 2011 walking-camera views are 15 years old. Where a 2024 street view or the 2023 aerial also shows the
  wall, they agree.
