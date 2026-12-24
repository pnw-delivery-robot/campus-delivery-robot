# Walks, kerbs and ground edges (16 and 17 Dec 2026)

Simulation only. Renders are ours (`tools/blender/look.py`); photos were looked at, never copied.

## What changed

- **Calumet Hall (D-025).** The route ends at the corner tower's door, [-76.9, -289.8]. The walk to it runs south from
  the sidewalk north of the drive (y = -260.4) across the drive to the plaza in front of the tower
  (x -85.2 to -71.0, y -291.4 to -268). Both are estimated: the press photos of 4 Aug 2026 show a wide concrete
  plaza at the tower, and no picture we may use shows where it meets the drive. Removed because no photo shows
  them: the courtyard walk and its apron (drawn from the illustrated map for the old outline) and the 3 m
  concrete apron round the whole hall. The press photos show planting beds and lawn along the east wall. The
  2018-lidar trees in the lawn strip east of the old car park are gone. One of them stood in front of the tower.
  Lake County's 2026 aerial (looked at only) shows that strip dug up. Route SULB to Calumet Hall: **329.8 m,
  11 edges**.
- **Bell tower pad.** A circle 8.35 m across at [-84.6, -65.1], one 2.1 m walk at bearing 140 to the plaza, and
  lawn everywhere else in its box. ![bell pad](paths_bell_pad.jpg)
- **Car-park islands** (`tools/campus_roads.py`, `ground.car_park_islands`). The car parks south of the Nelson
  building were rebuilt after the 2018 lidar. Their planted medians and one end island were asphalt in the model.
  In the listed areas, lawn with a concrete kerb round it is now cut out of the traced car surface. Hatched boxes
  painted on the asphalt have no kerb and stay. ![islands](paths_nelson_lot_islands.jpg)
- **Walk edges** (`tools/campus_paint.py`). Each walkway now has one width and one middle from end to end, so
  there is no step at every bend. Paving the photo alone shows within 1.2 m of a walk is kept only where a plaza
  or pad meets the walk. Within 3 m, paving seen only in deep shadow is not kept. This removes teeth and
  shadow-edge slivers.
- **Founder's Plaza line** (`path_corrections`): the line ran 1.2 to 1.9 m north of the walk from x -140 to -118.
  It is now on the walk. Its brick pavers (`ground.pavers`) are drawn.

![Calumet Hall from above](paths_calumet_from_above.jpg)

## Checks (scratch build)

`build_all.py`: every layer check passes (truth 30/30, buildings 14/14, props, landmarks 11/11).
`tests/campus_walk_lines_check.py` and `tests/campus_ground_look_check.py` pass. The route's raised ground is
concrete on the photo for 98.6 % of it, and 1 % is not. The committed graph and map are rebuilt.

## Left to do

- Calumet Hall: how the plaza meets the drive, the east side of the tower and the walk to the west are not on any
  usable picture (RG-R1 survey).
- Kerbs under trees still wander by up to 1 to 3 m: Woodmar Avenue's east kerb and median, the sidewalk east of
  the east car park (x 75 to 79), the dock court west of SULB, and the drive north of Fitness.
- Founder's Plaza under the evergreen (x -112 to -100): a step and a stub south. The photo cannot be read there.
- Other car parks may lack islands the same way; they are not listed until someone checks them.

## Ground rounds 3 and 4 (17 Dec 2026)

Simulation only. Renders are ours (`tools/blender/look.py`).

- **Two copies of the 2023 photo disagree by about 1 m.** The copy exported in Web Mercator for research sits
  0.45 to 0.53 m west and 0.83 to 0.98 m north of the repo's own copies (`campus_ortho_2023_15cm.jpg`,
  `route_ortho_2023_15cm.jpg`), by image correlation at 13 places (r 0.95 to 0.99). The painter, the traced car
  outlines and the walk-line check use the repo's copies. The round 3 and 4 patches were read on the research
  copy, so their outlines are moved by (+0.5, -0.9) m (FRAME note in `site_patches`). Not moved: the dock court
  (lidar) and the Nelson wall line. The Founder's Plaza line correction is moved 0.9 m south too. Anything else
  measured on the research copy has the same offset. That includes the Calumet Hall slab (NAIP was tied to it).
- **Kerbs straightened** (photo edges every 5 to 10 m, lidar steps where they read): Woodmar's east and west kerbs
  and their lawn strips, the east car park's east kerbs, the central island south of Nelson (the column light at
  (-11.5, -136.4) now stands on its lawn), the drive from 169th Street (median and west lane), and 173rd Street's
  south kerb east of the central entrance. The dock court is set from the lidar.
- **Places drawn from the photo's outlines:** the residence plaza is an octagon with its brick ring and centre
  square. The rest of round 3 is lawn to Nelson's south wall with one diagonal walk and the lions' pad, the
  north side of 171st as a 1.5 m walk with a lawn parkway, and the end islands of the lots south of Nelson.
  Round 4 adds lawn between the walk and the residence lot and Founder's Plaza joined straight under the
  evergreen. ![residence plaza](paths_residence_plaza.jpg)
- **Paint** (`tools/unity_look/ground.py`). Stall lines are now read in every car park, from the repo's whole
  campus photo. Each lot is yellow or white by its lines' colour together. The lots seen yellow in the videos
  (173rd, 169th) read yellow; the residence lot and the lot west of Lawshe read white. 173rd Street gets its
  white lane lines and stop bars, plus a double yellow centre line read along OpenStreetMap's line (483 m).
  ![Nelson lot](paths_nelson_lot_paint.jpg) ![173rd](paths_173rd_lane_paint.jpg)
- **Concrete streets.** Woodmar, 171st, 172nd, 170th and Ontario are jointed light concrete. The panel sizes are a
  guess. ![Woodmar](paths_woodmar_concrete.jpg)
- **Checked, not changed:** the 173rd east lot strip x 48..56, y -268..-333 is no stall row. The 2018 lidar has a
  bank falling 0.35 to 0.6 m to the lane, and the photo shows no stall lines on it.

Checks: `build_all.py` passes every layer check. `campus_walk_lines_check.py`, `campus_ground_look_check.py`
and `campus_buildings_check.py` pass. The route from SULB to Calumet Hall is 329.8 m. The graph and map are
rebuilt.

Left: Griffin's east porch ground (x 330 to 395). All ground data stops at x = 330 (DEM, photo, trees), so the
porch stands on the far lawn. The residence plaza's low seat walls need a structure, which belongs to the
landmarks or props layer. Still to do: yellow kerb faces, arrows and hatching, blue accessible bays, and 173rd's
medians, whose islands are not in the car outline. The COB and Anderson outlines are not measured: the scratch
venv has no LAZ reader. On the roof points both look about 1 m too wide rather than shifted. SULB's half-round
plaza and COB's forecourt are not done. 173rd's north kerb wanders at x 60 to 100.

## Ground round 5: past x 330 and y 440 (18 Dec 2026)

Simulation only. Renders are ours (`tools/blender/look.py`).

- **Ground grid widened** (`tools/campus_ground.py`) from x -280..330, y -520..440 to x -280..400, y -520..470
  (1360 x 1980 cells of 0.5 m). The 2018 lidar mask still ends at x 330, y 440; past it only what is drawn is a
  car surface. The repo's 15 cm photo was extended to cover the same box (`meta.json` says how; the service's
  picture now sits 0.45 m west and 0.9 m north of the 9 Dec one, so the new strips were asked that much east and
  south and match the old pixels to 2 of 255). Twelve more 2018 lidar tiles are in `worlds_src/indiana/lidar_edge/`.
- **169th Street** was not in the model at all (raised lawn up to y = 440). It is now one site patch, kerb to
  kerb: south kerb, north kerb, the six parking bays on the north side and the mouths of Leland, Woodmar,
  Forestdale, Huron, Ontario, Wicker and Schneider. Each kerb was read every 2 m on the 15 cm photo.
  ![169th Street from the north, before and after](paths_169th_before_after.jpg)
- **East of x 330:** Schneider Avenue's east half (kerb from the lidar gutter), the east ends of 171st, 172nd and
  173rd Streets, the drive down Griffin Hall's east end to its porch, and the car parks round the building on
  Schneider at 169th. That building is not in the model; its ground is lawn.
  ![Griffin Hall's east end from above](paths_griffin_east.jpg)
- **New walk lines** (`extra_paths`): 169th Street's north sidewalk (two lines, joined at the crossing at
  x = -12) and Schneider's east sidewalk. The graph and map are rebuilt; the route is unchanged.
- **Trees past the old edge:** 755 more trees, found by the same lidar tree finder on the new tiles
  (`tools/campus_lidar.py --edge-trees`). Trees on a mapped walk are dropped (61). The 1135 trees inside the old
  tiles are kept as they were.
- **SULB's half-round plaza** is a site patch on one circle (radius 12.56 m) from the canopy to the benches.
  Before, it was a trapezoid. Its edge in the ground layer still steps where it meets the lawn's 0.5 m turf
  cells (east side). ![SULB's half-round plaza](paths_sulb_half_round.jpg)
- **Turf edge:** the turf (lawn collision) now leaves out the grid's outer two cells, not one. The walk layer
  vectorises a sliver of pavement along the edge, and once the edge was lawn it met the turf edge to edge.

- **Anderson moved 0.8 m east** on its own (`building_moves`: +2.77, -0.51), by the 2018 lidar fit in
  [README.md](README.md). Its two west door nodes and its indoor way move with it, so the walks still reach the
  wall. It still touches the Classroom Office Building along the link (y = 334.39). Indoor links: unchanged.
- **A details entry with only doors keeps the building's block** (`campus_buildings.reshapes`). Only
  `open_ground_floor`, `courtyards`, `columns` and `canopies` rebuild a building from rectangles. A doors-only
  Potter entry, tried on a scratch copy of the details file, left the generated world byte for byte the same.

Cost: `campus_ground.glb` is 13.65 MB, up from 12.10 MB (budget 15 MB). `build_all.py` takes 2 to 4 min
(2:14 alone, 3:46 with other builds running), against 2:23 before.

Checks: `build_all.py` passes every layer check. `campus_walk_lines_check.py`, `campus_ground_look_check.py`
and `campus_buildings_check.py` pass. The route from SULB to Calumet Hall is 329.8 m.

Left:
- Schneider's west sidewalk and the cross streets' sidewalks east of it.
- The yellow kerb faces, arrows and hatching, the blue accessible bays, and 173rd's painted median.
- COB's east forecourt (an X of walks round two V-shaped beds), and the stepped east edge of SULB's
  half-round plaza.
- The residence plaza's seat walls. On the photo they are straight walls along the octagon's E, S and W faces,
  not a curved ring. The 2018 lidar reads 0.3 to 0.45 m over a band 1.5 to 2 m wide. They need a structure in the
  landmarks layer.
- 173rd's north kerb at x 60 to 100 lies within 0.5 m of the lidar gutter (y = -351.0). The photo reads it
  0.5 to 1 m further south, so it was left as it is.

## Ground round 6: paint, medians, forecourt (18 Dec 2026)

Simulation only. Renders are ours (`tools/blender/look.py`). Everything was read with a tool off the repo's 2023
15 cm photo (`campus_ortho_2023_15cm.jpg`): places, sizes and directions only, never its pixels.

- **Car-park marks** (`tools/unity_look/ground.py --read-marks` writes `worlds_src/indiana/paint_marks_2023.json`).
  The reader finds 59 accessible-bay symbols, 131 straight arrows (template match, then checked for shaft, head
  and clear sides) and 91 hatched areas (diagonal stripes at an even spacing, outline on two sides). Each was
  then looked at on the photo. 55 were not paint (cars, snow, trees, a pole's base, arrow heads read as
  hatching); they are listed in `markings` kind `photo_marks` `not_marks`. 13 symbols the reader missed or
  turned the wrong way are hand-read (`accessible_bay`). The ground layer draws 66 symbols as a blue square with
  our own wheelchair figure, 113 arrows and 62 hatched areas. Aisles beside a symbol are blue; other hatching
  takes its lot's line colour. The winter photo is too pale to tell blue paint from white. Not drawn: turn
  arrows, words, arrows on 173rd Street.
  ![Nelson lot and the lot south of 173rd](paths_accessible_bays_arrows.jpg)
- **Yellow kerbs** (`yellow_kerbs`). Where the photo shows yellow paint along the curb line, the curb's face,
  chamfer and top are yellow concrete: 136 m in 16 stretches (each 1.5 m or more, 90th percentile of
  (R+G)/2 - B at least 36). Every stretch was checked on the photo; pale kerbs and spring lawn reach 28 to 34.
- **173rd Street's medians.** Two raised concrete medians are site patches, measured across the street every
  2 m: x -79.3 to -35.3 (2.0 to 3.0 m wide) and x -5.6 to 46.7 (3.3 m tapering to 0.9 m, a round nose). Two
  painted yellow hatched medians run on from them (`markings` kind `hatch`) to x = -118 and x = 95. The photo
  shows the crosswalk cutting through the east nose at road level. The model keeps OpenStreetMap's traffic
  island raised, with a ramp up from each side. ![173rd Street's medians](paths_173rd_medians.jpg)
- **COB's east forecourt.** The surface maps had a paved diamond with a lawn diamond inside. It is now two
  V-shaped planting beds (lawn) inside the X of walks, a paved band east-west and a pointed plaza. These are
  three site patches, read as profiles every 2 m.
  ![COB forecourt, before and after (from above)](paths_cob_forecourt_before_after.jpg)
- **SULB's half-round plaza.** The photo's paint read lumps of the planting bed round it as paving, so the edge
  stepped. Two lawn patches (12.4 to 15.3 m from the circle's centre, clear of both walks) now give the arc a
  clean edge. ![SULB plaza, before and after](paths_sulb_plaza_before_after.jpg)
- **Schneider Avenue's west sidewalk** (`extra_paths`) runs from 173rd Street to the car park at y = 384.
  Middles were read every 2 m (x = 321.6 in the south, 320.3 in the north, 1.5 m wide). Street trees shade it
  from y = -150 to 170, so it is drawn straight there. The generator drops the 13 lidar trees within 1.6 m of
  the line (its rule for trunks on walks). The graph and map are rebuilt; the route is unchanged.
  ![a yellow kerb (left), Schneider's west sidewalk (right)](paths_yellow_kerb_schneider.jpg)
- The car-park patch round the Schneider Avenue Building now stops at the building's walls, which the
  landmarks round added.

Cost: `campus_ground.glb` is 14.48 MB, up from 13.65 MB (budget 15 MB). The paint adds about 0.2 MB and the
wheelchair figure is 43 triangles.

Checks: `build_all.py` passes every layer check (ground 30 of 30). `campus_walk_lines_check.py`,
`campus_ground_look_check.py` and `campus_buildings_check.py` pass. The route from SULB to Calumet Hall is
329.8 m.

Left:
- `tools/campus_surface.py` maps `aerial_surface.png` with `meta.json`'s `img` extent (x to 330, y to 440). The
  map has covered x to 400, y to 470 since round 5, so its answers are off away from the origin. Its `lines`
  listing says lawn under Schneider's west sidewalk, but the surface map has the walk there.
- Turn arrows and words, and the crosswalk's real cut through 173rd's east median.
