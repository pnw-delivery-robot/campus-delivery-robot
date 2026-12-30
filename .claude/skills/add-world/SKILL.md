---
name: add-world
description: Change or extend the world the cart drives in - since D-022 the Unity campus, generated from worlds_src/ by tools/gen_campus.py and built into Unity layers by tools/unity_look/ - ground, obstacles, props, parked cars, doors, people and lighting. The Gazebo worlds (test track, campus SDF, lighting presets) are finalized at the tag gazebo-final and are history only. Use when a task needs new ground, obstacles, props or lighting in the simulator.
---

# Worlds

Since 10 Dec 2026 (D-022) the simulator is Unity. Its campus is generated, like the cart, and never built or edited
by hand in the Unity Editor:

```
worlds_src/ ──tools/gen_campus.py──► generator output ──tools/unity_export.py──► truth layer (campus.glb, manifest, cart.json)
                                                      └─tools/unity_look/{ground,buildings,props}.py──► look layers
python tools/unity_look/build_all.py      # all of the above into unity/com.pnw.campus-sim/Campus/, then every check
```

`docs/unity/campus-import.md` and `docs/unity/layers.md` hold the contract; the `unity-campus` skill puts it into
Unity.

## Change the campus

- **Where things are** (outlines, heights, levels, curbs, walkway lines, routes): `worlds_src/` and the generator,
  with the source rules of the `campus-replica` skill. Things OpenStreetMap lacks go in
  `pnw_hammond_extra.yaml`, building details in `pnw_hammond_building_details.yaml`. Re-extracting OSM changes
  graph ids: tell Andre first (his edge costs are keyed by id).
- **How things look, props, parked cars, doors:** the layer generators in `tools/unity_look/`. Each layer has its
  contract (`docs/unity/layers.md`) and its check (`tests/unity_look_<layer>_check.py`). Positions come from
  data; looks never move a collider, a height or a trunk.
- **What moves** (doors opening, people walking, lawn drag): C# in `unity/com.pnw.campus-sim/Runtime/Life/`
  (`docs/unity/life.md`). How many people and how fast are ML-Agents environment parameters.
- **Lighting:** the sun and the lamps follow the clock (`CampusDaylight.cs`, `CampusLamps.cs`; `CampusBatch.Screenshot -hour <h>`
  for a picture). Chosen, not measured.

## How to verify

`python tools/unity_look/build_all.py` passes every check; in Unity `CampusBatch.BuildAll`, `CampusBatch.Report`
with no errors, `CampusBatch.Screenshot` looked at, `unity test unity/CampusSim --mode EditMode` exit 0. Then the
checks `CLAUDE.md` section 6 lists for the files you touched. Simulation only.

No test track or other scene exists in Unity yet. Driving tests on the campus: `CartCampusTests` (PlayMode): curbs,
grass, route. Grass passes only with a short motor burst (`log/STATUS.md`).

## Gazebo worlds (finalized, history)

At the tag `gazebo-final`, `tools/gen_world.py` wrote the test track (left-side bump, full-width step, 1:12 ramp,
two LiDAR posts) and `tools/gen_campus.py --world` the campus SDF installed by `cart_gazebo/CMakeLists.txt`, with
`--lighting day|overcast|dusk|night`, `--clutter N --seed S` and people moved by
`cart_gazebo/scripts/pedestrians.py`; they were checked with `gz sdf -k` and `tests/campus_route_drive.py`.
Nobody extends them. `tools/gen_campus.py` still writes an SDF world on every run because `tools/unity_export.py`
reads the generator's output from it.
