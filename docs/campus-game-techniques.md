# Game-world techniques and the campus simulator (9 Dec 2026)

Jih, 9 Dec: "do a lot of cleanup AI stuff for campus. also, i found this in the gaming industry and i believe we
can apply some techniques." He listed five. This is what each means for a Gazebo campus that has to be true for
wheels, LiDAR and cameras, and that lives in a public repo. Simulation only.

> Since 10 Dec 2026 the simulator is Unity (D-022); Gazebo is finalized at the tag `gazebo-final`. What is said
> below about the data and the generator carries over. The Unity props and people (`docs/unity/layers.md`,
> `docs/unity/life.md`) have since taken up two of the techniques: parked cars in stalls, sign posts at the
> accessible stalls and light poles on the car-park islands, each read off the photo; and people who walk the walks.

| Technique | Take it? | Here |
| --- | --- | --- |
| Streaming real-world geography (Cesium, Google Photorealistic 3D Tiles) | No | Google's tile policies rule out saving the tiles, extracting geometry and machine use (`docs/campus-sources.md`). The mesh is one fused skin: no curb a wheel can meet, no separate lamp post for the LiDAR, real cars and people baked in. The open version of the same idea is what `tools/gen_campus.py` already does: state lidar for heights and trees, the state photo for surfaces, OpenStreetMap for paths and outlines. |
| Procedural asset scattering | **Yes** | Rules that read our own map and place things where such things stand: sign posts at accessible stalls, light poles on car-park islands, lamp posts along walks, planters at pad corners, parked cars in stalls, bins and bike racks at doors. The old Gazebo world scattered 60 things at random. Every rule is checked against a look at the real place (the `campus-replica` skill's table of sources) and names its source. |
| AI textures and 3D assets | Partly | Generators we write ourselves (`tools/blender/`, Python): brick, concrete, asphalt, grass, cars, people. Licence-clean and reproducible. An outside generator needs an account, a licence check per asset and a person to approve each one; none is used. |
| Autonomous NPCs and living systems | **Yes** | In the old Gazebo world the 12 people were cylinders on fixed loops. People who walk the path network, bunch up at class change, stand in doorways and cross the cart's lane are what Andre's time-of-day rerouting needs for its per-edge costs and what Justin's detector needs to be tested on. Shapes first (the cylinders cannot be detected by a camera model), then behaviour. |
| Interactive world models | No | They produce pictures. The simulator needs geometry, collisions and LiDAR returns that agree with each other and with a ground truth. Possibly later, for varying how the camera picture looks. |

## Order of work, as planned on 9 December

Parked cars and walking people are in Unity since. What is left is the furnishing by rule along the route.

1. Furnishing by rule along the route, with the lamp post beside the north accessible stalls first
   (`worlds_src/street_view/satellite_view_2026-12-09.yaml`).
2. Parked cars in the stalls beside the main walk: the cart's LiDAR and camera see them all along that stretch.
3. People with a shape, then people who follow the paths and a timetable.
4. The same rules off the route, once a 15 cm photo of the whole campus is in the repo.

## What did not work

The 2018 state lidar cannot place lamp posts: at 2 points per m2 a 15 cm pole returns nothing or one stray
point (three isolated high returns in the 70 m by 160 m around the main walk, none at a known post).
