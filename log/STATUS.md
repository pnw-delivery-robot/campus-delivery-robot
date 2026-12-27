# Status

_Rewritten to be true right now. Last update: 2026-12-27 (creeping home by hand at 0.2 m/s with a dead LiDAR, a button held: tests only, `docs/drive-by-hand.md`); the same day (routing is on the Raspberry Pi, the Jetson runs only the AI); the same day or before (every live page gives the new cart's size, weight, wheels, casters and brakes); 2026-12-26 (a position for the cart and Nav2 steering round things, both simulation only); the same day (driving by hand with one checked gamepad, Start after a silent sensor, an inch mode for doors, a log that says why the cart stopped: tests only, no real pad or hardware, `docs/drive-by-hand.md`, `docs/cart-log.md`); the same day (tenth CAD round closed: rubber rear casters and an empty-cart limit of 23.0 kg, D-032; 22.51 kg on paper; every check that depends on the weight run again: two are below their aim, tipping forward with badly placed cargo at 1.12 times the brakes, aim 1.5, and two brakes holding 1.86 times what a 1:12 ramp needs, aim 2; one command for all checks, `tools/check_cart.py`; one page on the whole cart, `docs/cart-explained.md`; drawing and sums only, `docs/reports/2026-12-26-cad-round-10/`); the same day (the safety monitor also refuses turns into something close and stops when `/odom` goes silent; logic tests only); the same day (people on campus from a class timetable, simulation only); the same day (one route length, 325.5 m, on every live page); the same day (the docs describe the current two-wheel design; older plans marked replaced or removed); before that, 2026-12-25 (campus round 5, cloud: streets, drives and car parks on the kerbs the 2023 photo shows, 0.9 of 18.8 km of kerb still a guess under trees, missing sidewalks drawn, a check against Indiana's ramp, sidewalk and marking rules; every build check passes; rounds 4 and 5 run in Unity on a separate copy, 25 Dec: Report 0 errors, EditMode 124/0/1, CartCampus 3/3, CartDrive 2/4 known; still wrong: about 70 places a second look found, curb ramps, kerb steps, the graph in 13 pieces: LOG, `docs/reports/2026-12-25-streets-and-rules/`; campus round 4, cloud: side streets as fitted centre lines with one width a block, 594 pavement marks from the 2023 photo in MUTCD sizes, a door-to-door pavement check, a 105 m walk that was missing, posts out of doorways at Griffin and Porter; every build check passes; still open: faults on paths off the route: LOG); before that, 2026-12-24 (the goBILDA 5204 of D-030 is in the params, the CAD and the order list, held by two pillow blocks per wheel: a first layout that fits on paper, for the team to change in the CAD; no block chosen, the shaft's strength over bumps not known: BLOCKERS); the same day (D-031: CAD work makes a first version without waiting for approval, and the team reviews by working in the CAD file); the same day (the `cad-orchestrator` skill: a step-by-step CAD process for a swarm of agents, not run yet); the same day (Griffin's and Peregrine's walls stand where the plan has them, 0.75 m inside the roofs' drip line, with real windows; flickering faces and roof seams fixed over the campus with a new check; run in Unity on a separate copy: Report clean, EditMode 124/0/1, CartCampus 3/3, CartDrive 2/4 known, timing 3/3; round 2 run in Unity the same way with the same results: stray roof edges at Griffin, scraps of lawn at doors paved, the garage's lower levels marked and parked in; round 3 run in Unity with the same results: no strips of sky in Peregrine's stair halls, Nelson's west door, dark car windows, the garage's middle ramps; still open: Nelson's inner glass fronts over the doors, holes by stairs in five buildings; also 2026-12-24, merged from main: the decision logger, D-028: reads the team Discord daily; also 2026-12-23, merged from main: the real cart's open unknowns: controller timeout, E-stop gaps, campus permission; design notes only, nothing tested on hardware; before that, 23 Dec evening: 3697adc run in Unity on a separate copy, Report clean, EditMode 123/0/1, CartCampus 3/3, CartDrive 2/4 known, timing 3/3; three faults it showed are fixed, with Gyte's low blocks, Porter's canopy walls and the garage towers, in the cloud, not in Unity yet; before that, later on 23 Dec, in the cloud: nothing floats over Griffin and Peregrine, Peregrine's three stair bays, raised ground out of six drives, every Python check passes; before that: ground collider per building; Street View pass 3; interiors round 5 with Purdue room data, private; all loaded into the project: Report clean, EditMode 123/0/1, CartCampus 3/3, CartDrive 2/4 known, timing 3/3, bridge 63; the `campus-orchestrator` skill; see LOG. Before that: 2026-12-22 evening (this round loaded into the project, every check and Unity test run: see LOG; before that: second pass on outer doors against the re-laid plans: Powers 4, Services 2, SULB 1 moved onto the swings, Griffin's wing west door doubled, Peregrine's end porches kept on recorded Street View; every build check, EditMode 123/0/1, CartCampusTests 3/3, scratch build; before that 2026-12-21 late: outer doors set from the floor plans' door swings at Peregrine, Griffin, Gyte and SULB, Nelson's private plan found turned 180 degrees, an upper-floor door between two buildings opens through both: every build check, EditMode 123/0/1, PlayMode CartCampusTests 3/3, scratch build; before that 2026-12-21: the 19 Dec fixes loaded into the project: Report clean, EditMode 123/0/1, PlayMode 8 of 10 with the two known failures; before that 2026-12-19 night: a landmark's joined blocks open into each other, seen and collided: a generic join rule in `landmark_kit.py`, landmarks layer 25 s, no hole seen from outside, all build checks pass; before that 2026-12-19 evening: a landmark's collision is the hollow outer envelope of its blocks; before that 2026-12-19 later: trees on paving checked on the 2023 photo: 12 dropped, 39 moved onto their lawn, a check for it; the service yard, Services' south lawn and walks, two car-park lamps, house end walls; before that outer doors a landmark wall blocked, fixed at COB, Griffin, Peregrine, Potter and Powers, and checked by the landmarks check; before that 2026-12-18: campus round 2: doors, ground, paint, landmarks, life, the 171st walk on its sidewalk, no lawn inside buildings; final combined check: every build check, Unity EditMode 120/0/4 and 123/0/1 with the private interiors, PlayMode 8 of 10 with the two known failures; before that campus speed: GPU Resident Drawer, interiors drawn near the camera only, smaller look GLBs, a render budget test; before that Unity's cart drives on physical running gear: motors on the torque line, tyre friction, swivel casters; cart PlayMode tests); before that 2026-12-17 (the campus one to one: landmarks, doors, life, ground; private interiors D-027); before that 2026-12-10 late (the Gazebo simulator removed from `main`, D-024: it lives only at the tag `gazebo-final`; the campus tools read `build_all.py`'s `build/campus/`; before that: CI runs no Gazebo test, D-023; streets, kerbs and curb ramps: flush street edges drawn as lawn grades, lidar-gap streets filled, 170th 6 m, the Founders ramp carve fixed, the main walk's planting strip at road level, `docs/reports/2026-12-10-kerbs/`; before that: building outlines moved onto the 2018 lidar roofs, option 1 of issue #50, Jih's call; doors and indoor ways moved with them, route unchanged, D-021; Unity is the simulator and the source of truth, Gazebo finalized at the tag `gazebo-final` and the branch `gazebo-archived` (D-022); every pull request merged and every other branch deleted, unfinished work kept as `archive/*` tags; all 10 Dec campus fixes in main; walks by the walls the building outlines moved onto: walk ends in doorways onto the walls' faces, Powers' demolished corridor wing out of its outline, its east lean-to roof built, the Calumet Hall site patch on the 2023 lot's kerbs; roof heights re-measured inside the moved building outlines, none changed by more than 0.3 m; the fronts of 11 more buildings looked at in Street View and set, 16 of 17 right in kind; building outlines moved onto the 2018 lidar roofs, option 1 of issue #50, Jih's call; doors and indoor ways moved with them, route unchanged, D-021; Unity is the simulator and the source of truth, Gazebo finalized at the tag `gazebo-final` and the branch `gazebo-archived` (D-022); every pull request merged and every other branch deleted, unfinished work kept as `archive/*` tags; all 10 Dec campus fixes in main) by Claude, with Jih._

> **Since 10 Dec 2026 Unity is the simulator and the source of truth (D-022); Gazebo is finalized and removed from `main` (D-024).**
> Everything below marked "working in simulation" or "in sim" is a Gazebo result at the tag `gazebo-final`
> (`0449e7f`, also the branch `gazebo-archived`), not reproduced in Unity; since D-024 its files and tests are only there. `worlds_src/`, the
> campus generator, `params/cart.yaml`, the CAD and the real cart's ROS 2 code stay: Unity is built from them.
> Unfinished work is kept as tags: `archive/feat/furnish-the-main-walk-by-rule`, `archive/feat/campus-photo-15cm`,
> `archive/feat/localization`, `archive/spike/one-centre-caster`.

## Per deliverable

| Deliverable | State |
| --- | --- |
| Cart design v2 (bare bones, D-013 to D-015) | working in simulation and CAD: two computers (Raspberry Pi 5 drives, Jetson does the AI), 12 V 20 Ah battery checked by a power budget, parts placed by a search, LiDAR at 0.30 m, two headlights (`docs/reports/2026-12-03-iteration/`); since 24 Dec the goBILDA 5204 motor (D-030), since 26 Dec 22.51 kg on paper with rubber casters, limit 23.0 (D-032, `docs/reports/2026-12-26-cad-round-10/`), since 25 Dec 0.760 m long with two anti-tip wheels in front and the frame 30 mm forward on the axle (provisional, `docs/reports/2026-12-25-anti-tip-s30/`), with the mounts and brakes drawn, two pillow blocks per wheel, 192 mm goBILDA wheels, limited to 0.60 m/s (all provisional; `docs/reports/2026-12-24-motor-5204/`); whole cart checked in simulation (`docs/reports/2026-12-24-whole-cart-check/`): a spring brake per wheel is drawn so that the E-stop holds on a ramp, not proven; a relay that clamps the brakes when the Raspberry Pi hangs and a sensor per brake coil are in the wiring draft, their program in `cart_base/`, since 25 Dec with a check for runaway motors and brakes that do not hold, is not connected and never ran on hardware; owners' review open; nothing on hardware |
| params → Gazebo model | removed from `main` (D-024), at `gazebo-final` (history): two driven wheels, two swivel casters, tip check in the generator; the Unity cart is `cart.json` from the params, checked by `build_all.py` and the `unity_bridge` tests |
| Manual driving | working in tests with a faked gamepad, also under real ROS 2: gamepad over keyboard over autonomy through one mux and the safety monitor; since 25 Dec a pad that dies, goes out of range or freezes stops the cart (told to stop within 0.34 s, simulation only), nothing restarts by itself, autonomy waits for a resume, and an inch mode passes doors (`docs/drive-by-hand.md`); since 27 Dec a person can creep a cart with a dead LiDAR home at 0.2 m/s with a button held (Jih's choice; they are the lookout); since 26 Dec only the one pad that `tools/check_pad.py` checked can drive, and after a sensor went silent autonomy waits for Start (or `R`); the pad is Jih's Flydigi Vader 5 Pro; no real gamepad, radio or cart tried |
| The cart's log | working in tests: `ros2 bag record` on small topics without pictures or LiDAR, about 75 MB an hour, 2 GB kept, `tools/read_log.py` prints why it stopped (`docs/cart-log.md`); not on the Pi or the cart |
| Sensors in sim | in progress: IMU, LiDAR (230° arc), a proposed forward 3D LiDAR (ideal model of the Unitree L2), colour camera, 2 × VL53L1X (two zones each), GPS fix (ideal RTK, nothing uses it yet) and two headlights work; LiDAR/ToF/OAK-D size from datasheets; depth, IMU noise not yet |
| Worlds | in progress: test track; PNW Hammond campus from OSM + 2023 aerial photo + public lidar: car surfaces at road level, lawns and walkways 0.15 m higher, 102 generated curb ramps, the car park beside the main walk read off the photo edge by edge (8 Dec, `docs/reports/2026-12-08-car-park-edge/`), 1,087 real trees, 12 walking people, day/dusk/night; since 8 Dec brick and concrete fronts on every wall; since 10 Dec brick, buff brick, lap siding and ribbed metal fronts of the kind seen for 16 of 17 buildings (Calumet Hall estimated; window rhythm, storeys, pitched roofs and entrances generic: `docs/reports/2026-12-10-building-heights-fronts/`), shaped tree crowns and a sky (looks only, `docs/reports/2026-12-08-campus-looks/`), Calumet Hall traced ±5 m, ramps and curbs not surveyed; since 3 Dec the Student Union's covered walkway (8 piers, benches, tables) and Gyte's open floor on 17 columns and its courtyard are built, from 2011 Street View counts and lidar outlines with estimated sizes (`docs/reports/2026-12-03-campus-buildings/`); also the walls, the loading dock and the bell tower on Peregrine Path (the route's own walk), the covered walk south of the Student Union and a stair at Gyte; 14 buildings are still solid blocks (Jih, 4 Dec: a correct outside shell is enough), though all but the Nils K. Nelson building and Calumet Hall have been looked at and written down; since 4 Dec the ground picture is repainted, car surfaces dark, walkways light, lawns green, looks only (`docs/reports/2026-12-04-clear-ground/`), which showed the route running along the edge of the sidewalk for 42 m at Calumet Hall; also since 4 Dec the car surfaces along the route are outlines traced from the 15 cm photo of 2023 instead of the 2018 lidar grid (edges +/- 0.5 m in the sun, the 2018 grid under shadow and off the route), and curbs are straight lines, not 0.5 m staircases (`docs/reports/2026-12-04-straight-roads/`); 99 curb ramps; the service drive west of the Student Union is drawn by hand from Jih's sketch (straight asphalt, the yellow walking lane painted on it, a concrete pad at the wall); every mapped walkway is drawn as one strip with straight parallel edges (width read off the photo where it shows), and three walkway lines were moved onto the real walks; since 9 Dec the lawn is its own surface, 1.5 cm above the walks, with rolling resistance on every wheel that stands on it (chosen numbers, not measured: `docs/reports/2026-12-09-grass/`): at the torque the motors sustain the cart makes half the distance on grass, and one side on the grass pulls it off the walk; since 10 Dec Ontario Avenue is a street (it was a lawn with road-level pits: the lidar cannot see a concrete street), and house roofs, driveways and bare soil next to the campus are no longer drawn as concrete patches (`house_blocks`; `docs/reports/2026-12-10-ground-survey/`); later on 10 Dec the street sidewalks OSM does not map (Ontario both sides, Woodmar west, Wicker east, 173rd north: 2.4 km, 1.1 to 1.5 m wide, read off the 2023 aerial +/- 0.3 m) are concrete, a road-level trench under the spruces north of the Classroom Office Building is lawn again, and the houses north of 170th Street east of Wicker are a house block (`docs/reports/2026-12-10-campus-surfaces/`); 172nd has no sidewalk, 171st south and 170th are unread under trees; also 10 Dec the concrete streets 171st, 172nd and Woodmar are drawn at their measured widths (9.3, 5.5 and 9.2 m, from the 2018 lidar curb step and the 2023 aerial; 171st 0.9 m south of OSM's line) instead of one 9.5 m default that was drawn 9 m (`docs/reports/2026-12-10-street-widths/`); Ontario Avenue too since late 10 Dec: 9.3 m curb to curb instead of 7 m, leaning with OSM's line, the built curbs within 0.1 m of the lidar's at the median (`docs/reports/2026-12-10-ontario-width/`); also 10 Dec the 18 m of lawn across 170th Street at the lidar's east edge is street, 6 m wide (the paving there echoes like concrete and the tiles end inside the margin where OSM is not drawn, `docs/reports/2026-12-10-170th-street-gap/`); later 10 Dec (`docs/reports/2026-12-10-kerbs/`) the lidar decides only within 2 m of its own points, which fills the ~10 m gaps in Wicker Avenue and 173rd Street and the car parks at the tiles' edges (+1,784 m2), 170th Street is 6 m along its whole length, the flush edges of 172nd and 170th Street are lawn graded down to the street instead of a 15 cm kerb (`ground.kerbs`, 4 edges, 242 m, lidar ~0 cm and Street View: no curb), the planting strip east of the main walk is lawn at road level so the step stands at the walk's edge as in the 2018 lidar (`ground.lawn_at_road_level`), and a walk's crossing no longer has its last metre raised, so the Founders Plaza ramp is on Woodmar's kerb line instead of 2.3 m into the road; also late 10 Dec the ragged paving and lawn islands the paint draws from the photo's outline were settled place by place (`docs/reports/2026-12-10-ragged-ground/`, simulation only): 94 places 1,360 m2 -> 81 places 1,018 m2, every place with a verdict; Woodmar's west sidewalk south of the jog was drawn 10 m west on the front lawns and now runs beside the street (piece corrected in place); 45 places handed over to the streets, walks and buildings work; 16 lawn islands in deep shadow (973 m2) cannot be read |
| ROS 2 launch + bridge | the Gazebo launch and bridge removed from `main` (D-024), at `gazebo-final` (history); `control.launch.py` (mux, teleop) stays for the real cart; no ROS 2 link to Unity yet |
| CAD (build123d) | working, concept v2: open frame, bucket, mast, casters, parts on the deck, and since 24 Dec real mounts for the sensors, the 5204 motors, the casters and the electronics (provisional, `docs/reports/2026-12-24-cad-sensor-mounts/review.md`), with files to cut and print; since 25 Dec two anti-tip wheels on flat arms and the bumper on a rail between them (provisional; since the ninth round nylon wheels rated 1,864 N standing); STEP, renders, sim meshes, automatic checks (every pair of parts since 24 Dec; since 26 Dec also cut files, build order, lists and the guide, `check_all.py`, and the whole cart with its wiring in `tools/check_cart.py`). Checked on the computer only, nothing made; to change it: `cad/CHANGE-IT.md`; to build it: `build.md` in that report |
| Routing interface (Andre) | in progress: interfaces verified; campus route graph generated from OSM (285 nodes, 678 edges, SULB → Calumet Hall 325.5 m on the map, not measured on foot; `tests/route_numbers_check.py` holds the pages to it); since 8 Dec the walkway lines on the route picture are fitted to the 2023 photo (19 straight walks within 0.2 m of the middle of their concrete, 17 of them were 0.3 to 1.7 m off; 32 points moved by at most 2 m, no id changed: `docs/reports/2026-12-08-walk-lines/`); the committed graph is checked against the built one in CI; 280 m of its links run through buildings the simulator has as solid blocks (Peregrine Path's indoor part north of the Student Union: `docs/reports/2026-12-08-path-and-grass/`; Lawshe Hall's west covered walk was opened on 8 Dec); unsurveyed on foot; since 9 Dec the 6 links that run through buildings (Peregrine Path indoors, 309 m, 12 edge ids) carry `indoor: true` and no route is planned over them, ids unchanged (`docs/reports/2026-12-09-indoor-links/`); also 9 Dec, after a Street View walk, two walks east of Gene Stratton Porter Hall moved 1.1 to 1.4 m onto their concrete, read off the 50 cm export of the 2023 aerial (`docs/reports/2026-12-09-east-walk-lines/`); since 10 Dec a link that goes in through one wall and out through another is indoor too (the walk through that hall's glass link, 613/614), and the two walks through the Classroom Office-Anderson link's doors are closed by a sourced list (`indoor_links`): 9 links, 412.6 m, 18 edge ids, ids and route unchanged (`docs/reports/2026-12-10-door-links/`); Powers' one-storey corridor wing, demolished with the Gyte Annex about 2020, is out of its outline since 10 Dec (late), so the walks meeting at its old end (node 55) and Peregrine Path from node 55 to node 56 are outdoors, with sources; since 10 Dec 78 more points across the campus moved 0.5 to 2 m onto the 50 cm photo (`tools/campus_walk_fit.py --wide`, `docs/reports/2026-12-10-campus-walk-lines/`): OSM's walk lines lie about 0.8 m west and 0.7 m north of the concrete campus-wide, 0.44 m left after the moves; also 10 Dec (round 3) 56 points the earlier rounds left out moved 0.5 to 2 m: the south street sidewalk fitted in straight pieces, walks under 1.4 m wide and under trees fitted on the photo's own light strip, and Peregrine Path's two points under the canopy read from each side of it (`tools/campus_walk_fit.py --split --profile`, `docs/reports/2026-12-10-walk-lines-round-3/`); lawn under lines 40 -> 34 m; route and indoor links unchanged; the OSM building outlines lay about 1.55 m west and 0.3 m north of the 2018 lidar roofs (7 buildings, `docs/reports/2026-12-10-building-offsets/`); since 10 Dec they are moved onto them (`building_moves`, Jih's call, 0.04 m left), the 47 walk points OSM put on their walls (doors) or inside them (Peregrine Path indoors) moved with them; ids, the 18 indoor edges and the route unchanged; then (10 Dec, late) the walks by the moved walls: walk ends in five doorways put on the walls' faces, one walk west of Griffin Hall 0.74 m onto its concrete, the Calumet Hall site patch redrawn on the 2023 lot's kerbs, Powers' east lean-to roof built: 0.0 m of walk line inside a building off indoor links (was 14.0), lawn under lines 34 -> 6.5 m, 8 indoor links, 418.1 m, 16 edge ids, ids and route unchanged (`docs/reports/2026-12-10-walks-by-walls/`) |
| Steering round things (`cart_navigation/`) | in progress, simulation only: the real Nav2 with the safety monitor of pull request 74, a simulated cart, lidar and people; not in Unity, never on hardware; final drives: 39 of 39 short ones reach the goal, long routes fail (12 of 15); needs a walk map that nothing makes yet (`docs/ideas/2026-12-26-nav2-steering.md`) |
| Where the cart is (`cart_navigation/position.py`) | in progress, simulation only: the 3D lidar laid onto a saved map, with wheels, gyro and GPS; within 0.5 m in 45 of 47 replays, the whole route 2 of 2, long pieces fail their line (18 of 21); 8 of 95 deliberate attacks still get it lost without saying so; nothing on the cart gives it `/odom`, `/imu`, `/gps` or a map yet (`docs/ideas/2026-12-26-position.md`) |
| Perception | in progress: since 24 Dec the safety monitor stops the cart when commands or any required sensor go silent, at a curb closer than 0.5 m, and for people walking in from the side (this last one needs `/odom`, which nothing publishes yet); since 26 Dec it also refuses a turn towards something close that the 2D LiDAR sees (not what is behind it, so not the posts right after a doorway) and stops when `/odom` was there and goes silent; nothing watches behind when it reverses (logic tests and made-up simulations only, not run under ROS 2 or on hardware); MVP runs in sim on the new cart (LiDAR tracks, ToF curbs, camera overlay, safety monitor); curbs stopped for and ramps passed (4/4, also with the camera node off); 10 of 14 kinds of campus furniture stopped for, with the proposed 3D LiDAR all 14 kinds including the bench and the picnic table (without it those two are driven under); two shapes seen on campus, a slab bench and a round pedestal table (sizes estimated), are stopped for either way, but without the 3D LiDAR the cart stops 0.3 to 0.4 m late for the table and passes 5 cm from its seat; false tracks explained (ground seen from ramps) and labelled; no camera detector, no depth, not on hardware |
| Evaluation harness | in progress: live-sim scoring vs ground truth (people, curbs); no rosbag input, no baselines |
| Repo / CI | in progress: 5 public repos pushed (pnw-delivery-robot), wiki 8 pages, copied from `docs/wiki/` by the `Wiki` job once its pull request is merged, 14 research-goal issues seeded; CI green on GitHub (params, gitleaks, CAD checks, the Unity campus export with its layer, walk-line, ground-look and looks checks, the Unity bridge tests, the ROS 2 teleop and mux checks); branch protection not set; since 10 Dec only `main` and `gazebo-archived` on GitHub (unfinished work as `archive/*` tags); no Gazebo test runs in CI since 10 Dec (D-023) |
| People on campus (`tools/campus_crowds/`) | in progress, simulation only, invented people: a class timetable walked by SUMO; the cart gets stuck on 0 of 60 trips in a class change (longest stand 52 s); the shape of a day fails against published counts; no real count yet, not in Unity yet (`docs/campus-crowds.md`) |
| Dev env | in progress: conda/RoboStack on Linux verified; Mac partly run (env, build and teleop start on Jih's Mac; Gazebo no longer needed (D-022)); Unity 6000.3.30f1 and the Unity CLI run on Jih's Mac (campus built, EditMode tests pass, 10 Dec); Windows, container not verified |
| Team goals | in progress: goals as GitHub issues + Discord `#goals` channel webhook (bot removed, D-006) |
| Ask the cart why it stopped (`tools/ask_cart/`) | working on a computer-only bench with pretend sensors: Claude 24 of 24, script without AI 24, monitor's first word 14 (`docs/ideas/2026-12-25-ros-mcp.md`); never near the real cart |
| Decision logger (`tools/decision_logger/`, D-028) | in progress: the first real read worked and Jih agreed with it; daily read on once this is on `main`; no approved decision has travelled to this log yet, and 5 of the 14 test chats are unreported |
| Code checks (`tools/quality/`) | working: CI fails on new lint, type, dead-code, copy and size findings; planted faults are found (26 Dec, LOG); the findings already on `main` are still there |
| Goal and overview docs | working: `docs/GOAL.md`, `docs/how-it-works.md`, `docs/ideas/` (25 Dec), `docs/current-design.md` and `docs/cart-explained.md` (26 Dec: the newest cart and perception, one set of numbers on every live page); links checked by script; five ideas tested or looked at with the template (`docs/ideas/README.md`) |
| Agent skills | working: 21 project skills (incl. `unity-campus`; `cad-orchestrator`, 24 Dec) + 27 vendored (`.claude/skills/VENDORED.md`); `sim-run`, `add-world`, `cad-to-sim`, `add-sensor`, `dev-env-doctor`, `campus-replica` describe Unity since D-022 |
| Robustness (domain randomization) | working: 200-run batch on the test track, turning test (spike 2026-12-01) (Gazebo, history at `gazebo-final`); since 25 Dec hundreds of imperfect carts in two other simulators, a frozen test, goal of under 5 % not met (`docs/reports/2026-12-25-failure-rate/`); none in Unity yet. It is testing: the cart's driving is not trained |

## Done (with proof)

- Unity's cart drives on wheels (18 Dec, `docs/unity/python-bridge.md`, "The drive since 18 Dec"): driven wheels on
  motors limited by the params' torque line and current limit, tyre friction, swivel casters, braking at the tyres;
  first model kept as a fallback. PlayMode, SIMULATION ONLY: curbs 6/6 (was 2/6), brake stops, 20 mm lip, grass,
  route pass; slow-caster lip stall (7 of 13 cells agree with Gazebo) and tipping beyond the hand limit still fail,
  so the Gazebo tests stay the evidence for those. EditMode 103 passed, 4 skipped; `unity_bridge` 63 passed
  (`log/LOG.md`, 18 Dec). Chosen numbers wait for Adrian, Ian and Hunter (BLOCKERS).
- The campus one to one (17 Dec, `docs/reports/2026-12-16-campus-one-to-one/`): a landmarks layer of 15 hand-modelled
  buildings, the bell tower, lamps, signs, houses, car parks and 173rd's signals; 102 entrance doors that open; life
  (people, traffic, parked cars, daylight); ground fixes and paint. Proof: every `build_all.py` check, Unity
  `Report` clean, EditMode 103 passed 0 failed 4 skipped, screenshots (`log/LOG.md`, 17 Dec). Simulation only.
- Optional, private interiors layer in the Unity package (D-026, D-027, 17 Dec): loaded last when a team member
  copies `campus_interiors*` into `Campus/`, see-through glass, glowing ceiling lights, interior doors; nothing
  changes without it. No interior data in this repo (`.gitignore`, `tests/unity_export_check.py --private-only`).
  Proof: scratch Unity run, EditMode 107 (103 passed, 4 skipped without; 106 passed, 1 skipped with a synthetic
  room), `Report` clean both ways (`log/LOG.md`, 17 Dec). Simulation only.
- The Gazebo simulator removed from `main` (D-024, 10 Dec): `cart_gazebo/`, the Gazebo launches, world and model
  writers, 15 Gazebo tests, Gazebo in `environment.yml` and three skills; all at the tag `gazebo-final`. The campus
  tools and checks read `build_all.py`'s work folder (`build/campus/`). Scratch build: every `build_all.py` layer
  check, walk-lines, ground-look, buildings and looks checks and `unity_bridge` tests pass; committed graph and map
  unchanged. `colcon build` and the teleop checks: not run on this Mac (no ROS 2), left to CI's `ros` job.
- Streets, kerbs and curb ramps (10 Dec, simulation inputs only): 4 flush street edges drawn as lawn grades, the
  lidar-gap streets and car parks filled, 170th Street 6 m, the Founders Plaza ramp back on its kerb, the main
  walk's planting strip at road level; curb ramps 101 -> 102 (22 moved, 2 gone, 3 new, each explained), route
  356.2 m on the same edges, committed graph unchanged; every `build_all.py` layer check, ground-look (road-level
  green 0.8 % of the route picture, limit 1 %: the planting strip) and walk-line checks pass. The flared ramp at
  the main walk's south end is not done (why: the report): `docs/reports/2026-12-10-kerbs/`
- Roof heights and fronts (10 Dec, simulation inputs and looks only): every building's roof re-measured inside
  the moved outlines from the 2018 lidar (median, quartiles, cover): none changed by more than 0.3 m, the garage
  10.2 -> 10.1 m, Anderson left as an estimate (3 % of its roof seen); the fronts of 11 buildings looked at in
  Street View (captured 2011-07 to 2024-05) and set to five new Blender-baked kinds or `windows: none`, 16 of 17
  right in kind; buildings and looks checks, every `build_all.py` layer check, `unity_bridge` 63 passed, Unity
  BuildAll, Report (no errors), EditMode 44/44: `docs/reports/2026-12-10-building-heights-fronts/`
- Building outlines moved onto the 2018 lidar roofs (10 Dec, simulation inputs only): the 7 measurable OSM
  buildings now read +0.04 m east, -0.03 m north of their roofs (were +1.55, -0.30); route 356.2 m with the same
  waypoints, graph ids and 18 indoor edges unchanged; walk-line, building, ground-look and looks checks and every
  Unity layer check pass (export 57/57): `docs/reports/2026-12-10-building-offsets/` (section "Moved")
- The campus inside Unity, SIMULATION ONLY: built on Jih's Mac through the Unity CLI (Unity 6000.3.30f1, no menu
  clicking); compiles, all three look layers load, 76 doors with controllers, both NavMeshes baked, anchors 1:1
  (X east, Z north), cart and walk-around camera in the scene; `CampusBatch.Report` no errors; EditMode tests
  44/44; three screenshots. Play mode and the Python link not run yet: `docs/reports/2026-12-10-unity-first-run/`
- Grass tufts along the lawn edges read as grass in Unity, SIMULATION ONLY, looks only: single-sided cards lit like
  the lawn (the double-sided ones were lit from below on their back faces), turned along the edge (the old turn
  stood 29 % of blade bases on the concrete, now 0), 2,201 strips over 2,095 of the 2,137 m of lawn edge near the
  route; ground check 30/30, Unity report clean, EditMode 44/44: `docs/reports/2026-12-10-unity-tufts/`
- ROS 2 smoke test passes headless, including `/tof/left`, `/tof/right` (0.36–0.41 m on flat ground)
- Nav2 Route Server on Jazzy: `/route_server/DynamicEdgesScorer/adjust_edges`, `/compute_route`,
  `/compute_and_track_route` confirmed (routing-interface skill)
- foxglove_bridge runs on port 8765

- Domain randomization, 200 flawed carts: 93 % finish the test track; full-width steps ≥ 30 mm are the weak
  point (77 %): `docs/spikes/2026-12-01-domain-randomization/`
- Campus world + route graph from OSM; SULB → Calumet Hall is 325.5 m of walkway (276 m on the first map, 1 Dec), no street crossing:
  `docs/img/pnw_hammond_map.png`

- Perception MVP, SIMULATION ONLY: 97 % of people within 3 m tracked, 0 false tracks, 0 collisions on the
  campus route; position error 12.5 cm (target 10); ToF warns only 0.17–0.29 m ahead:
  `docs/reports/2026-12-02-perception-mvp/`

- Grass holds the cart back, SIMULATION ONLY, chosen numbers: 5.91 m on the walk, 2.92 m on the lawn in 10 s at
  2.26 N.m a wheel; gets on and gets back; with the default 4.59 N.m cap it does not slow. Route drive by pure
  pursuit: 414.8 s, 0 m on lawn, at most 0.32 m from its line; curbs 6/6: `docs/reports/2026-12-09-grass/`
- Campus looks, SIMULATION ONLY, looks only: a brick or concrete front with windows on every wall, 6 door bays,
  shaped tree crowns, a sky; collisions, heights and trunks unchanged; curbs 6/6, route drive 420.2 s, covered walkway 4/4, about 4 % slower:
  `docs/reports/2026-12-08-campus-looks/`
- Car surfaces along the route follow the asphalt on the 2023 photo, SIMULATION ONLY: the diagonal drive's curbs are
  straight within 0.07 m rms; curbs 6/6, route drive 427.6 s, drop test without the camera 4/4, covered walkway 4/4:
  `docs/reports/2026-12-04-straight-roads/`
- Campus ground reads as road, walkway and lawn, SIMULATION ONLY, looks only: road level dark in 98 % of samples on the
  route picture, lawn 100 % green, route on painted walkway for 85.6 % of its raised length; ground meshes unchanged,
  curbs 6/6: `docs/reports/2026-12-04-clear-ground/`
- Campus ground levels, SIMULATION ONLY: curbs stop the cart from four directions and ramps let it up
  (6/6), SULB → Calumet Hall reached with three drive crossings (360 m, 407 s):
  `docs/reports/2026-12-02-campus-levels/`

- Bought parts listed with sizes (`params/components.yaml`) and placed in the CAD (`cart_inside`); placement
  checked on paper: tray layout fits, LiDAR and camera poses pass; ToF is now the VL53L1X at its new pose:
  `docs/reports/2026-12-02-placement/`
- Buying order: plan v4 (D-017), `docs/budget-plan-2026-12.md`
- Campus looked at in Street View (Jul 2011 inside, walkways included; 2024 on the streets): `worlds_src/street_view/` (eight files, two passes) and `worlds_src/pnw_hammond_street_survey.yaml`

- Roadmap with gates and a to-do list per team: `docs/roadmap.md` (live copy: the Roadmap issue)

- Campus accuracy checked against lidar (10 of 17 buildings; heights now measured): `docs/campus-accuracy.md`
- Architecture, layer by layer, with what is missing: `docs/architecture.md`

- Base and motors for the bare-bones cart, SIMULATION ONLY plus hand numbers: two driven
  wheels and casters turn as commanded, skid steer does not; the goBILDA 71.2:1
  carries the ramp at 14 % of stall: `docs/reports/2026-12-02-base-sizing/` (128 runs, before D-030; the 5204 chosen since
  has the same published torque, speed and stall current)
- Decision D-013 and the v2 design with sources: `docs/design-v2.md`; buying list $2,849.26

- Cart v2 rebuilt, SIMULATION ONLY (`docs/reports/2026-12-02-cart-v2/`): turns at 100 % of the commanded rate;
  30 mm obstacle track passed at 0.6 m/s; no caster lift braking at 2.5 m/s² down a 1:12 ramp with 5 kg at
  the bucket rim; campus curbs 6/6; curb sensing 4/4 (stops 0.40 m before the edge); SULB → Calumet Hall
  reached at the params torque, 358 m in 428 s; manual takeover by (faked) gamepad and hand-back
- CAD v2, the drawing of 2 December, replaced since (today 760 × 554 × 868 mm, `docs/cart-explained.md`): `cad/checks.json` all pass (645 × 540 × 851 mm, clearance 70 mm, bucket 30 L); renders in `cad/renders/`

- Iteration D-015, SIMULATION ONLY and estimates (`docs/reports/2026-12-03-iteration/`): curb stops 4/4 with
  the camera node off; battery worst case 23.3 A of 30 A, about 5 h of driving (estimate); placement search
  applied (16.4 kg, 62 % on the driven wheels, tip limit 5.1 m/s²); 10 of 14 furniture kinds stopped for at
  about 1.3 m; all 107 false-track samples fall on curb ramps; night comparison of three headlight aims;
  `/gps/fix` agrees with odometry over 1.5 m; buying list plan v3 $3,057.25

- Forward 3D LiDAR proposal, SIMULATION ONLY (`docs/reports/2026-12-04-front-3d-lidar/`): 14 of 14 furniture
  kinds stopped for at 1.27 to 1.39 m; curb stops 4/4 with the camera node off; campus route not slowed;
  11 new unit tests
- Lip sweep, SIMULATION ONLY (`docs/reports/2026-12-04-lip-margin/`): 291 runs; the drive test now requires
  the cart to stay on the track

## In progress

- Research goals for Adrian, Ian, Hunter, Electrical, route survey: `goals/research_goals.yaml` → GitHub issues
- GitHub: branch protection and the org Project board (repos, wiki, issues and CI are done)

## Missing / not started

- **Localisation**: no SLAM, no odometry fusion on the cart. Nav2's settings and its route feeder are in `cart_navigation/` since 26 Dec, simulation only; so is a position from the 3D lidar on a saved map, wheels and GPS (`map -> odom`), but nothing publishes its inputs yet. Simulated drives used Gazebo's true position; in Unity, Python is given the true position

- Datasheet pass for OAK-D Lite stereo/FOV, JSN-SR04T, BNO085 noise (`docs/sensors.md` lists the gaps)
- Surveyed SULB → Calumet Hall data (doors, lips, ramps, curb cuts), pedestrians, Nav2 + SLAM bringup
- Perception: camera detector (RF-DETR) untested, no stereo depth, no real data
- Dev container; Mac/Windows verification

## Broken / known issues

- **Street edges with no curb are lawn grades, 3.5 m long** (`ground.kerbs`, 10 Dec): 170th Street's verges really
  lie 5 to 25 cm below the street, which the model cannot draw. The grades and the planting strip at road level
  beside the main walk have no turf, so no lawn drag. The main walk's south-end ramp is not modelled (BLOCKERS).
- **The campus frame mixes two datums**: OSM's walk lines (WGS 84) were 0.83 m west, 0.70 m north of the 2023
  photo, which equals the NAD83(2011) to WGS 84 difference here; the photo, the lidar and now the building
  outlines (moved onto the lidar on 10 Dec, `docs/reports/2026-12-10-building-offsets/`) are NAD83. Which one the
  frame claims matters for GPS and RTK (BLOCKERS).
- **A ground surface's friction does nothing in the finalized Gazebo build** (DART 6.19.5, gz-physics 7.5.0): only the
  wheels' own friction counts. No wet or icy patch can be made by giving the ground less grip, and grass has no
  grip loss (`docs/reports/2026-12-09-grass/`).
- **The simulated motors have a flat torque cap**; the real ones lose torque with speed. With the default cap the
  cart does not slow on the lawn (BLOCKERS).
- **Without the proposed 3D LiDAR the cart drives under a bench seat or a picnic-table seat** (simulation): the
  2D LiDAR sees one slice 0.30 m up. With a forward 3D LiDAR modelled on the Unitree L2 all 14 furniture kinds
  are stopped for (`docs/reports/2026-12-04-front-3d-lidar/`). The part is approved (D-017, plan v4 $3,650.05) but not ordered, and
  its driver is unverified on Jazzy and on a Raspberry Pi.
- **A lip that one caster meets alone stops the cart below a certain speed** (simulation, 291 runs,
  `docs/reports/2026-12-04-lip-margin/`): 13 mm passes at any speed, 20 mm needs 0.5 m/s, 25 mm needs 0.6,
  30 mm needs 0.85. The driven wheels are not the limit, and no wheel, torque or gearing change helps. The
  30 mm test at 0.6 m/s flips with half a kilogram. Decided (D-017): two casters stay until the lips are measured (issue #25 open). CI requires 20 mm.
- Perception on the new cart (simulation, first 240 s of the route): the false tracks are ground seen from
  curb ramps (labelled "possible_ground", not dropped); median position error 0.15 m against the 0.10 m target,
  cause not established.
- Nothing looks behind the cart: 230° LiDAR arc, no rear camera, and the tail swings in a turn on the spot.
- RTK corrections need a phone hotspot or a spare phone with the data SIM of plan v3 (or our own base station:
  `docs/design-v2.md`); nothing is bought or tried.
- Older reports (perception MVP, campus levels, placement, domain randomization, rocker differential) were made
  with an earlier cart that D-013 replaced, and say so at the top; `docs/reports/2026-12-02-cart-v2/` and
  `docs/reports/2026-12-03-iteration/` describe the current one.

- Curb sensing (two-zone VL53L1X) and 2.5 m/s² safety braking exist only in simulation; drops under about
  6 cm are not flagged by design. See `docs/reports/2026-12-02-placement/`.

- Gazebo (history): `/joint_states` publishes every physics step (~1000 Hz); the rate setting is ignored by gz-sim 8.10
- Gazebo (history): the camera reaches ~8.5 Hz of 15 Hz with software rendering on 2 CPU cores (smoke test passes it at ≥ 50 % with a WARN)
- Gazebo (history): `gz sim` and `parameter_bridge` exit with errors on shutdown (signal); harmless

## Blocked

- Real walkway world and route graph: route survey (RG-R1)
- Real geometry: the newest drawing (pull request 73) is not ready to build; bench tests of the motor shaft and the brake come first (RG-A3)

## Next up

00. Unity, the simulator of record since D-022 (D-019, D-020): the campus is built in four checked layers (truth, ground, buildings with 76 doors, props
    with parked cars) by `tools/unity_look/build_all.py`, and since 10 Dec built inside Unity on Jih's Mac
    (scene, report, 44/44 EditMode tests: `docs/reports/2026-12-10-unity-first-run/`). Next: Play mode (people,
    doors, the cart), the Python ML-Agents link, the 1 km2 road plane in the cart's NavMesh (the grass tufts read as
    grass since 10 Dec: `docs/reports/2026-12-10-unity-tufts/`).
00b. Unity (D-019): the campus exports at 1:1 with hollow buildings and passes its check in Python; the package,
    project and ML-Agents bridge are written and never run in Unity. Next: Jih opens it on the Mac
    (`docs/unity/README.md`, First run), the licence question to Dr. Ni, then the LiDARs on `RaycastCommand`.

0. Jih: hand the ready lines of the order list to the school (11 lines, $2,184.05, `docs/order-plan-v4.csv`);
   each team names a product for its 31 waiting lines ($1,236); owners review D-013 to D-017 (Adrian:
   kinematics and mass; Ian, Hunter: motor, wheel, caster; Samudra, JacJac: battery and fuses)
0a. Jih with Dr. Ni: ask Purdue for permission to run the cart on campus (request form, at least 30 days before use; `log/BLOCKERS.md`)
0b. Jih: route survey (was planned for 2026-12-04, no results in issue #14 yet) with `docs/survey/README.md` (41 must-have rows, about an hour)
1. (parked; to be redone in Unity, D-022; the unfinished work is the tag `archive/feat/localization`; Unity has no IMU, GPS or ROS 2 link yet) Localisation in simulation: `robot_localization` on `/gps/fix`, `/imu` and `/odom`, then Nav2's GPS tutorial
   (the largest software gap; normal navigation only, Andre's rerouting untouched)
1b. (parked; to be redone in Unity, D-022) Perception: the position error; the full route, dusk and night
1c. (parked; to be redone in Unity, D-022; the measured data carries over; unfinished work: tags `archive/feat/furnish-the-main-walk-by-rule`, `archive/feat/campus-photo-15cm`) Campus: furnishing by rule along the route, parked cars, people who walk the paths (`docs/campus-game-techniques.md`);
    a 15 cm photo of the whole campus (Jih said yes to the download; it needs his desktop app connected)
2. Walk the route with a ruler: every lip over 10 mm (issue #14)
3. Branch protection on main; org Project board
4. Jih: Discord `#goals` channel + GitHub webhook (instructions in the wiki, How We Work)
5. Datasheet pass for the remaining sensors, then OAK-D Lite stereo depth in sim
6. Dev container; verify the Mac and Windows setups
