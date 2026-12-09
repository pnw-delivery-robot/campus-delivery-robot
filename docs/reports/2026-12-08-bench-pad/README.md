# A bench and its pad beside the walk to Lawshe Hall (8 Dec 2026)

Simulation inputs only.

Jih, looking at the ground picture of the main walk: "there is a bench near the whites that is touching the
grass." The picture drew two white prongs on the north side of the walk to Lawshe Hall's east door, with grass
between them. The 2023 aerial photo shows what they are: one concrete pad with a bench in the middle. The
bench and its shadow hid the middle of the pad from the painter.

- Pad: x -82.0 to -78.1, from y = -144.0 down to the walk, lawn on the other three sides (`measurements.json`,
  about 0.2 m). A `site_patches` entry, concrete, no level change.
- Bench: a dark bar about 1.8 m long at (-80.0, -145.4), long side east-west. Now in the world as the
  catalogue's park bench (`furniture:` in `worlds_src/pnw_hammond_building_details.yaml`). Which kind of bench
  it is, how high, and which way it faces: not seen, estimated.

`now.jpg`: the same stretch as it is now, photo beside painted ground, and the bench from two places.

Seen, not built: two more dark bars of the same size on the concrete apron beside the car park, at
(-66.2, -134.3) and (-66.2, -162.5), long side north-south. Benches, bike racks or signs: not known. The second
stands where the model cuts its curb ramp from the south access aisle; the real apron is flush there.

## Google's walk-around pictures as a map of paths

Jih: "i think google maps has marked all of the walkable paths that is possible ... i mean the person i can
drag and walk around the paths and stuff. some of those paths are already mapped out."

That is Street View's coverage layer: the lines that light up when the little person is picked up. Looked at
on 8 Dec over the route strip (nothing saved or copied). What it is and is not:

- It is the track of whoever carried the camera in **July 2011**. It runs along nearly every walk on the strip,
  so it is a good checklist of walks that existed then.
- It also runs down the car park's aisles and across lawn, so a line is not always a walk.
- It is a position track, several metres off: Google's own outline of Lawshe Hall lies about 7 m from ours.
  It says that two places were joined on foot, not where the walk is. Where a walk is comes from the 2023 photo.
- It is from before the main walk was rebuilt, and before Calumet Hall.

One line checked this way: the track runs along Lawshe Hall's north side, between the end of the walk from the
west car park (-113.9, -125.8) and the walk to the north door (-104.4, -124.3), where the graph has two dead
ends. The panorama there shows the walk ending at the north door, then shrubs along the wall and lawn. No walk:
the graph is right, the camera crossed the grass.

Google's ordinary map layer, looked at first by mistake: the same kind of hand-drawn lines as OpenStreetMap's;
it lacks the two walks to Lawshe Hall's east side and has no Calumet Hall.

Not done: going through every coverage line on the campus this way. That is the next piece of work.

## Checks (simulation only)

| Check | Result |
|---|---|
| `tests/campus_buildings_check.py`, `campus_ground_look_check.py`, `campus_walk_lines_check.py`, `campus_looks_check.py` | pass |
| `tests/campus_curb_test.py` | 6 of 6 (`curb_test.json`) |
| `tests/campus_route_drive.py --torque 2.26 --grip 0.5` | Calumet Hall reached in 419.8 s of simulated time; furthest from the line 1.01 m (`route_drive.json`) |
| `bash tests/ros_smoke.sh` | pass |
| `tests/campus_covered_walkway_test.py` | 4 of 4 (`covered_walkway_test.json`) |
