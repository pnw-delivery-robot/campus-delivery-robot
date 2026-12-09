# Campus looks: building fronts, tree crowns, a sky (8 Dec 2026)

**SIMULATION ONLY, and looks only.** Nothing the cart drives on or bumps into changed: collisions, ground
heights, curb ramps and tree trunks are the same files as before. What changed is what a camera, or a person
looking at the simulator, sees.

Why: Jih asked what else would raise the quality of the Gazebo campus, whether Blender assets could be added,
and showed a friend's project that rebuilds Boston in Blender from Google Maps. Then: "lets add Blosm, add more
stuff to improve qualities using different technologies", and "cant you go around campus and keep doing what
you were doing".

## What changed

| Thing | Before | Now |
| --- | --- | --- |
| Building fronts | one flat colour with a dark band per floor | a textured panel on every wall: brick or concrete with windows, sills, a parapet; six kinds |
| The covered walkway where the route starts | grey back wall, flat brown piers | brick back wall with windows and the door C-2 bay, brick piers |
| Doors | none drawn | the 6 doors written down in `pnw_hammond_building_details.yaml` get a door bay |
| Roofs | the colour of the walls | dark |
| Tree crowns | eight-sided blobs, 80 triangles | five lumpy shapes with a leaf picture, 320 triangles near the route, about 110 elsewhere |
| Sky (day) | one flat pale blue | Gazebo's sky with clouds |
| Ground picture | flat green, grey and near-black; concrete burnt out to white in full sun | grain on lawn, asphalt and concrete; concrete capped below white |

![the covered walkway](before_after_covered_walk.jpg)
![Lawshe Hall](before_after_lawshe.jpg)
![Calumet Hall](before_after_calumet_eye.jpg)
![the lawn west of the walkway](before_after_lawn.jpg)
![the Student Union from the west](before_after_sulb_front.jpg)
![from above the Student Union](before_after_route_above.jpg)

More: `before_after_walk_start.jpg`, `before_after_peregrine_path.jpg`, `before_after_calumet.jpg`,
`before_after_campus_onboard.jpg` (the cart's own camera). Viewpoints: `views.json`.

## What is real in it and what is not

- **Real (seen or stated):** which KIND of front five buildings have. The Student Union is dark brown brick and
  Lawshe Hall is cream concrete with ribbon windows over a brick ground floor (Street View, Jul 2011, looked at
  on 8 Dec: `worlds_src/street_view/facades_2026-12-08.yaml`); Anderson is brick, the Nelson building silver
  panels (stated); the garage has open decks between brick piers (seen earlier). Calumet Hall and Gyte follow the
  red-brown they already had (estimated).
- **Generic:** every window, bay width (3.6 m) and storey height; the fronts of the other ten buildings, which
  nobody has looked at and which stay grey concrete; tree species; the sky.
- **Still wrong:** people are cylinders with a sphere for a head; benches, bins and lamps are boxes and
  cylinders; the ground is one picture, so within about 2 m of the camera it is a blur; it is December and the
  trees are in leaf (the aerial photo is a summer one).

## How it is made

Headless Blender (`bpy` 5.3.1 as a Python module), by script: `tools/blender/make_facades.py` models one bay of
wall as real geometry with procedural brick and concrete and renders it straight on under soft sky light;
`tools/blender/make_trees.py` fuses random spheres into lumpy crowns. Their output (`worlds_src/assets/`,
1.2 MB) is committed, and `tools/campus_looks.py` (plain Python, runs in the normal build) hangs the panels
3.5 cm outside every wall and scales a crown to every tree the lidar found. **The simulator build does not need
Blender.** `gen_campus.py --plain-looks` gives the old look.

## Blosm and Google's 3D city, and why neither is in

- **Google's Photorealistic 3D Tiles** are what make a Blender copy of a city look real (Blosm and similar
  add-ons import them). Not for this project: Google's Map Tiles API policies rule out offline use, object
  detection, machine interpretation, geodata extraction and 3D objects derived from the tiles
  (developers.google.com/maps/documentation/tile/policies); this repo is public, so committing them would
  republish them; they contain real cars and people; and the mesh is one fused skin with no separate curbs,
  doors, benches or trees, which is the opposite of what a cart 30 cm above the ground needs.
  Looking at Street View and writing down what a wall is made of is something else, and is what was done.
- **Blosm's OpenStreetMap import** was run headless on our 14 OpenStreetMap outlines: 14 plain boxes, 5 to 121
  faces each, with default heights (Police building 12.3 m against 7.0 m measured by lidar; Student Union 17.8
  against 13.3). OpenStreetMap has no heights or roof shapes for this campus, and the generator already uses the
  lidar. Its textured mode needs the paid asset pack. Not added.

## Measurements (simulation only)

| What | Result | File |
| --- | --- | --- |
| Speed with every sensor rendering (2 CPU cores, software rendering), two runs each | plain looks 0.332 and 0.324 of real time; new looks 0.314 and 0.315: **about 4 % slower** | `speed.json` |
| Triangles added | crowns 158,482 (were about 90,000); 1,937 wall and pier panels; 6 pictures of 512 x 2,176 pixels | `looks_check.json` |
| Looks check (new, no simulator) | pass: 17 buildings, 488 walls, every wall over 2.4 m has a panel, 6 door bays, panels 3.5 cm off their walls | `looks_check.json` |
| Buildings check (no simulator) | pass | |
| Ground look check (no simulator), with the grain | pass: road level dark, route light, lawn green, curbs and walkway edges straight | `ground_look_check.json` |
| Curbs stop the cart, ramps let it up | 6 of 6 | `curb_test.json` |
| Route drive, Student Union to Calumet Hall | reached in 420.2 s (418.8 s in the last run before this work, 4 Dec), 351 m driven, pitch at most 6.8 degrees | `route_drive.json` |
| ROS smoke test | pass | |
| Covered walkway test (the LiDARs see the new panels) | 4 of 4: three drives through without a stop, and a stop for the picnic table | `covered_walkway_test.json` |

## Limits

- The window rhythm is invented. A camera detector trained on this would learn our generic windows.
- 12 of 17 buildings have a front nobody looked at. Street View on the campus paths is from 2011, in full leaf,
  and loaded blurred in the built-in browser; our own photos are the fix (issue #14).
- The sky is nearly white towards the horizon in some directions.
- Not tried on a Mac. The build needs nothing new, but the textures and 158,000 crown triangles are new load.
- Not rerun: the drop test, the furniture test and the perception evaluation. Their geometry is unchanged
  except that walls and square piers are 3.5 cm fatter to a LiDAR.

## Next

1. People a camera can recognise: MakeHuman for Blender (MPFB, output CC0) installs headless here; clothes and a
   walking pose are the work.
2. The furniture kit from our own photos and a tape measure (the real bench, bin, lamp, bike rack).
3. Our own photos of the fronts on the route, to replace "generic" with "this building".
4. Walkway, road and lawn as their own surfaces with repeating close-up textures.
