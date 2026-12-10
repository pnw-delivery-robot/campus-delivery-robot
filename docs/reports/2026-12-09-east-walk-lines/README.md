# Two walk lines east of Gene Stratton Porter Hall moved onto their concrete (9 Dec 2026)

Simulation only: this moves lines in the campus model; it says nothing about the real cart.

## What changed

`worlds_src/pnw_hammond_extra.yaml`, `path_corrections`, five `move` entries:

| Walk | Before | After |
|---|---|---|
| Diagonal from the street corner, at the sidewalk | (86.2, 54.7) | (87.9, 54.7) |
| The same diagonal, at its bend | (111.6, 78.1) | (112.5, 77.1) |
| Walk north to the glass link door, at the sidewalk | (119.2, 54.4) | (120.3, 54.4) |
| The same walk, where the diagonal joins | (119.2, 81.7) | (120.3, 81.7) |
| The same walk, in front of the door | (119.2, 86.9) | (120.3, 86.9) |

`python tools/gen_campus.py` rewrote `cart_navigation/graphs/pnw_hammond.geojson` (only these points and the
lengths of the links they end) and `docs/img/pnw_hammond_map.png`. The delivery route is unchanged
(same 11 links, same waypoints).

## Why

Street View (Jul 2011, `worlds_src/street_view/paths_2026-12-09.yaml`, pw-04 and pw-05) says both are
concrete walks. Where they are comes from the 2023 IndianaMap aerial. These walks are outside the 15 cm
route picture, so the 50 cm export of the same aerial (`worlds_src/indiana/campus_ortho_2023.jpg`, pixels
0.50 m by 0.66 m) was read across each line every half metre:

- diagonal: middle 1.14 m south-east of the line at the corner, 1.35 m at the bend; 43 of 68 readings,
  rms 0.16 m, light strip 1.5 m wide;
- walk north: middle at x = 120.23 at the sidewalk, 120.42 at y = 81.7; 38 of 53 readings, rms 0.20 m.

Mean brightness of the photo along lines parallel to each walk line (left of the line +, in metres):

| | -1.5 | -1.0 | -0.5 | 0 | +0.5 | +1.0 |
|---|---|---|---|---|---|---|
| diagonal, before | 158 | 155 | 135 | 109 | 101 | 100 |
| diagonal, after | 109 | 122 | 150 | **157** | 145 | 117 |
| walk north, before | 113 | 119 | 112 | 91 | 81 | 81 |
| walk north, after | 91 | 93 | 113 | **119** | 112 | 91 |

Before, the concrete was 1 to 1.5 m to one side of each line; after, the line runs down the middle of it.

The 50 cm and 15 cm exports agree: on the walk at x = -127.46, which both cover, the middle read from each is
within 0.02 m of the other; on the main walk (x = -67.98) within 0.3 m, the 50 cm one noisier. Accuracy here:
+/- 0.4 m.

`east_walks_before_after.jpg`: the photo with the lines before and after. At 14 pixels per metre from
0.5 m pixels the strip's edges are soft; the table above is the measurement.

## Checks (simulation only)

- `tests/campus_walk_lines_check.py`: all pass. Worst line on the route 0.07 m off its walk, worst elsewhere
  0.46 m; the committed graph is the built one; no route link indoors.
- `tools/campus_surface.py lines`: walkway line over lawn, whole campus, 56 m before, 40.5 m after; the
  diagonal is off the list. Most of what is left is the narrow walk west of Calumet Hall's car park,
  which is there but under tree crowns (pw-03).
- Not run: the Gazebo curb test and route drive (the simulator is frozen, D-018, and the route did not move),
  and a Unity rebuild (`tools/unity_look/build_all.py` then `CampusBatch.BuildAll`).

## Found, not changed

- pw-05: the walk north ends at a double glass door, but the graph line runs on through the one-storey link
  (3.5 m inside the outline) and that link is not marked indoor. A route could be planned through the doors.
- pw-02: two walks south of the Student Union end at a car park; their lines run on across it.
