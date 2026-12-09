# The car park beside the main walk: its edge, its pads, its aisles (8 Dec 2026)

Simulation inputs only. Nothing here is a claim about the real cart.

## What was wrong

The car park east of the main walk (Peregrine Path), 115 m of it right beside the route, had its edge traced
from the 2023 aerial photo by `tools/campus_roads.py`. The tracer took parked cars, hatched paint, wheel stops
and tree shadow for edge:

- teeth of up to 2 m along the whole west edge (1.2 m from the real line, root mean square);
- two bumps of raised ground in the hatched access aisles, where the walks from the west end;
- the south-west corner 1.2 m off, the south kerb 0.5 m off;
- the 1.6 m concrete apron between the walk and the car park painted as lawn for 20 m (the painter's fault);
- a 2 m bulge of raised ground into the drive north of Calumet Hall, at the corner island.

## What was done

Every edge was read off the same photo as numbers: the median brightness across the edge, over the whole
stretch, so that one car or one shadow does not move it (`tools/campus_photo_profile.py`, new;
`measurements.json`, 16 readings, about 0.2 m). Nine `site_patches` with straight edges then say what is
raised and what is car surface (`worlds_src/pnw_hammond_extra.yaml`, each with its source).

| What | Where (campus metres) |
|---|---|
| Planting bed at the north end | x -66.2 to -58.4, y -131.0 to -126.9 |
| Concrete apron beside the walk | ends at x = -64.3, y -131.0 to -184.75; wheel stops at x = -63.7 (seen, not built) |
| Hatched access aisles | y -151.45 to -147.5 and y -164.8 to -160.0 |
| Concrete pad between the aisles | x -64.3 to -58.95, y -160.0 to -151.45 |
| Concrete pad further south | x -64.3 to -58.6, y -189.7 to -184.75 |
| Lawn strip with a kerb | kerb x -64.1 to -63.8, y -189.7 to -246.6 |
| South-west corner | kerb along x = -58.45, then the south kerb at y = -254.2 |

The model's curb line against that edge, every half metre (`edge_before_after.json`):

| | before | after |
|---|---|---|
| Root mean square distance | 1.17 m | 0.09 m |
| Largest | 4.4 m | 0.4 m |
| Places more than 0.5 m off | 126 of 190 | 0 of 190 |

Also:

- The two access aisles are car surface people walk on (`walked_on`): the walks that end in them stay at road
  level and get a curb ramp at the apron's edge, at (-64.5, -149.4) and (-64.5, -162.2). Before, each ended in
  a bump of raised ground.
- `tools/campus_paint.py`: paving that adjoins a walk for 3 m or more stays in the picture. Before, a stretch of
  photo concrete up to 1.5 m wider than its walk was taken out whole, which erased the apron wherever the photo
  read it a pixel narrow.
- `tools/campus_edge_step.py --near --far`: compares two surfaces with a strip between them, and says so when
  the bands are far enough apart for a slope to read as a step.

## Curb or flush? What the 2018 lidar says (`lidar_steps.json`)

| Edge | Step | |
|---|---|---|
| Apron against the asphalt | 0 cm (11 places) | flush |
| Pad between the aisles against the asphalt | -3 cm | flush |
| Pad at y = -187 against the asphalt | +1 cm (1 place) | flush |
| Lawn strip against the asphalt, across the kerb | 0.5 cm (8 places, -10 to +5) | flush |
| Main walk against the car park, 5 m apart, across the apron | 4.5 cm | a gentle fall, no step |
| **Main walk's east edge against the lawn strip** (y -192 to -245) | **10 cm** (8 places, 6 to 30) | **a drop at the walk's own edge** |
| Main walk's west edge against the lawn | -4 cm | flush |

So the real ground here has no curb at the car park's edge at all. The apron is a gentle fall from the walk to
the asphalt. South of y = -190 the step is at the **walk's east edge**: the planting strip lies about 10 cm
below the walk, and level with the car park.

The model has two flat levels and puts a 15 cm step along every car surface (`ground:` in
`pnw_hammond_extra.yaml`: "the harder case for the cart"). That stays. It means:

- along the apron the model has a curb where the real ground is flush: the cart would stop for a curb that
  is not there;
- along the lawn strip the model's step is 2.2 m further east than the real drop: **a cart that drifts off
  the walk's east side there meets nothing in the simulator and a 10 cm drop in 2018's ground.** Not fixed in
  this change: the model has no "low ground that is not a car surface". In `log/BLOCKERS.md`.

Both pads are at road level in the model, because that is what the lidar says.

## Pictures

Each picture: before on the left, after on the right; in each half the photo beside the painted ground.
Yellow dots: the model's curb line. Magenta: curb ramps.

- `before_after_apron_and_aisles.jpg`: y -127 to -185
- `before_after_lawn_strip.jpg`: y -184 to -248
- `before_after_south_west_corner.jpg`, `before_after_north_end.jpg`, `before_after_corner_island.jpg`

## Checks (simulation only)

| Check | Result |
|---|---|
| `tests/campus_ground_look_check.py` | pass (`ground_look_check.json`) |
| `tests/campus_walk_lines_check.py` | pass (`walk_lines_check.json`) |
| `tests/campus_buildings_check.py`, `tests/campus_looks_check.py` | pass |
| `tests/campus_curb_test.py` | 6 of 6 (`curb_test.json`) |
| `tests/campus_route_drive.py --torque 2.26 --grip 0.5` | Calumet Hall reached in 420.0 s of simulated time; furthest from the line 0.94 m, mean 0.15 m (`route_drive.json`) |
| `bash tests/ros_smoke.sh` | pass |

The painted ground changed kind (light, green, dark) on 0.56 % of the route picture; outside the car park the
largest change is 7 square metres in a 10 m square, at the plaza, where paving that meets a walk is now kept.

## Not done, and why

- **The curb ramp at the main walk's south end** (red warning strip on the photo, Street View Jul 2011) is
  still not there. The model instead has a bulge of raised ground in the drive and a ramp out in the lane,
  made by an OpenStreetMap line that ends in the drive. Straightening the kerb there would cut a 1.8 m ramp
  across the 1.6 m sidewalk exactly where the route turns west, and the model's ramps have vertical sides: the
  cart would drop 8 cm into it sideways. The same holds at x = -105, where the route itself crosses. A real
  ramp there has flared sides. Needs a look at how the ramp and the sidewalk meet, then ramps with flares.
- The wheel stops along the apron (x = -63.7) are painted, not built.
- East of x = -31 the 15 cm picture ends: the south kerb jumps half a metre there.
- The edge is good to about 0.2 m where the photo is clear and 0.5 m at the corner island (tree shadow).
- The lidar is from 2018. The photo of 2023 shows the same layout; nothing was checked on foot.
