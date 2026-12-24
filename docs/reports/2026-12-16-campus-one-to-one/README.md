# Campus one to one (16 Dec 2026, in progress)

Simulation only. Jih asked for a campus that someone who walks it daily cannot tell from the real one: every
building, walk, landmark and moving thing in its place, stylised rather than photoreal.

## What the request means, in the trade's words

| Jih's words | Term | What we hold the model to |
|---|---|---|
| "one to one", "we can't tell the difference" | as-built digital twin, exterior LOD3 (CityGML levels of detail) | massing, rooflines, openings and entrances where they are; colour families right; no invented detail |
| "make the buildings accurate" | facade articulation, fenestration (window rhythm, sizes, sills, frames), parapets, penthouses, canopies | per side, from photos and the outer walls of the floor plans |
| "fix the paths" | hardscape, path network, kerbs, curb ramps, fillets at junctions, paving material | on the 15 cm 2023 aerial within 0.3 m, clean vector edges |
| "signs, lamps, everything" | wayfinding and site furniture (pylons, building signs, emergency call posts, lighting, banners, bollards) | where the photo shows them, not evenly spread |
| "animations" | ambient life: traffic, pedestrians, flags, the bell | deterministic and off in training (docs/unity/life.md) |
| "gauntlet loop" | adversarial reference-versus-render review with acceptance criteria | render the same view as a photo, list every difference a regular would notice, fix, repeat |
| "schematics, fire exit plans" | as-built floor plans, life-safety plans | outlines and exterior openings only (see below) |
| "design studio" | PNW Design Studio, the School of Engineering's workshop inside University Services, opened Feb 2021 | not a separate building; the David Roberts Center on Indianapolis Blvd is another place |

## Sources new this round

- **2018 lidar, the rest of it** (USGS 3DEP `IN_Statewide_Opt2_B1_2017`, public domain): the tiles south and north
  of those the repo holds measure Fitness (main hall 11.76 m, parts 8.39, 4.1, 5.74), Peregrine (eaves 12.4, ridges
  14.5 to 14.8, tower 16.3), Griffin (eaves 12.9, ridges 15.0 to 15.3, tower 16.8), Anderson (12.26 and 8.21) and
  University Services (7.13). Until now these were guesses of 12 m.
- **USDA NAIP, flown 1 Aug 2025** (public domain, 0.6 m): Calumet Hall's foundation slab. The old outline, traced from
  the illustrated campus map, was 5.0 m too far west and 8.7 m too far north; the slab is now the outline.
- **Bell tower**: [bell-tower.md](bell-tower.md).
- **Purdue's floor plans** of all 38 PNW buildings (the user's own access, 83 floors; 7 sheets have no drawing on the
  portal). Only line work was read, never names. They were used to check outlines (Anderson, the garage, Lawshe,
  the Student Union, Nelson and Fitness agree with the model's outlines to 0.95 to 0.985 intersection over union;
  Calumet Hall's plan fits the NAIP slab at 0.97) and to place exterior windows and doors. The plans themselves stay
  out of the repo; whether facts derived from them may be published is in log/BLOCKERS.md.
- **Building inventory**: the model has 16 of PNW's 38 buildings. All 16 that stand inside the modelled area are
  there except two small sheds by University Services (PNW's warehouse is not one of them: it seems to stand north of this site). The others are off this site: Riley Center and the 173rd St wings
  (just south), Schneider Avenue Building (just east), four on Indianapolis Blvd (600 m west), the Impact Lab
  downtown, the observatory at Lowell, Westville (48 km) and Gabis Arboretum (31 km).
- Corrections: OpenStreetMap's "Purdue University Police" is the Central Heating and Cooling plant (PNW's map; three
  flues and a cooling-tower yard on the aerial; the police are in the Schneider Avenue Building). The model's
  "Gyte Annex" is a wing that still stood in 2023, not the demolished Gyte Annex.

## How it is built

A fourth Unity layer, **landmarks** (`tools/unity_look/landmarks.py`, `landmark_kit.py`, one file per landmark in
`landmark_parts/`), models what the rule-driven buildings layer cannot: real rooflines, penthouses, canopies,
the bell tower, signs. A part names what it stands in for; Unity hides that and drops its colliders.
`tests/unity_look_landmarks_check.py` holds each replaced building's collision to the truth outline and height and
keeps the delivery route's corridor clear. `tools/blender/look.py` renders any view for the compare loop.

## Round 2: outer doors and the Classroom Office Building's west face (18 Dec)

Simulation only. Two layers place doors. The buildings layer takes positions from
`worlds_src/pnw_hammond_building_details.yaml` (`doors` with `at`) and puts doors it only has in words (Street View
notes) on a wall by rule. The landmark parts draw their own. Before this round 29 of the buildings layer's 75 doors had
a landmark door facing the same way within 3 m. Now 41 of 81 do.

**How each door was settled.** In order of trust: a door swing on the outer wall of a floor plan (exterior only,
D-026: no sheet numbers or rooms here); a walk on the 2023 15 cm aerial that ends at the wall; Street View in words
(which doors there are and of what kind, never where).

| Building | Change to the landmark part | Why |
|---|---|---|
| 169th St. garage | north-west tower's glass door moved to the tower's other side | plan swing at x 134.6; the walk meets it there |
| Powers | north door on the east wall made double; glass door added at the south end of the east wall; the west porch's door and side light | plan swings; walk end at y 202.6 |
| Student Union | dock doors open (two roll-ups, one single); east wall: a door at its north end, beyond the lean-to | Street View words: "north end of the east facade, beyond the north end of the lean-to". The plan's double door at y 2.4 opens into the lean-to, so it is not an outer door |
| Fitness | door K-1: double glass doors in the hall's north wall at x 39 | Street View tag K-1; the plan's small vestibule there lies 5 m outside the truth outline and is not built |
| Griffin | a door in the wing's west face at y -471.6 | plan swing on the outer wall; walk nearby |
| Potter | the dock's roll-up door under the canopy is a double swing door | plan swing. The plan's double door by the tower opens into Powers' connecting block, not outdoors |

Positioned doors were added for the Student Union (+8), Gyte (+2) and Lawshe (+8 on the walls of its open ground
floor). Each says what it rests on. The other buildings get none on purpose. Any entry in the details file rebuilds a
building from rectangles (the file says so under Powers). Tried on Calumet, Peregrine, Griffin, Potter and Anderson,
it moved Potter's outline, and its landmark part refused to build. Their doors stay words in the buildings layer.
That is most of the 40 still more than 3 m apart (Anderson 0 of 4, Griffin 0 of 3, Porter 1 of 6, COB 2 of 7). A
door behind a porch or canopy is written at the porch's front, so it can lie 3 to 7 m from the part's door and still
be the same door.

![SULB east](doors_sulb_east.jpg) ![Powers east](doors_powers_east.jpg)
![garage north-west tower](doors_garage_nw.jpg) ![Fitness K-1](doors_fitness_k1.jpg)
![Griffin west wing](doors_griffin_west.jpg)

**Are the Classroom Office Building and Anderson too wide?** Measured on the 2018 lidar's first returns
(`tools/campus_building_fit.py --model`, run on the wider EPT points round the campus, and the last roof point
every 2 m across each wall):

- **Classroom Office Building: one face, 1.57 m.** North of the one-storey strip (y 292.5 to 308.3), the
  three-storey block's west face is at x = -131.56, not -133.13. Bare ground (0.0 m) reaches -132.0 and the roof
  (14.2 m, parapet 14.9 m) starts at -131.5. Its other walls read within 0.6 m. The truth outline now has that face
  (`building_info` pts in `worlds_src/pnw_hammond_extra.yaml`). The landmark part's tall block follows it along its
  whole west side, where the lidar shows the same edge over the one-storey strip.
- **Anderson: not too wide, about 0.8 m too far west.** The main block's east wall reads 1.57 m and the north
  wing's 1.06 m outside the outline, its west wall 0.44 m inside (last roof points: west -127.2, east -90.85
  against -128.53 and -91.53). The fit is +0.80 ± 0.20 m east, -0.03 north, grow +0.23. **Not moved.** Anderson
  moves with Powers and COB in one `building_moves` group, and moving it alone would leave its west entrance walk
  about 0.8 m short of the door. The walks are not this round's to change. **Moved on 18 Dec** (+0.80 m east,
  in its own `building_moves` group): its west door nodes follow it, so the walks reach the wall
  ([paths.md](paths.md), round 5).

![COB west face, lidar](lidar_cob_west_face.jpg) ![COB west face, render](cob_west_face.jpg)

Checks: `build_all.py` passes every layer check (landmarks 12 of 12, doors included).
`campus_walk_lines_check`, `campus_ground_look_check` and `campus_buildings_check` pass.
`campus_surface.py indoor` is the same as before. The route is 329.9 m as before. The walk graph is unchanged, so
`gen_campus.py` was not needed. In Unity (a scratch copy of the project, without interiors): `CampusBatch.BuildAll`
ran, `Report` found no errors and the EditMode tests gave 103 passed, 4 skipped.

## Round 2: the widened ground's east and north edges, and the residence plaza's seat walls (18 Dec)

Simulation only. The ground now reaches x 400 and y 470 ([paths.md](paths.md), round 5). What newly lies inside it:

- **Schneider Avenue Building** (OpenStreetMap way 434951729, `building=university`, 2450 169th St, through
  Nominatim). New in `buildings:` of `worlds_src/pnw_hammond_extra.yaml` and as `landmark_parts/schneider.py`. Its
  outline is OpenStreetMap's shape set on the 2018 lidar's roof edges (OSM's west wall lay 1.7 m west). The outline,
  outer doors and outer windows were checked against Purdue's facilities floor plans (Purdue sign-in; exterior only,
  D-026). There are two roofs: 4.85 m over the long wing and the west block, 5.2 m over the east block, measured over
  the median ground round the walls. The site falls 3.5 m to the south, and the model's ground is flat. The east
  block's roof reaches 1.6 to 1.8 m past its south and east walls. The brown-buff brick is seen at low confidence.
- **A flat-roofed building south of it** (OSM way 1443014136, unnamed): 4.6 m, outline from the lidar, buildings
  layer only. HVAC units stand beside it.
- **Houses east of Schneider Avenue**: 92 rectangles in `houses.py`, found in the lidar's roof points and checked
  on the 2023 aerial, with heights and roof class measured as before.
- **169th Street's north side**: the fronts of five flat-roofed buildings. The ground stops 2 to 4 m into them;
  the rest of each building lies outside it.
- **A white-walled two-bay enclosure** east of Griffin's east drive, 1.5 m high (lidar).

**Residence plaza seat walls** (`campus_items.py`): concrete walls 0.40 m thick, 0.42 m high with a pale cap and
colliders. They stand on the octagon's east, south and west faces and on the 4.85 m of each diagonal next to those
faces. The 2023 aerial shows them, and the lidar reads 0.35 to 0.44 m. The north face and the middle of each diagonal
are open, so the footway through the plaza crosses no wall.

**Anderson** (`anderson.py`) now takes its position from the truth outline instead of a fixed +0.80 m. Its meshes are
the same to the byte.

![Schneider from the south-east](schneider_se.jpg) ![Schneider west entrance](schneider_west.jpg)
![plaza seat walls](plaza_seat_walls.jpg)

Checks: `build_all.py` passes every layer check (landmarks 12 of 12, 14.15 MB), and so do `campus_buildings_check`
and `campus_looks_check`. The walk graph does not change near the new buildings.
