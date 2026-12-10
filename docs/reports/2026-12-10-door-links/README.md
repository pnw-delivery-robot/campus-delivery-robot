# No route through building doors (10 Dec 2026)

Simulation inputs only: this changes which route-graph links the planner may use. It says nothing about the
real cart.

## The problem

Since 9 Dec a link is marked `indoor: true` (no route is planned over it) when 3 m or more of its line is more
than 1.5 m inside a building outline. Short passages through doors slipped under that. The Street View walk of
9 Dec (`worlds_src/street_view/paths_2026-12-09.yaml`, pw-05) found the walk north to Gene Stratton Porter
Hall's double glass door: its line runs on through the one-storey glazed link between the two wings, 3.5 m
inside the outline and never more than 1.7 m from a wall, and the link was open to the planner.

## What changed

`tools/gen_campus.py`: a link is also indoor when its line goes **in through one wall of a solid building and
out through another** (`through_walls()`). A walk through a building is told from one that clips a corner or
runs just inside a wall by the building on both sides of the stretch: the outline must reach more than 1.5 m
(`INDOOR_FROM_WALL_M`) beyond the line on each side.

| Every stretch of line that enters and leaves an outline | outline beyond the line, smaller side |
| --- | --- |
| Gene Stratton Porter Hall, the glass link (613/614) | 8.54 m: closed |
| Potter, Peregrine Path (339/340, already indoor) | 11.2 m |
| Gyte, Peregrine Path (333/334, already indoor) | 51.9 m |
| Peregrine Hall, two wall clips | 0.26 m, 0.14 m: open |

`worlds_src/pnw_hammond_extra.yaml`, new `indoor_links`: links closed by hand, each with its source and a
point `at` that must lie within 1 m of exactly one link (the build stops otherwise, so a moved line cannot
close the wrong link). It holds the one case geometry cannot decide, below.

Every indoor link's metadata now also says why (`indoor_why`): `well inside a building`, `through <building>`
or `listed: <name>`.

## Why a list as well as the rule

OpenStreetMap sometimes splits a walk through a building at a node inside it: two walks meet the indoor way at
a door on each side of a corridor. Each of the two links then only *ends* inside, and a route through the node
passes both doors. Geometry cannot tell that from walks that meet a path in front of a door where the outline
is a little long. Both cases are on the campus (`door_links.jpg`):

- **Classroom Office-Anderson link** (node 59, -118.5, 322.2), 1.7 m inside. Street View Jul 2011
  (`entrances_2026-12-09.yaml`, "link to Anderson, west face"; `northwest.yaml`, the link's east face): a
  one-storey enclosed corridor with a glass double door on each face and a walk to each, "people pass through
  it, a cart cannot". Listed: both walks closed (805/806 from Woodmar Ave, 45.8 m; 807/808 across the court,
  28.6 m). Their far ends (nodes 238 and 239) keep their other links, so nothing else is cut off.
- **Powers' one-storey corridor wing, south end** (node 55, -72.8, 180.6), 1.5 m inside. Peregrine Path from
  the south and the east-west walk meet there. The aerial shows light concrete bulging north to about y = 180
  where the walks meet, which puts the walk junction in front of the corridor, and the outline about 3 m too
  long; Street View put the corridor's door on its east face near (-71, 179). Left open: closing it would cut
  the outdoor east-west walk (17 m and 30.5 m links) on an outline that may be wrong. Not settled.

A rule that closed every link ending inside an outline would have closed the Powers walks with the corridor's.
The Potter-Classroom Office link (nodes 57, 58) needs nothing: each door has its own node and the 3.1 m link
between them was already indoor; the walks to the two doors stay open as dead ends.

## For Andre

No id changed, no line moved: 945 features before and after, same geometry. Three links (six edge ids) are
newly marked, and the 12 edges marked on 9 Dec gained only `indoor_why`. To keep the Nav2 route server off
every indoor link, send

`closed_edges: [333, 334, 337, 338, 339, 340, 341, 342, 343, 344, 345, 346, 613, 614, 805, 806, 807, 808]`

(`python tools/campus_surface.py indoor --share <dir>`, `indoor_links.json`), or filter on `metadata.indoor`.
Nine links, 412.6 m.

## Checks

Share folder built as `tools/unity_look/build_all.py` does (`gen_campus.py --truth-json --ground-model-out
--levels-out --route-json`), in a scratch folder; the committed graph and map from a separate run with the
default `--graph` and `--map` and `--world` in the scratch folder. The two graphs are byte for byte the same.

- `tests/campus_walk_lines_check.py --share ...`: all pass (`walk_lines_check.json`). Committed graph is the
  built one; no indoor link on the route; walkway line inside solid buildings on links not marked indoor
  **20.5 m before, 13.5 m after** (limit 25 m): the walks meeting at Powers' corridor end (7.5 m), the walks to
  the Potter-Classroom Office link doors (5 m), two wall clips (1 m).
- `tools/campus_surface.py indoor --share ...`: lists 613/614 (`through Gene Stratton Porter Hall`).
- SULB to Calumet Hall: the route file is byte for byte the same (11 links, 356.2 m, edge ids
  560, 322, 320, 318, 316, 314, 526, 524, 486, 491, 279).
- Graph nodes inside a solid outline with two or more open links (a route could pass through): two before
  (nodes 55 and 59), one after (node 55, Powers, left open on purpose).

Not run: the Gazebo curb test and route drive (frozen, D-018; no line, ground or route changed) and a Unity
rebuild (no environment here has shapely).

## Limits

- The Unity ground painter (`tools/unity_look/ground.py`, `walk_segments`) leaves indoor links out when it lines
  up walk panels. The walk area comes from the surface maps and does not change, but on the three newly closed
  links (about 103 m of line, nearly all outdoors) the walks would get the plaza pattern instead of panels along
  them. Not rebuilt or looked at.
- A closed link is closed whole: the 7 m of walk up to Gene Stratton Porter's door and the 18 m on into the
  courtyard north of the link go with it, as do the walks to the Classroom Office-Anderson link's doors. The
  junction 7 m short of that door (node 164) can still be reached; the courtyard's other walks still reach
  node 165.
- Node 55 at Powers stays a junction 1.5 m inside the corridor's outline: in the simulator a route there runs
  into the corridor's south end. Whether the walks meet outside the corridor or pass through it needs a look on
  site.
- Positions come from a 50 cm photo and OpenStreetMap outlines; nothing here was measured on site.
