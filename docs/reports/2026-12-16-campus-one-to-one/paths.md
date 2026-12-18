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
