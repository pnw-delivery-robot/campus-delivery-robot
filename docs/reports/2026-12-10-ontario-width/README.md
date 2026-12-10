# Ontario Avenue at the width it has (10 Dec 2026)

Simulation only: this moves where the campus model's road level is along one street next to the campus. It says
nothing about the real cart.

## What was wrong

Ontario Avenue is concrete, so the lidar's asphalt mask finds only pieces of it. Since the 10 Dec ground survey
(`docs/reports/2026-12-10-ground-survey/`) it has been a `street` site patch in `worlds_src/pnw_hammond_extra.yaml`,
x = 125.0 to 132.0, 7 m wide, read off the 2023 aerial and centred on OpenStreetMap's line. The same day the
street-widths work (`docs/reports/2026-12-10-street-widths/`) measured it with the 2018 lidar's curb step at
9.29 m curb to curb. The photo reading was narrow because tree shade and parked cars darken the street's edges.

## Measured

`python tools/campus_street_width.py "Ontario Avenue" --look <scratch>`, every 5 m along OSM's line between 173rd
and 171st Street (68 stretches):

| Reading | Stretches | Width [quartiles] | Middle from OSM's line (+ east) |
|---|---|---|---|
| lidar curb step (2018) | 55 | 9.29 m [9.20, 9.46] | +0.53 m [0.44, 0.60] |
| photo brightness (2023, 50 cm) | 60 | 7.93 m [6.98, 8.82] | +0.46 m |
| photo saturation (2023, 50 cm) | 62 | 9.48 m [8.41, 9.95] | +0.28 m |

The same numbers as the street-widths report. In the tool's straightened picture (`look_ontario.jpg`: north at
the top, OSM's line down the middle, brightness edges blue, saturation orange, lidar steps magenta) the lidar steps lie on the street's
visible edges all the way along. The brightness edges move inwards under trees and beside parked cars. The lidar
step is the reading used, as on the other concrete streets.

The street is not parallel to the model's y axis. OSM's line runs from x = 129.2 at the south end to 127.9 at the
north end, and the curbs follow it: a straight-line fit (Theil-Sen) through the lidar steps moves 0.34 m (west curb)
and 0.31 m (east curb) west for every 100 m north. A rectangle at x = 124.4 to 133.7 would be 0.6 m off at both
ends.

## What changed

One site patch in `worlds_src/pnw_hammond_extra.yaml`, with its source rewritten:

| | Old | New |
|---|---|---|
| West edge | x = 125.0 | x = 125.0 at y = -349.5 to 123.8 at y = 35.5 |
| East edge | x = 132.0 | x = 134.3 at y = -349.5 to 133.1 at y = 35.5 |
| Width | 7.0 m | 9.3 m |
| Ends | north edge of 173rd, south edge of 171st | the same |

The edges are the fitted middle line, `x = 128.539 - 0.003162 y`, with the median lidar width (9.29 m) either
side, rounded to 0.1 m. Of the 55 lidar steps, 91 % (west) and 85 % (east) lie within 0.3 m of the new edges. For
a rectangle at x = 124.4 to 133.7 that would be 42 % and 31 %, and for the old patch 22 % and 0 %.

`patch_before_after.jpg` shows three 60 m stretches on the 2023 aerial: the old patch in red, the new one in cyan,
the lidar steps in magenta. `measurements.json` holds every stretch: lidar curbs, both photo readings, and where
the built model's curbs stand before and after.

## What the change did (simulation only)

Built with `tools/gen_campus.py --world <scratch>/campus.sdf` (graph, map, route, truth and levels also written
into scratch), once from `d3fd382` and once with the change:

- **Built curbs**: in the level grid, where the raised share crosses one half (the line the meshes are cut on),
  the street is now 9.39 m wide (median, quartiles 9.36 to 9.39). The west curb is 0.02 m from the lidar step at
  the median (quartiles -0.08 to +0.10) and the east curb 0.08 m (-0.04 to +0.16). 89 % and 85 % of stations are
  within 0.3 m. Before: 7.11 m, with the west curb 0.73 m and the east curb 1.24 m inside the lidar's. The built
  street comes out about 0.1 m wider than the patch on both builds, from the grid smoothing.
- **Level grid**: 832.5 m² went from raised to road level, all inside the new patch
  (x = 123.75 to 134.25, y = -349.75 to 35.25). Nothing went the other way, and nothing changed elsewhere.
- **Route, graph, map, curb ramps**: the SULB to Calumet Hall route is the same (356.2 m, the same 11 edge ids).
  The built graph and map are byte-identical to the committed ones, so they are not in this commit. 101 ramps
  before and after, at the same places. Ontario has no walkway line between 173rd and 171st.
- **Trees**: 1,105 to 1,101. The generator drops a lidar tree whose top stands on a car surface or inside a site
  patch. The four now on the street are (124.5, -40.5), (132.5, -54.5), (124.5, -276.5) and (124.5, -287.5),
  10 to 14.5 m tall. The tree positions are canopy tops on a 0.5 m grid, 0.3 m outside to 0.85 m inside the
  measured curbs. The trunks are probably on the lawn strip, with crowns leaning over the street. The rule is
  the one that took a tree on Woodmar's edge in the street-widths change, and it is left as it is.
- Car-surface share 0.234 to 0.235. Gazebo raised boxes 3,519 to 3,476 (bigger streets, fewer pieces of lawn).

## Checks (simulation only)

- `tests/campus_ground_look_check.py` on the scratch build (with a scratch wrapper that points its `SHARE` at the
  scratch folder): all pass. Road level dark on the 50 cm picture 0.885 to 0.882 (0.80 needed): more of a light
  concrete street is now road level. On the 15 cm picture 0.959 to 0.961, a different random sample, since
  Ontario is off that picture. The curb-straightness and walkway-edge checks are unchanged.
- `tests/campus_walk_lines_check.py --share <scratch>`: all pass, and the output is byte-identical before and
  after. The committed graph is the built one.
- `tools/campus_surface.py lines`: identical before and after.
- `tools/unity_look/build_all.py --out <scratch> --work <scratch>`: every layer check passes (truth 57 checks,
  ground 26 of 26, buildings 14 of 14, props all). 101 ramps, 1,101 trees, car surfaces 137,752 m² (136,990 in
  the street-widths build), walk 48,714 m², lawn 395,392 m², 13,625 curb-face segments. The open Unity project was
  not rebuilt.
- Not run: `tests/campus_curb_test.py` and the route drive. Gazebo is frozen (D-018), and no walkway, ramp or
  route moved.

## Found, not changed

- **173rd Street's north sidewalk on `claude/fix-campus-surfaces-6f2078`** (not merged): its piece "Ontario to
  Wicker Avenue" starts at x = 133.5. Ontario's east curb there is now about x = 134.3, so after a merge the
  sidewalk would raise a 0.8 by 1.4 m piece of Ontario's east gutter at the corner, because later site patches
  win. Start it at about x = 134.7 when the two meet. That branch's Ontario sidewalks (west x 119.2 to 121.9, east
  x 136.7 to 138.8) and its 173rd piece ending at x = 124.5 still clear the new curbs.
- `house_blocks` "between the east campus drive and Ontario" (to x = 124) and "between Ontario and Wicker" (from
  x = 133) now overlap the street by up to 0.2 m and 1.3 m. They only change which photo paving is painted. The
  street is painted from its patch either way, so they are left alone.
- The small road-level bits beyond Ontario's east curb (driveways or an alley in the lidar mask, from the ground
  survey) are outside the new patch and unchanged.
