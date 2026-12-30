## 2026-12-30 (the walk map of the real campus) · Claude, for Jih · feat/walk-maps
Goal: Jih, 29 Dec: "Build them one at a time with replayable tests. Fix route_feed so it waits for Start".
Did: `tools/walk_map.py` makes one small file from the campus model, and `walk_maps` sends it as `/walk_map` and `/walk_map_wide` (`navigation.launch.py walk_maps:=true`, off by default because the simulators send their own). Pavement only, 0.20 m from every kerb that goes down, roads shut but for four crossings.
Evidence, SIMULATION INPUTS ONLY: the cart with 0.15 m on each side fits along all 325.5 m, narrowest 2.1 m; against the built campus no lawn, step, road or thing under it; Nav2's planner finds 17 of 17 pieces. No drive on it yet. A second agent attacked it: kerb ramps painted onto the road counted as walk, mended.
Known: the last 26 m before Calumet Hall are a guess of the campus model. About 38 m lie on the service drive west of the Student Union, where cars drive. The file was made on a computer with stand-ins for missing libraries: make it once more on a full install and compare.
Next: Jih decides whether the cart may drive those two stretches by itself.
