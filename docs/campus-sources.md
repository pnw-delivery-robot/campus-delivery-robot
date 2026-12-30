# Campus replica: sources and what each one gives

The campus (`tools/gen_campus.py`) is built only from sources we are allowed to use in a public Apache-2.0 repo.
Unity, the simulator since D-022, builds its campus from the generator's output; so did the Gazebo world finalized
at the tag `gazebo-final` (the DART rows below are from that time). Every number in `worlds_src/` names its source.

## Used

| Source | What it gives the world | Licence | Where |
| --- | --- | --- | --- |
| OpenStreetMap (Overpass API, snapshot 2026-12-01) | building outlines, walkways, crossings, roads, parking | ODbL 1.0, attribution | `worlds_src/pnw_hammond_osm.json` |
| Indiana GIO orthophoto, Lake County 2023, 6-inch (`Indiana_Current_Imagery`) | the ground texture: real paths, lawns, lots, shadows; 0.15 m over the whole campus, and older cuts at 0.5 m (whole campus) and 0.15 m (route) that some tools still read | CC0 | `worlds_src/indiana/campus_ortho_2023_15cm.jpg`, `campus_ortho_2023.jpg`, `route_ortho_2023_15cm.jpg` |
| Indiana GIO 2016–2020 bare-earth DEM (QL2 lidar, Lake County flown 2018) | ground elevation, 1 m grid: the route drops ~1 m from SULB to Calumet Hall, max slope ~3 % | CC0 | `worlds_src/indiana/campus_dem_2018.npz` (not used in physics yet, see below) |
| USGS 3DEP lidar point cloud, project `IN_Statewide_Opt2_B1_2017` (Lake County flown 2018, ~2 points/m², public Entwine tiles on `usgs-lidar-public.s3.amazonaws.com`) | (1) which ground is asphalt that cars drive on: asphalt returns a weak laser echo; (2) every tree: position, height, crown width; (3) measured height steps between car surfaces, lawns and walkways | public domain (USGS) | `worlds_src/indiana/lidar/*.laz` (12 tiles, 4 MB) → `tools/campus_lidar.py` → `car_surface_2018.png`, `pnw_hammond_trees.json`, `lidar_measurements.json` |
| The same lidar, roofs | roof height of 10 buildings and a check of their outlines (`tools/campus_accuracy.py`) | public domain (USGS) | `worlds_src/indiana/building_heights_2018.json`, `docs/campus-accuracy.md` |
| US Access Board ADA guide ch. 4; INDOT Design Memo 16-12 and Standard Drawing E 604-SWCR; PennDOT pedestrian pocket guide | curb ramp slope 1:12 (8.33 %) maximum, 6 in design curb, 24 in detectable warning strip across the ramp | public rules | `ground:` in `pnw_hammond_extra.yaml` |
| Hammond municipal code, chapter 101 (codelibrary.amlegal.com/codes/hammond, read 25 Dec 2026) | § 101.058: a sidewalk falls 1 in per 3 ft toward the curb (2.8 %, steeper than PROWAG's 2.1 %); § 101.009: cross gutters at most 2 in deep. §§ 101.063 (driveways) and 101.095 to 101.097 could not be opened. It gives no curb height, street width or corner radius | public law | compared only |
| Google Street View, looked at only (2026-12-02 and 2026-12-03; rules in the `street-view-survey` skill) | what is there, how many and what kind: covered walkways under upper floors, rows of columns and piers, a courtyard, doors, fixed furniture, where walkways meet asphalt. Counts and kinds only: no length is read off a picture. Inside campus the imagery is from Jul 2011 and covers the walkways (no Nils K. Nelson building, no Calumet Hall); Woodmar Ave and 173rd St are from 2024 | our words only; no image or geometry kept | `worlds_src/street_view/*.yaml` (five areas, incomplete: the browser dropped out), `worlds_src/pnw_hammond_street_survey.yaml` |
| The same lidar, outlines (2026-12-03) | outline of Gyte, its annex and its courtyard, and of the Student Union, from returns more than 4 to 6 m above the ground, about ± 0.5 m. Replaces the OpenStreetMap outline of the Student Union (2 to 3.5 m off) and our photo trace of Gyte (south wall 2 to 3.5 m off) | public domain (USGS) | `pnw_hammond_extra.yaml`, `pnw_hammond_building_details.yaml` |
| Jih's own videos, 2 Dec 2026 | which furniture stands under the roofs today (round tables, slab benches, picnic tables) | ours; not committed (people walk through them) | `docs/survey/video-notes-2026-12-02.md` |
| AASHTO curb types (via TxDOT), ADA 303 and PROWAG R302 | vertical curb = 6 in or more, mountable = less; lips over 1/2 in must be ramped; 48 in clear width | public rules | `ground.standards` in `pnw_hammond_extra.yaml` |
| PNW illustrated campus map (maps.pnw.edu, Concept3D) | until 16 Dec 2026: Calumet Hall's position and U-shape (not in OSM or the 2023 photo) | © PNW; used to measure, not copied | replaced by the next row |
| USDA NAIP aerial photo, flown 1 Aug 2025, 0.6 m pixels | Calumet Hall's outline, traced from its foundation slab, about ±0.5 m (since 16 Dec 2026) | public domain | footprint in `pnw_hammond_extra.yaml` |
| PNW news and facilities pages, Purdue capital projects page | Calumet Hall: 3 floors, 42,000 sq ft, NE corner of 173rd and Woodmar | facts | `pnw_hammond_extra.yaml` |
| Wikipedia, Purdue News (1988, 1998), Structurepoint, Design & Build with Metal | floors and floor areas of SULB, CLO, Anderson, Powers, Lawshe, Potter, Nelson | facts | `building_info` in `pnw_hammond_extra.yaml` |
| Our own tracing of the 2023 photo | the asphalt drive west of the Student Union (15 cm pixels). Until 2026-12-03 also Gyte and its annex, now from lidar | ours | `site_patches` in `pnw_hammond_extra.yaml` |
| Our own generated pictures and shapes (8 Dec 2026, `tools/blender/`, headless Blender 5.3) | how building fronts and tree crowns look: six kinds of wall (brick, concrete, panels, a parking deck) with generic windows, five crown shapes, a leaf picture, grain on the ground picture | ours | `worlds_src/assets/`, `tools/campus_looks.py` |
| A satellite view Jih sent (9 Dec 2026; app and capture date not on the picture), looked at only | what stands on the main walk beside the car park: a lamp post where the 2023 photo has a dark mark, sign posts at the accessible stalls, light poles on the car park's islands, planters | not copied: notes only | `worlds_src/street_view/satellite_view_2026-12-09.yaml` |
| Google Street View, looked at only (8 Dec 2026) | what two buildings on the route are made of: the Student Union dark brown brick, Lawshe Hall cream concrete with ribbon windows over a brick ground floor | not copied: notes only | `worlds_src/street_view/facades_2026-12-08.yaml`, `facade:` in `pnw_hammond_extra.yaml` |
| Google Street View, looked at only (10 Dec 2026), and the 2023 aerial | what eleven more buildings are made of: wall material, window pattern, entrance kind, colour class, with the capture month (2011-07 on the campus paths, 2024-05 and 2024-06 on the streets). Calumet Hall is not in any picture we may use | not copied: notes only; the fronts are baked by `tools/blender/make_facades.py` (five more kinds) | `worlds_src/street_view/fronts_2026-12-10.yaml`, `facade:` in `pnw_hammond_extra.yaml` |

## Checked, not used (and why)

| Source | Why not |
| --- | --- |
| OSM trees, street lamps, benches, bins, bike racks, entrances, kerbs, barriers | None are mapped for the campus (Overpass query, 2026-12-02): these have to come from the survey or from tracing |
| Mapillary street-level photos | The API needs an account token; no PNW coverage checked yet |
| Concept3D map API (`api.concept3d.com`) | The page's key is PNW's; we only read the map like a visitor does |
| PNW photos, virtual tour (pnw.edu/visit) | Copyrighted: fine to look at for floors, colours and entrances; never committed or used as textures |
| Google Maps / Earth 3D geometry and imagery | Terms forbid extracting geometry or imagery. Looking is fine: see the street-level row above |
| Indiana 2026 orthophoto | Does not cover Lake County |
| Google Photorealistic 3D Tiles (what Blosm and similar Blender add-ons import to copy a city) | Google's Map Tiles API policies rule out offline use, object detection, machine interpretation, geodata extraction and 3D objects derived from the tiles; a public repo would republish them; they contain real cars and people; and the mesh is one fused skin with no separate curbs, doors or furniture. Asked by Jih on 8 Dec 2026 |
| Blosm's OpenStreetMap import (GPL add-on, run headless on 8 Dec 2026) | 14 plain boxes with default heights (Police building 12.3 m, lidar 7.0 m): OpenStreetMap has no heights or roof shapes here, and our generator already uses the lidar. Its textured mode needs a paid asset pack |
| DEM as a Gazebo heightmap | DART's heightmap contacts were wrong in tests (boxes slid tens of metres, heights off by up to 6 m). The ground is two flat levels instead (below); the real 1 m fall along the route is not modelled |
| Raised ground as ~4,000 collision boxes | Correct, but DART then steps 30× slower (it pays for every shape on every step: 1.3 s of sim per 25 s). One triangle mesh for the whole raised level runs at 1.5–2× real time and the cart drives on it |

## Ground levels and trees (2026-12-02)

What the lidar measured on this campus (`worlds_src/indiana/lidar_measurements.json`, 821,085 points):

| Question | Measured | What the world does |
| --- | --- | --- |
| Are walkways higher than the lawn next to them? | No: median −1 cm (quartiles −5.5 to +3.5 cm) over ~2,200 places | walkways and lawns share one level |
| How high is the step from a car surface to the ground beside it? | where there is a step over 8 cm (36 % of edges): median 14.5 cm, i.e. the 6 in curb. Over all edges the median is 4.5 cm: many parking-lot edges are flush or lower | one 0.15 m curb on every edge (the harder case for the cart) |
| Where are the car surfaces? | weak single-return ground echoes at least 3 m wide, joined to an OSM street, drive or lot; minus 4,200 m² that the 2023 photo shows rebuilt as concrete or lawn; plus OSM drives the photo shows as dark pavement | about a quarter of the area is car surface |
| Where are the trees? | 1,890 tree tops 3 m or more above the ground (median height 15.6 m, crown radius 4.1 m); 119 more dropped because today's pavement is where the trunk would be | the trees that do not fall on a building or a rebuilt site are in the world; those within 25 m of a walkway are solid (count: [scorecard](campus-accuracy.md)) |

Curb ramps are not surveyed: they are read off the photo, or placed where a walk meets a road (count:
[scorecard](campus-accuracy.md)). Each is 1:12 and 1.8 m long. A walkway that only runs
along a curb stays raised; a walkway island shorter than two ramps is cut through at road level.

## Where the car surfaces end (2026-12-04)

Along the route (x -150 to -30, y -335 to +35) the car surfaces are outlines traced from the 2023 IndianaMap
photo at 15 cm (`tools/campus_roads.py` -> `worlds_src/indiana/car_outline_2023_route.json`), edges +/- 0.5 m in
the sun; under shadow and parked cars the 2018 lidar grid is kept (+/- 1.5 m). Elsewhere: the 2018 grid.
Google Street View was looked at for what the strips are (`worlds_src/street_view/roads_check_2026-12-04.yaml`);
on the campus paths it is from July 2011 and shows the layout from before the path was rebuilt, so it gives no
positions. Report: `docs/reports/2026-12-04-straight-roads/`.
Since 25 Dec every car surface's straight sides lie on the kerb the photo shows (`tools/campus_streets.py` `kerb_path`, +/- 0.3 m);
what neither photo nor lidar shows is listed in `docs/reports/2026-12-25-streets-and-rules/kerbs_not_shown.json`.
Light up the shade first (local contrast, CLAHE): kerbs in tree shade show on the same photo. `tests/campus_kerb_evidence_check.py` measures every
kerb's evidence; `docs/reports/2026-12-25-kerbs-in-the-shade/`.

## How the ground looks (2026-12-04)

The ground picture is the 2023 aerial repainted by `tools/campus_paint.py`: dark where the model's ground is at
road level, light where the photo shows concrete (on campus) or the model says paving (floors under roofs,
ramps, concrete site patches), green elsewhere. It adds no source: every pixel comes from the photo, the
car-surface grid, OpenStreetMap walkway lines or `pnw_hammond_extra.yaml`. `--ground-look photo` gives the
photo itself. Report: `docs/reports/2026-12-04-clear-ground/`.

## Where the walkway lines are (2026-12-08)

OpenStreetMap's walkway lines are hand-drawn. Along the route they are now fitted to the 2023 aerial at 15 cm
(`tools/campus_walk_fit.py`): where the photo shows concrete across each line, one straight line through the
middles, corners where two walks' lines cross. It adds no source: the photo is the same CC0 picture, the
corrections are our own measurements (`path_corrections` in `pnw_hammond_extra.yaml`, each with the walk's
fitted line, its width, the number of readings and their scatter). The graph keeps OpenStreetMap's nodes and
edges, so the ODbL attribution stands. Report: `docs/reports/2026-12-08-walk-lines/`.

## How buildings and trees look (2026-12-08)

`tools/campus_looks.py` adds thin textured panels 3.5 cm outside every wall (a 3.6 m bay of brick or concrete
with windows, repeated; doors that were written down get a door bay) and replaces the eight-sided tree crowns
with five lumpy shapes scaled to each tree's lidar height and width. A sky replaces the flat background by day.
Nothing the cart drives on or bumps into changes; trunks are untouched. What is real: which KIND of front the
Student Union and Lawshe Hall have (seen), Anderson, Nelson and the garage (stated or seen earlier). What is
generic: every window, bay and storey size, and the fronts of the ten buildings nobody has looked at (grey
concrete, as plain as before). `gen_campus.py --plain-looks` gives the old look.
Report: `docs/reports/2026-12-08-campus-looks/`.

## Still estimated (replace with the route survey, RG-R1)

- Calumet Hall's entrance plaza and the walk to it from the sidewalk (the footprint is its 2025 slab, ±0.5 m; the
  door is the corner tower's, D-025).
- Floors of Lawshe, Potter, SULB (from floor area), Gyte and the annex (default 2), all unlisted buildings (default 3).
- Facades: the right kind of wall; windows and entrances mostly generic.
- Curbs: the same 0.15 m everywhere; real ramp positions, widths and slopes; whether the concrete walk inside the
  drive south of SULB is flush with the asphalt (the model raises it).
- Trees: 2018 positions, estimated trunk thickness, leafy crowns on a leaf-off photo.
- The 2023 photo shows a parking lot where Calumet Hall now stands.

## Ideas for the next passes

- Openly licensed street-level photos (Mapillary CC-BY-SA, Wikimedia Commons) to check facades and entrances.
- Benches, lamp posts and bike racks from the lidar (objects 0.5–5 m tall that are not trees) or the 15 cm photo.
- Lidar tiles for the north and south ends of the photo (the 12 tiles stop at y = −385 m and +337 m).
- Our own photos and measurements from the survey: these can be committed (blur faces and plates first).
