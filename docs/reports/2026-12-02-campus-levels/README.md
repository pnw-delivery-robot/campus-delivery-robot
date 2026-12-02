# Campus ground: roads low, walkways and lawns one curb higher, real trees

> **SUPERSEDED CART (2026-12-02).** This report was made with the six-wheel rocker-bogie cart, which decision
> D-013 replaced with two driven wheels and two casters. The method and the campus world still apply; the
> cart numbers do not. Current results: `docs/reports/2026-12-02-cart-v2/` and `docs/reports/2026-12-03-iteration/`.

**Simulation only.** 2026-12-02, branch `feat/perception-mvp`.

The campus world used to be one flat plane with the aerial photo on it. It now has two ground levels, curb
ramps and the real trees, all from public data.

![levels, ramps and trees](../../img/campus_levels_map.png)

## What the data says about PNW's ground

Source: USGS 3DEP lidar, 821,085 points over the campus (flown 2018, public domain);
`tools/campus_lidar.py` → `worlds_src/indiana/lidar_measurements.json`.

| Question | Measured |
| --- | --- |
| Walkway versus the lawn beside it | level: median −1 cm (quartiles −5.5 to +3.5 cm), ~2,200 places |
| Ground beside a car surface versus the car surface | median +4.5 cm over all edges; 36 % of edges have a step over 8 cm, and there the median is 14.5 cm |
| Design curb | 6 in = 15 cm (INDOT's curb-ramp drawings assumed a 6-in curb) |

So walkways are raised above the roads, not above the grass: lawn and walkway are one level, and the step
is at the edge of the asphalt. Many parking-lot edges have no step at all.

![height along the route and the measurements](route_height_and_measurements.png)

## What the world does with it

| Thing | In the world | From |
| --- | --- | --- |
| Car surfaces (streets, drives, lots) | road level, 23 % of the area | lidar echo strength (asphalt is dark to the laser), checked against the 2023 photo |
| Lawns and walkways | 0.15 m above road level | 6 in curb; lidar where a curb exists |
| Curb | vertical, on every edge of a car surface | simplification: the harder case |
| Curb ramps | 104, slope 1:12, 1.8 m long, with a 0.61 m warning strip | accessibility rules; positions generated where a walkway meets a car surface, not surveyed |
| Trees | 1,110 in the world, 375 near walkways with a solid trunk | lidar canopy height; trunk thickness estimated |

The SULB → Calumet Hall route now goes down to road level three times: across the drive at SULB (on the
concrete walk laid in the asphalt), across the diagonal drive, and across the drive in front of Calumet Hall.

## Checks

| Check | Result | Evidence |
| --- | --- | --- |
| Curbs stop the cart from all four directions, ramps let it up | 6 of 6 pass | `curb_test.json`, `python tests/campus_curb_test.py` |
| Cart drives SULB → Calumet Hall | reached; 360 m in 407 s, mean cross-track 0.10 m, body pitch up to 5.4° on ramps | `route_drive.json`, `python tests/campus_route_drive.py --torque 2.26 --grip 0.5` |
| Speed of the simulation, physics only | 1.5× real time (the first version with ~4,000 collision boxes: 0.06×) | wall and sim time in `route_drive.json` |
| Perception MVP on the new world, day | **the cart stops at the top of a curb ramp and stays there**: 13 % of the route in 240 s, stopped for 188 s. While it ran: 94 % of people within 3 m tracked (70 samples), position error 10 cm, 1 false track, 0 collisions | `perception_day.json`, `python tests/campus_perception_eval.py --lighting day` |
| Speed with cameras, LiDAR and people | 0.21× real time on 2 cores (0.3× before the trees and the ground mesh) | wall and sim time in `perception_day.json` |

Both drives use the what-if cart (stall torque 2.26 N·m, grip 0.5): the cart as specified still cannot
skid-steer (RG-D7).

## Finding for perception: the ToF curb detector cannot tell a legal ramp from a drop

With perception running, the cart stops at the top of the ramp down to the diagonal drive (route metre 47)
and never moves again. `/perception/curb` says `left=drop right=drop`: the two ToF sensors read 0.41–0.47 m
where flat ground reads 0.38 m.

That is geometry, not noise. The sensors sit 0.2 m up and look 30° down. On a 1:12 down-slope the beam
travels up to 0.47 m before it meets the ground, 7 cm more than on the flat. The detector calls anything more
than 4.5 cm longer a drop (`classify_tof`, threshold 0.045 m of range, about a 2.3 cm step). So every legal
curb ramp downhill reads as a drop-off, and the safety monitor has no way out of a drop-off stop.

The first ramp (at SULB) was passed at speed and on a diagonal; the detector flagged it too late to stop.

Options, not decided (`log/BLOCKERS.md`, issue labelled `needs-human`):

1. Raise the drop threshold above what a 1:12 ramp can produce (about 9 cm of range, a 4.5 cm step). A 15 cm
   curb still reads 30 cm longer. Cost: drops between 2.3 and 4.5 cm are no longer flagged.
2. Use the IMU: once the front wheels are on the ramp the body pitches and the reading comes back; let the cart
   creep at walking pace while the reading is consistent with a slope of 1:12 or less.
3. Take ramps from the map: the route graph knows where the crossings are.
4. Mount the ToF sensors steeper or add a second pair, so slope and step can be told apart.

Until then `ros2 launch cart_bringup campus.launch.py` stalls 47 m into the route. The physics-only drive above
does not use perception and reaches Calumet Hall.

## Two things that went wrong on the way

1. **Thousands of collision boxes made DART 30× slower.** The raised ground was first 3,500 boxes. DART
   pays for every shape on every step: 1.3 s of simulation in 25 s. It is now one triangle mesh.
2. **A collision mesh is only a skin.** With half of the curb faces wound the wrong way round, the cart drove
   straight through curbs facing south and west and carried on underneath the lawn, at full speed and
   without any error. `tests/campus_curb_test.py` exists because of that.

## Known gaps

- One curb height everywhere; real ramp positions, widths and slopes are not surveyed (RG-R1).
- The real ground falls about 1 m from SULB to Calumet Hall; the world has two flat levels.
- Lidar is from 2018: trees planted or removed since are wrong; crowns are drawn in leaf on a leaf-off photo.
- The lidar cells are 1 m: a 2.5 m strip of asphalt west of the walk south of SULB is lost for 10 m, so the
  cart climbs to the raised level and back down once more than it would in reality. The winding walk through
  the south parking lot is not resolved either (it is at road level).
- Curb edges follow 0.5 m cells, so diagonal curbs are stepped.
- No benches, lamp posts, bike racks, railings or steps from data yet.
