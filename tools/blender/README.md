# Blender, used as a tool that makes pictures and shapes

The campus's building fronts and tree crowns are made here, by script, with headless Blender. **The simulator
does not need Blender**: what these scripts write is committed in `worlds_src/assets/`, and
`tools/campus_looks.py` (plain Python) puts it into the generated campus. In Unity (the simulator since D-021)
that is the truth layer `campus.glb`, which shows them only where a look layer is missing; the look layers make
their own fronts and crowns in code (`tools/unity_look/`, `docs/unity/layers.md`). The Gazebo world at the tag
`gazebo-final` used them too. Looks only: no collision, height or trunk changes.

## Set-up (once, outside the ROS environment)

    python3 -m venv ~/blender-venv            # any Python that the current `bpy` wheel supports (3.13 for Blender 5.3)
    ~/blender-venv/bin/pip install bpy numpy pillow      # about 1.1 GB

Checked on Linux x86-64 with `bpy` 5.3.1 (8 Dec 2026). No display is needed: Cycles renders on the CPU.
Not checked on a Mac; the desktop Blender's own Python (`blender -b -P script.py`) should run the same scripts.

## Scripts

| Script | Writes | Takes |
| --- | --- | --- |
| `make_facades.py [kind ...] [--samples 64]` | `worlds_src/assets/facades/<kind>.jpg`, `atlas.json` | about 75 s a kind on two CPU cores |
| `make_trees.py` | `worlds_src/assets/trees/crown_<shape>_<hi\|lo>.obj`, `leaves.jpg` | 10 s |

After running one: `python tests/campus_looks_check.py`, then `python tools/unity_look/build_all.py`, and look
at pictures (`CampusBatch.Screenshot`, the `unity-campus` skill).

## Rules

- **Only our own work goes in.** A picture or shape made by these scripts is ours (procedural materials, random
  shapes with a fixed seed, noise). Nothing from Google (Street View, satellite, 3D tiles), from PNW's photos or
  from a model site is used as a texture or as geometry. What a building is MADE of may be written down from
  looking (`facade:` in `worlds_src/pnw_hammond_extra.yaml`, with its source); how it is drawn is generic.
- A downloaded asset needs a licence that allows a public repo (CC0, or our own), written in
  `worlds_src/assets/README.md`. When in doubt, leave it out.
- Keep it small: the campus runs at about 0.3 times real time on two CPU cores with software rendering. Crowns
  stay at 400 triangles or fewer, pictures at 512 pixels a bay.

## Tried and not used

- **Blosm** (the Blender add-on for OpenStreetMap, terrain and Google 3D cities; GPL, `vvoovv/blosm`), 8 Dec 2026.
  - Its Google 3D-tiles import is what makes a city look real, and it is not for us: Google's Map Tiles API
    policies rule out offline use, object detection, machine interpretation, geodata extraction and 3D objects
    derived from the tiles (developers.google.com/maps/documentation/tile/policies), the repo is public, and the
    mesh contains real cars and people.
  - Its OpenStreetMap import ran headless on our 14 outlines and gave 14 plain boxes with default heights
    (Police building 12.3 m; the lidar measured 7.0 m), because OpenStreetMap has no heights or roof shapes for
    this campus. Our generator already does better. Its textured mode needs the paid asset pack.
- **MPFB** (MakeHuman for Blender, `makehumancommunity/mpfb2`; code GPL, assets and output CC0) installs from
  GitHub and has the base body, shapes and rigs but no clothes or skins. It is the candidate for people a
  camera could recognise: not done yet (`log/BLOCKERS.md`).
