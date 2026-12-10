# Walk lines the 9-10 Dec rounds left out, moved onto their concrete (10 Dec 2026, round 3)

Simulation only: this moves lines in the campus model; it says nothing about the real cart.

The 10 Dec round (`docs/reports/2026-12-10-campus-walk-lines/`) left four things out: the sidewalk along the
south street, walks narrower than 1.4 m, walks under trees, and Peregrine Path under the canopy north of the
Student Union. This round does all four where the photo can measure them. Positions come only from the 2023
IndianaMap aerial (50 cm export). Street View only says what a strip is.

## What changed

- `tools/campus_walk_fit.py` has three new options. Without them it works as before, which is how
  `tests/campus_walk_lines_check.py` calls it.
  - `--split M` cuts a walk into straight pieces and fits each one. It cuts where the walk's own corners leave a
    straight line by more than 0.3 m, then about every M metres. Where two pieces of one walk meet nearly in
    line (within 20 deg), the joint goes to the mean of its places on both fitted lines, not to their crossing.
  - `--profile` reads the photo's own brightness (red, green, blue mean, read between pixels) on lines parallel
    to each fitted walk, in 0.1 m steps. It finds the light strip's centre and width at half height. This check
    does not use the concrete picture.
    - Where the concrete fit and the light strip agree within 0.35 m, the fit stands.
    - Where the concrete picture has no fit, the strip's centre is fitted itself, in windows of 8 m. Reasons
      for no fit: a walk under 3 pixels wide, a walk read together with a lawn strip, or a walk seen in pieces
      between tree crowns. A strip fit needs at least 3 windows in one straight line, a strip 1 m wide or more
      (narrower is a painted line or a kerb), and rms 0.2 m or less.
  - `--box X0,X1,Y0,Y1` limits the run to walks with a point in the box. Write it as `--box=...` when X0 is
    negative.
- `worlds_src/pnw_hammond_extra.yaml` gets 56 `move` entries after the 10 Dec `walk_fit --wide` block, under a
  dated comment:
  - 53 are written as the tool gave them.
  - (-51.9, -342.0) is cut to exactly 2.0 m south. The tool said 2.004 m, and leaving the point out would put a
    2 m kink in the sidewalk.
  - The two canopy points are read from the walk on each side of the canopy (see below).
- `worlds_src/street_view/paths_2026-12-10b.yaml`: four views, pwb-01 to pwb-04, all from Jul 2011. Each agrees
  that the strip is the walk.
- `cart_navigation/graphs/pnw_hammond.geojson` and `docs/img/pnw_hammond_map.png` are regenerated.

| Where | Points | Moved | Fit; where the photo's light strip lies |
|---|---|---|---|
| South street sidewalk, x = -162 to -31, and one point east of the drive (61.3, -346.4) | 11 | 0.9 to 2.0 m south | concrete or strip fit by pieces; strip within 0.12 m of the line |
| Walk under a row of trees along the west edge, x = -152 to -162, y = -56 to -318 (pw-03) | 10 | 0.5 to 1.25 m east | concrete or strip fit; strip within 0.17 m |
| West street sidewalk, x = -162 to -163, y = 9 to 435, 1.3 to 1.7 m wide, under trees (pwb-04) | 6 | 0.6 to 1.25 m east | concrete or strip fit; strip within 0.14 m |
| Narrow walk beside a drive, x = -11, y = 367 to 434, 1.6 m wide (pwb-03) | 4 | 0.6 to 0.8 m east | concrete fit; strip within 0.11 m |
| Peregrine Path under the canopy, x = -73.6, y = 135 and 140 (pw-06, pwb-01) | 2 | 1.5 and 1.6 m east | strip on each side of the canopy |
| East street sidewalk, x = 217 | 3 | 0.6 to 0.9 m east | concrete or strip fit; strip within 0.11 m |
| Seven other walks north of y = 50, and 13 on the south-east campus (y = -411 to -489) | 20 | 0.5 to 1.1 m | concrete or strip fit; strip within 0.21 m |

The strip numbers are how far the light strip's centre lies from the fitted line, per walk piece, as
`--profile` reads it. A strip fit is fitted on that strip, so for those it is near 0 by construction; they are
checked by the independent reading under Evidence instead.

**Under the canopy** the photo sees the roof (y = 138 to 146), not the walk. The walk's middle is read on each
side of it:

- north of the canopy, on the open walk: x = -71.18, -71.29 and -71.35;
- south of it, on the paving at the door and the ramp: x = -72.47, -71.68 and -72.46.

Each point goes onto the straight line between the two means. pwb-01 shows one walk going straight on under the
canopy, with a ramp beside it on the east. On the first try the strip fit through the canopy tilted the two
points (x = -72.34 and -72.66), so it was not used.

**Rules**, the same as in the rounds before:

- a move is 0.5 to 2 m;
- a point is moved only if it lies on one walk, where two walks cross at 30 deg or more, or where two pieces of
  one walk meet;
- nothing inside a building outline or within 2 m of one;
- no point that an earlier entry already moved;
- no move that slides a point off another walk's line, meaning:
  - more than 0.3 m off a line already confirmed on its concrete (on the 15 cm or the 50 cm picture),
  - or tilting a line not yet confirmed by more than 4 deg, counting the move of its other end.

A light strip found by the strip fit must also be 110 or brighter and stand 25 above the ground 2 m to either
side. A building's shadow is darker than that: it gave false fits at y = 153 (x = 134 to 194) and x = 58.

Of the 302 points the tool would move, 55 were kept. `candidates.json` lists every one with its reason:

| Why a point was left | Points |
|---|---|
| Move under 0.5 m | 115 |
| Fit narrower than 1 m or wider than 3.5 m | 36 |
| Would slide off another walk's line | 30 |
| Within 2 m of a building, or inside one | 18 |
| Strip too faint: shadow | 15 |
| Already moved by an earlier entry | 14 |
| Two walks crossing at under 30 deg, or three walks | 12 |
| Move over 2 m (including the 2.004 m one, then cut to 2.0 m) | 5 |
| Other: wide on few readings, or no strip on the fit | 2 |

## Evidence

**Brightness across the moved lines.** `brightness.json` (made by `bright.py`) reads the photo along lines
parallel to every stretch of line that has a moved end, before and after. This reading does not use the fit.
The numbers are mean brightness (0 to 255) at the offset in metres. **Bold** is the brightest value of each row.

| Stretch | Side that is + | -1.5 | -1.0 | -0.5 | 0 | +0.5 | +1.0 | +1.5 |
|---|---|---|---|---|---|---|---|---|
| South sidewalk, x = -135 to -112, before | north | **191** | **191** | 155 | 119 | 105 | 104 | 103 |
| South sidewalk, after | north | 110 | 149 | 179 | **191** | 184 | 136 | 112 |
| Under trees, y = -276 to -299, before | east | 66 | 64 | 67 | 73 | 94 | **108** | **108** |
| Under trees, after | east | 67 | 76 | 98 | **108** | 105 | 81 | 75 |
| Narrow walk, x = -10.4, y = 367 to 415, before | east | 103 | 97 | 99 | 108 | **122** | 119 | 110 |
| Narrow walk, after | east | 98 | 104 | 118 | **120** | 115 | 96 | 88 |
| West sidewalk, y = -318 to -346, before | east | 96 | 96 | 98 | 105 | **133** | 132 | 122 |
| West sidewalk, after | east | 98 | 106 | 131 | **134** | 126 | 90 | 82 |

Before, the concrete lies to one side of each line. After, the line runs down its middle.

Over all of them (50 cm export):

| | Stretches | Strip centre off the line (median) | Within 0.3 m |
|---|---|---|---|
| Both ends moved | 26 | 1.0 m → 0.04 m | 0 → 25 |
| At least one end moved | 75 with a strip found both times (84 read) | 0.85 m → 0.25 m | 4 → 41 |

None got worse by more than 0.2 m. A stretch with one end moved still leans across its strip where its other
end was left. That end is a junction, a point near a building, or a point too close for a move.

**Calibration.** `calibration.json` (made by `calib.py`) compares two readings of the strip's centre on the same
line: one on the 50 cm export and one on the 15 cm route picture. It covers every walk stretch of 12 m or more
that the 15 cm picture covers.

| Stretches | Median difference | 90th percentile | Within 0.1 m | Narrowest walks (1.6 m) |
|---|---|---|---|---|
| 27 | 0.03 m | 0.09 m | 24 | 0.03 and 0.04 m |

The two outliers (0.85 and 1.43 m) are places where the walk runs into a paved area beside it on one export.
There the strip reads 4.2 m against 5.8 m wide, and 2.6 m against 5.5 m. The fit's 1 to 3.5 m width rule
leaves such readings out. Accuracy of the moved lines: about ±0.4 m.

**Pictures.** `before_after.jpg` shows six of the places on the photo, with the lines before (red) and after
(green) and the building outlines (magenta).

**Checks** (simulation only, on a scratch build):

- `tests/campus_walk_lines_check.py`: all pass.
  - Route walks are within 0.07 m of their middle; the worst walk elsewhere is 0.46 m off.
  - The committed graph is the built one.
  - On the route picture no line is over lawn.
- Lines over lawn, whole campus (`tools/campus_surface.py lines`): **40.0 m → 34.0 m**.
  - What is left is the walk under trees at x = -153 to -159, y = -263 to -299 (19 m and 9 m). It is now on the
    photo's light strip, but the ground there is painted as grass by the site patch "Calumet Hall site (was a
    parking lot in 2023)" in `worlds_src/` (estimated from the PNW illustrated map). A grass site patch wins
    over a walk. This round does not change it; see "Not done".
- Lines through buildings (`tools/campus_surface.py indoor`):
  - 20.5 m lie on links not marked indoor, as before.
  - The indoor links are the same 6 links with the same 12 closed edges.
  - Their length went from 309.4 m to 311.1 m: on Peregrine Path (edges 333 and 334) the two canopy points moved
    east. Its part well inside a building is unchanged at 33.3 m.
- SULB to Calumet Hall route: `route_sulb_calumet.json` is byte for byte the same (15 waypoints, 356.2 m).
- `tests/campus_ground_look_check.py`: all pass (road level dark, route light, lawn green, curbs straight).
- `tools/unity_look/build_all.py` into a scratch folder (not the Unity project): every layer was built and every
  check passes. Truth: 57 checks. Ground: 26 of 26. Buildings: 14 of 14. Props: all. The open Unity project was
  not rebuilt.
- Not run: the Gazebo curb test and the route drive. Gazebo is frozen (D-018). Moved walk ends move their curb
  ramps; none of these moves is on the route.

To redo the measurements (`B` and `A` are share folders of a build before and after: `campus/` with the graph,
truth, levels and route, plus `models/`):

```bash
python tools/campus_walk_fit.py --share A --wide --split 40 --profile --yaml --look /tmp/look
```

```bash
python docs/reports/2026-12-10-walk-lines-round-3/bright.py B A /tmp/brightness.json
```

```bash
python docs/reports/2026-12-10-walk-lines-round-3/calib.py A /tmp/calibration.json
```

## Not done

- **The Calumet Hall site patch.** The walk under trees beside it is on its concrete in the 2023 photo, but the
  patch (estimated, PNW illustrated map) paints grass over 28 m of it. Calumet Hall was built after the photo.
  Someone on campus should check whether the walk is still there. If it is, cut the patch back from it in
  `worlds_src/`; if not, take the walk out of `extra_paths` or `path_corrections`.
- **The Peregrine Path junction at (-73.3, 158.0)**, north of the canopy. It would need a 2.0 to 2.1 m move,
  just over the limit. The points further north on that walk are within 2 m of the Powers building.
- **Points within 2 m of a building (18)**, so that indoor links stay indoor. These wait for the building
  outlines. `docs/reports/2026-12-10-building-offsets/` (#51) measures the OSM outlines about 1.55 m west and
  0.3 m north of the lidar roofs, which line up with the photo; whether to move them is a team question
  (issue #50, `log/BLOCKERS.md`). Until the outlines move, a walk fitted onto the photo on a
  building's west side sits about 1.5 m closer to the model's wall than to the real one. This round kept every
  moved point 2 m or more from the model's walls, and the line length through walls not marked indoor stayed
  at 20.5 m.
- **The east end of the south sidewalk** (x = -27 to -4), where the line crosses a drive entrance (pwb-02).
  Also (44.4, -344.4), a 3.2 m move.
- **14 points an earlier entry already moved** where the new piece fit differs by 0.5 m or more. Most are on
  wide places or where three walks meet. Reading them again needs a reason, not just a new number.
- Moves under 0.5 m (115 points).
