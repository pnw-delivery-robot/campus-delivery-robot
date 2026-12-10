# Walk lines across the rest of the campus moved onto their concrete (10 Dec 2026)

Simulation only: this moves lines in the campus model; it says nothing about the real cart.

## What was found

Read against the 2023 IndianaMap aerial, OpenStreetMap's walk lines lie about **0.8 m west and 0.7 m north**
of the concrete across the campus, not only on the route:

| Walks off the 15 cm route picture, fitted | Shift of the concrete's middle from the line | Quartiles |
|---|---|---|
| 35 running north-south | 0.83 m east (median) | 0.58 to 0.98 m |
| 16 running east-west | 0.70 m south (median) | 0.53 to 0.97 m |

The route walks fitted on 8 Dec (`docs/reports/2026-12-08-walk-lines/`) were off the same way. A shift this even
looks like OpenStreetMap traced on imagery that is offset from IndianaMap's, so **the OSM building outlines may
be off the same way**. That is not checked: the 2018 lidar grid in the repo is bare ground (no roofs), and
roof edges in the photo lean. Until it is, only walk lines are moved.

## What changed

- `tools/campus_walk_fit.py --wide`: the same fit (one straight middle line per walk, corners onto it or where two
  fitted walks cross), read on the 50 cm export of the photo for the walks off the 15 cm picture. A fit wider
  than 3.5 m or with rms over 0.25 m is not trusted (at 0.5 by 0.66 m pixels a sidewalk and the kerb strip or
  drive beside it read as one strip). Without `--wide` it behaves as before.
- `worlds_src/pnw_hammond_extra.yaml`: 78 `move` entries from it, one line each with its walk and fit. Kept
  only: moves of 0.5 to 2 m; one walk, or two crossing at 30 degrees or more; strips 1.4 m wide or more; no
  point inside a building outline or within 2 m of one (15 dropped: an indoor link must stay indoor, and the
  first try moved three Peregrine Path points inside a building enough to lose that link's `indoor` mark); not
  the two points of Peregrine Path under the canopy north of the Student Union (Street View pw-06).
- `cart_navigation/graphs/pnw_hammond.geojson` and `docs/img/pnw_hammond_map.png` regenerated. The route,
  the indoor links (6 links, 12 closed edges) and every edge id are unchanged.

## Evidence

Street View (Jul 2011, `worlds_src/street_view/paths_2026-12-09.yaml` pw-06 to pw-08): what three of the
strips are. Positions come only from the photo.

Mean photo brightness along lines parallel to a walk line (metres; for a walk running south, + is east):

| | -1.0 | -0.5 | 0 | +0.5 | +1.0 |
|---|---|---|---|---|---|
| housing walk north-south, before | 120 | 127 | 145 | 163 | 162 |
| housing walk north-south, after | 138 | 157 | **163** | 165 | 137 |
| walk along the north car park, before | 164 | 163 | 159 | 127 | 118 |
| walk along the north car park, after | 159 | 166 | **164** | 163 | 159 |

`before_after.jpg`: two of the areas, the lines before and after.

Checks (simulation only):
- `tests/campus_walk_lines_check.py`: all pass. Route walks within 0.07 m of their middle, committed graph is
  the built one, 20.5 m of line on links not marked indoor (as before), lawn 40 m.
- `tools/campus_walk_fit.py --wide` after: the median shift left is 0.44 m (north-south walks) and 0.44 m
  (east-west walks). What is left is mostly under 0.5 m, on narrow walks or at the points left out.
- `tools/unity_look/build_all.py` into a scratch folder (not the Unity project): every layer built, truth 26/26,
  ground 14/14, buildings and props checks pass. The open Unity project was not rebuilt.

## Not done

- The long sidewalk along the south edge (y = -343) is 1 to 2 m off but not moved: the tool takes all 160 m of
  it as one straight walk, it bends, and no straight line fits (pw-08). The tool needs to split long walks.
- Walks under 1.4 m wide, walks under trees, and moves under 0.5 m.
- Whether the OSM building outlines share the 1 m shift (see above).
- Gazebo curb test and route drive: not run, the simulator is frozen (D-018). Moved walk ends move their curb
  ramps; none is on the route.
