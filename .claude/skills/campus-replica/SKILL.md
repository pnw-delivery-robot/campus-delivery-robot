---
name: campus-replica
description: Make the Gazebo PNW Hammond campus closer to the real one - find public sources (OpenStreetMap, IndianaMap aerial photos and lidar elevation, PNW maps and pages, open street-level photos), trace or measure buildings, walkways, doors and curbs, record every number's source, regenerate the world and check it with pictures. Use for any change to worlds_src/ or tools/gen_campus.py.
---

# Campus replica

Inputs live in `worlds_src/`; `tools/gen_campus.py` builds worlds, the route graph, the map and the aerial
ground model from them. Sources and their licences: `docs/campus-sources.md`. Keep that file current.

## Rules

1. **Every number gets a source** in `pnw_hammond_extra.yaml` (`source:` / comment): stated, measured,
   traced from <image>, estimated from <data>, or default.
2. **Only commit what the licence allows**: OSM (ODbL, attribution), Indiana GIO imagery and elevation (CC0),
   our own photos (faces and plates blurred). PNW photos, the virtual tour and Google imagery are for looking
   at and measuring only, never committed or used as textures.
3. Don't call private APIs with someone else's key; read public pages like a visitor.
4. Re-extracting OSM renumbers the route graph: tell Andre first (his edge costs use the ids).

## Several sources, each for what it is good at

Jih, 9 Dec 2026: "use multiple data as reference". One source alone got a lamp post wrong twice in one day.

| Question | Source | May be committed? |
| --- | --- | --- |
| Where is an edge, how long, how wide | 2023 state photo (15 cm on the route strip), measured with `tools/campus_photo_profile.py` | yes (CC0) |
| How high, which roof outline, where trees stand | 2018 state lidar (2 points per m2: it does not see lamp posts or signs) | yes (public domain) |
| What a thing is, how many, is it still there | Google's satellite view and Street View, looked at in the browser | no: notes in our own words only |
| What a path or building is called, how paths connect | OpenStreetMap | yes (ODbL) |

- Before building or closing anything, look at it in at least two of these. Where they disagree, the newer look
  wins on what is there and the measured one on where it is. Write the disagreement down.
- A position never comes from a Google picture as a length. It may come as "beside what": the third stall line,
  the pad's corner, the joint between walk and apron, each of which is measured on the state photo.
- Read the capture date off the page. The year in a map's copyright line is not it; Street View on the campus
  paths is from July 2011.
- Enlarge before concluding. A lamp post seen from above is a dot and a thin shadow; the shadow's tip is not
  where the post stands.

## Workflow

1. Find the gap: `python tools/campus_tiles.py --out /tmp/tiles` (the 2023 photo beside the painted ground along
   the route, with the graph, the route, the ramps and the curb line on both), or compare
   `docs/img/pnw_hammond_map.png` with the aerial and with PNW's map. Curb or flush: `tools/campus_edge_step.py`.
2. Measure: crop the aerial with a grid in campus metres (see how the log entries did it: pixel → local via
   `worlds_src/indiana/meta.json`; x = (lon − lon0)·cos(lat0)·111320, y = (lat − lat0)·110574).
3. Edit `worlds_src/pnw_hammond_extra.yaml` (buildings, building_info, extra_paths, site_patches, ground, endpoints).
4. `python tools/gen_campus.py` (graph + map), `colcon build`, `python tools/campus_snapshot.py --world
   install/cart_gazebo/share/cart_gazebo/worlds/pnw_hammond.sdf` and look at the pictures.
5. `python tests/campus_route_drive.py --torque 2.26 --grip 0.5` still reaches Calumet Hall.
6. Log entry + `docs/campus-sources.md`.

## Buildings that are not solid blocks

- `worlds_src/pnw_hammond_building_details.yaml` + `tools/campus_buildings.py`: open ground floors under upper
  storeys (`open_ground_floor`, with a clear height), `courtyards`, `columns` (a `row`, a `grid` or a list),
  `canopies` and `furniture` at a known place. A building not listed there stays one solid block.
- Cut-outs must run along x or y (the campus is on a north-south grid). Every entry needs a `source`.
- Where numbers come from: outlines and roof edges from the lidar (`worlds_src/indiana/lidar`, load with
  `campus_lidar.load_points()`; roofs lean in the aerial photo, lidar points do not); what is there and how many
  from Street View (`street-view-survey` skill: counts and kinds, never lengths); the rest is `estimated` until
  the tape survey. Write down what was seen and not built under `seen_not_built`.
- After a change: `python tests/campus_buildings_check.py` (no simulator), `colcon build`, pictures with
  `python tools/campus_snapshot.py --views-json <file>`, then `python tests/campus_covered_walkway_test.py`.
- `python tools/gen_campus.py --no-details` builds the campus of solid blocks, for comparison.

## How it looks: building fronts, tree crowns, sky

- `tools/campus_looks.py` adds textured panels 3.5 cm outside every wall and shaped tree crowns; the pictures
  and shapes are in `worlds_src/assets/`, made by the scripts in `tools/blender/` (headless Blender; read its
  README). The simulator build does not need Blender. Visual only: never move a collision, a height or a trunk
  from there. `gen_campus.py --plain-looks` gives flat walls, blob crowns and no sky.
- A building's kind of front is `facade:` in `pnw_hammond_extra.yaml` with a source (seen, stated or estimated);
  without one it gets `concrete_grey`. Street View may say WHAT a wall is made of, never how wide a window is,
  and no Google or PNW picture is ever a texture. Google's 3D tiles (Blosm's city import) are not allowed at
  all: `docs/campus-sources.md`.
- The LiDARs and the ToF sensors see visual meshes. After changing the looks: `python tests/campus_looks_check.py`
  (no simulator), `colcon build`, pictures (`tools/campus_snapshot.py --views-json
  docs/reports/2026-12-08-campus-looks/views.json`), then `python tests/campus_covered_walkway_test.py`.
- Check the speed before adding triangles: the campus runs at about 0.3 times real time with every sensor
  rendering on two CPU cores.

## Things that stand at a known place, and things placed by rule

- `furniture:` in `pnw_hammond_building_details.yaml` lists single things (a bench, a lamp post), each with a
  source that says WHERE from one source and WHAT from another.
- `stall_rows:` holds rows of parking stalls as measured lines (`lines_y`) and what lies between them (`bays`).
  `furniture_rules:` places things from them: `one_per_stall` put the 13 stall signs there. A new rule goes into
  `tools/campus_buildings.py furniture_from_rules`; the buildings check validates rows and rules.
- Read lines and edges off the 2023 photo as numbers (a brightness profile across them), not by eye; enlarge the
  photo with a metre grid to see what the numbers mean. A tall thing leans in an aerial photo: a lamp post is a
  dark bar up to 2 m long, not a dot.
- New kinds go into `tools/campus_furniture.py` with weight 0 (the random scatter must not change) and are run
  through `python tests/furniture_detection_test.py --kinds <new kinds>`, with and without `--lidar3d false`.
- Things beside the route must not stop the cart: `tests/campus_covered_walkway_test.py` drives past them.

## Ground levels, curb ramps and trees

- `tools/campus_lidar.py` reads the committed lidar tiles (`worlds_src/indiana/lidar/*.laz`, USGS, public domain)
  and rewrites `car_surface_2018.png` (where cars drive), `pnw_hammond_trees.json` and
  `lidar_measurements.json`. Needs `pip install scipy "laspy[lazrs]"`. Run it after changing OSM roads, the
  thresholds at the top of the file, or after adding tiles; look at the mask over the photo before committing.
- `tools/campus_ground.py` turns the mask into two levels (car surfaces at 0, everything else one curb up),
  puts a 1:12 ramp wherever a walkway centreline changes level, and writes the photo-draped mesh, the curb
  faces, the trees and **one collision mesh**. Do not go back to collision boxes: ~4,000 boxes made DART 30×
  slower. Numbers and their sources: `ground:` in `pnw_hammond_extra.yaml`.
- The survey is from 2018. Where the campus changed, add a `site_patches` entry (grass/concrete = raised,
  asphalt = car surface); the 2023 photo check in `campus_lidar.py` catches rebuilt asphalt on its own.
- A ramp in the wrong place is a walkway line crossing the mask edge: fix the walkway or the patch, not the ramp.
- Path or grass: `python tools/campus_surface.py at x,y` says what the ground is (lawn, pavement, car surface,
  paving at road level, building); `lines` lists every walkway line with lawn under it or inside a solid
  building; `trace <file>` says what a recorded drive drove on. The map is written by the painter
  (`*_surface.png`), so it knows what the picture shows, not what is really there.
- Walkway lines come from OpenStreetMap, drawn by hand: they run along a walk's edge or a metre or two beside it.
  `python tools/campus_walk_fit.py --yaml --look <dir>` reads the 15 cm photo across every straight walk, fits
  one straight line to each walk's middle (along the campus grid where the walk follows it) and prints the
  `path_corrections` that put each corner on its line or where two lines cross. Look at the pictures, choose
  by hand at a plaza (the route should cross it at a right angle; give the other walk a `via` corner), write
  each correction with its source, run `python tools/gen_campus.py` and commit the regenerated graph and map,
  then `python tests/campus_walk_lines_check.py`. `move` keeps the graph's ids; tell Andre that lengths changed.
  It only sees the route picture (x -150 to -30, y -335 to 35): the rest of the campus needs a 15 cm photo first.
- Where is an edge, exactly? `python tools/campus_photo_profile.py x -67,-57 --over -192,-222` prints the photo's
  brightness across it (the median over the stretch, so one parked car does not move it) and the edges it finds,
  to about 0.2 m. Is it a curb? `python tools/campus_edge_step.py x,y x,y --raised left|right` (2018 lidar).
  Write a site patch from those numbers, with straight edges; put the readings in the report. A car-surface
  edge traced by `campus_roads.py` beside parked cars, hatching or wheel stops is wrong by a metre or two.
- A walk line that ends on a hatched aisle or a marked lane: give that asphalt patch `walked_on: true`, or the
  ground builder raises a bump under the line's end.
- `tools/campus_roads.py` traces the car surfaces along the route from the 15 cm photo and writes
  `worlds_src/indiana/car_outline_2023_route.json` (straight-edged outlines; the 2018 grid still decides which
  areas are car surfaces at all). Run it with `--look <dir>` and look at the pictures before committing. A car
  surface it gets wrong is fixed with a site patch, not by editing the JSON.
- The ground's edge is not on the 0.5 m grid any more: `Ground.raised` is a smoothed share per cell, and the
  collision mesh, the visual mesh and the picture are all cut where it crosses one half. `levels.npz` carries
  it as `raised`; anything that needs to know where a curb face stands reads that, not the edge of a cell.
- `tools/campus_paint.py` paints the ground picture: car surfaces dark (from the same grid as the heights),
  walkways light (from the photo, on campus only), the rest green. Looks only. `--ground-look photo` gives the
  untouched photo. After changing it, the walkways, the site patches or the car-surface grid, rebuild, run
  `python tests/campus_ground_look_check.py` and look at pictures (`tools/campus_snapshot.py --views-json
  docs/reports/2026-12-04-clear-ground/views.json`). Green under the route in that check means the walkway
  line is off the real concrete: move the line, do not widen the paint.
- Lawn is its own collision surface (`meshes/turf.obj`, 1.5 cm above the walks, from the painter's surface map)
  and every wheel on it is held back by rolling resistance (`cart_gazebo/plugins/terrain_drag.py`, a Gazebo
  Python system that reads `pnw_ground/turf.npz`). Numbers: `ground.turf`, all estimates. Do not try to give
  a ground surface less grip or tyre slip in its `<surface>`: neither does anything in this build (DART 6.19,
  gz-physics 7.5), only the wheels' own friction counts (`docs/reports/2026-12-09-grass/`). `--no-turf` gives
  the campus without it. Check with `python tests/campus_grass_test.py --torque 2.26 --grip 0.5`.
- Check a change with `python tests/campus_route_drive.py --torque 2.26 --grip 0.5 --trace out.json`
  (`--start-at 320` jumps to the last crossing) and look at `campus_curb_ramp.png`.
- More lidar: the Entwine tiles are at `usgs-lidar-public.s3.amazonaws.com/IN_Statewide_Opt2_B1_2017/`
  (EPSG:3857, `ept.json` for the layout). The workspace shell can't reach it; the browser can.

## Indiana GIO services (CC0)

`https://di-ingov.img.arcgis.com/arcgis/rest/services/DynamicWebMercator/<name>/ImageServer/exportImage`
with `Indiana_Current_Imagery` (photo) or `Indiana_2016_2020_DEM` (elevation, feet, `format=bsq&pixelType=F32`).
The server keeps pixels square in degrees: compute height = width × Δlat/Δlon or it widens the box.
The workspace shell can't reach these hosts; the browser can.
