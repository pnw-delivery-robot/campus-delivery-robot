# How accurate is the Gazebo campus?

Checked 2026-12-02 (looks updated 2026-12-08) against the public lidar survey (`python tools/campus_accuracy.py`) and the 2023 aerial photo.
**Short answer: where things are is right to about a metre or two; how things look is generic (brick and concrete fronts of the right kind for 5 of 17 buildings since 8 Dec, `docs/reports/2026-12-08-campus-looks/`).**
Simulation only. Nothing here has been checked with a tape measure yet (route survey, issue #14).

![south lot](img/campus_south_lot.png)

## Scorecard

| Thing | In the world | How good | How we know |
| --- | --- | --- | --- |
| Building positions and outlines | 17 buildings | **good**: for the 10 we could check, 87–99 % of each outline has a roof under it | 2018 lidar |
| Building heights | lidar roof height for 10; guesses for 7 | **good for 10** (flat roof to about half a metre; roof plant and penthouses are not modelled). Before this check the guesses were off by 1.9 m on average, 5 m at worst | 2018 lidar |
| Buildings we could not check | 5 outside our lidar tiles (Fitness Center, Peregrine, Griffin, Anderson, University Services); 2 built after 2018 (Nils K. Nelson, Calumet Hall) | **unknown**; Calumet Hall is traced from a drawing, ±5 m | none yet |
| Building fronts, doors, windows | since 8 Dec: brick or concrete fronts with windows on every wall, of six kinds; 6 doors at written-down places | **right in kind for 5 of 17 buildings** (Student Union, Lawshe seen; Anderson, Nelson, garage stated or seen earlier); windows, bays and storeys are generic; 12 buildings not looked at | Street View notes, `facade:` sources |
| Roads, drives, parking lots | every asphalt surface, 23 % of the area | **good**: edges within about 1 m (traced from the photo along the route, the 2018 grid elsewhere); since 8 Dec the car park beside the main walk is read off the photo edge by edge: its west edge within 0.1 m of the reading (it was 1.2 m off, with teeth where cars and wheel stops stood); the readings themselves are good to about 0.2 m. Other car parks along the route still have traced edges | lidar echo strength + 2023 photo; `tools/campus_photo_profile.py` |
| Curbs | a 15 cm step at every asphalt edge | **partly**: where a real curb exists it is 14.5 cm (median), but only about a third of edges have one. Measured 8 Dec beside the main walk: the car park's whole west edge is flush (apron, pads, kerb with lawn strip: 0 to 3 cm), and the real step is at the walk's east edge, about 10 cm down into the planting strip south of y = -190. The model has neither right there: a curb at the flush edge, nothing at the drop | lidar; 2024 street imagery on Woodmar; `docs/reports/2026-12-08-car-park-edge/` |
| Curb ramps | 104, one wherever a walkway meets a road | **unverified**: generated, 1:12, not where the real ones are | none |
| Walkway network | 279 points, 666 links, from OpenStreetMap; since 8 Dec the lines on the route picture are fitted to the photo | **good along the route** (19 straight walks measured: lines within 0.2 m of the middle of their concrete, widths read off the photo, 1.6 to 4.7 m; before, 17 of them were 0.3 to 1.7 m off); **fair elsewhere** (lines within 1–2 m, widths assumed); walks under roofs, in shadow or on paved places are not measured | 2023 aerial at 15 cm (`tools/campus_walk_fit.py`, `tests/campus_walk_lines_check.py`); OSM over the photo elsewhere |
| Walkway surface | none of its own: it is the aerial photo; level with the grass | **right in height** (measured), **poor to look at** | lidar |
| Ground picture | 2023 aerial photo, 15 cm pixels along the route, 50 cm elsewhere | sharp from above, a smear at eye level | Indiana GIO |
| Slopes | none: two flat levels | **missing**: the real ground falls about 1 m along the route, 3 % at most | lidar elevation, not used in physics |
| Trees | 1,110 | **good in position and height** as of 2018 (about 1 m); trunk thickness guessed; since 8 Dec crowns are lumpy shapes with leaves instead of eight-sided blobs, still not the real species | 2018 lidar |
| Benches, lamps, bins, bike racks | 60 placed at random | **wrong**: not the real ones | none |
| People | 12 simple figures walking the paths | made up | none |
| Light and weather | day (with a sky since 8 Dec), dusk, night; no rain, snow or glare | limited | none |
| Map coordinates | metres east and north of the SULB centre, tied to latitude and longitude | **good**: GPS data can be placed on it | `worlds_src/indiana/meta.json` |

## What it is good for, and what not

- **Good for:** route planning and rerouting on the real path network; LiDAR mapping and localisation experiments at
  building scale; obstacle and curb logic; anything that needs "PNW Hammond, roughly right, in ROS 2".
- **Not good for:** anything a camera has to recognise; door-to-door delivery (no doors); slopes; centimetre ground
  truth; any claim about real performance.
- **Reusing it in another project:** the world, its route graph and its data live in `cart_gazebo` and `worlds_src/`.
  `ros2 launch cart_bringup campus.launch.py` starts it; swap the cart model for another robot in the world file.

## Buildings, one by one

| Building | height before (guess) | lidar roof | lidar top | footprint with a roof under it |
| --- | --- | --- | --- | --- |
| 169th St. Parking Garage | 12.0 m | 10.2 m | 12.3 m | 97 % |
| Purdue Fitness & Recreation Center | 12.0 m | outside the lidar tiles we have |  | 0 % |
| Peregrine Hall | 12.0 m | outside the lidar tiles we have |  | 0 % |
| Griffin Hall | 12.0 m | outside the lidar tiles we have |  | 0 % |
| C.H. Lawshe Hall | 12.0 m | 12.9 m | 13.0 m | 96 % |
| Student Union and Library | 12.0 m | 13.3 m | 17.6 m | 92 % |
| Donald S. Powers Computer Education Building | 8.0 m | 8.7 m | 9.6 m | 94 % |
| Andrey A. Potter Laboratory Building | 12.0 m | 11.7 m | 11.8 m | 88 % |
| Classroom Office Building | 12.0 m | 14.2 m | 14.3 m | 95 % |
| Edward D. Anderson Building | 12.0 m | outside the lidar tiles we have |  | 2 % |
| Gene Stratton Porter Hall | 12.0 m | 8.5 m | 8.6 m | 96 % |
| Purdue University Police | 12.0 m | 7.0 m | 7.2 m | 99 % |
| University Services | 12.0 m | outside the lidar tiles we have |  | 0 % |
| Nils K. Nelson Bioscience Innovation Buildin | 16.0 m | built after the 2018 survey |  | 0 % |
| Calumet Hall | 10.2 m | built after the 2018 survey |  | 0 % |
| Millard E. Gyte Science Building | 8.0 m | 8.3 m | 11.6 m | 87 % |
| Gyte Annex | 8.0 m | 5.3 m | 5.5 m | 94 % |

10 of 17 buildings measured. Guessed height minus lidar: median +0.0 m, mean absolute 1.9 m, worst +5.0 m.

## What would raise the accuracy most, in order

1. The on-foot survey of the route: real curbs, ramps, lips, doors (issue #14).
2. Lidar tiles for the north and south ends, so the last five old buildings are checked.
3. Our own photos of building fronts (the only fronts we may use).
4. Walkways, roads and lawns as their own surfaces, so the scene reads at eye level.
5. The real slopes, once the physics engine handles a height map or the ground is built from sloped pieces.
