# Decisions

## D-001 · 2026-12-01 · Six-wheel rocker-bogie, all six driven
**Replaced by D-013: the cart has two driven wheels and two casters.** Kept as a record.
Chose: rocker-bogie, 6 × Pololu 37D 50:1, 150 mm wheels. Extra motor cost spread across teams.
Rejected: double wishbone (Adrian's proposal option B); 4 driven + 2 idlers (not enough thrust on ramps).
Why: online and commercial practice for sidewalk robots; no prior design work to lose.

## D-002 · 2026-12-01 · Differential modelled as a spring coupler on DART
**No longer applies (D-013): there is no differential.** Kept as a record.
Chose: `rocker_differential.py`, k = 3000 N·m/rad, c = 20.
Rejected: `<mimic>` on DART (refused by the engine), `<mimic>` on Bullet (stalls at bumps), no differential.
Why: see docs/spikes/2026-12-01-rocker-differential.md. Revisit when DART in gz-physics supports mimic.

## D-003 · 2026-12-01 · Stack
ROS 2 Jazzy + Gazebo Harmonic, Ubuntu 24.04 / JetPack 7.2. RF-DETR Nano detector (Apache-2.0).
Public repo, Apache-2.0, under a GitHub org.

## D-004 · 2026-12-01 · Secrets live in Discord, never in git
Private resources channel in the team Discord holds env files and webhooks. `.env.example` in git.

## D-005 · 2026-12-01 · Suspension stops at rocker ±10°, bogie ±15° (for now)
**No longer applies (D-013): there is no suspension.** Kept as a record.
Chose: `rocker_limit_deg: 10`, `bogie_limit_deg: 15` in params, enforced in sim joint limits.
Rejected: ±25° / ±30° (the first guess): the CAD sweep (`cad/src/checks.py`) shows the inboard front and
rear motors entering the tray past these angles.
Why: sim limits must match a cart that can be built. Reopen when Adrian changes the tray, motor position or
arm lengths; a real rocker-bogie wants about ±20–25°.

## D-006 · 2026-12-01 · Team goals are GitHub issues, shown in a Discord channel; no bot
Chose: `goals/research_goals.yaml` seeds GitHub issues (labels, milestones) with a workflow; a `#goals`
Discord channel gets issue/PR activity through a GitHub webhook (Discord webhook URL + `/github`).
Rejected: the custom Discord goals bot (written and tested, then removed at Jih's request): one more
service to host, a token to protect, and a second place where goals live.
Why: one source of truth (GitHub), nothing to deploy, people still see updates in Discord.

## D-007 · 2026-12-01 · CAD toolchain: build123d via the text-to-cad `cad` CLI, plus vendored skills
Chose: `cad/src/*.py` in build123d, run with `cad` (earthtojake/text-to-cad, MIT); STEP for Onshape,
GLB meshes for Gazebo, renders and automatic checks. Vendored skill packs listed in
`.claude/skills/VENDORED.md` (MIT / Apache-2.0 only, no hooks). `cad` telemetry off.
Rejected: CadQuery directly (same kernel, fewer conveniences), Onshape as the source (not scriptable by
agents), flowful-ai skills (PolyForm licence), committing the third-party SolidWorks reference (licence,
and it has no part files).
Why: agents can edit and check the design in Claude Code; Adrian still gets STEP for Onshape.

## D-008 · 2026-12-01 · Repos: one core repo plus four small ones
Chose: `campus-delivery-robot` (params, CAD, sim, ROS 2 packages, log, wiki), `rerouting` (Andre),
`perception` (training/eval), `firmware` (Mechatronics/Electrical), `.github` (org profile, templates).
Rejected: splitting CAD and sim into separate repos (they share `params/cart.yaml`; splitting breaks the
single source of truth); one monorepo for everything (Jih asked for organized repos; heavy ML and
firmware toolchains don't belong in the sim workspace).
Why: each team gets its own space; the robot itself stays in one place.

## D-009 · 2026-12-01 · Domain randomization for testing, not GPU-parallel RL (for now)
Chose: randomized batches in Gazebo (`tools/dr_batch.py`, CPU-parallel) to find which flaws break the
design; synthetic perception data with randomized lighting/clutter later.
Rejected for now: Isaac Lab with thousands of parallel robots on a GPU. That trains learned controllers
(Disney's walking characters need one); our cart drives with classical control and Nav2.
Why: answers the design questions we have today. Reopen if we decide to learn a controller (e.g. curb
climbing or traction control) with Dr. Ni's GPUs.

## D-010 · 2026-12-02 · Campus ground: two flat levels as one collision mesh
Chose: car surfaces at road level (the ground plane), everything else 0.15 m higher, 1:12 ramps where a
walkway meets a car surface; the raised level, its curb faces, the ramps and nearby tree trunks are ONE
triangle mesh (`pnw_ground/meshes/collision.obj`, default FCL collision detector).
Rejected: a height map of the real relief (DART contacts wrong, see campus-sources.md); ~3,500 collision
boxes (correct, but 0.06x real time instead of 1.5x); the Bullet collision detector (the cart sinks 2.5 cm
into the ground plane and jitters by 1 cm on the mesh); raising walkways above the lawn (the lidar says they
are level, median difference 1 cm).
Why: curbs and ramps are what the cart and the ToF curb detector have to deal with; the 1 m of relief is not.
Cost: a mesh is a skin, so `tests/campus_curb_test.py` must pass after any change to the ground.

## D-011 · 2026-12-01 · Curb sensor, motors, battery, and a spending order (Jih)
**The motors and the 24 V battery are replaced by D-013, and the buying order by plan v4 (D-017).** The curb sensors stand.
Chose: (1) the curb sensors are 2 x Pololu VL53L1X, each read as two zones; the sim, the pose (0.25 m, 28 deg
down) and the curb detector follow (slope between two ground points; up to 1:12 either way is not a drop).
(2) 7 drive motors: six driven wheels and one spare. (3) The 24 V 20 Ah LiFePO4 battery; the 50 Ah is not
bought. (4) Buy in the order of `docs/budget-plan-2026-12.md`: step 1 is $3,025 of parts, steps 1 + 2 are
$3,634, under the $3,000-4,000 ceiling. No shipping or tax: parts are bought through the school
(added 2026-12-02; the first version of this record counted 8 % shipping). (5) Safety stops brake at 2.5 m/s2.
Rejected: keeping the TF-Luna model (not the part in the budget); raising the single-beam threshold (a ramp
still reads as a drop of look-ahead / 12); four driven wheels (the sim cannot turn even with six at rated
torque); the 50 Ah battery (about 10 cm too tall for the tray, 6 kg heavier, ramp thrust margin 34 % -> 11 %).
Why: the sim must model what is bought, and the sheet's $5,123 does not fit the ceiling.
Decided by Jih as co-lead on 2026-12-01 ("just make it happen", ceiling about $3,000-4,000); drafted by Claude.
To confirm with the owners: Adrian (battery bay, mass), Ian and Hunter (motors, braking), Samudra and JacJac
(battery, converters), each team for the lines moved to step 3.

## D-012 · 2026-12-02 · Frame and components first; a shell only if there is time (Jih)
Chose: the cart is an open aluminium-extrusion frame with the parts mounted on it. The printed shell (the
styled body in `cad/src/body.py`) is built only if everything else is done.
Rejected: designing around the shell first (it is the least necessary part and the most print time).
Why: one year, small budget; the frame carries everything that makes the cart drive.
Consequences, not yet done: the CAD and the sim still show the shelled body and place the LiDAR in a notch
of the tray and the camera behind a visor. They need frame brackets at the same poses, and the electronics
need a splash-proof box because nothing else keeps rain off them. `cart_inside` (shell off) is the closer
picture today. Shell research (RG-A4) drops to "if time".

## D-013 · 2026-12-02 · Bare-bones cart: two driven wheels, bought parts on USB, RTK GPS first (Jih)
Reverses D-001 (six-wheel rocker-bogie) and the 7 motors and 24 V battery of D-011; D-002 and D-005 no longer apply.
Chose: (1) two driven wheels in front and two swivel casters behind; no rocker-bogie, no differential.
(2) Motors: 2 x goBILDA 5203 Yellow Jacket 71.2:1 (12 V, 84 rpm, 9.2 N.m stall) plus one spare, on 200 mm
wheels; the battery therefore becomes 12 V. (3) The RoboClaw 2x30A goes on USB straight to the Jetson; no
Teensy and no micro-ROS in the drive or safety path. (4) The ZED-F9P RTK GPS moves into the first order.
(5) ROS 2 Jazzy stays, with stock packages (RoboClaw driver, LiDAR, camera, GPS, robot_localization, Nav2)
plus cart_perception and the rerouting package. (6) Removed: shell and lid, lid lock, LTE router, six
ultrasonics, rear camera, security hardware, custom PCB. Cargo is a bucket on an open frame.
Rejected: four-wheel skid steer with the 37D motors (0 % of the commanded turn even at 90 % of stall) or
with stronger motors (turns properly only at 90 % of stall); two 37D motors (58 % of stall on a 1:12 ramp;
the 100:1 stops there); casters in front (30 mm lip not crossed); a bought base (Scout Mini $4,500-5,000);
dropping ROS 2 (every bought part has a ROS 2 driver, and both papers' code is ROS 2).
Why: the six-wheel cart cannot turn, nothing connects ROS to motors, nothing localises the cart, and few
people are building. Fewer custom parts means fewer things only this team can fix.
Evidence: `docs/reports/2026-12-02-base-sizing/` (128 simulator runs, SIMULATION ONLY, plus hand numbers
from maker data), `docs/design-v2.md` (sources for the RoboClaw, Nav2 GPS, InCORS and JetPack claims).
Cost: a 30 mm lip from a standstill needs near-stall torque, and casters are poor on rough ground; top speed
about 0.85 m/s; the cart can tip forward under hard braking downhill (hand estimate, untested); an open
frame keeps no rain off; RTK corrections need internet and the LTE router is gone.
Not done yet: `params/cart.yaml`, the Gazebo model, the CAD, the placement check and the tests still
describe the six-wheel cart. Papers: nothing of the perception or rerouting work is removed.
Decided by Jih as co-lead on 2026-12-02 ("show me proof for each and we can change it ... lets re design
everything"); drafted by Claude. To confirm with the owners: Adrian (kinematics and mass, repo rule), Ian and
Hunter (motor, wheel, braking), Samudra and JacJac (12 V battery, fuses), Andre (GPS), the security team
(whether a paper or grant line needs the removed hardware).

## D-014 · 2026-12-02 · Cart v2 details settled while building the model; manual driving (Jih, Claude)
Jih's calls: (1) the cart must also be drivable by hand, with a gamepad or a keyboard; (2) the removed shell,
lock and security hardware stay out even if a presentation or proposal mentions them (the presentations
change); (3) "finish everything": rebuild the model, CAD and tests for D-013.
Chose, each for a measured reason (`docs/reports/2026-12-02-cart-v2/`, SIMULATION ONLY):
(a) 150 mm casters, not 125: with 125 mm the cart stops at the 30 mm one-sided lip of the obstacle track at
half of stall; with 150 mm it finishes. (b) The LiDAR low on the front of the deck (0.26 m, 230 deg clear),
not on a mast above the bucket: a mast looks over children, benches and bollards. Nothing looks behind.
(c) The two VL53L1X and the IMU on a USB-to-I2C bridge on the sensor shelf: their runs to the Jetson would be
over the 0.5 m I2C rule. (d) base_link under the middle of the drive axle, the point the cart turns about.
(e) One command mux (stock `twist_mux`): gamepad (stock `joy` + `teleop_twist_joy`) over keyboard
(`tools/wasd_teleop.py`) over autonomy, all through the safety monitor. (f) The what-if cart (stall torque,
low grip) is gone: every world uses the cart of `params/cart.yaml`.
Rejected: keeping the rear camera (D-013 removed it; revisit after the first drives); a sticky manual mode
(autonomy resumes 0.5 s after the pad goes quiet; revisit on hardware).
Not decided: the motor ratio stays 71.2:1; Claude's advice is to keep it for the first build and buy a pair
of 50.9:1 ($109.98) to swap in later. GPS corrections stay on INDOT's network over a hotspot; our own base
station is the offline option if the team wants it.
Kinematics and mass in `params/cart.yaml` changed: Adrian approves them at review (repo rule 2).


## D-015 · 2026-12-02 · Two computers, a named 12 V battery, LiDAR at 0.30 m, headlights, simulated GPS (Jih, Claude)
Jih's calls: (1) the Jetson does only the AI, another computer does the rest ("whats the best arquitecture?");
(2) a 12 V battery is fine "as long as the math check out"; (3) two lights for night; (4) find the best
spots for the parts; (5) GPS and a phone SIM in; (6) routing work stays at normal navigation (get from A to B,
go round things): Andre's rerouting is not touched.
Chose (`docs/reports/2026-12-03-iteration/`, SIMULATION ONLY where a simulator is involved):
(a) **Raspberry Pi 5 (4 GB) is the robot computer; the Jetson is the AI computer; one Ethernet cable.** The Pi
has the RoboClaw, LiDAR, GPS, IMU and curb sensors and runs the motor driver, mux, safety monitor, curb
detector, LiDAR tracker, localisation and Nav2. The Jetson has the camera and runs the camera detector, the
fusion and the rerouting AI. Rule: the cart drives and stops with the Jetson off. Checked: the curb-stop test
passes 4/4 with the camera node not running (`perception.launch.py ai:=false`). The same split is how Leo
Rover (Pi + Jetson add-on), TurtleBot 4 (Pi 4B, 4 GB) and the JPL Open Source Rover (Pi + RoboClaw) are built.
4 GB, not 8: the TurtleBot 4 does the same job on 4 GB, and the 8 GB board costs $130 to $175 in late 2026.
(b) The curb sensors and the IMU on the Pi's own I2C pins (runs 0.17 to 0.45 m). The USB-to-I2C bridge of
D-014 (c) is dropped.
(c) **Battery: 12 V 20 Ah LiFePO4 with a 30 A BMS** (reference product Bioenno BLF-1220A, 256 Wh, 2.4 kg,
$192.99). `tools/power_budget.py`: about 5.0 h driving on the flat, 4.4 h at night with the lights, 3.5 h
on ramps; worst case 23.3 A against 30 A; fuses 30 / 25 / 10 A. A pack with a 20 A BMS is too small.
(d) **LiDAR scan plane at 0.30 m** (was 0.26): at 0.26 m it saw the cart's own curb-sensor brackets and the
safety monitor held the cart still. 0.30 m is the lowest height clear of the cart. Returns inside the cart's
own footprint are also dropped in software.
(e) Parts placed by `tools/placement_search.py`: battery on the centre line just behind the axle, Pi beside
the LiDAR, Jetson and RoboClaw in the rear box (62 % of the weight on the driven wheels, tip limit
5.1 m/s² loaded down a 1:12 ramp).
(f) Two LED lights of about 3 W on the front top rail, aimed 5° down: at 15° down they light the ground and
legs only (night comparison, an uncalibrated renderer).
(g) A simulated GPS fix on `/gps/fix` (an ideal RTK fix at the antenna on the mast). Nothing uses it yet.
(h) A "possible ground" label on LiDAR tracks while the cart is tilted. It is a label: no track is dropped.
(i) Buying list: plan v3, $3,057.25 (`docs/budget-plan-2026-12.md`): + Pi 5 and its parts, + lights,
+ data SIM for GPS corrections over a hotspot, − USB-to-I2C bridge, battery named.
Rejected: everything on the Jetson (model work, reflashing and containers could then stop the wheels);
the Pi 5 with 8 GB (price); a 20 A-BMS battery (worst case 23.3 A); the LiDAR on a mast (D-014);
discarding tracks that look like ground (a leg seen from a ramp lands in the same band).
Cost, measured in this iteration: (1) the standard track test (30 mm lip at 0.6 m/s) now stops at the lip.
The cart is 2.5 kg lighter with this battery. At the simulator's torque cap (half of stall) it crosses 13 mm
at any speed, 20 mm from 0.5 m/s, 25 mm from 0.6 and 30 mm only at 0.85; the heavier cart of D-014 crossed
30 mm from 0.6. Putting 68 % of the weight on the driven wheels (the frame about 35 mm further forward on
the axle) brings 30 mm at 0.6 back and changes no other cell; not done, it is a kinematics change for one
cell of the table. At stall torque this cart crosses 30 mm from 0.3 m/s.
(2) **The 2D LiDAR does not see a bench or a picnic table
approached between the legs: the cart drove under the seat until the bucket hit.** Not solved: BLOCKERS, issue #23.
(3) Whether a Pi 5 carries Nav2 with a GPS position is not measured.
Kinematics and mass in `params/cart.yaml` changed (body mass and centre of mass, LiDAR height): Adrian
approves them at review (repo rule 2). Electrical (Samudra, JacJac) to confirm the battery and fuses.

## D-016 · 2026-12-02 · A forward 3D LiDAR is proposed; the lip problem is the casters; two corrections (Jih, Claude)
Jih asked how Starship-class robots sense, whether recent technology gives an alternative to their many
cameras, and, if not, to fix the bench and lip results; the work was split between three agents.
Found (sources in `docs/reports/2026-12-04-front-3d-lidar/` and the research notes in the PR): Starship uses
9 to 12 cameras with radar, ultrasonics and time-of-flight and no LiDAR; Serve, Avride, Ottonomy and Coco 2
use a 3D LiDAR with cameras. No operating robot relies on one 2D LiDAR. Camera-only needs fleet training
data this team does not have.
Chose, as a PROPOSAL (nothing bought, in no buying plan until Jih says so): **one Unitree 4D LiDAR L2 looking
forward from the camera's post at 0.80 m, on the Raspberry Pi**, next to the 2D LiDAR and the curb sensors,
which stay. Its cloud becomes a second clearance; the safety monitor takes the smaller of the two, and with
the sensor fitted the cart does not drive without a fresh 3D clearance. SIMULATION ONLY: all 14 furniture
kinds are stopped for at 1.27 to 1.39 m (the bench and the picnic table by the 3D sensor alone), curb stops
4/4 with the camera node off, the campus route is not slowed.
Cost: $419 to $477.80 plus about $15 for a USB-Ethernet adapter; about 10 W, so driving time 5.0 h → 3.9 h
(estimate); 0.5 kg at 0.80 m; nothing under 8 cm is reported unless it is a full-width step; the maker's driver
is verified only on ROS 2 Foxy, not on Jazzy or a Raspberry Pi. The model is an ideal sensor.
Rejected: a depth camera as the stop (the OAK-D Lite is passive, so blind at night, and sits on the Jetson;
an Orbbec Gemini 336L at $379 is the fallback if the L2 fails its bench checks); multizone time-of-flight
chips (about 1 to 3 m in mild light, less in sun); the Livox Mid-360 ($899 or more: all the money left).
Lips (`docs/reports/2026-12-04-lip-margin/`, 291 runs, SIMULATION ONLY): the driven wheels never stop the cart;
one caster meeting a lip alone does. Bigger drive wheels, bigger casters, more torque, grip, weight shift and
other gear ratios do not fix it. One caster on the centre line crosses 20 to 30 mm at 0.1 to 0.5 m/s but
drops the sideways tip angle from about 40° to 28° (hand number). Not decided: issue #25.
**Corrections to D-015:** (1) "At stall torque this cart crosses 30 mm from 0.3 m/s" is wrong. The cart was
turned by the bump and left the track; the test judged by distance only. `tests/drive_test.py` now requires
the cart to stay on the track and reach the landing. (2) "Putting 68 % of the weight on the driven wheels
brings 30 mm at 0.6 back" was one run; the sweep finds no such effect at 0.3 or 0.5 m/s.
Price found: the OAK-D Lite is $269 since July 2026, not the sheet's $169.
Kinematics and mass in `params/cart.yaml` changed again (body mass, centre of mass, battery 3 cm further back):
Adrian approves them at review (repo rule 2).

## D-017 · 2026-12-02 · Buy the forward 3D LiDAR (plan v4); keep two casters until the lips are measured (Jih)
Jih said yes to both recommendations of D-016.
(1) **Plan v4, $3,650.05, is the approved order**: plan v3 plus the Unitree 4D LiDAR L2 ($477.80 in stock at
RobotShop, $419 at the maker), a USB-Ethernet adapter (about $15) and the OAK-D Lite at its current $269.
About $350 stays under the $4,000 ceiling. Closes issue #23.
(2) **The cart keeps its two casters for now.** The route's lips are measured first (issue #14). If none that
one caster can meet alone is over 13 mm, nothing changes. If some are, the next step is to simulate two
casters on a pivoting cross beam before considering one centre caster, which costs sideways stability
(about 40° → 28°, hand number). Issue #25 stays open until the survey is in.
Why: no operating sidewalk robot relies on one 2D LiDAR, the 3D sensor closed the bench gap in simulation
without slowing the route, and it is the only sub-$900 unit found with a hemisphere view and a 5 cm blind
zone. The caster change is not worth its cost before the real lips are known.
Cost and risk accepted: about 10 W (driving time 5.0 h → 3.9 h, estimate); the maker's driver is verified
only on ROS 2 Foxy. Fallback if it fails its bench checks: Orbbec Gemini 336L depth camera ($379), which
plan v4's remainder does not fully cover alongside the L2.
Bench checks before the real cart may rely on it: the driver at full rate on a Pi 5 under Jazzy with sane
time stamps; a plank at 0.40 to 0.46 m approached at 0.85 m/s at noon and at night; a wheel stop, a scooter
deck and dark wet asphalt; the sensor facing low sun; no false stops on a curb ramp.
Not confirmed by the owners: each team's lines in plan v4, the team sheet's OAK-D Lite price.

## D-018 · 2026-12-09 · The Gazebo simulator is frozen; the simulator moves to Unity (Jih)
Jih, after the professor asked for Unity: "park all 3 gazebos. lets stop it there and kill that part of the
project so that we dont have to worry about gazebo."
(1) **Frozen as of `main` at `0449e7f`** (branch `frozen/gazebo-2026-12-09`): the Gazebo world files, `cart_gazebo/`,
the ROS 2 launch and bridge, the simulator tests in `tests/` and the `sim-run`, `add-world`, `cad-to-sim` and
`gazebo` skills. Nobody is asked to keep them passing. CI runs the simulator job only when a pull request
touches those files.
(2) **Parked, not merged, not deleted:** `feat/furnish-the-main-walk-by-rule` (`459dafc`, one 55-minute test
short of a pull request), `feat/campus-photo-15cm` (`a6c50a0`), `feat/localization` (`95a85ea`).
(3) **Kept alive, because Unity is built from them:** `worlds_src/` and the campus generator
(`tools/gen_campus.py` and the `tools/campus_*.py` it uses), `params/cart.yaml`, the CAD, the perception code.
The measured campus is the asset; Gazebo was one output of it.
(4) **New simulator work is Unity 6 with ML-Agents**, modelled on the professor's IndustryNav benchmark: Python
reads what the cart sees and sends actions. It arrives in its own pull requests (`unity/`, `docs/unity/`).
Why: the professor wants his other projects ported onto this robot, and they run on Unity with ML-Agents.
Cost accepted: every "working in simulation" result in `log/STATUS.md` is a Gazebo result. None of them has
been reproduced in Unity. Lawn drag, curb lips, the safety monitor, the furniture and curb tests and the
route drive have no Unity counterpart yet.
Not decided: whether ROS 2 stays for the real cart; who maintains Gazebo if a teammate still needs it.
Worth bringing back first: the 15 cm photo of the whole campus on `feat/campus-photo-15cm` is data, not
simulator. The Unity ground would use it.

## D-019 · 2026-12-10 · How the Unity simulator is built (Claude, for Jih to confirm)
After D-018. Jih: build the campus in Unity at 1:1 "since we are going to have to use lidar", buildings
"empty indoors so that we can also port indoors stuff", and the ML-Agents link so his Python can run vision
models on what the cart sees.
(1) **Versions:** Unity 6000.3.30f1 (6.3 LTS), URP 17.3.0 installed but not yet switched on, ML-Agents
`com.unity.ml-agents` 4.2.0 with Python `mlagents-envs` 1.1.0 (both communicator API 1.5.0; Python 3.10.1 to
3.10.12), glTFast 6.19.0, AI Navigation 2.0.17, Input System 1.20.1, Test Framework 1.6.0. Where each was
checked: `docs/unity/campus-import.md`, `docs/unity/python-bridge.md`.
(2) **The campus stays generated.** `tools/gen_campus.py` stays the source of truth; `tools/unity_export.py`
writes `campus.glb` (20 MB, glTF X = minus east, Y up, Z north, so Unity shows X east, Z north),
`campus_manifest.json` and `cart.json`. They are git-ignored build outputs, like STEP files, and CI rebuilds
and checks them (`unity-export`). Scale is checked by four anchors 100 m and 10 m apart.
(3) **Every building is a hollow shell:** 0.30 m walls inside the outline, roof and floor slabs, nothing
inside. Doors are cut only where `pnw_hammond_building_details.yaml` writes a position (6, all estimated).
Street View entrances (70) are listed in the manifest by wall side and words, never cut: Street View gives no
position (campus-replica and street-view-survey rules).
(4) **The bridge follows IndustryNav's shape:** behaviour `CampusCart`, camera sensor `ego` plus 4 vector
observations (east, north, heading, speed), 3 continuous actions laid out like IndustryNav's signal, its
environment parameters (`spawn_x` ... `use_ai_control`), one custom side channel. So the professor's agents
can drive this cart later with little change.
(5) **LiDAR:** our own sensors on `RaycastCommand` against the mesh colliders, not yet built. Unity Simulation
Pro's sensors need a Unity Industry licence, and its ray-traced LiDAR does not run on macOS.
Not decided: the Unity licence (`log/BLOCKERS.md`); URP or HDRP for good (IndustryNav uses HDRP); a NavMesh
agent type for the cart (the walk-person NavMesh leaves out the service drive the route uses).

## D-020 · 2026-12-10 · The campus's look is rebuilt in layers; Unity is driven through its CLI by an agent (Jih)
Jih (9 Dec): "dont use gazebo as reference, that one sucks. build grass, paths, buildings, doors, etc add
animations, collisions". Then: "the whole idea is to have the campus on unity so you build through the cli using
the skills and agentic workflows". And: Unity Personal for now (issue #45).
(1) **Positions from data, looks new.** Outlines, heights, levels, curbs, trunks and furniture stay the
generator's and the truth layer's; every visible surface is rebuilt in three layers (`docs/unity/layers.md`):
ground (`campus_ground.glb`), buildings (`campus_buildings.glb`), props (`campus_props.glb`). Textures are made in
code. `tools/unity_look/build_all.py` builds and checks all of them (CI `unity-export`).
(2) **Doors from words:** besides the 6 doors with written positions, the Street View entrances are placed from
their words on the measured wall and marked `approximate`, 76 in all. This relaxes D-019 (3) for doors only:
the cart never goes indoors, so a door's place moves nothing it drives on. A survey with a tape replaces them.
(3) **Windows:** Street View counts (how many bays) are used where noted; elsewhere a default bay width, named
as a default in the manifest.
(4) **Unity is built by an agent with a shell on the machine that runs Unity**, through the Unity CLI and the
`CampusBatch` steps (`-executeMethod` or the Pipeline's eval), following the project skill `unity-campus`. A
cloud session cannot: it has no macOS shell and Unity's servers are blocked from it.
(5) **Life:** doors open for the cart and people (`DoorController`), people walk the walk NavMesh
(`Pedestrians`), grass holds the cart back (`LawnDrag`, the Gazebo-era law, chosen not measured), physic
materials per surface (chosen, not measured), a walk-around camera.

## D-021 · 2026-12-10 · The OpenStreetMap building outlines move onto the lidar (Jih)
Question (opened the same day, issue #50): against the roofs in the 2018 USGS lidar the OSM building outlines lay
1.55 m west (quartiles 1.50 to 1.65) and 0.30 m north (0.26 to 0.66) of where they stand (7 of 14 measurable;
`docs/reports/2026-12-10-building-offsets/`, `tools/campus_building_fit.py`). The walk lines had been 0.83 m west
and 0.70 m north of the 2023 photo, and about 80 of their points were moved onto it, so walls and walks were no
longer off together. Options were: (1) move them by the fits, (2) trace them on the lidar, (3) leave them.
Decided (Jih, 10 Dec: "fix the issue, move it and check"): option 1.
(1) `building_moves` in `worlds_src/pnw_hammond_extra.yaml`: each measured building by its own fit, buildings
that share a wall as one group, the unmeasurable ones by the median; translation only. Everything that builds or
checks the campus reads the outlines through `campus_buildings.load_osm()`.
(2) Walk points OSM put on a building's wall (doors) or inside it (indoor ways) move with their building; points
placed on the photo by `path_corrections` stay.
(3) Details taken from the lidar stay where they are: the Student Union keeps its traced outline, Gyte its own.
Lawshe Hall's west front is rebuilt from the lidar (canopy, open wing, piers).
(4) A building moved apart from neighbours it touches is cut back to their walls (Potter).
Not decided: which datum the campus frame claims (WGS 84 or NAD83), for GPS and RTK (BLOCKERS). The route graph
keeps its ids and the route is unchanged, so Andre's interface is not touched.

## D-022 · 2026-12-10 · Unity is the project's simulator and its source of truth; Gazebo is finalized and dropped (Jih)
Jih: "keep unity as the source of truth of the project from now on so update every documentation, gazebo will be
left as it is as a 'finalized' version / dropped."
(1) **Unity 6 with ML-Agents is the simulator of record** (`unity/`, `unity_bridge/`, `docs/unity/`, built by
`tools/unity_look/build_all.py` and put into Unity with the `unity-campus` skill; D-019, D-020). Every new
simulation result comes from Unity and is labelled "simulation only". `CLAUDE.md`, the docs and the project skills
say so; `CLAUDE.md` section 6 names the Unity check for each kind of change.
(2) **Gazebo is finalized and dropped.** Its files stay in the repo unchanged, as history: `cart_gazebo/`, the
Gazebo launch and bridge, the generated Gazebo worlds, the Gazebo tests in `tests/`, and the vendored `gazebo`
skill (the project skills keep their Gazebo steps in a "history" section). The finalized version is the tag
`gazebo-final`, at `0449e7f` (in `main`); Jih asked for a branch too, so the branch `gazebo-archived` points at the same commit.
Nobody fixes, extends or maintains it; whoever still needs it checks out the tag. A Gazebo result says nothing
about Unity until it is reproduced there.
(3) **Unchanged:** `params/cart.yaml` stays the one source of geometry, masses, motor limits and sensor specs
(rule 2). `worlds_src/`, `tools/gen_campus.py` and the `tools/campus_*.py` it uses, and the CAD stay in use: the
Unity campus and cart are built from them. Geometry is never edited in the Unity scene or Editor. Only the Gazebo
simulator is dropped: the ROS 2 code for the real cart (perception, curb detector, safety monitor, command mux,
teleop, Nav2) is not.
Supersedes D-018 (1) and (4): "frozen" becomes "finalized and dropped", the branch `frozen/gazebo-2026-12-09` gives
way to the tag `gazebo-final` (the branch was deleted), and the Gazebo test rules of `CLAUDE.md` section 6 give
way to Unity checks. D-018 (3) stands: the measured campus is the asset. D-018 (2) changes in form only: the parked branches are still
not merged, but on the same day (Jih: "merge all into main and squash all branches, theres too many") every branch
but `main` was deleted from GitHub once its work was in `main`, and the unfinished ones are kept as tags:
`archive/feat/furnish-the-main-walk-by-rule`, `archive/feat/campus-photo-15cm`, `archive/feat/localization` and
`archive/spike/one-centre-caster` (still needs Adrian's approval). `git push origin archive/<name>^{commit}:refs/heads/<name>`
brings one back as a branch.
Cost: every "working in simulation" result in `log/STATUS.md` is still a Gazebo result. No Unity test yet drives
the cart over a lip, brakes it hard, meets a curb, drives it on the lawn, stops it before a drop or for furniture,
takes it through the covered walkway or along the route; for each, the Gazebo test at `gazebo-final` was the last
evidence.
CI: the `sim` job (Gazebo) still runs unchanged, when a pull request touches files outside the Unity work, docs,
log, CAD and agent files (the `changes` job), until someone decides to drop it.
Not decided: whether ROS 2 stays on the real cart (left open by D-018, not changed here).

## D-023 · 2026-12-10 · CI runs no Gazebo test (Jih)
Jih, 10 Dec: "we are using unity", "clean ci". The `sim` job (colcon build, Gazebo smoke test, lip, braking, curb
and grass drives in Gazebo; 10 to 12 minutes on every campus pull request) and the `changes` job that gated it are
removed. What it checked that is not Gazebo stays: the walk-line, ground-look and looks checks now run in
`unity-export` on the campus `build_all.py` builds (the ground-look check got `--share`); the teleop mux and
teleop quit checks run in a new `ros` job, only when the ROS 2 code, the teleop tool, the params, the environment
or the workflow change. The Gazebo tests stay at the tag `gazebo-final`. Lips, braking, curbs, grass, drops and
furniture have no test in CI until Unity has them (CLAUDE.md section 6).

Not decided: dropping the `sim` CI job; whether ROS 2 stays on the real cart (left open by D-018, not changed here).

## D-024 · 2026-12-10 · The Gazebo simulator leaves `main`; it lives only at the tag `gazebo-final` (Jih)
Jih: "clean the codebase, since we don't use gazebo anymore".
(1) **Removed from `main`:** `cart_gazebo/` (bridge config, the lawn's rolling-resistance plugin, the people and
route-follower nodes), `cart_bringup/launch/sim.launch.py` and `campus.launch.py`, `tools/gen_world.py`,
`tools/sim_dashboard.py`, `tools/campus_snapshot.py`, `tools/snapshot.py`, `tools/dr_batch.py`, the Gazebo runs of
`tools/base_sizing.py --sim`, the SDF writer of `tools/gen_model.py`, the 15 tests that need Gazebo running
(`tests/drive_test.py`, `brake_tip_test.py`, `turn_test.py`, `night_lights_test.py`, `ros_smoke.sh`,
`ros_drive_check.py`, `campus_curb_test.py`, `campus_grass_test.py`, `campus_drop_test.py`, `campus_route_drive.py`,
`campus_covered_walkway_test.py`, `furniture_detection_test.py`, `campus_perception_eval.py`, `curb_eval.py`,
`campus_manual_override_check.py`), Gazebo and `ros_gz` in `environment.yml`, and the `gazebo`, `sim-robustness`
and `rocker-bogie` skills (the rocker-bogie left with D-013). All of it is unchanged at the tag `gazebo-final`
(`0449e7f`) and the branch `gazebo-archived`; `git checkout gazebo-final` brings it back to look at or run.
(2) **Kept and rerouted:** the campus generator still writes its SDF world, because `tools/unity_export.py` reads
it; the built campus the campus tools and checks read (`campus/`, `models/`) is `tools/unity_look/build_all.py`'s
work folder, `build/campus/` by default, instead of `install/cart_gazebo/share/cart_gazebo` after `colcon build`;
`--share` still names another. `tools/gen_model.py` keeps the mass, centre of mass, size and tip checks (read by
`tools/placement_search.py` and `unity_bridge/tests`). `cart_description` installs the CAD meshes and the params;
`cart_bringup` keeps `control.launch.py`; `cart_perception` and `cart_navigation` are unchanged. The committed route
graph and map are unchanged.
Partly reverses D-022 (2), which kept the Gazebo files on `main` "unchanged, as history". D-022 (1) and (3) stand.
Why: nobody runs them since D-022 (and since D-023 CI does not either); they made every search and every agent
read two simulators.
Cost: the tests that were the last evidence for lips, braking, curbs, grass, drops, furniture, the covered walkway
and the route (`CLAUDE.md` section 6) can no longer be run from `main`, only at the tag, and they test Gazebo, not
Unity. `params/cart.yaml` keeps `sim_torque_limit` (the Unity cart reads it) and its comments say where the
removed tests are.

## D-025 · 2026-12-16 · Calumet Hall's delivery door is the glass entrance at its north-east corner (Jih)
Jih: "yes, the glass door on the corner is the entreance".
The delivery route ends at the glazed entrance tower at the north end of the hall's east wing, near [-76.9, -289.8],
not at the courtyard ([-105, -288], an estimate from the illustrated campus map). Photos of the opening (Aug 2026)
show the glass doors and the "CALUMET HALL" canopy there. Since the same day the hall's outline is its foundation
slab on the USDA NAIP photo of 1 Aug 2025, which moved it 5.0 m east and 8.7 m south.
Why: the courtyard point was a guess; the corner door is where people go in.
Cost: the route ends somewhere else, so its length and its last ramps change (docs/reports/2026-12-16-campus-one-to-one/).

## D-026 · 2026-12-16 · Purdue's floor plans: exterior facts may be used in the public repo, nothing else (Jih)
Jih, asked whether facts from Purdue's facilities floor plans (read with a team member's own Purdue sign-in) may be
published: "i would say yes, but limited".
(1) **May go in this public repo:** what anyone can see from outside: a building's outline, how many storeys, where
its outer doors and windows are. Each such number says "floor plan, exterior only" in its source, so it can be found
and removed if Purdue or the team asks.
(2) **Never in this repo:** the plans themselves, any picture or trace of them, rooms, room names or numbers, uses,
interior walls, people's names, the building and floor list with areas. They stay off GitHub's public side.
(3) **Saying so in public:** "outlines and outer doors and windows were checked against Purdue's facilities floor
plans (Purdue sign-in)". Not "public" or "found on the PNW website": the portal needs a Purdue account.
A branch of a public GitHub repository cannot be private: every branch is visible. Where private plan data is
needed, it goes in the private repository `pnw-delivery-robot/campus-private` (made 17 Dec, Jih: "Create private
repo"; the plan geometry of all 38 buildings is there), not on a branch here.
Why: the plans are the best source there is for outlines and openings; the exterior is visible to anyone anyway.
Cost: the rules depend on each number keeping its source label.

## D-027 · 2026-12-17 · Interiors are modelled from the floor plans, privately; the public campus stays hollow shells (Jih)
Jih: "ok we can push the hollow inside to live open source but make the interiors using the floor plans. use the
same process and make it private repo", then "put furniture inside the buildings".
(1) **This public repo** keeps every building as an outside shell (walls, windows, roofs, entrances), hollow
inside, as before. Its Unity package can load an optional fifth look layer, `interiors`, when its files are present
in `Campus/`; without them nothing changes. It holds only the loader, a synthetic test room and guards
(`.gitignore`, `tests/unity_export_check.py`) that stop `campus_interiors*` from ever being committed here.
(2) **The interiors** (interior walls, glazing, doors, columns, stairs, slabs, ceilings, lights and furniture) are
generated from the plans' line work by `interiors/` in the private repository `pnw-delivery-robot/campus-private`
and copied into a local Unity project by hand. D-026 (2) holds for them: none of it, nor any picture of it, comes
here. The furniture is chosen from each room's size and shape, not read from the plans (their text and furniture
layers were never read): it is a guess and says so.
(3) The cart still never goes indoors (indoor links carry no route); interiors are for the people walking the
simulated campus and for pictures, not evidence about the cart.
Why: the user wants to walk into the buildings; D-026 keeps plan-derived interiors off the public side.
Cost: a public build and CI never see the interiors; they are checked only on a team member's machine.

## D-028 · 2026-12-24 · A daily reader drafts the team's decisions from Discord (Jih)
We're building a small tool that reads the team's Discord once a day and drafts an entry here when something has really
been decided, because decisions made in chat keep missing the documentation.
It uses AI, not keyword search, since the hard part is telling "we decided" from "we're still talking". A person approves
every entry in a private repo before it reaches this public one.
What this changes: D-006 said no to a Discord bot because it was one more service to host and a token to protect. This one
isn't hosted, as it's a GitHub job that starts, reads and stops, and goals still live in GitHub issues. There are still
keys to protect, and they stay in the private repo's settings.
Jih told the team their messages would be read, checked the first read, and said yes to running it daily. How it works:
`tools/decision_logger/README.md`.

## D-029 · 2026-12-16 · We write everything down, including our mistakes (Jih)
We document everything we do on this project, and that includes the decisions we make and the mistakes along the
way. We do it so everyone on the team stays informed.

## D-030 · 2026-12-23 · We're using goBILDA 5204 motors to drive the cart (Jih, Ian)
We chose the goBILDA 5204 Yellow Jacket 71.2:1, a motor with built-in gears and an encoder, which is a sensor that
tracks how far the motor has turned. Thomas found that it holds up really well for the load we're planning around,
about 55 lb in total. Its 80 mm shaft is also long enough to run through a pillow block, a bearing in a mount that
attaches to the chassis. That way the chassis carries the weight, instead of 20 to 25 lb resting on the motor's 8
mm thick shaft.
What else we looked at: Ian found a 12 V, 84 RPM HD Premium Planetary Gearmotor at RobotShop for about $59.99. It's
a solid motor with a bit more torque (turning force), but it can draw 20 A when it stalls, so two of them could
pull 40 A. That would have meant paying more for heavier-duty wire and a higher capacity motor driver, the board
that powers the motors. We also looked at the goBILDA 5203, which has the same gearing but a 24 mm shaft, and went
with the 5204 because the 80 mm length is made for a pillow block setup.
What this changes: We're ordering three motors, two to drive the cart and one spare, and each drive wheel gets its
own pillow block. The 55 lb figure is still an estimate with some margin, since nothing has been weighed yet.

## D-031 · 2026-12-24 · We make a first version, and the team reviews it by working in the CAD (Jih)
Until further notice, CAD work doesn't wait for approval first. We make a first version, then the team reviews it, and
reviewing means opening the CAD file and working on it.
What this changes: the rule that movement and mass need approval first is paused, and the CAD process (`cad-orchestrator`)
no longer stops for a yes along the way. When a part or a layout isn't chosen, whoever is designing picks a real product
or a sensible layout, marks it provisional, and writes down why and what changes if the team picks another.
What stays: nothing is bought because of a provisional choice, the checks still have to pass, and a safety check that
fails stays a fail until it's fixed.
Cost: some of the first version will be thrown away. The cart is still code, and the CAD file is made from it, so the
team's changes have to be copied back into the code before the next file is made, or they'd be lost.

## D-032 · 2026-12-26 · Rubber rear casters, and the empty cart may weigh 23 kg (Jih)
We chose the rubber-tyred rear caster (Blickle LKPA-VPA 150G, 150 mm, 1.0 kg each) and raised the limit for the empty
cart, `mass_budget.all_up_max` in `params/cart.yaml`, from 22.0 to 23.0 kg.
Why rubber: it rides softer and quieter than hard nylon, which is kinder to the sensors and to people nearby.
Why 23.0: the old 22.0 came from a line in `docs/design-v2.md` ("17.0 kg empty, 22.0 kg with 5 kg of cargo") that meant
the cart with its cargo. It was never a limit worked out for the empty cart. With honest weights the cart is 22.51 kg on
paper, so the rubber caster needs the higher limit.
Rejected: the nylon-wheel caster (LKPA-POA 150G, 0.8 kg each, 22.11 kg in all). It is lighter, but harder and louder,
and it was over the old limit as well. Taking weight out instead: the ninth round's list had no cut that was drawn.
What this changes: the checks that depend on weight were run again at 22.51 kg; which pass and which do not is in
`docs/reports/2026-12-26-cad-round-10/`. Both casters fit the same four holes, so one line in `params/cart.yaml` swaps
them. The caster's friction for rubber (0.8) is an estimate, and no trip was simulated again.
What stays: nothing is bought (D-031), nothing has been weighed, and the margin under 23.0 is 0.49 kg with about 2.6 kg
still guessed. The makers' ratings of the motors and brakes do not move with this limit.

## D-033 · 2026-12-26 · The Raspberry Pi 5 does the routing, the Jetson runs only the AI (Jih)
The Pi does routing, the controller and everything low level. Andre's averages keep the rerouting timing.
The AI is for a stuck cart. It chooses between four things: wait, go round, another route, or call the person. It is tested in
simulation only.
Rejected: letting the AI back the cart off. Nothing looks behind the cart when it reverses.
What this changes: D-015 put the rerouting on the Jetson. The rest of D-015 stays.
Not measured: whether a Pi 5 can carry navigation and routing together.

## D-034 · 2026-12-29 · The cart costs 3,500 USD in all, and is bought once (Jih)
Everything counts inside it: both LiDARs, the stop circuit, a remote stop, cutting, and every tool the lab does not lend. Tax and shipping do not: the school buys.
No brake and no stop is made cheaper to get there. On 30 Dec: the lab lends the tools, a band saw and a drill press.
Picked for it: the LG290P GPS kit (not the ZED-F9P), the 15 Ah battery (not 20), a 130 mm foam block in the cargo box, aluminium from Zoro. The Jetson is hoped for as a loan. No camera in the first build.
What this changes: plan v4 (D-017) and the 3,000 to 4,000 ceilings are out of date. `docs/parts-list.csv` is the list and `tools/budget_check.py` fails over the limit.
What stays: the targets (23 kg, tipping 1.5, brakes 2), the 3D LiDAR (D-017), rubber casters (D-032; now a US shop's, not Blickle's), and every pick of a product stays provisional (D-031).

## D-035 · 2026-12-31 · The cart keeps its place by three rules that are on by default (Jih)
Jih: "Switch 128 on". Cars in a car park are no landmarks (`cars_out`), the map or what stands round the cart judges GPS against the wheels (`witnesses`), and the cart waits 90 s, not 30, for a sure position before it calls a person (`unsure_for`).
Why: in 60 simulated trips 26 were lost over the position without them and none with them, together with the slab edge change of pull request 127, which stays off.
What stays open: 6 of 124 planted faults still end sure of a wrong place; without the slab edge change only 24 pairs of trips stand behind it until the exam's next run. `docs/ideas/2026-12-30-position-parked-cars.md`, part 3.

## D-036 · 2026-12-30 · Only self-driving waits for the remote stop (Jih)
The cart does not drive itself until the remote stop is built, tried and in the stop loop: until then a lost gamepad does not stop a cart that drives itself.
A person may drive it by hand before that. In simulation a lost gamepad stops it within 0.3 m from full speed; nothing was tried on hardware.
The conditions: (1) on blocks, with the gamepad's radio taken away and the stick held, the real wheels stop; (2) on the ground only the gamepad, because the keyboard's guard against late key presses was only tried with a pretend laptop;
(3) a marked bridge stands in for the remote stop's contact, and nobody presses Start or R while it is in.
Since 31 Dec the wheels obey only a person unless they are started with `remote_stop:=true`. Not solved: somebody who says that with the bridge still in.

## D-037 · 2026-12-31 · The aluminium plates are cut on the university's waterjet (Jih)
Free. The same two Zoro sheets, one new file for each. Threads, countersinks and the holes that must meet the real brakes and bearing blocks stay hand work: the jet cuts them small.
Nothing is cut before one real brake and corner bracket are tested; then one drive side, for the shaft test, and only then the rest. The team runs the machine itself (Jih, 30 Dec: "we run the water jet"); the band saw files stay as the fallback.
The same day: twelve screws fewer (177), and a slow backwards test for a possible second version with its drive wheels at the rear.
