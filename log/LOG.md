# Log (newest first, never edited after the fact)

## 2026-12-30 (the four pages fit the redrawn cart) · Claude, for Jih · docs/four-pages
Goal: Jih, 30 Dec: "update everything, ci/cd". Pull request 98 brought up to date with `main`, the redrawn cart (pull request 101) in it. It stays a draft: Jih reads it first.
Did: `docs/architecture.md` and `docs/current-design.md` stay deleted; what 101 had written there (price, weight, 1.8 hours, no camera, the Jetson over USB, the 3D LiDAR in the Pi's own socket, the
remote stop that is a drawing) is in the four pages now. Where both had changed a line, the facts are 101's and who decides is Jih's. The note "being redesigned" is gone.
Also corrected: a gamepad lost while the cart drives itself does not stop it yet; what tips the cart and which edges it gets over; brakes 2.0 times, one alone does not hold.
Evidence: the checks on links, route numbers, size and speed. Words only: in `params/cart.yaml` only comments differ from `main`.
Left: the whole-trip exam of 30 Dec (pull request 121) is not in `main`, so the pages still give the failure rate of 25 Dec.

## 2026-12-30 (three reviewers try to break the cart, and what tips it) · Claude, for Jih · cad/buy-once
Goal: Jih, 30 Dec: "keep trying to break"; "i dont want the robot getting stuck or tipped".
Did: three reviewers who had not drawn it (four rounds of them in the end) asked 40 hard questions about building it, its strength and its parts and wiring; about 30 were worth a change ([review](../docs/reports/2026-12-30-cad-buy-once/review.md)). Changed in the drawing: room for wires and hands in
the electronics box, a lid with a drawing and straps, the fan outside, a rib and a sheet in the foam block (its top would have broken under a 5 kg bag), a thicker neck on the 2D LiDAR's stool, a printed switch panel, the stop button 35 mm lower.
In the lists: the stop loop in two separate cables, motor commands over an isolated serial link, parts for thick wire that were missing. New checks: wire room, board screws, and that the step pictures show today's drawing.
Simulated: the exam's two tipped trips again, 1,500 trips with the anti-tip wheels in the model for the first time, pushes from every side, 1,000 random slab edges ([study](../docs/reports/2026-12-30-cad-buy-once/tipping_and_edges.md)).
Round 2, three more reviewers: the stop button faces up now (a slap from the side could tip the empty cart), the rear uprights' lower brackets lie across the cart, straps moved to where the floor is free below (a new check), wires that may never share a sleeve are named, a five-port splitter,
three better diodes for warm relays.
Round 3, three more: no gap for a finger beside the turning tyres, a free way for a hand to the stop button, a page to print for each plate, both brakes ordered first. New and not cured: with food in it the cart tips off a kerb of 12 cm or more met at an angle ([sim](../docs/reports/2026-12-30-cad-buy-once/sims/drops.py)).
Round 4, the last, three more: a ring inside each wheel so that no finger goes through its openings, screws for relay K1, the right crimped leads, FRONT and TOP on every printed plate, how to move a dead cart; backwards it tips off a 10 cm drop.
Then every price looked up at a shop, and the drawing held against what the shops sell: the bumper foam on sale is 29 g heavier than drawn, the wires with their sleeves 20 g, the large washers 19 g lighter (1.3 mm thick, not 2). To stay at 2.00 the two curb-sensor blocks
became hollow (26 g; they carry a board of 1 g and still hold 2.1 times a 50 N push, by finite elements). `budget_check.py` counts only the guessed part of a line.
Evidence, on paper and in simulation only: 3,357 USD (223 more: parts that were missing, and real prices); 20.56 kg; tipping 1.60; two brakes 2.00, 10 g to spare; 0 of 1,500 trips tipped; a steady push of 65 to 85 N at the box's rim does tip it; edges to 20 mm crossed when moving.
Next: the route keeps half a metre from every drop over 8 cm; the wiring goes to electrical for review; somebody measures the slab edges on the route.

## 2026-12-30 (the real circuit boards in the drawing, brakes back at 2.0) · Claude, for Jih · cad/buy-once
Goal: Electrical's three boards have their sizes: put them in the drawing instead of the stand-ins, with the wires of relay K12 and the second brake resistors. Jih, 30 Dec: "keep reviewing the CAD".
Did: control board 100 x 100 mm, brake board 100 x 94 with a capacitor that stands 64 mm high, radio stop board 90 x 62 on the floor in front, its antenna clear of metal (a new check). The contactor, the RoboClaw, K6, D1, the fan,
the GPS board and the 3D LiDAR's converter moved for them. The wire list follows Electrical's drawing of 30 Dec and has the same numbers. Two older board files are marked "do not order": their relays are mirrored.
With 0.14 kg more wire the brakes fell to 1.98. Taken out: the solid middle of the foam block (0.10 kg) and the third foot of the 2D LiDAR's stool with its rail and two brackets (0.10 kg). Corrected in the weight sum: fuse block 0.34 kg (a shop's
page) for 0.30, the 2D LiDAR and printed mounts 0.28 for 0.35 (its parts add up to that).
Evidence, on paper only: 3,134 USD; 20.54 kg; tipping 1.61; two brakes 2.00, 33 g to spare; `cad/src/check_all.py`, `tools/check_cart.py`. Nothing built or weighed.

## 2026-12-30 (the cart redrawn to cost 3,500 USD) · Claude, for Jih · cad/buy-once
Goal: Jih, 29 Dec: "we have areal budget constraint and you blew it off so much, RE DO THE CAD AND EVERYTHING TO NOT GO OVER"; 30 Dec, asked if the lab can lend the tools, a band saw and a drill press: "yes tools are ok".
Did: the cart drawn again for what it may cost, tools and every stop included. One kind of rail from ten 1 m bars, posts screwed straight to the frame, every plate from two sheets for a band saw and a drill press,
a 130 mm foam block in the front of the cargo box, the 15 Ah battery, the brakes drawn the way their maker's drawing shows, places for the GPS board, the borrowed Jetson and the remote stop. No camera and no lights in the first build.
`docs/parts-list.csv` is the shopping list; `tools/budget_check.py`, also in `tools/check_cart.py`, fails over 3,500 USD, on a line without a price, and when the drawing needs a part no line buys.
Evidence, on paper only: 3,125 USD, about 640 in lines with a guess; 20.57 kg (was 22.51); tipping 1.58 (was 1.12, aim 1.5); two brakes 2.00 (was 1.86, aim 2, nothing to spare); `cad/src/check_all.py` and `tools/check_cart.py` pass (not run: the boards' KiCad check, Unity's). Two other agents attacked it (`review.md`): nine faults, fixed or written down. In the 24 Dec simulation it fails as often as the cart before (12.2 and 12.1 % of 1,500 trips). Nothing built or weighed.
Not done: the frozen exam on this cart; the remote stop's design; everything in the page of guesses, `docs/reports/2026-12-30-cad-buy-once/`.

## 2026-12-30 (the kerb check gives one figure on every computer) · Claude, for Jih · fix/kerb-same-everywhere
Goal: the campus check failed pull requests by chance: on one map 2.51 or 2.61 % guessed kerbs, limit 2.6 % then, depending on the computer GitHub gave it.
Found: OpenBLAS, the library under numpy, adds up in another order on another processor. In the drawn streets that moves nothing by more than a millimetre, but one kerb line then begins at another
corner, 3.8 m on. The check read every kerb each half metre from its first corner, so all its points moved. That beginning is chance: ten of them give 2.23 to 2.58 % on the same map.
Did: `tests/campus_kerb_evidence_check.py` writes every kerb line the same way first, reads it from ten beginnings 5 cm apart and takes the mean: 2.45 %, 453 m of 18,522 m. A stretch over the
beginning of a line is no longer cut in two. The limit goes down from 2.6 to 2.5 % (Jih, 30 Dec); the classes and every other number stay.
The list names each guessed place and in how many of the readings it is one.
Evidence: the same result file to the byte with OpenBLAS set to five kinds of processor, without numpy's newer instructions and on one thread. Every line begun at another corner and moved by up
to a millimetre: within 0.03 %. New: `tests/campus_kerb_same_test.py`, in the same job; a second agent planted twelve mistakes, it missed three, and those are tests now.
Why 2.5 %: the old figure stood by chance at the limit, the mean stands 28 m of kerb under 2.6 %, and small invented car parks would pass more easily. Of 60 a size (40 x 30, 25 x 18, 15 x 10,
10 x 6 m) now 60, 59, 57 and 55 fail; before, on the luckier computer, 59, 54, 52 and 39. Some 10 m of new guesses fail the check.
Not changed: the campus itself. Two computers may still write that one line from another corner into the campus files.
## 2026-12-30 (heights over the ground worked out three times as fast) · Claude, for Jih · perf/lidar-ground
Goal: Jih, 30 Dec: "keep improving the cart. update documentation, look for stale code and places to optimize. all ran through a council, harnesses and agents".
Did: `local_ground.py`, which tells ramps, holes and things apart in every cloud of the 3D lidar, adds up a cell's 25 neighbours in one go from lists made once.
No threshold, rule or message changed. This is a driving program, so it waits for Jih.
Evidence, SIMULATION ONLY, on a cloud computer, never a Raspberry Pi: 15.2 to 4.3 ms a cloud, five clouds a second; the same bytes out.
`test_ground_same_as_before.py` runs the old way beside the new one over drives with holes that come and go, empty clouds, points on the border and two outlines of the cart:
the same to the last bit. A planted mistake (one table used again every turn, which the 52 older tests miss) is caught.
Dropped: a quicker snow filter. It won 12 to 23 % only, and nothing tested it well enough.
Before the real cart: run that test once on the Raspberry Pi, whose processor may round differently.
## 2026-12-30 (skills and comments made true again) · Claude, for Jih · docs/skills-true-again
Goal: Jih, 30 Dec: "keep improving the cart. update documentation, look for stale code and places to optimize. all ran through a council, harnesses and agents".
Did: twelve skills corrected against the code: the CAD's origin (under the middle of the drive axle), which Unity drive tests exist and that some are red, the one STEP file,
parts that are gone (ultrasonics, LTE antenna) and one that was missing (3D LiDAR), how to run the perception tests. Comments in the Nav2, mux and launch files: what still has no sender on the
real cart, who sends `/cmd_vel_auto`, and that a blocked cart can wait almost 4 minutes before it calls a person. Seven campus tools and checks named an old folder, `/tmp/ue`; now `build/campus`.
Evidence: three separate reviewers checked the list of corrections first. The two YAML files parse to the same values and the two launch files are the same code without their
docstrings; in the tools only three default folders differ. `cart_navigation` tests and the checks on links, route numbers, size and speed pass. No ROS 2 launch and no Unity run.
Not changed: `unity_bridge/tests/csharp/run.sh` still falls back to folders of an earlier computer (it needs Mono to try); the C# comments. The exam counts comments in `cart_navigation` and
`cart_bringup` as a new version of the program: merge this between exam runs.
## 2026-12-30 (pages made true again) · Claude, for Jih · docs/pages-true-again
Goal: Jih, 30 Dec: "keep improving the cart. update documentation, look for stale code and places to optimize. all ran through a council, harnesses and agents".
Did: 14 pages corrected against the code. Driving by hand: the cart's size, how close to the middle of a door it must be, how far it takes to stop at 2.2 m/s², and that
the motor driver is written but connected to nothing. Unity pages: URP is already set up in git, twelve build steps, the cart's tyres, and that the lawn drive passes only with a
short motor burst. Campus pages: Calumet Hall's outline, trees, the 15 cm photo, where the curb ramps come from. Sensors: a row for the Unitree L2. Getting started: clone first,
a Python environment outside the repo, where to stop without Unity.
Evidence: three separate reviewers checked the list of corrections first and dropped three. The stopping test (`cart_perception/test/test_hand.py`) and the campus generator were run again, SIMULATION ONLY.
The checks on links, route numbers, size and speed pass. Unity not run.
Not changed: any code, param or test; pages that pull requests 98 and 101 change; dated reports. For the campus session: comments in `CampusPhysicsMaterials.cs`,
`CartRunningGear.cs` and `CampusBatch.cs` still say the old thing (frictionless wheels, 0.9 for the casters too, 11 steps).
## 2026-12-30 (the route waits for Start) · Claude, for Jih · fix/route-waits-for-start
Goal: Jih, 29 Dec: "Build them one at a time with replayable tests. Fix route_feed so it waits for Start".
Did: `route_feed` listens to hand_drive's lock. Before Start it sends Nav2 nothing, for as long as it takes. When somebody takes the cart on the way, Nav2's goal is taken back; after the next Start the cart goes on from where it stands on the route.
Found on the way and mended: a call to a person for nothing when the last missing thing came just at 40 s; a new route given while the cart was not sure of its place made it drive; a dead Nav2 on the way was told to nobody.
Evidence, SIMULATION ONLY: `tests/route_start_check.py` 16 of 16 (real route_feed, hand_drive and mux, pretend Nav2), `tests/route_start_order_check.py` 15 of 15, 11 of them failed before the review. With the real Nav2 and position program in the trip exam's world, metres 60 to 95: Start 60 s late, arrived; driven by hand for 3 m and left 50 s, arrived after Start. A second agent attacked it: eight faults, mended.
Next: Jih decides whether the cart may go on by itself after a Start in the middle of a trip.

## 2026-12-30 (one campus walk becomes the trip exam's numbers) · Claude, the campus walk session in the cloud · feat/campus-walk
Goal: one walk that measures what the exam guesses, a logger for the GPS receiver, and a script that turns the results into exam inputs.
Did: `docs/survey/measuring-sheet.pdf`, two pages for a phone or a pen. `tools/campus_walk/`: `survey.py` turns the sheet, loose texts, Sensor Logger exports and pins into `survey.json` and a report; `gps_log.py` logs an NMEA receiver and says where it had no centimetre fix.
The steps reach the exam only when somebody looked at the whole walk and every step can be read, because the exam takes them in place of all its guesses. "Not measured" and "nothing there" stay apart. In `docs/survey/README.md`, stop D is now D1 to D3, as on its map.
Evidence: 305 tests on made-up data, among them damaged files and a pretended serial port; with the exam's branch laid beside it, the exam takes the output. Three checkers who had not written it found 51 faults, several of which lost a step without a word; those are corrected and are tests now. NOT TESTED ON HARDWARE: no receiver was connected, and nobody has walked the route with the sheet.
Not done: the exam itself is untouched (`feat/whole-trip-exam`, not on main). The logger sends the receiver no corrections. A walk that covers part of the route gives the exam width and things, but no steps.
Next: somebody walks the route with a ruler; then the exam runs again with `--survey`.

## 2026-12-30 (the campus build runs what it can side by side) · Claude, for Jih · perf/campus-build
Goal: Jih, 30 Dec: "keep improving the cart. update documentation, look for stale code and places to optimize. all ran through a council, harnesses and agents".
Did: `tools/unity_look/build_all.py` starts each program as soon as the files it reads are written, instead of one after another. `--jobs 1` is the old way.
Every check starts only after the last file. A failure stops the others and ends the build with that program's exit code.
Evidence: all five campus files byte for byte those of the old way, into an empty folder and into one with spoiled files of an older build; the JSON files differ only in date, commit and folder.
17 tests: every program waits for what it reads, whichever is the slowest, and each failure ends the build with an error; three planted mistakes are caught. On a 4-core cloud computer, busy with other work:
530 s, where the same steps one after another add up to 866 s. The checks together may take 9 GB of memory: `--jobs 1` on a small computer.

## 2026-12-30 (a check that never ran, and tests side by side) · Claude, for Jih · fix/checks-that-check
Goal: Jih, 30 Dec: "keep improving the cart. update documentation, look for stale code and places to optimize. all ran through a council, harnesses and agents".
Found: `tests/campus_buildings_check.py` looks whether the route runs through a wall, a column, steps or a bench. In CI nobody gave it a route: it wrote "not checked" and passed.
Did: CI hands it the route it builds one step earlier (`--route`), and a missing file is an error. New: a route cut short, or with its ends somewhere else, fails. The cart's half width comes from
`params/cart.yaml` (0.277; the copy here said 0.27). Eight tests hold bad routes against it; the real route passes (1,312 points). The generator's two Gazebo-only options and OpenCV are gone from that job.
Also: `cart_base`'s and `cart_perception`'s tests run side by side, one file per worker. Not freely: `test_sweep3d.py` shares one random generator, and 2 of its tests fail now and then in another order
(over 300 other seeds a curb beside the cart stops it for nothing in 65: a lead for the false stops). The same 415 tests run.

## 2026-12-30 (the wiring check in a sixth of the time) · Claude, for Jih · perf/wiring-check
Goal: Jih, 30 Dec: "keep improving the cart. update documentation, look for stale code and places to optimize. all ran through a council, harnesses and agents".
Did: `faults.py`, the check of every fault in the drawn stop circuit, asked for the state of each wire and contact again in every pass, 387 million times. Now it works
them out once per round and follows a list of neighbours. No rule, fault or limit changed. It now stops with an error if the relays never come to rest; before, it went on.
Evidence, sums on a drawing, nothing built: the same printed table to the byte in all three modes, every pair of faults included; about 170 s before, 25 s after, on a 4-core cloud computer.
A same table proves little: two wrong solvers print it too (found by a second agent). So `solver_check.py` runs the old solver beside the new one and compares every relay after every
step: every single fault and some 60 pairs in three circuits, 2.1 million steps, no difference, and eight planted wrong solvers are all caught. A sample of it runs in every wiring check.
Corrected: `faults.txt` was older than its program: 79 lines had the start test's old messages. No fault changed from held to not held.
For the wiring thread: a new relay or radio stop goes into `E`, `COIL` and `ARM` as before.

## 2026-12-30 (the copy check misses fewer copies) · Claude, for Jih · fix/copy-detector
Goal: Jih, 30 Dec: "keep improving the cart. update documentation, look for stale code and places to optimize. all ran through a council, harnesses and agents".
Did: `tools/quality` compared the telling pieces of two functions with all their pieces, so an exact copy made of everyday code went unseen, such as a 27-line function
in two building files. It now compares like with like: 53 pairs in the repository, 20 before, none of those lost.
Also: the advice `# noqa: COPY` never worked. A copy that has to stay now says so beside its name: `# copy on purpose: the reason`; without a reason it does not count.
Evidence: comparing every pair of functions the slow way finds the same 53; two new tests fail without the fix; no new finding in this change. Old copies fail nobody: only new ones do.
Two of the last eleven code merges (73 and 85) would have been asked for such a reason.

## 2026-12-30 (the cart's environment lacked a package) · Claude, for Jih · fix/cart-environment
Goal: Jih, 30 Dec: "keep improving the cart. update documentation, look for stale code and places to optimize. all ran through a council, harnesses and agents".
Found: `environment.yml` had no `vision_msgs` since Gazebo left with it (D-024), so `lidar_obstacles` and `camera_fusion` end at once in the documented environment. The whole-trip exam met it for real.
No test saw it: the unit tests put a pretend package in its place. The safety monitor does not need it.
Did: the package added; `robot-state-publisher`, which nothing starts, removed. New in CI: `tests/ros_programs_import_check.py` loads all nine programs of `cart_perception` and `cart_navigation` with the real packages.

## 2026-12-30 (campus rounds 7 and 8 go to main) · Claude, the campus session in the cloud · feat/campus-round-8
Did: Jih chose "Put both on main" on 30 Dec. Both rounds joined with main (9adfb41), no conflict. The route map's point numbers changed again: 336 points, 800 links; whoever loads it must take the new file.
Evidence: `check_cart.py --quick`, not run before, has no failure (7 pass, 2 below aim, 2 not run); buildings, kerb evidence, crowds, route numbers and docs links pass; no new quality finding. The model is the one Unity ran at 5b67c29.
Next: round 9, the thin green line at the streets' edges first.

## 2026-12-30 (campus round 8 in Unity: compiles, no new failure, the grass test passes) · Claude, the campus session in the cloud and on Jih's Mac · feat/campus-round-8
Goal: Jih, 30 Dec: "Run round 8 now". The test only; nothing pushed.
Did: ran 5b67c29 in Unity on Jih's Mac, in the separate copy. `build_all.py` (289 s) and `BuildAll` (27 s) pass with no compile error, `Report` 0 errors and 0 warnings.
Tests, SIMULATION ONLY: 133 run, 130 passed, 2 failed, 1 skipped. EditMode 124 passed, 1 skipped. CartCampusTests 3 of 3. CartDriveTests 2 of 4, the two known failures (BrakeTip_TipsBeyondHandLimit; Lip_SlowCasterStall, 10 of 13 cells).
Grass: passes with the burst Jih allowed (4.59 N.m per motor, only for driving back onto the walk). The other drives keep 2.29 N.m, and the way back at 2.29 is still run and printed beside it: on the lawn the cart gets 0.73 m where it gets 5.92 m on the walk. Whether a real motor can give the burst is for the bench.
Route: reached in 537.2 s, 319.8 m driven, 0.00 m on lawn, at most 0.34 m off the line, pitch at most 4.8 degrees. Curbs and ramps 6 of 6. Batches 5256 (limit 5400), 5517 (5900), 1513 (1600).
Pictures: a session that built nothing looked at 24, once, by eye. The Student Union's east ramp joins the paving at its foot and the landing at its door. Woodmar's and 169th Street's drives join their streets.
NOT corrected, though round 8 meant to: a thin green line still crosses the road at the model's edge at 173rd Street and at 169th Street; kerbs, walks and lane paint change there at once.
Also seen: kerb ends stand as stubs on the walk at the bus lane ramp, the main crossing and in `street_traffic`; the residence car park's hatched crossing has a ramp at one end only (`car_park`); the Union ramp's grass bank is a flat dark green,
with a sliver of grass at the planter and bushes through the rail; the car park north of 169th Street is cut off straight; ragged lawn points there; the plaza corner's ramp has a sharp corner out in the asphalt; two drives end at a wall without a garage door.
Not checked: flicker (still pictures). `check_cart.py --quick` was not run.
Next: round 9 takes these, the green line first; pushing rounds 7 and 8 is Jih's choice.

## 2026-12-30 (campus round 8: what Unity's pictures of round 7 showed wrong) · Claude, the campus session in the cloud · feat/campus-round-8
Goal: Jih, 24 Dec: "keep improving it. recursively do it til the campus is done". Outdoors only. Nothing pushed.
Did: the Student Union's east ramp redrawn where the 2023 photo has it, a curved 1 in 13 ramp from a paved court to the bay between the two low side buildings; the 2018 laser points give the heights (the old
place was lawn 0.9 m up). One mouth for Woodmar Avenue's two drives; the alley at x -119 to 173rd Street; 169th Street's three driveways and the car park behind them, which a kerb closed off; two ramps at the
north car park's plaza corner without the lone round of kerb; the bus lane ramp's slope carried under its kerb (ledge at most 14 mm, was up to 55).
`tests/campus_ways_check.py` also rolls down ramps that belong to a building: round 7's Union ramp fails it, Powers' and the new one pass. The ledge limit of `campus_graph_check.py` goes from 8 to 7.
Unity code, NOT compiled (no Unity in the cloud): `CampusLifeBuilder.cs` draws the far streets as wide as they leave the model and cut along its edge, against the green line at 173rd Street.
A test changed: `CartCampusTests` "one side on the lawn" starts at x -70.4, not -69.9, because the walk's edge moved to -70.45 in round 7. Nothing else in the grass test is touched by this round; the burst Jih allowed is joined in from round 7.
Evidence, SIMULATION ONLY: the final build passes all 15 checks that need no Unity: ground, buildings, landmarks, props and truth layers, 344 ramps, streets, kerb jogs, paths v1.0, graph (7 ledges, none on the route), ways, rules, markings, walk lines; 52 navigation tests. Route 325.5 m, 336 points, 800 links. `check_cart.py --quick` was not run.
A reviewer who had built nothing looked at each place from above and in 3D and found eight things; the five larger ones are corrected and were looked at again: four good, the house walk not finished.
Not done: Peregrine's hatched crossing (three such places match the photo; the spot in Unity's picture was not found), the main drive crossing's curved ramps, a street along the model's west edge at x -277,
Gyte's north ramp that goes down, small steps where lawn meets a dropped kerb, a house walk at (-177, -438) that stops 0.6 m short of the kerb. Guesses are in `docs/reports/2026-12-27-what-marks-are-for/`.
Next: Unity on the Mac, on Jih's yes.

## 2026-12-30 (GitHub's campus check gets its missing package) · Claude, the campus session in the cloud · fix/ci-laspy
Did: the `unity-export` job failed on main at fdcdf5d: `tests/campus_kerb_evidence_check.py`, new in round 6, reads the 2018 lidar with `laspy`, which the job did not install. It installs `laspy[lazrs]` now.
Evidence: in a clean Python environment with exactly the job's packages and a fresh clone of main, that check and the three after it pass. The campus itself was not at fault; the seven checks before it had passed on GitHub.

## 2026-12-30 (the grass test may use a short motor burst for the way back) · Claude, the campus session in the cloud · feat/campus-round-7
Goal: Jih chose "Allow the short burst" on 30 Dec: only for driving back onto the walk, the limit per motor goes from 2.29 to 4.59 N.m (half of stall); the other grass drives keep 2.29.
Did: `CartCampusTests.Grass_HoldsTheCartBackAndItGetsBackOntoTheWalk` sets the limit per drive. The pass line is unchanged. The same drive at 2.29 N.m still runs first and is printed beside the burst.
The weak result stands, SIMULATION ONLY: at 2.29 N.m, what a motor may give all day, the 22.5 kg cart got 1.47 m in 20 s and stayed on the lawn; loaded to 27.5 kg it would need 2.6 N.m before it moves (worked out). The grass numbers are chosen, not measured.
Not run in Unity yet, not even compiled there: it may still fail. The docs' older grass rows are for the 16.9 kg cart.
Next: the next Unity run on Jih's Mac; whether a real motor can give 4.59 N.m for that long without overheating is for the bench test.

## 2026-12-30 (campus round 7 in Unity: no new failure, the cart drives the route; nine things to fix in the pictures) · Claude, the campus session in the cloud and on Jih's Mac · feat/campus-round-7
Did: ran 5d6668e in Unity on Jih's Mac, in the separate copy, on Jih's go for the test only. `build_all.py` (307 s) and `BuildAll` (26 s) pass, `Report` 0 errors and 0 warnings.
Tests, SIMULATION ONLY: EditMode 124 passed, 1 skipped. CartCampusTests 2 of 3, CartDriveTests 2 of 4, the same three failures as round 6 (grass; BrakeTip_TipsBeyondHandLimit; Lip_SlowCasterStall, 10 of 13 cells).
Route: Student Union to Calumet Hall reached in 537.1 s, 319.8 m driven, 0.00 m on lawn, at most 0.34 m off the line, pitch at most 4.8 degrees. Curbs and ramps 6 of 6. Batches 5210 (limit 5400), 5700 (5900), 1524 (1600).
Found in the pictures, not fixed: the Student Union's east door ramp ends in lawn about 9 m from the nearest walk (no check rolls down ramps of the landmarks layer: `campus_ways_check.py` should);
a grass strip across the Woodmar driveway at (-177, -445); the green hairline at 173rd Street's west edge (x -280) is still there and the street narrows there; a kerb stub and an 18 to 55 mm ledge at x -74.4 to -74.8 by
the bus lane ramp; jogs at the main drive's crossing ramps; ragged grass at 169th Street's driveways; loose kerb bits by a ramp (`street_traffic`); the Peregrine car park's hatched crossing has a ramp on one side only.
The grass test's "one side on the lawn" start (x -69.9) now lies on the walk, whose west edge moved from x -69.95 to -70.45: that part tests no grass until its start is moved.
Not checked: flicker (still pictures). Nothing pushed.
Next: `docs/reports/2026-12-27-what-marks-are-for/` lists these; fix, build, check, Unity again.

## 2026-12-29 (campus round 7: streets, marks and ramps as what they are for) · Claude, the campus session in the cloud · feat/campus-round-7
Goal: Jih, 27 Dec: "ok keep fixing exteriors", first the walking lines and the ramps for the disabled, "not blobs and splats and draw what it is seen, use logic", "no to interiors only. exteriors".
Did: about 140 driveways with flared mouths and the sidewalk carried across, verges as lawn, walks as strips of one width, alleys, car parks with their stalls and wheelchair symbols;
ramps at 21 access aisles and at doors of the Student Union, Powers, Gyte, Anderson and the Schneider Avenue Building; route links go up the real curb ramps (`tools/campus_ramp_links.py`).
New check `tests/campus_ways_check.py`: a wheelchair rolled from every crosswalk, access aisle and ramp must reach a walk; it found 67 faults in round 6, now 2 (access aisles whose way on the photo does not show).
Three looks at every 60 m of campus, photo beside model, by reviewers who had built nothing; the last found 37 smaller things, corrected but for the ones under trees. `main` (ddb6b2e) is merged in.
Evidence, SIMULATION ONLY: the final build passes every check that needs no Unity: ground, buildings, landmarks, props and truth layers, 343 ramps, streets, paths v1.0, rules, markings, walk lines, kerbs,
crowds, 52 navigation, 31 tool and 63 bridge tests. Ledges beside ramps 42 to 8, none on the route (limits lowered). Route 325.5 m, 334 points, 792 links. `tools/check_cart.py --quick`: 0 fail (2 below aim, 2 not run).
Not done: not run in Unity (the bus lane ramp and the main drive's crossing ramps moved, so the route must be driven again); Gyte's north ramp, which goes down 1.3 m, is not built;
guesses are listed in `docs/reports/2026-12-27-what-marks-are-for/` for a look on campus. Nothing pushed.
Next: Unity on the Mac, then Jih decides on pushing.

## 2026-12-30 (campus round 6 joined with main and merged) · Claude, the campus session in the cloud · feat/campus-round-6
Goal: Jih chose "Merge both to main" on 30 Dec for round 6 (this repository and the private interiors).
Did: joined with main at ddb6b2e, then at 7cbf41e (pull request 100: comments, settings and unused parts; the campus build does not read them). Clashes only in three Unity pages, this log, the status page and `state.yaml`: main's pages kept, every log entry of both sides kept.
Evidence, SIMULATION ONLY: campus built again from the joined version and every check outside Unity run on it. Unity ran round 6 on 27 Dec, before the join, and round 7, which contains this join, on 30 Dec.
Known: `Grass_HoldsTheCartBackAndItGetsBackOntoTheWalk` is red with the 22.5 kg cart; Jih allowed a short motor burst for one part of it, which follows with round 7. The route map's ids changed: whoever loads it (Andre's rerouting) must take the new file.

## 2026-12-29 (the four pages brought up to date with steering and position) · Claude, for Jih · docs/four-pages
Goal: Jih, 29 Dec: "Yes, update both", to bringing pull requests 98 and 100 up to date with `main`. Jih still reads this one before it merges.
Did: `main` merged in. `docs/architecture.md` stays deleted; what pull requests 91 and 95 had put there and in the old tables is now in the four pages:
position and Nav2 steering exist in `cart_navigation/`, simulation only, and nothing on the real cart feeds them. `README.md` still called position and the
motor driver "missing"; each now has its real level.
Evidence: `tests/docs_links_check.py`, the route, speed and size checks, `tools/quality/check.py`. Words only: no code or number changed. Unity not run.
Left: no pass line exists for the position program on a real recording; that is Jih's to set.
Later the same day: Jih's changes of 29 Dec, as Jih's agent passed them on: $3,500 in all without tax and shipping, Jih makes every decision and the teams review, the cart must
work without the Jetson. Those lines are corrected in the pages, `log/STATUS.md` and `log/BLOCKERS.md`. The cart is being redesigned, so parts, weight and wiring are not
touched: the pages carry a note. Open: what happens if a Pi 5 is too slow, since the way out through the Jetson is gone.

## 2026-12-27 (four main pages for the docs) · Claude, for Jih · docs/four-pages
Goal: Jih, 27 Dec (UTC): "make the documents human readable, easy to find and well documented for anyone to reference", and "these rigurous
testings for sim will be converted to irl?". Jih chose four main pages and sees them before they merge.
Did: new `docs/how-we-test.md`: which simulation tests become real tests, with pass lines, and which do not. `docs/how-it-works.md`,
`docs/cart-explained.md` and `docs/roadmap.md` took in `docs/architecture.md`, `docs/current-design.md` and what still holds in
`docs/design-v2.md`. The first two are gone; the third is now `docs/reports/2026-12-02-bare-bones-design/`, with its sources.
Also: the wiki said `main` is protected (it is not) and left out the drivetrain repo.
Evidence: `tests/docs_links_check.py`, the route, speed and size checks. Words only: no code, number or test changed.
Left: no pass line exists for unplugging a sensor or for the distance to a bench; new tests wait for Jih.
`log/STATUS.md` opened with one paragraph of old updates about 1,500 words long; it now points here, where those entries are.
Older entries and dated reports still name the three old pages; they are not edited.

## 2026-12-27 (stale code, comments and settings) · Claude, for Jih · clean/stale
Goal: Jih, 27 Dec (UTC): "look everywhere for stale code, stale everything, bad info anything". This is the code; the pages are another pull request.
Removed: seven parts nobody uses any more from `params/components.yaml` (ultrasonics, rear camera, Teensy, USB-I2C bridge, LTE router, 24 V 50 Ah
battery: D-011, D-013, D-015; aluminium base plate: the CAD's floor is HDPE); the `--views` option of `tools/street_view_walk.py`, which wrote a file for a
Gazebo tool that is gone; three keys of the old Discord bot (D-006) in `.env.example`; three Gazebo or solved issues in `log/state.yaml`.
Moved: `tools/base_sizing.py` into its report of 2 Dec, the only place that uses it.
Corrected: 22 Unity files said they had never been compiled or run in Unity (compiled since 10 Dec, in Play mode since 17 Dec); four skills still waited for Adrian's approval of mass and
geometry (paused by D-031) or said Unity has no tests for lips and braking; `params/cart.yaml` said there is no CAD; error messages told people to
run `colcon build` for the campus; the Pi's line in the parts list lacked routing (D-033).
Evidence: `params/cart.yaml` has the same values; `tools/check_cart.py --quick`, the placement, power and mass tools and `base_sizing.py` print
the same as before, apart from one corrected sentence and run times; the C# is the same once comments are taken out. Not run in Unity.
Found, not changed: two Unity drive tests still ask for 0.9 and 0.85 m/s, but the cart does 0.60 at most since 26 Dec (`CartCampusTests` route,
`CartDriveTests` lips), so the route test asks for more than the cart can do and the last column of the lip table no longer matches Gazebo's. They need a run in Unity.
Next: the Gazebo-only options of `tools/gen_campus.py` and the unused C# methods, after campus round 6.

## 2026-12-27 (the position program brought up to date and merged) · Claude, for Jih · feat/cart-position
Goal: Jih, 27 Dec: "ok sure to all", to "Position, PR 95: merge it after 91?", asked with "8 of 95 planted faults still got the cart lost without it noticing".
Did: the steering branch (pull request 91) with today's `main` merged in. Clashes only in pages and this log. `docs/how-it-works.md` and `docs/architecture.md` now say what
is simulated and what the real cart still lacks.
Evidence, SIMULATION ONLY: the seven drives in the entry below ran with this program. One drive more with Nav2 shut out, as before Start is pressed: the cart stays put, `route_feed`
tries five goals and calls a person after 3 min 40 s.
Next: one real drive with the L2 and a GPS receiver recorded.

## 2026-12-27 (Nav2 steering brought up to date and merged) · Claude, for Jih · feat/nav2-steering
Goal: Jih, 27 Dec: "ok sure to all", to "Steering, PR 91: merge it?" and "Position, PR 95: merge it after 91?".
Did: `main` merged in: driving by hand, creeping home, the checks on size and links. The clashes were in this log, `log/STATUS.md` and the list of
ideas; no line about driving or stopping clashed. The short status page of pull request 99 is kept, with one row added.
Evidence, SIMULATION ONLY: seven more drives with the new stop code, together with the position program: five of 70 to 90 m arrive (moved cars, no GPS and
snow among them), a dead lidar and a wrong map end with a call to a person, nothing touched. 37 steering tests and the page checks pass.
Found: since driving by hand is on `main`, the mux shuts Nav2 out until someone presses Start, and `route_feed` does not know it. Written in
`cart_navigation/README.md`, not changed in the code.
Next: the position program (pull request 95). Before the real cart: `route_feed` should wait for Start, if Jih wants that.

## 2026-12-27 (stale pages, all repos) · Claude, for Jih · docs/stale-facts
Goal: Jih, 27 Dec (UTC): "i dont think the overview is updated, update everything look everywhere for stale code, stale everything, bad info anything". This is the words; code and configs are another branch.
Did: `log/STATUS.md` rewritten to one page (5,500 words before; the old text is in git). Corrected: Unity's pages and the wiki still said Play mode never ran; the route
survey "planned for Friday"; `main` "is protected"; blockers on building fronts, simulated people, position and first-pick wheels; six known issues that were Gazebo's or solved;
the old 22 kg limit; "pull request 74" as a place to build from. On GitHub: the organization's front page, firmware's and perception's to-do lists, issues 2, 19, 20, 25 and 39;
16 (curb sensors, solved in simulation) and 4 (shell, D-012) closed.
Evidence: `tests/docs_links_check.py`, route, speed and size checks, `tools/quality/check.py`. Words only: no code, number or test changed. Unity not run; its results are quoted from the entries of 25 Dec.
Not touched: Thomas's and Andre's repos. Left for Jih: draft pull request 98 (four main pages).

## 2026-12-27 (round 6 again in Unity: the cart drives the route) · Claude, the campus session in the cloud and on Jih's Mac · feat/campus-round-6
Did: ran dad1fb2 in Unity on Jih's Mac, in the separate copy. `BuildAll` and `Report` 0 errors, EditMode 124 passed and 1 skipped.
Route: Student Union to Calumet Hall reached in 536.8 s, 319.8 m driven, 0.00 m on lawn, at most 0.34 m off the line. Curbs and ramps 6 of 6; the bus lane ramp is climbed.
Still red: the grass test (the cart's weight, 0.73 m in 10 s, not back onto the walk; Jih has the choice) and the two known `CartDriveTests`.
Seen in the pictures: the ramp is one slope, the kerb across 173rd Street is gone. Left: a ledge of 15 to 54 mm at the ramp's west edge (x -74.6 to -75.0, y -34.5),
about a metre from the route; a hairline of green on 173rd Street at x -280.
Joined with `main` (b1ae5e0), which changed documents only: the tested model is the same. Render budget and frame times not run again.
SIMULATION ONLY. Next: Jih decides about merging; then the 42 ledges beside ramps and the indoor leftovers.

## 2026-12-27 (round 6 in Unity: a ledge at the bus lane ramp) · Claude, the campus session in the cloud and on Jih's Mac · feat/campus-round-6
Did: ran round 6 (fb8ee45) in Unity on Jih's Mac, in a separate copy. `BuildAll` and `Report` 0 errors, EditMode 124 passed and 1 skipped, render budget and both
Play mode walks pass, `CartDriveTests` only the two known failures. All three `CartCampusTests` failed; on 25 Dec all three passed.
Ramp and route: the bus lane's curb ramp, moved to its kerb in this round, stood square to a kerb that runs askew across the walk, so its side cut the walk off with a
ledge of 21 to 56 mm; the cart stopped there, 55.5 m into the Union to Calumet route. The ramp's sides now follow the walk (`along:` in `ground.curb_ramps`).
Every cloud check had passed: `campus_paths_check` lists the step but never fails on it. New finding `ledge` in `tests/campus_graph_check.py`: a step over what the cart
climbs on a wheel's line within 1 m of a curb ramp. It fails the pushed round 6 at that ramp. Limits: 0 on the route, 42 elsewhere (walk lines that pass beside the
real ramp, mostly at street corners: next round).
Grass: not the campus. The cart of tenth-round CAD weighs 22.51 kg (16.98 before), so at its all-day torque (2.29 N.m a motor, 47.7 N) it barely beats the lawn's chosen
drag (44.2 N): 0.73 m in 10 s, and it doesn't get back onto the walk. The test is not changed; it stays red until Jih decides (`log/BLOCKERS.md`).
Also: a kerb across 173rd Street at the model's west edge is gone. Seen in the pictures and good: the houses' walls and roofs, the walk edges on 173rd Street, the glazed
link at Potter. Not good yet, indoors: light round Nelson's east door, pale strips in Griffin's ceiling, posts between some inner double doors.
SIMULATION ONLY. Next: `CartCampusTests` again on the Mac with this version; Jih's choice about the grass test; the 42 ledges.

## 2026-12-26 round 6 (kerbs in the shade, a council, the route map) · Claude, the campus session in the cloud · feat/campus-round-6
Did: Jih, 25 Dec: "keep testing, council test, add rigurous harnesses". Report: `docs/reports/2026-12-25-kerbs-in-the-shade/`. Three people who built
none of round 5 judged it apart from each other (photo, Indiana's rules, does the cart get through) and found about 70 faults every check had passed.
Corrected on the photo with its shadows lifted: 162 curb ramps in their kerbs and apart, kerbs that stepped sideways, walks, islands and corners; every
half metre of kerb has a source, 2.3 % is a guess. The route graph is joined (13 pieces to 4) and has the sidewalks and painted crossings of the streets.
Unity scripts, NOT compiled or seen yet: `CampusLifeBuilder.cs` (stand-in houses have all walls and both roof sides, streets start at the model's
edge); solid outside doors close against a stop.
Two later looks by others found 15 more faults, then 2 made by the corrections; what the photo can settle is corrected. A last look, 26 Dec, at ten places: on the route, the
curb ramp at the bus lane stood 0.8 m behind its kerb; corrected, with two smaller edges.
Four new checks in CI, each with a planted fault: kerb evidence, curb ramps, route graph, kerbs that step sideways.
`docs/unity/` and the wiki no longer say that Play mode was never run.
Results, SIMULATION ONLY, cloud build: every `build_all.py` check and every check `CLAUDE.md` names passes, `unity_bridge` 63 passed. Paths (v1.0): Union to
Calumet Hall 0 model faults, campus 29 (one is the fenced substation's pad, an island in earnest), 104 of 120 doors.
Code: the new checks of pull request 77, tried on this round, found 19 things (long functions, unexplained `noqa`); corrected. The joining of
walkway lines is `tools/campus_join.py` now; `_halls.py` no longer takes a step's bricks from whatever came before the loop. The graph, the
landmarks GLB and the kerb readings are byte for byte the same before and after.
Route graph: points and ids changed again (348 points, 850 links): tell Andre before a merge.
27 Dec: joined with `main` (be6d2a8: split files, new cart, 0.55 and 0.60 m/s, driving by hand); every GLB is byte for byte the one of 26 Dec, all checks run again.
Not run in Unity yet when this was written.
Next: the Unity test on Jih's Mac (look at the houses' roofs, the streets' ends, 173rd Street's walk edges, Nelson's east door); the visit list.

## 2026-12-27 (which computer does what, and other outdated facts) · Claude, for Jih · docs/computers-and-status
Goal: Jih, 27 Dec (UTC): the docs match tonight's decisions: "the Jetson runs the AI; the Raspberry Pi 5 does routing, the controller and
everything low level. Andre's averages keep the rerouting timing." The AI is for a stuck cart, tested in simulation only.
Did: corrected `docs/architecture.md`, `how-it-works.md`, `cart-explained.md`, `design-v2.md` and two wiki pages. Also outdated: the wiring
called a sketch, the motor controller's timeout, Unity's cart tests called missing, and three rows in `log/STATUS.md`.
Evidence: `tests/docs_links_check.py`, the route, speed and size checks. Words only: no code, number or test changed.
Decided by Jih the same night: D-033 records the split and leaves D-015 as it was, and "back off" is not one of the AI's choices.
Not measured: whether a Pi 5 carries Nav2 and routing together (`log/BLOCKERS.md`).

## 2026-12-27 (a dead LiDAR: a person may creep the cart home) · Claude, for Jih · feat/creep-home
Goal: Jih chose it on 26 Dec: with a silent LiDAR the cart stops, and a person may drive it slowly by hand while a button is held. Until now it stayed blocked for everyone.
Did: X / Square on the pad: 0.2 m/s and 0.3 rad/s at most, only while a LiDAR and nothing else is silent. Needs a press made after the LiDAR went silent; ends on
letting go, a dead pad, or any change in which LiDARs are silent. Drop-offs and what the other LiDAR sees still stop it. Never for autonomy or the keyboard. The rule is in
`hand.py` (rule 6) and again, on its own, in `safety_monitor.py`; `creep_speed` is in `params/cart.yaml`; every use is in the cart's log. X does nothing until
`tools/check_pad.py` has asked for it.
Found by a second agent trying to break it, all fixed: people walking in were missed when scans came 0.4 to 0.5 s late (also outside creeping); with the second LiDAR
dying as well the cart could start again without a new press; X was live on a pad checked before the button existed; an older keyboard command could slip out at 0.2 m/s;
the guide promised that a dying 3D LiDAR's few points still stop the cart (they do not: it now says so); the speed cap was not really tested.
Evidence, SIMULATION ONLY: `cart_perception/test` 311 passed (46 for creeping; 23 deliberate faults put into the new code, all caught), `tests/test_cart_log.py`
17 passed; about 1.6 million random values the same as on main while X is not pressed; real ROS 2 Jazzy in the cloud: `tests/teleop_mux_check.py` 28 of 28,
and the real mux, `hand_drive` and safety monitor together with made-up sensors: every step as described.
Also: `tests/teleop_mux_check.py` failed in about one run of four, on main too: it looked for the keyboard's command after 1.0 s, just when the switch
from autonomy to the keyboard ends (zero for 0.5 s, then 0.5 s until the mux lets go). It now waits 1.6 s.
Didn't finish: no real pad, LiDAR or cart. With both LiDARs dead only a drop-off stops it: the person is the lookout.
Next: Jih runs `tools/check_pad.py` with the real pad (it now asks for X too), then unplugs each LiDAR with the wheels off the ground.

## 2026-12-26 (a reviewer for what the checks cannot see) · Claude, for Jih · feat/code-reviewer
Did: `.claude/agents/code-reviewer.md`, an agent that reads one change and reports. It looks for what `tools/quality/check.py` cannot find.
`tools/quality/review_case/` is a made-up change to test it with. CLAUDE.md section 9 says when to use it.
Evidence: one run, 26 Dec: 8 of 8 planted faults, no false alarm, two real extras (`review_case/README.md`). One run says little about how
often it misses; repeat it after every edit.
Not done: it does not run in CI. That would need a paid API key.

## 2026-12-26 (the dated reports in one index, dead links found by CI) · Claude, for Jih · docs/links-and-index
Goal: Jih, 26 Dec: "clean the docs and everywhere".
Did: `docs/reports/README.md` lists all 48 reports by subject and says they describe their own day; `docs/reports/` had no page of its own.
`tests/docs_links_check.py`, new in CI, fails on a link or a file path that leads nowhere in the pages and skills that describe today, and
on a report that the index misses. The log, the decisions and the dated reports are not read: they may name what is gone.
Found by it and fixed: `cad-iterate` sent people to `cad/src/body.py`, which is gone; two paths in `docs/unity/python-bridge.md`.
Not checked: addresses on the web, and anchors inside a page.
Also: `tools/quality/check.py` read types from whatever Python packages a computer had, so CI found problems that a run at home did not.
It no longer looks at installed packages: two environments, one with numpy and shapely and one without, now both count 957.

## 2026-12-26 (one copy of each small campus helper) · Claude, for Jih · clean/shared-geometry
Goal: Jih, 26 Dec: clean the code. First the copied helpers that `tools/quality/check.py` found.
Did: `tools/geo2d.py` (point in a ring), `tools/xy_args.py` (a place such as `-72,-261.2` on the command line) and `tools/masks.py`
(grow, shrink, blur) replace the copies in twelve campus tools. Three unused names removed on the way. Tests in `tools/tests/`.
Left on purpose: the copies inside `tests/unity_*_check.py`, because a check that shares code with what it checks cannot find that
code's mistakes. The copies in the files of the running campus round wait until it is merged.
Evidence: the campus was built twice, with the old and the new tools: every generated mesh, texture, manifest and GLB is the same, apart from
the commit and time stamps and the code's own hash in `painted.json`. `build_all.py` passed every check on the new build. 8 new tests.
Next: the same copies in the files of the running campus round.
After the merge with main also in two landmark parts (`nelson.py`, `campus_items.py`): `campus_landmarks.glb` byte for byte the same.

## 2026-12-27 (ask the pretend cart why it stopped) · Claude, for Jih · feat/ask-the-cart
Goal: Jih, 25 Dec: try the new tools that suit our cart; this one is ROS MCP with Inspect AI, in simulation only.
Did: `tools/ask_cart/`: the real mux, curb detector, 3D lidar check and safety monitor (pull request 74, `4d07596`) with pretend sensors, motors
and route follower, in a network with no way out; ROS MCP cut down to looking; 24 frozen cases and 5 unlisted breakdowns, pass lines committed first.
Results, COMPUTER ONLY, not Unity (Unity has no ROS 2 link): Claude 24 of 24, a script without AI 24, the monitor's first word 14. Unlisted
breakdowns: Claude 5 of 5, script 0. `test_read_only.py` 19 passed. Pages: `docs/ideas/2026-12-25-ros-mcp.md`, `-inspect-ai.md`.
Found: ROS MCP can drive and can be pointed at any address; rosbridge asks for no password (a small program drove the pretend cart 1.2 m).
Neither goes on the real cart as it is.
Speed: the pretend cart drove at 0.55 m/s, the normal speed in `params/cart.yaml`.
The bench was tidied for the code checks on 27 Dec; on the 24 cases again the script got 24 and the first word 14. Claude was not asked again.
Not repeated with the newer stop software that is on `main` since: it has more reasons to stop.
Next: the script as a "why am I standing still" line on the cart.

## 2026-12-27 (a check holds the pages to the cart's size and weight) · Claude, for Jih · feat/cart-size-check
Did: `tests/cart_size_check.py`, a CI step: the live pages must give the drawn size (or the params' limits), the empty weight, the weight limit and the drive wheels of
today's cart. Like the speed and route checks; dated reports and the log are not read.
Evidence: `tests/cart_size_test.py`, 22 cases; run on main before the pages were matched, it lists the old numbers that were there.
Not caught: casters, brakes, driving time, and a size written with only one or two of its numbers.

## 2026-12-27 (every page gives the new cart) · Claude, for Jih · docs/match-new-cart
Goal: Jih, 26 Dec: "everything has to coincide". The new cart (tenth CAD round) and the new stop rules are on main; the pages still described the cart before them.
Did: `docs/current-design.md` is one current design, no longer "on main today" beside "in review", and sends the reader to `docs/cart-explained.md` for the rest. Size,
weight, limit, wheels, casters, brakes, driving time and cargo box corrected in the README, how-it-works, ideas, roadmap, architecture, the CAD questions, the research
goals, the wiki, the route survey and `cad/README.md`; links to pull requests 73 and 74 now go to the reports. The picture of 25 Dec is replaced by `cad/renders/cart_iso.png`.
Evidence: `tests/route_numbers_check.py`, `tests/cart_speed_check.py`, a link check over every page and `tools/quality/check.py` pass. Words and numbers only: no code, no parameter.
Left as they were: the approved buying plan of 2 Dec (older wheels and casters, no brakes; a note on it now says so), reports and older log entries.
Not done: nothing fails yet when a page copies an old size or wheel; the speed and route checks do that for speed and route only.
Next: that check; then move what is still true in `docs/design-v2.md` into the current page.

## 2026-12-26 (driving by hand: merged with the new stops, and reviewed) · Claude, for Jih · feat/drive-by-hand
Goal: bring `feat/stop-on-silence` and main into this branch, then try to break it.
Did: `hand_drive` stays, `teleop_twist_joy` is gone, speeds come from `params/cart.yaml` only. The safety monitor has both: the short distances
of inching, and the new stops for turns, silent `/odom` and an old curb limit. Inching keeps the turn check at its full 5 cm. `hand.py`'s `joy()` is
split into named steps (1.5 million random steps gave the same answers before and after); the tests are now in `test_hand.py`, `test_one_pad.py` and `test_doors.py`.
Fixed: (1) while inching the status, and so the log, named the wide corridor's distance (a door frame's), not the one that counted; (2) `tools/read_log.py`
had no words for a refused turn or for silent wheel sensors; (3) `tools/check_pad.py` crashed on Windows, and spoiled the settings when it wrote a second
time after a pad name with a quote in it; (4) the mux check killed every `hand_drive` on the computer, now only its own.
Tried and held: other pads, a twin beside the right one, a wrong name, reconnects; a dead link with the stick held; Start early, held, or with a
silent sensor (3,000 random runs, no wrong start); recorder hung, killed, disk full.
Found, by design or open: a twin pad **alone** counts as the checked one unless `--only-this-one` was used; a pad lost while the cart drives
itself does not stop it; no driving by hand while a sensor is silent; a clumsy driver gets stuck half through a door (48 of 60 made-up tries got
through in 25 s, 2 touched the frame). All in `docs/drive-by-hand.md`.
Evidence, SIMULATION ONLY: `cart_perception/test` 251 passed, `tests/test_cart_log.py` 16 passed; real ROS 2 Jazzy in the cloud:
`tests/teleop_mux_check.py` 25 of 25, `tests/teleop_quit_check.py` and `tests/cart_log_check.py` pass (76 MB an hour, a sender waits 6 ms at most).
There, after programs were killed hard, a new `hand_drive` hung in Fast DDS's shared memory and the mux check failed; the cart stayed locked. The
runs that passed used `FASTDDS_BUILTIN_TRANSPORTS=UDPv4`.
Didn't finish: **no real pad, no Pi, no cart.**
Next: Jih runs `tools/check_pad.py` with the real pad, wheels off the ground, and decides whether a person may inch the cart while a sensor is silent.

## 2026-12-26 (one pad only, Start after a silent sensor, a log) · Claude, for Jih · feat/drive-by-hand
Goal: Jih: the cart must listen only to his pad (a Flydigi Vader 5 Pro); after a needed sensor was silent autonomy waits for Start; and "we get
diagnostics if we plug the laptop to it and it keeps a logger".
Did: (1) `cart_perception/pads.py`: `hand_drive` takes `/joy` only while the pad `joy_node` really has open is the one in `gamepad.yaml` and
its buttons were checked. `tools/check_pad.py` asks for each button and writes name and numbers; no ROS. (2) A `no-data:` reason, or no word
from the safety monitor for 0.5 s, ends autonomy; only a new press of Start or `R` after the sensor is back starts it again. The safety
monitor is unchanged today. (3) `cart_log.py` runs `ros2 bag record` on a short list without pictures or LiDAR; `tools/read_log.py --from` copies the newest log and
prints why it stopped. (4) Speeds only from `drivetrain` in the params, with the 0.60 and 0.55 m/s of #78 (same lines) and a new `inch_speed`.
Found: `joy_node` takes the first pad with a matching name, else the first of all; `/joy` names no pad. RoboStack's SDL2 is SDL3 underneath, whose
own Flydigi driver may number buttons differently: `SDL_JOYSTICK_HIDAPI=0` switches it off. Linux before 6.17 does not know this pad over its dongle.
Evidence, no hardware: `cart_perception/test` 216 passed; `tests/test_cart_log.py` 16 passed; under real ROS 2 Jazzy in the cloud `tests/teleop_mux_check.py`
25 of 25, `tests/teleop_quit_check.py` passes, `tests/cart_log_check.py` passes: 75 MB an hour, a sender waits at most 6 ms with the recorder running, hung, killed or the
disk full. Once by hand: the real `joy_node` 3.3.0, `check_pad.py` and `hand_drive` with a pad made up below them (answers of the kernel faked): SDL counted
the same buttons and axes, the numbers fitted, the named pad drove, a second one was ignored. Not kept as a test.
Didn't finish: **no real pad, no Pi, no cart.** The dongle's behaviour when the pad's battery dies is unknown. The laptop's network link to the cart is not set up.
Next: Jih runs `tools/check_pad.py` with the real pad, wheels off the ground.

## 2026-12-26 (a position for the cart, for review) · Claude, for Jih · feat/cart-position
Goal: Jih, 26 Dec: "Yes, start on position", then "Add and open", to a pull request with the position program. It sits on top of the Nav2 steering branch (pull request 91).
Did: `cart_navigation` finds where the cart is: the 3D lidar's cloud laid onto a saved map, with wheels, gyro and GPS, and says "unsure: ..." when it does not know.
`route_feed` then stands, and calls a person after 30 s. It also tries up to four other goals before it gives up, and counts 1.4 m from the end as arrived. New dependency
small_gicp 1.0.1 (MIT), through pip. `position.launch.py` takes the lidar's and the antenna's place from `params/cart.yaml`. 15 tests.
Evidence, SIMULATION ONLY, new random numbers, once: within 0.5 m in 45 of 47 replays, never lost without saying so in those; the whole route 2 of 2; the long routes that failed
before 18 of 18; nothing touched in 47 drives. **One line fails:** long pieces 18 of 21 (line 90 %); the other three stood and called a person. **It can still be fooled:** 8 of 95
deliberate attacks got it lost for 2 s or longer without saying so. All of it in `docs/ideas/2026-12-26-position.md`.
The tested code was written again so that people can read it. The new code gives the same numbers to the last digit in 15 replays and 25 attacks, and the same results with 23
kinds of broken messages. Nine more drives with it: the whole route and six long pieces arrive, a dead lidar and a wrong map end with a call, nothing touched.
Tried and dropped: KISS-ICP and RKO-LIO (lose the way on the L2's pattern), Nav2's AMCL (0.5 to 3 m off).
Not done: anything on hardware; nothing publishes /odom, /imu or /gps, nothing makes the saved map from a recording, no timing on the Pi or the Jetson.
Next: Jih reviews pull request 91, then this one; then one real drive with the L2 and a GPS receiver recorded.

## 2026-12-26 (three faults of the Nav2 steering fixed) · Claude, for Jih · feat/nav2-steering
Goal: Jih, 26 Dec: "Add and open", to the fixes found while testing a position for the cart: into this branch.
Did: (1) the wide costmap is sent whole every time (`always_send_full_costmap`). Before, it went out once, and a program that missed it waited for ever: the
slow starts whose cause was unknown. (2) The planner plans turns of 0.80 m radius, not 0.60 m, the least the controller will drive: at the limit
the cart crept round a U-turn at 0.03 m/s and gave up. (3) The start check reads only the part of the walk map round the cart. With a map of the whole campus it read 40
million cells at every step, and the trip never began. Two tests more, 37 in all.
Evidence, SIMULATION ONLY, with these three, a position program and a change in how goals are chosen, both not on this branch: 47 of 47 starts within 6.3 s, the old long routes 18
of 18 (12 of 15 before). The three were not driven alone, so pass line 4 of `docs/ideas/2026-12-26-nav2-steering.md` stays failed for this branch.
Next: Jih reviews this branch; the position program comes as a pull request of its own.

## 2026-12-26 (main merged into the Nav2 steering branch) · Claude, for Jih · feat/nav2-steering
Did: `main` with the safety monitor (74) and the new cart drawing (73) merged in, so that the steering branch merges cleanly again. Conflicts only in the
log files and in CI's list of tests. The outline Nav2 uses is now the one in `params/cart.yaml`; before, the drives took it from the open pull request.
Evidence: 35 steering tests, the speed, route and code checks pass. SIMULATION ONLY, with 74's last version: 11 of 12 more drives pass; the twelfth is the known slow
stop after a dead sensor (1.05 s, line 0.6 s).
Next: a position for the cart, then the long routes again. That work is not on this branch.

## 2026-12-26 (the result of the Nav2 steering drives) · Claude, for Jih · feat/nav2-steering
Goal: the 72 final drives announced in the entry below, once, against the pass lines written before them.
Results, SIMULATION ONLY: short drives 23 of 23 to the goal by day and 16 of 16 in made-up snow (safety monitor on the cloud without flakes), 10 of 10
call a person when there is no way, nothing touched. **Two lines fail:** long routes 12 of 15 (line 90 %), and 0.95 to 1.53 s to stand after a sensor
dies (line 0.6 s, announced). One contact in a long drive came from a person our test had placed inside the cart.
Found: a hairpin within 1.6 m stops the cart in 3 of 5 later drives; without a real position a 35 m drive drifts 1.2 m; one costmap was silent after 15 of 72 starts
(1 in 5, not 1 in 6 as below), healed by one reset, cause unknown, and it is not the shared-memory transport.
Did: part 2 of `docs/ideas/2026-12-26-nav2-steering.md`, its row in the ideas list, one line in `cart_navigation/README.md`. No code changed.
Next: Jih decides about the snow filter and whether this is kept; a position for the cart, then the long routes again.

## 2026-12-26 (Nav2 steers round things, for review) · Claude, for Jih · feat/nav2-steering
Goal: Jih, 25 Dec: "we don't want the car to be constantly stuck on anything"; 26 Dec: "Open it", to a pull request with the Nav2 steering for review.
Did: `cart_navigation` is now a ROS 2 package: Nav2's settings with the cart's numbers from `params/cart.yaml`, heights over the local
ground so that a ramp is not a wall, a filter for falling snow, a start check, and the route in pieces of at most 10 m. The safety
monitor is untouched and keeps the last word. 35 tests of the logic, run in CI; seven Nav2 packages and scipy in `environment.yml`.
Evidence, SIMULATION ONLY: three rounds of drives with the real Nav2 and pull request 74's safety monitor. The rounds found among others: ramps
taken for walls, gaps too narrow for the safety monitor, the person beside the cart blocking every plan, and a costmap that is silent
after the start in about 1 of 6 starts (Nav2 is then reset once). `navigation.launch.py` was started and its programs came up. The pass lines for
the final drives are in `docs/ideas/2026-12-26-nav2-steering.md`, written before them.
Found while looking for existing functions: `cart_perception.sweep3d` already reads clouds and turns them into base_link, so it is used.
Not done: anything on hardware, Unity (no lidar, no ROS 2 link), a position, the walk map, timing on the Pi or the Jetson.
Next: the final drives, once; then Jih decides about the snow filter in front of the safety monitor (`cart_navigation/README.md`).

## 2026-12-26 (the tenth drawing in the simulators; the cart branch tidied for main) · Claude, for Jih · cad/sensor-mounts
Goal: the drawing's weight, casters and balance changed, so test it again; then make this branch agree with main.
Evidence, SIMULATION ONLY, the last simulated cart against the tenth drawing on the same trips, rules written first: hard 12 m test, failed or dangerous of 400: 54 -> 45 in
simulator 1, 39 -> 33 in simulator 2. Whole route with flat walkways "from memory" (nobody measured them), 325.5 m: arrives alone 58 -> 57 of 60 and 149 -> 149 of 150, no real failure. Not
worse in any test. The steering used there exists only in the simulators. A hard shove forward (34 N.s) tips it in 2 of 20 tries in one simulator and 20 of 20 in the
other, before and after: only a real push test can tell. Earlier whole-route results used 375 m, an old length: about 28 instead of 32 of 100 trips would not arrive by length alone.
Did: main merged (speeds only in `params/cart.yaml`, the stop software, one route length). The code checks found 114 things on this branch, now 0. The safety code in
`cart_base` was cut into smaller steps: old and new gave the same output over 220,000 random steps each. `tools/check_cart.py`: 0 fail, 2 below aim.
**Not ready to build**: the list is in `docs/cart-explained.md`.

## 2026-12-26 (tenth CAD round closed: rubber casters, 23 kg, one command for every check) · Claude, for Jih · cad/sensor-mounts
Goal: act on the review council's findings; put in the project lead's decision (D-032: rubber rear casters, the empty cart may weigh 23.0 kg); clear the leftovers; one page on how the cart works.
Did: the council's findings are fixed in the drawing and the build guide, with a check for each (`cad/src/check_all.py`). A second brake relay K11 and two real circuit boards (Electrical). Casters, limit, parts list and documents follow D-032. New: `tools/check_cart.py` (all cart checks, one table; `--quick` in CI), `tools/weight_checks.py`, `docs/cart-explained.md`. The start test's words name K9 and K11; the motor driver takes its top speed from the params, no copy.
Evidence, drawing, hand sums and program tests only: `check_cart.py` 9 pass, 2 below their aim, 0 fail. 22.51 kg of 23.0, 759.7 x 554.0 x 867.7 mm, 635 parts with no overlap, worst case 28.2 of 30 A. `cart_base` 104, `cart_perception` 18, `unity_bridge` 63 tests passed; `build_all.py` done with no failure. `docs/reports/2026-12-26-cad-round-10/`.
Problems found: two margins are under their aim: tipping forward with badly placed cargo down a ramp 1.12 (aim 1.5), two brakes on 1:12 1.86 (aim 2). Test 13's loaded pull may slip on paper. A shove of 34 N s now throws the cart over its front wheels in our flat model (simulation only); lighter, it survived. The guide called the antenna the highest point; it is the plate behind the 3D LiDAR, 868 mm. The committed parts list and two cut files were older than the model; they are compared now.
Not done: no trip simulated with the new weight and casters; no place for the GPS receiver board and the USB-to-Ethernet adapter; nothing in Unity itself was run; nothing bought, built or measured.
Next: measure one brake (test 0a); find room to move the battery back; place the two boards; weigh the first parts.

## 2026-12-26 (a second agent tried to break the stop software) · Claude, for Jih · feat/stop-on-silence
Goal: somebody who did not write the safety monitor looks for a way to make it drive when it must not.
Found and fixed: a scan that was cut short, or had a dead sector ahead, counted as "clear" and the cart drove on; now any hole over 5 degrees in the
230 degree view is `no-data:2d-lidar`. A thin leg against the bumper, or a hand on the LiDAR, was taken for the cart itself; now it stops driving forward.
Evidence: `cart_perception/test` 153 passed; 13 of the 14 new cases fail without the fixes. Simulation, braking at an assumed 0.8 m/s2, contacts with standing
things: driving 7 of 300 before (main), 0 of 900 now; turning on the spot 128 of 300 before, 11 of 500 now, mostly things behind the LiDAR's view. **Run under real
ROS 2 Jazzy in the cloud**, three times each, publisher killed, time to a zero command: 2D LiDAR and curb sensors 0.37 to 0.42 s, 3D LiDAR 0.34 to 0.47 s,
`/odom` and commands 0.30 to 0.32 s. No real sensor and no cart.
Still open: somebody who walks into the cart's way and never stops is touched in 109 of 200 made-up meetings as long as nothing publishes `/odom` (0 of 200 with it).
A LiDAR that repeats one old picture with new time stamps is not noticed. In a tight corner only straight reverse is left, and nothing watches behind.

## 2026-12-26 (turning beside something, silent odometry, old values) · Claude, for Jih · feat/stop-on-silence
Goal: the rule "stop for anything in front, a silent LiDAR means stop, no driving on with the camera", also for turning and for old values.
Did: (1) `too-close-to-turn`: no turn, on the spot or in a curve, that would bring the cart's outline to within 5 cm of a `/scan` point while it
reacts and brakes (8.4 degrees at 0.4 rad/s). That look alone misses the rear corners, because the LiDAR loses a point long before they get
there, so a point about to drop out of sight is followed 60 degrees on. The other direction and straight driving stay free. (2) `/odom` heard
and then silent for 0.3 s, late or not a number: `no-data:odom`. Never heard: as before, and the status says `odom=never-heard`;
`require_odom` (false) forbids that too. (3) `lidar_obstacles` no longer uses a tilt or odometry older than 0.3 s; a curb speed limit that is
not a number, negative, old or missing can only slow the cart down (0.5 m/s). A negative one used to drive it backwards. (4) `_update` had 35
paths and is now small named methods. Left as they were: reversing at up to 0.3 m/s with nothing watching behind, and starting again by itself
1 s after a silent sensor is back.
Evidence, SIMULATION AND LOGIC TESTS ONLY: `cart_perception/test` 139 passed (110 before; 26 fail on the old code). The split alone: 600,000
random steps, old and new side by side, every output the same. With the new stops: 1,200,000 steps, never faster, never the other way, and every
difference is one of the three new reasons. 400 full turns near thin poles: 163 hit before, 129 with the first look alone, 11 with both, all 11
with a pole behind the LiDAR's view from the start; 55 of 237 harmless turns are refused too. From 0.55 m/s the cart gets 0.38 m (`/odom`,
commands), 0.44 m (2D LiDAR, curb sensors) or 0.49 m (3D LiDAR) after the last message, if it brakes at the assumed 0.8 m/s2.
**Not run under real ROS 2, nothing on hardware.** All limits provisional.
Didn't finish: a turn right after a doorway: the rear corners are still between the posts and the LiDAR has lost them. Beside a wall under 36 cm
from the tyre the cart can't turn away on the spot, and in a 0.85 m corridor it can't turn at all, only drive on: a planner has to know.
Next: a button press before the cart starts again after a silence; `/odom` from the motor driver, then remembering what dropped out of sight.

## 2026-12-26 (people on campus from a class timetable; MiroFish tried) · Claude, a session in the cloud · feat/campus-crowds
Did: Jih, 25 Dec: "add scheduled mirofish for campus. update doc for mirofish simulation, I really need the bot to see that the campus would
behsve like a campus", and to add SUMO and AgentSociety where they fit. New `tools/campus_crowds/` (people from PNW's calendar and a
partly guessed timetable, walked by SUMO 1.29.0 over the route graph, the cart among them with its own stopping rule), numbers in
`params/campus_day.yaml`, check `tests/campus_crowds_check.py`, how it works in `docs/campus-crowds.md`. Pass lines were written before any run.
Results, SIMULATION ONLY, invented people, 60 random weekdays: the cart at 0.55 m/s stuck on 0 of 60 trips (longest stand 52 s), middle
trip 2.3 % slower; at the old 0.80 m/s 1 of 60 stuck, at the same corner; walking speed 1.32 m/s; **the shape of a day FAILS**: the middle walk has 0.28 of the 4-hour count that counts on five US campuses expect. MiroFish's
engine dropped: over 30 minutes for one what-if, and its made-up students copied each other. AgentSociety read, not run.
Records: `docs/ideas/2026-12-26-*.md`.
Not done: PNW's real class times, any count of real people, the same people in Unity.
Next: the real timetable, one 30-minute count.

## 2026-12-26 (buildings.py split into the parts it is made of) · Claude, for Jih · clean/split-buildings
Goal: Jih, 26 Dec: "split the code too". The second of the long files.
Did: `tools/unity_look/buildings.py` (2,393 lines) is now the command only. The code is in `tools/unity_look/building_parts/`: what we know of
each building in `styles.py`, and doors, windows, walls, roofs and slabs, materials, the glTF writer and the manifest in files of their
own; `layer.py` calls them in order. The function that read a door's place from the words had 70 paths through it; each kind of place is
now a function of its own. The names `landmark_kit.py` and the interiors import still come from `buildings`.
Evidence: from the same generator run, `campus_buildings.glb` (8.8 MB) and its manifest are the same byte for byte as with main's version,
except the commit and time stamps. The old and the new reader of door words agree on 10,680 combinations of our notes' words.
18 new tests in `tools/tests/`; CI runs every `build_all.py` check. Unity was not run: its input is the same.
Next: `ground.py`, `props.py` and `landmark_kit.py` after the running campus round is merged.

## 2026-12-26 (unity_export.py split into the parts it is made of) · Claude, for Jih · clean/split-unity-export
Goal: Jih, 26 Dec: "split the code too". The first of the long files.
Did: `tools/unity_export.py` (1,855 lines) is now the command only (128 lines). The code is in `tools/truth_layer/`: reading the SDF,
triangles, shells, doors, front panels, the glTF writer, the manifest, and `export.py`, which calls them in order. The 400-line
`export()` became ten steps. The names other tools import still come from `unity_export`. New `tools/tests/`, run in CI.
Evidence: from the same generator run, `campus.glb` (23.2 MB), `campus_manifest.json` and `cart.json` are the same byte for byte as with
main's version, except the commit and time stamps. Unity was not run: its input is the same.
Next: `tools/unity_look/buildings.py`; `ground.py`, `props.py` and `landmark_kit.py` after the running campus round is merged.

## 2026-12-26 (the cart's speeds are written in one place) · Claude, for Jih · fix/one-speed
Goal: Jih, 26 Dec: the speed in `params/cart.yaml` is the source of truth; everything else agrees with it.
Did: the gamepad's full speed was typed into `cart_bringup/config/gamepad.yaml`; `control.launch.py` now sets it from
`drivetrain.max_speed`. The keyboard teleop reads it too, and Shift can no longer ask for more (with `--speed 0.8` it asked for 1.2).
`teleop_mux_check.py` now starts the launch file the cart uses, gamepad half included, instead of its own copy of the command.
`tests/cart_speed_check.py`, new in CI, fails when code or configuration repeats either speed, or a page names an old one.
New speeds, Jih, 26 Dec: 0.55 m/s when the cart drives itself (was 0.80), 0.60 m/s at most (was 0.85). By hand: W 0.40 (was 0.55), Shift + W
0.60 (was 0.83), the gamepad's full speed 0.60 (was 0.85), its walking button as before. Nothing about stopping changed. The rest of
the new cart (wheels, brakes, `max_decel`) stays in pull request 73.
Found by it: the routing page and the routing skill for Andre said the cart's service speed is 1.0 m/s; it was 0.80.
Motor numbers at the new speeds: `gen_model.py`, `placement_eval.py` and `power_budget.py` pass. By their sums the cart stops in 0.14 m
from its normal speed (0.25 before) and drives 4.2 h by day (3.9).
Cost: in the old simulator one caster needed 0.6 m/s for a 25 mm lip and 0.85 for 30 mm (simulation only). At 0.55 m/s that leaves 20 mm.
Not done: the Unity drive tests have not run at the new limit. They start from `max_speed`, so the results in CLAUDE.md are for 0.85 m/s.
No code on the real cart reads `service_speed` yet: there is no navigation launch. Whoever writes it must read it from the file.
Not changed: speeds that say how a test was driven.
Evidence: the check lists 7 copies before this change and 0 after; planted ones are found. The mux and quit tests run in CI's `ros` job.

## 2026-12-26 (code checks that only let the numbers go down) · Claude, for Jih · feat/code-checks
Goal: Jih, 26 Dec: clean the code and docs, find dead code and bad practice, and add harnesses against bad code. This is the harness.
Did: `tools/quality/check.py` measures lint, types, dead code, copied code and size on `main` and in the working copy, and fails on new
findings only; a CI job runs it. `tools/quality/functions.py "what it does"` searches the functions there are, Python and C#. A Claude Code
hook (`.claude/settings.json`) runs the quick part after each edit. CLAUDE.md section 9 and the pull request template ask for both.
Why this way, and which tools were left out: `tools/quality/README.md`.
Evidence: `tools/quality/tests` 14 passed: every planted fault in `tests/planted/` is found, the good file has none, the hook reports a
planted edit. Tried on pull requests 73 and 74 before they merge: rules that only complained about house style were taken out.
Found on `main`: 1,148 findings. The largest: 165 functions made in a loop that read the loop's variable later, 17 files over
800 lines, a point-in-polygon test written in nine places, 15 functions nobody calls. None is fixed here.
Not done: no C# types or Unity analyzers (they need Unity's assemblies); no formatter, on purpose.
Next: clean one area per pull request; an AI reviewer for what these checks cannot see.

## 2026-12-26 (eight pictures of the old simulator removed) · Claude, for Jih · docs/remove-old-pictures
Goal: Jih, 26 Dec: "old prs and stuff removed since it makes no sense. we want to keep everything up to date with new data".
Did: removed eight pictures of 2 Dec from `docs/img/`, all from the Gazebo simulator that D-024 removed. `campus_aerial`, `campus_calumet`,
`campus_route`, `campus_trees`, `campus_walkway`: the campus is now `docs/img/pnw_hammond_map.png` and the Unity campus. `cart_onboard`,
`cart_three_quarter`, `sim_dashboard`: the cart is now `docs/img/cart_design_2026-12-25.png` and `docs/current-design.md`.
Evidence: each picture was opened; no page, script or test names one, only older entries of this log. Git history keeps them.
Kept on purpose: dated reports and research, and `docs/design-v2.md` and `cad/renders/` until pull request 73 replaces them.

## 2026-12-26 (a check that the pages give the map's numbers) · Claude, for Jih · feat/route-number-check
Goal: the route length and graph size in the pages can't drift from the map again (the entry below fixed them by hand).
Did: `tests/route_numbers_check.py`, in CI's `params` job: works out the route length, nodes and edges from the committed graph and fails when a
live page gives others. Dated records are not read. Also corrected: the wiki source and the `routing-interface` skill called edge ids stable, but
the last two map rounds that touched the graph renumbered over 660 of about 960; the `campus-replica` skill said Unity has no route test, it has.
Tested on the map now on `main`: a second shortest-path method on the drawn lines gives 325.52 m too; no edge's length is more than 5 mm off its
line; every edge of the route but the last is an OpenStreetMap walk and lies on a walk or the service drive in the 2023 photo; the doors are 304 m
apart in a straight line. The last 34 m, at Calumet Hall, are an estimate, and the route starts 6.6 m from SULB's west door: the pages say so.
Evidence: `tests/route_numbers_test.py` in CI (276m, 364 meters and 364-metre count as well). On the pages as they were before the fix the check
finds the wrong numbers, now 0. No simulator was run.
Next: the same for the cart's size and wheels, once pull request 73 merges.

## 2026-12-26 (the route survey shows today's route) · Claude, for Jih · docs/survey-route-now · issue #14
Goal: whoever walks the route measures the right places. The survey's map was from 2 Dec: 364 m, ending 28 m west of today's Calumet Hall door.
Did: map, stop table and 17 expected values in `docs/survey/` redone from the committed map: 325.5 m, one road-level stretch from B1 to C2 (39.3 m),
one drive crossing at E (6.7 m), end at (-76.9, -289.8). The questions did not change. C2's ramp (width, place) is the one read off the 2023 photo in campus round 6, not on `main` yet.
Evidence: stops placed on the generator's route and ramps (within 0.3 m); the picture looked at. Nothing measured on site.
Not done: the fill-in Sheet in Jih's Claude account still has the old values.
Next: walk it (RG-R1), B1 and E2 first: those two ramps are only assumed.

## 2026-12-26 (one route length on every live page) · Claude, for Jih · docs/one-route-length
Goal: Jih, 26 Dec: everything has to agree. The route first; size, wheels, brakes and speed follow the new cart (pull request 73).
Did: SULB to Calumet Hall is 325.5 m, with 285 nodes and 678 edges in the graph: worked out again from the committed map. It measures the planned
line on the map along the middle of the walks; nobody has measured it on foot. It starts where the walk ends, 6.6 m from SULB's west door, and its
last 34 m (the drive and the plaza at Calumet Hall) are an estimate. The other 291.6 m are OpenStreetMap walks, seen on the 2023 photo. The 319.9 m in the 25 Dec entry is what the simulated cart drove: it cuts corners and stops within
1 m of the goal. The wiki source said 276 m (the map of 1 Dec) and an old graph size, `docs/campus-accuracy.md` an old size, STATUS 356 m, and the
map picture rounded to 326 m; all say 325.5 now. The `routing-interface` skill's
1.0 m/s is gone (it points at the params) and its indoor links are 8, 416.9 m.
Left as dated records: this log, `docs/reports/`, `docs/spikes/`, `docs/unity/research/`, and the 356.2 m "in the export of 10 Dec" in
`docs/unity/campus-import.md` and a comment in `CampusScaleTests.cs`.
Evidence: `gen_campus.py` run again: the graph is byte for byte the committed one, route 325.5 m; a second
shortest-path method on the drawn lines gives the same. A script that compares the
pages with the graph found 3 wrong numbers before the edits and 0 after. No simulator was run.
Not done: Andre's page still says 276 m (it is Andre's). The published wiki follows by itself (the entry below).
Next: match size, wheels, brakes and speed when pull request 73 merges.

## 2026-12-26 (the public wiki follows docs/wiki by itself) · Claude, for Jih · feat/wiki-sync
Goal: Jih, 26 Dec: a GitHub job that updates the public wiki each time `docs/wiki/` changes on `main`. It was copied by hand and drifted for weeks.
Did: `.github/workflows/wiki-sync.yml` (pushes to `main` that touch `docs/wiki/`, or by hand from the Actions tab, `main` only) and
`tools/wiki_sync.py`. A page on the wiki is replaced only when its text is one `docs/wiki/` had at some commit. Anything else was typed on the wiki:
the job then writes nothing, shows the edit and fails. Pages only the wiki has stay.
Evidence: `tests/wiki_sync_test.py`, 6 passed (in CI's `params` job). On copies of the real wiki: today's needs no change, the one of 1 Dec ends up
identical to `docs/wiki/`, a second run does nothing, a hand edit stops it. The job's own steps ran against a local copy, never on GitHub yet.
Problems found: GitHub has no permission for the wiki alone, so the job's token can write to the code too, for that job only. `main` has no branch
protection (GitHub's API says so), though `docs/wiki/How-We-Work.md` says it has.
Limits: someone who puts an older copy back on the wiki by hand is not noticed, because that text is one of ours.
Next: merge when Jih says so; the merge changes `docs/wiki/Home.md`, so it is the job's first real run.

## 2026-12-26 (the docs describe the current cart; the six-wheel idea is out) · Claude, for Jih · docs/two-wheel-cart
Goal: Jih, 26 Dec: remove the six-wheel idea everywhere, and describe the current CAD design and the newest perception work instead.
Did: new `docs/current-design.md`: the cart of pull request 73 and the perception of pull request 74 next to what `main` has, and why the cart
is not ready to build. README, how-it-works, architecture, roadmap, design-v2, references, sensors, the wiki source, `cad/README.md`, CLAUDE.md
and three skills point at it or lost their six-wheel text. `docs/cad-research-by-team.md` and `goals/research_goals.yaml` rewritten for this
cart: goals A1, A4 (shell), D2, D3, D6, D7 left the file, their GitHub issues stay. The old spending plan left the budget page (link to its history).
Left as dated records: this log; D-001, D-002, D-005 and D-011, now marked as replaced; the reports of 2 and 3 Dec and both spikes, which
already say so where they used that cart; `tools/base_sizing.py`, whose old motors are the comparison in its report.
`params/cart.yaml`: one comment line removed, no number changed.
Evidence: 69 links in the changed pages checked by script; `gen_model.py`, `placement_eval.py`, `power_budget.py` pass; `cart_perception/test` 18
passed, `unity_bridge/tests` 63 passed; the goals file still loads in `tools/seed_issues.py` (dry run). Unity was not run.
Not done: the published wiki and issues 3, 6, 10, 13, 18 and 19 still have old text; they change when this merges. The cart's ninth CAD round
is not on GitHub, so it is not described.
Next: when pull requests 73 and 74 merge, drop the "on `main` today" columns in `docs/current-design.md`.

## 2026-12-25 (driving by hand: a dead pad stops the cart) · Claude, for Jih · feat/drive-by-hand
Goal: Jih asked whether the cart can be driven over Bluetooth. A person always walks beside it; the pad is for moving it by hand, indoors too.
Found, by reading the source of `joy_node`, `teleop_twist_joy` and `twist_mux` (links in `docs/drive-by-hand.md`): (1) Linux keeps a dead
Bluetooth pad's last stick position and `joy_node` repeated it with a fresh stamp, so the cart drove on until the radio gave up: 20 s by
the Bluetooth default, 8 m at walking pace. (2) Once the pad was gone, autonomy had the cart half a second later, unasked. (3) A link
that came back with the stick held drove again. (4) With the outdoor distances the cart cannot pass a 0.80 m door or go near a wall.
Did: `hand_drive` (new node, rules in `cart_perception/hand.py`) replaces `teleop_twist_joy`. A pad drives only after it was let go and a
dead-man button pressed anew. It stops on silence (0.2 s), on late messages, and when nothing on it changes for 0.3 s while it asks for
motion; that last rule also stops a stick pressed against its end stop, and is off for a pad on a USB cable (`pad_link:=usb`). After a
person drove, by pad or keyboard, the cart stays stopped: the mux locks autonomy out until a resume (pad Menu button, `R` in the keyboard
tool, `/drive/resume`), also at start and if `hand_drive` dies. Inching: with the pad's inch button held the safety monitor allows 0.3 m/s,
keeps the cart's width plus 5 cm clear (15 cm outdoors) and stops 0.25 to 0.30 m before a thing (0.8 m outdoors); drops, people walking in
and silent sensors stop it as before, and autonomy never gets these distances. `/drive/hold` is a stop button for a laptop: not an E-stop.
Chosen here, PROVISIONAL, for Jih and Justin to confirm: all of the above and every number in it.
Evidence, SIMULATION ONLY (a faked pad, link and cart): `cart_perception/test` 178 passed (110 old, 68 new; the random run also with 20
seeds; 40 before the review). Link lost with the stick held: told to stop within 0.34 s; standing after 0.45 s and 0.11 m at 0.3 m/s, 0.49 s and 0.16 m at 0.4,
0.67 s and 0.42 m at 0.85, with the untested 2.5 m/s2 braking of the params; 0.71 to 1.40 s with the monitor's 0.8 m/s2. The old chain in
the same rig: 20 s and 8 m. Under real ROS 2 Jazzy (RoboStack, twist_mux 4.5.0, in the cloud): `tests/teleop_mux_check.py` 20 of 20, twice, and once after the review;
`tests/teleop_quit_check.py` passes. **No real pad, no real radio, nothing on hardware.**
Reviewed by a second agent, which broke it with its own tests; fixed, a test each: (1) `joy_node` starts a reopened pad with "all let go", so
a pad that came back with the stick held could drive: letting go must now last 0.3 s; (2) two programs on `/joy` let a dead pad drive: now
no pad drives; (3) the dead-man of a pad not let go first did nothing against autonomy: it now stops it; (4) a button number of -1 meant the
last button; (5) an axis beyond 1 asked for more than full speed; (6) the wide and the narrow 3D reading are two messages, and a command between
them stopped an inching cart at a door for a second.
Didn't finish: no pad is chosen or bought; button numbers unchecked, and on a DualSense our resume number is the R2 trigger (set 9 first); whether a real thumb trips the 0.3 s rule is unknown; no motor driver,
so no battery, fault or speed for a laptop view. `CLAUDE.md` rule 6 still describes the mux check as "gamepad over keyboard over autonomy":
its wording is left for a person to change.
Next: the six hardware checks of `docs/drive-by-hand.md`, first with any pad on a USB cable.

## 2026-12-25 (ninth CAD round: front wheels that hold a shove, the weight with sources, Electrical's new boxes) · Claude, for Jih · cad/sensor-mounts
Goal: anti-tip wheels and arms that hold 800 N; a mass budget with a source for each weight and real cuts toward 21.0 kg; fix placeholders.
Did: nylon wheel Blickle PO 50/8G (1,864 N standing) on an M8 screw; each arm now has a plate across the frame's front, a bolted angle, a screw in the rail's tapped end and a block under a rear lug. Casters and bucket are real products with published weights (Blickle LKPA-POA 150G, Utz EUROWAVE). Lighter: floor 1/8 in with two windows, tray of corrugated sheet, mast 20 x 20, bucket angles 1/16 in. Electrical's round 9 boxes drawn and in parts.csv, which now has links and prices where a page was read.
Evidence, drawing, hand sums and a linear study only: one arm alone at 800 N up and 480 N sideways, least factor by hand 1.98; study 1.59 except one node on a glued edge (1.05 to 1.35). `cad run src/checks.py` ok (579+ parts, no overlap), `gen_model.py` ok at 21.88 kg, `placement_search.py` agrees, `placement_eval.py` no problems, `power_budget.py` margin 1.9 A, `unity_bridge` 63 passed, `cart_perception` 18 passed, `build_all.py` done with no failure. `docs/reports/2026-12-25-cad-round-9/`.
Problems found: 21.0 kg not reached: honest weights added 1.1 kg, the cuts took 1.15 off. With rubber-tyred casters the cart is 22.28 kg, so the nylon-wheel one is drawn: a team decision. The cart is more nose-heavy: braking with badly placed cargo down a ramp tips at 1.02 times what the brakes can do (was 1.15).
Not done: nothing simulated again (caster friction 0.9 to 0.4, new centre of mass); holes for Electrical's boards, F1, S2, rear light hole, clamps, lid notches, splash cover; Jetson hole pattern (not public); prices from Blickle and Utz.
Next: the team picks the caster tyre; move the battery back (the search prefers 80 mm) to win the tipping margin back; weigh the first parts.

## 2026-12-25 (failure rate, rounds 6 and 7, tested on fresh trips) · Claude, for Jih · cad/sensor-mounts
Goal: tall lips and GPS gaps, the two causes of lost trips on the whole route.
Did: compared carts that climb lips; steering that copes with GPS gaps and stops before a lip marked as too tall; three more frozen tests by a team that built nothing. Decided by Jih (card): measure the route's lips before any four-wheel redesign.
Evidence, SIMULATION ONLY: whole route, not arriving 40 % with the 24 Dec cart, 32 % now, 15 % with tall lips fixed first (27 % with the 24 Dec cart). Hard test 15.8 and 11.2 % failed or dangerous (22.2 and 17.8 %). Under 5 % holds in both simulators nowhere.
Problems found: a setting picked after tuning made the cart ask for help in 7 of 10 trips in one simulator; the test caught it and it is off. All numbers assume 10 s GPS gaps; with 20 s at most 10 of 60 trips arrive.
Not done: the steering is only in the simulators, not in the cart's software; the front wheels need a stronger version.
Next: someone walks the route with `lip_survey_sheet.md`; log the real receiver's GPS gaps on the route.

## 2026-12-25 (a second look at the runaway and brake checks in cart_base) · Claude, for Jih · cad/sensor-mounts
Goal: try to break the entry below, by someone who did not write it.
Did: lying encoders, sensors and clocks, late loops and crashes against a motor model of our own. Fixed with tests: between the green button and `reset()` the wheel check slept while the pulses went on, so a shorted transistor drove 1.6 m in 2 s
unseen; a check that crashed, or a port error other than OSError, left the last speed running; a coil, wheel or current reading of NaN passed as good; one trembling encoder count hid a dead wheel; one missing reading ended the excuse of a push.
Evidence: 100 `cart_base` tests, 9 of the 10 new ones fail on the code before; the wiring fault check is unchanged. Pretend parts and hand sums only.
Problems found: each draft for Electrical adds one fault that can keep the brakes open (the pin: when the Pi wants to stop, the button still works; the relay: after the button too); the README now says how to avoid it (4.7k at the pin's transistor, the relay's coil on RUN). An encoder that counts half is not seen at low speed.
Not done: nothing ran on hardware; the recordings behind the 390 trips are not in the repo, so those counts were not run again.
Next: as below.

## 2026-12-25 (a motor runs away or a brake is dead: does the cart cut power and clamp in time) · Claude, for Jih · cad/sensor-mounts
Goal: the red team's open points in `cart_base/`: the wheel-speed check only asked for speed zero and was slow, a dead brake was not seen.
Did: new `wheel_watch.py` joins the older speed rule with a check of the current against duty, battery and wheel speed. Its alarm ends the pulses to relay K8 (motor power off, brakes clamp) and sends duty zero. The pulse pin now stays high when the
pulses end: K8 lets go in 0.20 s on paper, was 0.42. New `RollWatch` (does the cart roll in the 60 s after a stop); the start test can run with one switch for both brakes. `wiring.md` section 12 and the README say what it needs.
Evidence, simulation and hand sums only: on 170 new recorded faults 164 caught within 0.35 s; the six late ones are shorted transistors while full voltage was asked anyway, slowest 2.1 s, one not within 6 s. False alarms 5 in 390 trips, all in trips that
failed anyway (older rule 26). From 0.55 m/s the faulty wheel still rolls 0.48 m on the flat, 0.80 with the slowest parts, and the cart swings by 42 to 67 degrees. 90 `cart_base` tests; the wiring fault check gives the same result as before.
Problems found: that is too far beside people. A standing push against closed brakes finds only 25 % of single dead brakes, because casters standing askew hold the cart too; push and slow roll finds all in our simple model. As drawn it cannot run: the
motors have no power while the brakes are clamped.
Not done: nothing ran on hardware; no node uses this code; whether the RoboClaw's current has a sign is unknown and the check needs it.
Next: Electrical decides on two drafts, an extra pin that opens K8 at once and a relay in the brakes' 24 V lead; the 15 bench steps in `cart_base/README.md`.

## 2026-12-25 (the simulated failure rate, rounds 1 to 5 and a frozen test) · Claude, for Jih · cad/sensor-mounts
Goal: Jih: keep iterating until the simulated failure rate is a good number (goal: under 5 % in both simulators).
Did: five rounds by separate teams (steering, mechanical, electrical, perception, weather, route), then a frozen test run once on fresh trips by a team that built nothing, a whole-route test, and a red team.
Evidence, SIMULATION ONLY, 400 paired trips a simulator: failed or dangerous 22.5 and 18.2 % before, 12.5 and 8.0 % now. Whole route: about 3 in 10 trips do not arrive, no clear gain from the changes. The 5.5 % of 24 Dec does not hold: the
simulators had different trips then. `docs/reports/2026-12-25-failure-rate/`.
Not done: the goal; the red team's findings (a dead brake is not seen in 6 s, GPS that lies, the wheel-speed check) are open.
Next: tall lips and GPS gaps on the whole route; someone walks the route with `lip_survey_sheet.md`.

## 2026-12-25 (eighth CAD round: anti-tip wheels, frame 30 mm forward) · Claude, for Jih · cad/sensor-mounts
Goal: draw package S30 of the mechanical review: the frame 30 mm forward on the drive axle and two free wheels in front that catch the cart when it pitches forward.
Did: new `cad/src/anti_tip.py`: an Alco AL-87501 wheel (2 x 13/16 in, $4.74) a side on a flat 1/4 in arm on the lower rail's outer face, four M5 each, and a 400 mm rail between the arms that carries the foam bumper.
Frame, bucket, mast, casters, battery, electronics and sensors 30 mm forward; drive plates recut. New build step 10, tests 14 and 15, cut file `cut_antitip_arm.dxf`. `checks.py` checks the new parts (views, ramp foot, kerb, turning air, switch panel).
Params, provisional (D-031): envelope length 0.760 (was 0.680: the wheels stand ahead of the frame), footprint x -0.5035 to 0.2565, caster pins x -0.360, body 18.87 kg at x -0.115, cart 21.93 kg of the 22 allowed, new block `anti_tip`.
Not as asked: wheels at y 0.182, not 0.170 (a flat arm on the rail reaches no further in); the switch panel did not move (it would stand 1.8 mm from the tyre); mast at -0.4532.
Evidence, drawing, hand sums and simulation only: `checks.py` ok, 536 parts, none inside another; 32.0 mm under the wheels, touch at 8.6 degrees, 14.2 mm left at the foot of a 1:12 ramp; arm at 420 N: 1.26 before a rail screw slips,
strength study 5.6 on yield straight up; `placement_search.py`, `gen_model.py`, `placement_eval.py`, `power_budget.py` ok; `build_all.py` done, no check failed; `unity_bridge` 63, `cart_perception` 18 passed. Unity not run. `docs/reports/2026-12-25-anti-tip-s30/`.
Second check, by another session: sums redone and agreeing; wheels moved 14 mm back to x 0.216, so the foam leads by 15 mm (was 1.1); 420 N is a standing load, a hard shove gives about 550 to 1,000 N (`nose_down.py`), and `checks.py` now holds the metal to 800; texts corrected.
Problems found: the wheel is rated 356 N, too little for a hard shove, and a stronger one breaks the 22 kg limit; one arm alone yields when pushed sideways, so the rail between them must stay on (BLOCKERS).
Didn't finish: Unity's cart does not build the anti-tip wheels (`cart.json` carries them). Nothing made or bought.
Next: the simulators copy `anti_tip` and the new footprint; the team's word on 0.760 m and on the wheel; tests 14 and 15 once a cart stands.

## 2026-12-25 (the goal, how the robot works, and what is proven) · Claude, for Jih · docs/goal-and-proof
Goal: Jih, 25 Dec: have it really well documented how everything works, and test new ideas in the open, as a team.
Did: `docs/GOAL.md` (the goal and how we work toward it), `docs/how-it-works.md` (one delivery step by step, what happens when
something fails, five levels of proof), `docs/ideas/` (a one-page template for trying a tool, and a list of ideas tested, dropped ones
included). README's "What works today" was from 10 Dec and said Unity's Play mode was never run; it has run since 17 Dec. It now gives
a level of proof per row. The same correction in `docs/architecture.md`, `docs/roadmap.md`, `docs/design-v2.md` and BLOCKERS.
Fixed: CI's `params` job failed on `main` since cf21e28, because the campus generator now needs shapely and scipy, which the job did
not install.
Evidence: `cart_perception/test` 18 passed, `unity_bridge/tests` 63 passed (Python 3.10.12); the `params` job's generator, buildings,
placement and power steps run in a clean environment; every link and file path in the new pages checked by script. Unity was not run
for this entry: its results are the ones in the entries below.
Problems found: the failure rates (pull request 73) come from MuJoCo and our own top-view model, not from Unity, the simulator of
record (D-022). The pages say so.
Left for later: `docs/unity/README.md`, `docs/unity/life.md` and the wiki's Getting-Started still say Play mode was never run; the campus
session corrects them in its next round. Rows about pull requests 73 and 74 need an update when those merge.
Next: Jih reviews; the crowd simulation is the first to use the template.

## 2026-12-25 (rounds 4 and 5 run in Unity on a separate copy) · Claude, the campus session in the cloud · feat/campus-round-3
Did: the two entries below, with main at 2379f2c and the private interiors, built and tested in Unity on Jih's Mac, in a copy.
Results, SIMULATION ONLY: BuildAll, Report 0 errors; EditMode 124 passed, 1 skipped; PlayMode `CartCampusTests` 3/3 (319.9 m of
route, 0 m on lawn, curbs 6 of 6), `CampusRenderBudgetTests` 1/1, the frame-time and Play mode tests pass, `CartDriveTests` 2/4
(the known `Lip_SlowCasterStall_ReproducesGazebo` and `BrakeTip_TipsBeyondHandLimit`). No new failure.
Still wrong: people who built none of it found about 70 faults the checks pass over: curb ramps standing in the lane or cut into each
other, six ramps the photo shows and the model lacks, kerbs that step sideways on a straight street, stand-in houses round the
campus without walls or roofs, streets that stop short of the model's edge, a route graph in 13 pieces.
Next: those, with a check for each kind (the next outdoor round). The route graph's points and ids changed: tell Andre.
Three lines of older entries and of STATUS reworded: they said what rooms of Nelson are used for (D-026 (2)).

## 2026-12-25 round 5 (streets hidden by trees, sidewalks, Indiana's rules) · Claude, the campus session in the cloud · feat/campus-round-3
Did: Jih, 25 Dec: some streets are "just black blobs here and there because they got blocked by trees", fix streets and paths "and run it
through indiana guidelines". Report: `docs/reports/2026-12-25-streets-and-rules/`. Every straight side of a street, drive and car park now
lies on the kerb the 2023 photo shows (`tools/campus_streets.py` `kerb_path`, `_refine`); where the photo shows none the 2018 lidar
decides, and what neither shows is listed (`kerbs_not_shown.json`: 0.9 of 18.8 km, mostly Schneider Avenue and 172nd Street). 264
outlines read by hand (beds, islands, corners, walks), 44 more paint marks (638), missing walks on Wicker, Woodmar, 169th, 171st and 173rd,
a 3.9 m street-level strip on Woodmar Avenue that was drawn as walk (lidar), an invented drive on 173rd Street gone.
New check `tests/campus_rules_check.py` (in CI): walks, ramps, landings, crossings and stop lines against INDOT's ramp and sidewalk
rules (PROWAG) and the 2025 Indiana MUTCD. It fails only for what the model itself sets; where the campus breaks a rule the model
keeps the real shape and the report lists the place.
Two pairs of people who drew none of it compared photo and model: about 45, then about 50 spots, redrawn.
Results, SIMULATION ONLY, cloud build: every check `CLAUDE.md` names passes (ground layer 33 of 33,
buildings 14, landmarks 17, props, truth, streets, paint, walk lines, ground look, looks, `unity_bridge` 63). Rules: 166 curb ramps, all
8.3 % or less, 151 with a full turning space; 104 of 104 crosswalk ends on a ramp or level ground; 27 real places break a rule and are
listed. Paths (rules frozen, v1.0): the Union to Calumet Hall has no model fault; the campus 29 (round 4: 26) and 104 of 120 doors
(105): three east doors of the Fitness Center open onto lawn now, as the photo shows no paving there.
Route graph: points moved, so its positions (and round 4's ids) changed: tell Andre before a merge.
Not run in Unity yet: joined with round 4 into one Unity test.
Next: that test on Jih's Mac; the visit list in BLOCKERS.

## 2026-12-25 round 4 (streets, paint, paths, and what a second look found) · Claude, the campus session in the cloud · feat/campus-round-3
Did: Jih's reports of 24 Dec ("the street roads are weird blobs, use usa street rules", "its missing a path", floating pieces,
missing walls and doors). Streets are fitted centre lines with one width a block and round corners (`tools/campus_streets.py`);
the paint the 2023 photo shows, in MUTCD sizes (`tools/campus_markings.py`, `worlds_src/pnw_hammond_markings.yaml`, 594 entries,
each with its source); a check of the pavement from door to door (`tests/campus_paths_check.py`, v1.0, rules frozen). Then someone
who built none of it compared photo and model, and that was fixed too: a 105 m kerbed walk south of the campus drive's car park,
street corners, a median, painted crossings without a curb ramp 65 to 14 (10 of the 14 need none), the main walk's width, the ramp
at (-68, -260). Landmarks: a lantern under Griffin's pavilion roof (chosen: no photo from the ground found), open porches with
collision at their posts only, garage cars with bumpers and lamps, Gyte's roof joins and court windows, COB's outline and east wall,
the Student Union's north entrance and wind lobbies. New check: no drawn piece hangs free (`tests/unity_look_floating.py`).
In the private interiors: walls the plans draw and the readers missed (thick piers, walls drawn as one line), glass doors in
Nelson, the cafeteria from Jih's sketch, one leaf to a door, benches out of the way people walk.
A second fresh look then found posts in front of two Griffin doors and Porter's west door, a missing planting island, two bent
kerbs, lawn at Nelson's west door and a wall across Potter's door to the COB link: fixed, and the landmarks check now holds
every doorway free 1.5 m out and in (it was 0.6 m out).
Results, SIMULATION ONLY, cloud build: `build_all.py` every check; ground look, walk lines, streets, buildings, looks, markings
and paths checks, `unity_bridge` tests pass.
Door to door (v1.0, modelling faults): Student Union to Calumet Hall 0 before and after; campus 111 to 26; doors the pavement
reaches 78 of 116 to 105 of 120. The route graph's ids changed: tell Andre before this is merged.
Not run in Unity yet.
Next: the Unity test on Jih's Mac; Jih on 25 Dec: streets hidden by trees in the photo, and streets, paths, ramps and markings
against Indiana's rules (2025 Indiana MUTCD, INDOT's ramp and sidewalk rules): the next outdoor round; the site list in BLOCKERS; the walk's edge bed at x -65 (kerb on the photo, 10 cm on the 2018
lidar) needs a look on foot.

## 2026-12-24 (seventh CAD round: the brakes clamp when the computer hangs) · Claude, for Jih · cad/sensor-mounts
Goal: three open points of the brake round: the Raspberry Pi dies and the brakes stay open; one dead brake coil goes unnoticed; the brakes take much of the driving time.
Did: wiring draft: relay K8 holds only while the Pi keeps pulsing a pin, a current sensor per brake coil, a converter for the 3D LiDAR alone, a third lamp ("press green"), a driver for the coils (DRV110) as an option only. K4's
part number was not in its maker's list: now V23074-H1005-A502. K1 must be the -BN version. New `cart_base/`: motor driver core, brake watch, heartbeat with a test of the stop circuit before every start. Pure Python, no node uses it.
New: parts and cost (about $4,000, over a quarter of it guessed), permission and law, weather card, in the report's `details/`.
Params, provisional (D-031): body 18.14 kg, cart 21.20 of the 22 allowed; K4 moved, it had stood under no strap. Driving about 2.4 h, 3.0 on paper with the option.
Evidence, computer and hand sums only: 64 single faults (68 with the option) each end stopped and held, or are listed as hidden with a test; heartbeat relay lets go 0.2 to 0.75 s after the last pulse; `checks.py`, `gen_model.py`, `placement_eval.py`,
`power_budget.py` ok, 63 `cart_base` tests. Nothing built or bought. Unity not run.
Didn't finish: the newer RoboClaw manual's command pages could not be read; the brake's hold voltage is not published; the Jetson's converter is not chosen.
Next: Electrical reviews the draft; test 0a; the bench list in `cart_base/README.md`.

## 2026-12-24 (sixth CAD round: a brake that holds) · Claude, for Jih · cad/sensor-mounts
Goal: Jih: the E-stop means a full stop. Jih picked a spring brake on each wheel (card, 24 Dec); a design choice, not a purchase.
Did: StepperOnline SWB-03 (2.0 N.m, clamps without power) on each drive shaft between the bearing blocks, with new plates, collar, ring and printed cover; relays, breaker, fuse block, resistors, 24 V converter, side panel,
Raspberry Pi and IMU holders placed. Wiring draft shows the brakes: no 24 V, no driving. A second agent found 7 mistakes, fixed. Lighter lid, breaker, GPS plate, bucket on two angles.
Params, provisional (D-031): cart 21.13 kg of the 22 allowed, track 4 mm wider; driving about 2.5 h (was 4.1).
Evidence, computer only: holds a loaded cart on 1:12 with 1.96 times to spare by hand sums, one brake alone 0.98 (not enough); `checks.py`, `gen_model.py`, `placement_eval.py`, `power_budget.py`, `unity_bridge` tests ok. Unity not run.
Didn't finish: the brake's length and how its hub grips the shaft are not published: test 0a before any drive-side plate is cut. One open brake coil is only seen by a check that is not written. The second 12 V converter is not in the CAD.
Next: test 0a; the simulated failure rate (Jih wants it much lower).

## 2026-12-24 (fifth CAD round: the whole cart checked, then changed) · Claude, for Jih · cad/sensor-mounts
Goal: Jih asks whether it will really move, with several tools, and with small faults put into the simulator on purpose.
Did: `docs/reports/2026-12-24-whole-cart-check/`: seven separate reviews, then about 14,000 runs of an imperfect cart in MuJoCo, a top-view model and Drake, before and after the changes. In the CAD: battery stops and
straps that reach, a vented lid that comes off, shaft collars, a 20 x 40 rear mast on plates, room for 30 mm brackets, a 15 mm foam bumper, the missing hardware. A wiring draft and a brake proposal, for Electrical.
Params, provisional (D-031): max 0.60, service 0.55 m/s, max_decel 2.2; footprint x -0.535 to 0.145; body 17.10 kg, com x -0.165; cart 20.16 kg of the 22 allowed. `placement_search.py` now fails when the params' mass or com disagree.
Evidence, simulation and hand sums only: failed trips 84 % before, 20 % after, 5.5 % with level casters, GPS filter and operating rules; `checks.py` ok, 402 parts, none inside another; `gen_model.py`, `placement_eval.py`, `power_budget.py` ok.
Problem found: with the E-stop pressed on a 1:12 ramp the cart rolls away; the braking relays only slow it to a creep (BLOCKERS). A second reviewer found 8 mistakes in this round's work, fixed before the commit but one:
Unity's lip test still asks for 0.85 m/s, which the cart no longer does. Unity was not run.
Didn't finish: the brake; relays and resistors are not in the CAD; caster weight, corner bracket and slot depth unknown until a part is measured. Nothing made or bought.
Next: the brake in the CAD, then tests 0, 1, 2 and 2b.

## 2026-12-24 (fourth CAD round: E-stop, headlights, and a bucket that stands on something) · Claude, for Jih · cad/sensor-mounts
Goal: the holders still missing, as part of the iterations Jih asked for.
Found: the bucket (300 mm wide) hung in a 360 mm opening with nothing under it, since the first design; no check looked at that.
Did: two 360 mm rails under the bucket and four screws through its floor; `checks.py` now lists what the bucket stands on and fails under two; a boxed E-stop (Schneider
XALK178) on a cut plate on the mast's left side; each headlight on one M5 x 45 through the square tube. New DXF `cut_estop_plate`.
Params, provisional (D-031): body 15.97 kg (was 15.39), centre of mass x -0.159, z 0.303; headlights x -0.004. Cart 19.03 kg of the 22 allowed.
Evidence, on the computer only: `checks.py` ok, 296 parts, none inside another; `gen_model.py`, `placement_eval.py`, `power_budget.py` ok; tip limit loaded down 1:12 4.76 m/s2.
Didn't finish: the E-stop box's hole drawing was not found; headlights and bucket not chosen; lid without air or cable holes. No part made or bought.
Next: the lid; the rear mast's brackets.

## 2026-12-24 (third CAD round: a real drive wheel, easy to change, easy to build) · Claude, for Jih · cad/sensor-mounts
Goal: Jih asks to keep building on it, so that it is easy to edit and easy to make for real.
Did: goBILDA's 192 mm Wasteland wheel and 1313-1632-4008 hub drawn from their drawings, with the outer bearing block inside the hollow wheel; the motor's four holes read
from goBILDA's drawing. New: `cad/CHANGE-IT.md` (what to change where), `cad/src/make_files.py` (STEP, DXF, STL and a counted parts list in one command),
`cad/src/build_steps.py` and `build.md` (nine steps with pictures); the STEP's parts are in five folders; `checks.py` names the parts that touch.
Params, all provisional (D-031): wheel 192 x 72 mm, 0.83 kg; track 0.482; max 0.82, service 0.77 m/s (gamepad too); half width 0.277. Cart 18.45 kg, 554 mm wide.
Evidence, on the computer only: `checks.py` ok, 275 parts, none inside another; `gen_model.py`, `placement_eval.py`, `power_budget.py` ok; seven trial changes: five fitted, one
was refused rightly, one (a longer nose) showed that the front mounts did not follow the frame, now fixed. Shaft in a bump about 87 MPa by hand (was 376); plates 3.2 or more.
Problem found: a wheel skidding sideways with 100 N still bends the shaft to about 285 MPa; its steel is unpublished; the bearing's place does not change that.
Didn't finish: E-stop and headlight brackets, bucket straps, lid; the mast's brackets not proven; RoboClaw and Jetson holes. The Unity cart was not driven with the new wheel.
No part made or bought. Next: tests 1, 2 and 9 of `tests.md`; then those brackets.

## 2026-12-24 (second CAD round: the real cart gets the mounts) · Claude, for Jih · cad/sensor-mounts
Goal: Jih likes the first cart design and wants it reviewed and built on, with the motors and the Jetson in it.
Did: the sensor mounts and the frame of the entry below are now in `cart.py`; new `cad/src/drive_mount.py` (a cut plate per side, two goBILDA blocks, tie rails,
caster plates); a rail beside each caster; an electronics tray; the mast fixed to both rear rails; `checks.py` compares every pair of parts. Three new DXF.
Found in the first design: the IMU was inside the battery (moved to x 0.020); the motor bracket had no holes; the mast stood on one rail; each caster had one rail.
Params, all provisional (D-031): mast and antenna x -0.480, IMU x 0.020, body 15.39 kg (was 13.58), centre of mass x -0.145, z 0.296; `drive_axle` describes the plates.
Evidence, on the computer only: `cad run cad/src/checks.py` ok, 275 parts, none inside another; `tools/gen_model.py`, `placement_eval.py`, `power_budget.py` ok; the drive
plate keeps a safety factor of about 3 in a bump of three times the load (`proof.md`). Empty cart 18.8 kg of the 22 allowed.
Didn't finish: drive wheel and hub not chosen; the motor's shaft in a hard bump not proven; motor, RoboClaw and Jetson holes unconfirmed; the mast's brackets not proven;
E-stop and headlight brackets, bucket straps and the lid not designed. The Unity cart was not driven with the new mass. No part made or bought.
Next: tests 1, 2 and 9 of `tests.md`; pick the drive wheel.

## 2026-12-24 (first CAD round: sensor mounts and a hybrid frame) · Claude, for Jih · cad/sensor-mounts
Goal: mounts for the four sensors, then the frame around them from bought parts and simple cut plates, with files ready to make.
Did: `cad/src/sensor_mounts.py`, `hybrid_frame.py`, `cut_files.py`; three ideas compared; strength checks; six DXF for the water jet, two STL,
a parts list, a weight table and real-life tests, all in `docs/reports/2026-12-24-cad-sensor-mounts/` (start at `review.md`).
Evidence, on the computer only: the models' own fit checks pass; `cad run cad/src/checks.py` ok (the cart itself is unchanged); at 50 N on each sensor
every part keeps a safety factor of 2 or more, except the corner brackets at the post's foot (`proof.md`).
Problems found: a post fixed to one 2020 cross rail alone twists it, so a square tube was added; the first, printed 3D LiDAR holder failed (0.6) and is now
cut aluminium; most of the post's lean was the 20 x 20 rail itself, so it is a 20 x 40 rail now;
the hybrid frame is not lighter (about 6.1 kg before, 6.3 now).
Didn't finish: the post's shake just meets the goal (32 against 30 a second, with joints glued in the model); the front brackets at its foot are not proven; nothing is in
`cart.py`, the params or `checks.py`; no part made or bought.
Next: tests 1 and 2 of `tests.md`; then the drive wheel and its bearing.

## 2026-12-24 (curbs up close, empty lawn, people walking in) · Claude, for Jih · feat/stop-on-silence
Goal: put the perception review's findings on the safety monitor into the ROS code, smallest version, checked by geometry first.
Did: (1) the curb detector also looks at the near spot's height (8 cm): closer than 0.5 m both spots lie on the lower ground and the
slope said "ok". Start-up zeroing takes only ground within 4 cm, so a cart switched on at a curb stays still. (2) At a drop-off only
straight back is left. (3) An empty lawn is no dead 2D LiDAR if the open arc's rays arrive, the cart's own frame is seen and the 3D LiDAR
is on; needs full-circle scans. (4) Stops for people who would walk into the cart within 1.8 s (`core.Tracker`); needs `/odom`, off until
something publishes it. (5) Data age from the time stamp once the clocks agreed; too old stops at once. The 3D height limit stays at 8 cm.
Evidence, SIMULATION ONLY (random encounters, made-up mix, people who never dodge), 1,200 pairs: cart moving at contact 119 (9.9 %) -> 34
(2.8 %); without `/odom` 110 (9.2 %), so nearly all of the gain waits for the motor driver. 200 curb encounters: 6 driven off -> 0.
Stops for nothing, 5 runs, per 100 m: empty lawn 94 -> 73, people beside 60 -> 76: still far too many, mostly 3D LiDAR noise.
A second reviewer found and fixed two more (a blind strip in an empty scan, a sensor clock running ahead) and that a taped curb sensor
read as "rise": closer than 10 cm is now no reading. `cart_perception/test` 110 passed (65 old, 45 new). 72,000 random fault steps, old and new code side by side: the new one moved where
the old one stood only after an empty-lawn scan. **Not run under real ROS 2, nothing on hardware.** All limits provisional.
Didn't finish: nothing sees an edge beside or behind the cart, or people behind it.
Next: `/odom` from the motor driver; the real 3D LiDAR's noise; how many returns the real frame gives.

## 2026-12-24 (silence means stop: the safety monitor) · Claude, for Jih · feat/stop-on-silence
Goal: the whole-cart check Jih asked for found that the cart kept its last speed when commands or sensors went silent.
Did: the safety monitor sends `/cmd_vel` 20 times a second and sends zero without a command for 0.3 s, without fresh 2D LiDAR, 3D LiDAR or either curb sensor, with an almost empty scan, or when ROS time stands still. It
starts stopped. Each curb sensor reports for itself (`/perception/drop_left`, `drop_right`), so a dead one no longer hides the other. Reversing at most 0.3 m/s, turning at most 0.4 rad/s, since nothing looks behind.
`use_sim_time` is now false by default. `core.WheelFault` (a dead motor or encoder) is written and tested, not wired in: nothing publishes wheel speeds.
Evidence: `cart_perception/test` 65 passed; 45 of them fail on the old code; a second reviewer's 1,500-step random fault run (fake ROS) found no wrong movement. **Not run under real ROS 2, nothing on hardware.** All limits provisional.
Didn't finish: if the Pi, the monitor or the USB cable dies, only the motor driver's own timeout can stop the cart, and there is no driver in the repo; `cart_perception/README.md` lists what it must do.
Next: a bench try with real sensors; the driver.

## 2026-12-24 (round 3 run in Unity on a separate copy) · Claude, the campus session in the cloud · feat/campus-round-3
Did: the entry below, with main at 2379f2c and the private interiors, built and tested in Unity on Jih's Mac, in a copy.
Results, SIMULATION ONLY: `build_all.py` every check; BuildAll, Report 0 errors 0 warnings; EditMode 124 passed, 1 skipped;
PlayMode `CartCampusTests` 3/3 (329.8 m of route, 0 m on lawn, curbs 6 of 6), frame-time tests 2/2,
`CampusRenderBudgetTests` 1/1, `CartDriveTests` 2/4 (the known `Lip_SlowCasterStall_ReproducesGazebo` and
`BrakeTip_TipsBeyondHandLimit`). The 5204 motor changes no cart test's result. Batches: car park 5,447 of 5,900 (5,862 in
round 2), class change 5,068 of 5,400 (5,201), main walk at night 1,533 of 1,600 (1,598).
Seen in the pictures: Peregrine's stair halls show no strips of sky, Nelson's west door has no gap, the garage's cars have dark
windows, its middle ramps their stalls and arrows; no flicker in 226 pairs of pictures.
Still wrong: Nelson's inner glass fronts are NOT done, as the entry below says: nearly all are open over the door up to the ceiling
and 13 upstairs doors have a slit of 3 to 8 cm beside the frame. Sky or black holes by stairs in Schneider, Lawshe, Potter,
Powers and Services; thin slivers over windows in Nelson, Peregrine's top floor, COB and SULB; the garage's cars have no
bumpers or lights and their sides stand out like flaps.
Next: these, and the walks that stop short on the lawn (Jih, 24 Dec).

## 2026-12-24 round 3 (what round 2's Unity pictures still showed) · Claude, the campus session in the cloud · feat/campus-round-3
Did: `garage.py`: the parked cars' windows are as dark as their tyres (`glass_dark` turns see-through with the
interiors), one material less on each car node, and stalls, arrows and two driving cars on the covered middle ramps.
`nelson.py`: the west glass door reaches its mullions (3 cm of daylight on each side before; the other 196 outside
door leaves stand within 1 cm of their frames, measured). In the private interiors: the shell round every stair hall
has a whole inner side up to 4.3 m (the slits of sky in Peregrine's halls: the inner faces stood 2 mm outside the
wall, cut along the porch roof, and only where a test ray had met them), and the sight check counts gaps from 4 mm
there, looking from four times the points (it found joints of about 5 mm in Potter's, Gyte's and the garage's halls
too, closed: the inner sides overlap in the corners); Nelson's inner glass fronts have a door that fits their
opening, with wall over and beside it (the plan's sliding panels were read as hinged doors; hinged doors are our
choice); the wall over openings is drawn with the lining, about 260 fewer drawn parts.
Results, SIMULATION ONLY, scratch build in the cloud: `build_all.py` every check, with main at 2379f2c merged
(landmarks 15/15, 14.0 of 15 MB); `pytest unity_bridge/tests` 63 passed; the private interiors' 33 checks pass (59.3
of 60 MB).
Not run in Unity yet: the car park and night views were within 1 % of their batch budgets in round 2, to be measured
again.
Next: the Unity test; the ragged paving edges.

## 2026-12-24 (round 2 run in Unity on a separate copy) · Claude, the campus session in the cloud · feat/campus-round-3
Did: the entry below, on main at 6ea1980 with the private interiors, built and tested in Unity on Jih's Mac, in a copy.
Results, SIMULATION ONLY: `build_all.py` every check; BuildAll, Report 0 errors 0 warnings; EditMode 124 passed, 1 skipped;
PlayMode `CartCampusTests` 3/3 (329.8 m of route, 0 m on lawn), frame-time tests 3/3 alone, `CartDriveTests` 2/4 (the known
`Lip_SlowCasterStall_ReproducesGazebo` and `BrakeTip_TipsBeyondHandLimit`). Batches: car park 5,862 of 5,900 (5,689 before),
class change 5,201 of 5,400, main walk at night 1,598 of 1,600 (1,533 before): the entry below expected no more, wrongly.
Seen in the pictures: Griffin's roof edges, Student Union's doors and the garage's covered levels are right.
Still wrong: Peregrine's three stair halls are NOT closed: from inside on the ground floor strips of sky show at 2.9 to 3.8 m,
where the shell's faces look outward only and Unity does not draw a face from behind; 34 of Nelson's 36 new upstairs doors
stand in openings with no wall over the frame; the garage's cars have windows that the interiors make see-through.

## 2026-12-24 round 2 (what the Unity pictures showed: stair halls, Griffin's roof edges, grass at the doors, the garage's lower levels) · Claude, the campus session in the cloud · feat/campus-round-3
Did, from the faults the entry below lists as still wrong:
- `landmark_parts/_halls.py`: Peregrine's three stair halls are closed under their porch roofs (the soffit runs on over them,
  an inner face over door and window); the entrance block's walls end under its roof (both halls: they stood up to 0.14 m
  through it at the eaves); `outside()` cuts upright faces too, it kept or dropped them whole;
- `griffin.py`: the bar's north eave ran on 3 m across the tall block's wall, it stops there now (`flush`); the small roof on
  the tall block's west wall has closed ends and stops at the wall's corners;
- `tools/unity_look/ground.py`: scraps of lawn under 2 m2 inside paving (154, trees' pits kept) and strips under 0.2 m between
  paving and a building (121, one of them before Student Union's south doors) are paved: 82 m2;
- `garage.py`: the three levels under the roof have stalls, arrows, light tubes and parked cars (places chosen); the parked cars
  stood across the stalls as two boxes each, they stand in them and look like cars.
Not a fault: the "open" part of Fitness's north canopy is the light well of the 2018 lidar and the 2023 aerial.
In the private interiors: every inside door of Fitness and Porter was missing, and a third of Nelson's upstairs, because their
plans draw doors without the arc; the sight check looks a hundred times finer in stair halls; no lining crosses the shell.
Results, SIMULATION ONLY, scratch build in the cloud: `build_all.py` every check (landmarks 15/15); `campus_looks_check`,
`campus_buildings_check`, `campus_walk_lines_check`, `campus_ground_look_check` pass; `pytest unity_bridge/tests` 63 passed; the
private interiors' 33 checks pass on the rebuilt layer.
Not run in Unity yet. No new materials on any node, so no more batches than before; landmarks 14.0 of 15 MB, interiors 57.4 of 60 MB (59.5 before).
Next: the Unity test on Jih's Mac, then the outer doors the plans have and the model lacks, and the ragged paving edges.

## 2026-12-24 (two pillow blocks per wheel) · Claude, for Jih · claude/amazing-pascal-4e09e8
Goal: settle the two points the entry below left open. Jih, 24 Dec: make a first version, then the team works on it in the CAD
file. So the 0.10 kg stays, and two pillow blocks per wheel are drawn, both between motor and tyre. Provisional.
Did: `params/components.yaml` has the blocks (size, bore, four of them) and a new `drive_axle` section (spacing, air to the
tyre, bracket); `cad/src/frame.py` draws a bracket with two walls, both blocks and the motor 19.5 mm further in from it. The
`drive_axle` check now also looks at the shaft left for a hub, the room between the motors and parts inside each other.
Results, on paper, track width and wheels unchanged: 5 mm from the outer block to the tyre, 30 mm of shaft in the wheel,
70.8 mm between the motors. Blocks up to 16 mm thick, or a spacing up to 40 mm, still pass.
Shaft, by hand, as a 7 mm round bar at the outer block: 70 MPa at 62 N per wheel, 125 MPa at 111 N (25 lb), 210 and 376 MPa
in a bump of three times that. The steel is not published, so the limit is unknown; soft 304 stainless, to compare, gives
205 MPa. Standing looks fine, hard bumps are not shown. A separate axle would be stronger, but the coupler and the uncut
80 mm shaft do not fit the width.
Corrected: the entry below and its report said that with two blocks the motor mostly only turns the wheel. That holds only if
the motor can move by about 0.02 mm. Clamped hard, its bearing still gets 0.5 to 1.3 times the wheel's load.
Evidence: `docs/reports/2026-12-24-motor-5204/`, `cad/checks.json`, `cad/renders/cart_front.png`. Run on Jih's Mac:
`cad run src/checks.py` all pass; in scratch copies the check fails with a 20 mm block, a 70 mm wide block, a spacing of 10
and of 60 mm, and 2 mm to the tyre; `gen_model.py`, `placement_search.py`, `placement_eval.py`, `power_budget.py` as before;
`build_all.py` every layer and layer check; `unity_bridge` 63 passed (grpcio 1.62.3 again, see below); `cart_perception` 18.
Not done: nothing run in Unity. The bracket has no screw holes and no way yet to reach the inner block's screws; solid, the
pair is 0.74 kg, and the mass list has 0.8 kg for all brackets and fasteners. The motor's mount with play is not designed. No
block, hub or wheel chosen, nothing ordered. Of the CAD pictures only the front view is new.
Next: ask goBILDA about the shaft's steel and sideways load; the team changes the layout in the CAD.

## 2026-12-24 (the 5204 motor in the design files) · Claude, for Jih · claude/amazing-pascal-4e09e8
Goal: make the design files follow D-030: the goBILDA 5204 (5204-8002-0071) in place of the 5203, with a pillow block per
drive wheel.
Did: read the motor's numbers on goBILDA's product page, drawing and spec sheet; put them in `params/`, the order list
($3,576.05, was $3,570.05), `docs/design-v2.md` and the budget plan. The torque, speed and stall current are the 5203's; the
weight (501 g), size (125.1 x 37.5 mm) and shaft (79.5 mm) are not. `cad/src/frame.py` draws the new motor and shaft from
`params/components.yaml`, with a placeholder pillow block; `cad/src/checks.py` has a new check, `drive_axle`.
Results, on paper: it fits at the present track width (0.480 m, nothing moved): 30 mm between motor and tyre, 16 mm left
after an 8 mm plate and a 6 mm block, blocks up to 17 mm thick. Body 13.48 -> 13.58 kg, cart 16.98 kg, 62 % on the driven
wheels, tip limit 4.92 m/s2, worst case 24.5 A of 30 A; best deck layout unchanged.
Problem found: one pillow block between the motor and the wheel does not take the weight off the motor. The wheel hangs
outside it, so the motor's own bearing still gets 2.3 to 4.5 times the wheel's load as drawn, 0.7 at the very best (hand
estimate, assumptions in the report). In BLOCKERS for Ian, Hunter and Adrian, with three ways out.
Evidence: `docs/reports/2026-12-24-motor-5204/`, `cad/checks.json`. Run on Jih's Mac: `cad run src/checks.py` all pass, the
new check fails with a 20 mm block; `placement_search.py`, `power_budget.py`, `placement_eval.py`, `gen_model.py`;
`build_all.py` every layer and layer check; `unity_bridge` 63 passed (Python 3.10.12, with grpcio 1.62.3 because the pinned
1.48.2 does not compile on this Mac); `cart_perception` 18 passed.
Not done: nothing run in Unity (no EditMode or PlayMode test with the new mass; the C# change is one comment). Of the CAD
pictures only the front view is new, the others show no difference; the wheel and caster meshes are as before. Not
changed, as history: D-013, plan v2 in the budget plan, `tools/base_sizing.py` and its report. The team's budget workbook
was not looked at. Nothing ordered. Not in the mass: the pillow blocks, since none is chosen.
Correction to the entry on the step-by-step CAD process, below: the `cad` tool does run on Jih's Mac, from a throwaway environment (cad 0.11.21).
Next: Adrian approves the mass; Ian and Hunter ask goBILDA how much sideways load the shaft takes and name the blocks.

## 2026-12-24 (first version first: the team reviews in the CAD) · Claude, for Jih · docs/cad-first-version
D-031: until further notice CAD work does not wait for approval first. We make a first version and the team reviews it by working in
the CAD file.
Changed to match: `CLAUDE.md` rules 2 and 5, the pull request template, `cad-iterate`, `onshape-release` and
`cad-orchestrator` (gates 1 to 3 are now lists to meet, not waits; unchosen parts get a real, provisional product; step 9
hands the team a STEP file and brings their changes back into the code; the kickoff message says all this).
The catch: a STEP file opened in Onshape has shapes but no build history (Onshape's help), and nothing changed there reaches
the code by itself. CI already makes `cart.step` on every run (the `cart-step` download).
Not done: no design round has been run and no team member has worked in a file yet, so bringing changes back is untested.
No part or parameter changed here; the 5204 motor is a separate pull request (#71).
Next: Duet's first round, the sensor mounts, with a provisional 2020 rail.

## 2026-12-24 (a step-by-step CAD process for a swarm of agents) · Claude, for Jih · docs/cad-orchestrator
Goal: Jih: "cad design process step by step for claude. RESEARCH, find how, people do it, and then have the orchestrator
send agents", with Claude Duet as the orchestrator.
Did: researched how engineers, robotics teams and AI agents do CAD, and wrote the project skill
`.claude/skills/cad-orchestrator/`: eleven steps, four gates where a person decides, a brief for each kind of agent,
checklists for a part, an assembly and the cart, the message that starts Duet, and the sources with what is unproven.
`cad-iterate`, `cad/README.md` and `VENDORED.md` point to it.
Evidence: links and file paths in the skill checked by script; the main numbers read at their sources
(`references/sources.md`); CI's `cad` job passes on `main` on Linux, so a cloud session can run the CAD checks.
Corrected after a second research pass on Opus (design methods; standards): an E-stop that lets the cart roll on a ramp is
a fail, not a note; no thread locker near printed plastic; a step to make and try the real part; a rule for changes after a
gate; numbers for bolts, holes, gaps, sensor heat and mount stiffness; NASA's cancelled NPR 7123.1C replaced by 1D.
Not done: no round has been run, so the process itself is untested. The `cad` tool is not installed on Jih's Mac, so no
CAD command was run here. The paid standards and textbooks were not read, only free samples and summaries (list in
`references/sources.md`). No part, parameter or decision changed.
Next: a first round on the sensor mounts. The sensors are chosen; Adrian must name the 2020 rail (maker, slot width, nut)
before gate 3.

## 2026-12-24 (the halls' walls and windows, flicker and seams over the campus, last open pieces) · Claude, the campus session in the cloud · feat/campus-round-2
Did, after Jih saw floors that flicker, walls and roofs that clip through, and buildings that look like shells, the dorms first:
- `landmark_parts/_halls.py`, `griffin.py`, `peregrine.py`: all 1,150 m2 of window glass on both halls lay on opaque white
  boards; the windows are openings with a sash now. The walls stood on the truth outline, which is the roofs' drip line;
  the floor plan's outer wall (exterior only, D-026), laid at its own scale, stands 0.75 m inside it on average (overlap
  0.94 on both halls, 0.86 before). Each wall stands there now (`eaves`, wall by wall), the roofs keep to the outline with
  deep soffits, and stair bays, porches, doors and entrance blocks moved with the plan;
- `landmarks.py`: the manifest says where such walls stand (`eaves`); `tests/unity_look_landmarks_check.py` holds the
  collision walls to them instead of to the drip line;
- `landmark_kit.py`, `ground.py`, `props.py` and eight parts: two faces on one plane, which Unity flickers between, taken
  apart (signs, car wheels, paving on paving, the bell tower, Student Union's beam); roofs run up to the walls beside them
  (Fitness, Lawshe), ridge caps, gable slits, the gap at Griffin's entrance roof. New check
  `tests/unity_look_flicker.py`, run by the landmarks check: 543 pairs on the old build, none over 0.5 m2 now;
- `garage.py`: the open stair from the roof deck to the raised middle; `sulb.py`: the glazed front 1.55 m further out
  (plan, exterior only); `fitness.py`: the hall's west wall; `gyte.py`: no wall between its two outlines.
- `landmark_kit.py` (`_open_joins`): over a low roof the taller wall behind it was cut away up to the low roof's collision
  top, a slit 0.3 to 0.5 m high into Classroom Office Building; a parapet drawn on both its sides no longer counts as
  closing the view there. Porter's step walls start at the lower roof, Gyte has the step between two of its roofs;
- `calumet.py`: the room windows were a solid grey (blinds seen in the photos), so the hall read as an empty shell; they
  are glass now;
- `nelson.py`: where a window bay of one storey ends at a flush panel of the other it had no sill or soffit, and one
  looked in over the panel; `sulb.py`: the roof edge's coping reaches 5 cm in past the parapet's inner face;
- `landmark_kit.py` (`doubles`): takes a rank, a least shared area and an angle, for the private interiors' use.
- `_halls.py`: Peregrine's collision wall behind an entrance block shut two doors upstairs, it is open there from the second
  floor to the block's top now; a gable's foot reaches 0.12 m in, not 0.25 m, where it met the rooms' walls; `griffin.py`: the plant room's door is a
  plain one; `fitness.py`: the wall's foot no longer crosses the rooms' walls.
Results, SIMULATION ONLY, scratch build in the cloud (no Unity there): `build_all.py` every
layer and layer check; the landmarks layer rebuilt after its last fix, 15 of 15 (14 before: flicker is new); looks, buildings,
walk lines, ground look pass; `unity_bridge` 63 passed (Python 3.10.12). The private interiors have 33 checks now.
In Unity, on Jih's Mac in a separate copy, SIMULATION ONLY: `build_all.py` every check; BuildAll and Report 0 errors, 0
warnings; EditMode 124 passed, 1 skipped (the C# change of 23 Dec evening compiled, its new test passes);
`CartCampusTests` 3/3; `CartDriveTests` 2/4 (the known `Lip_SlowCasterStall_ReproducesGazebo` and
`BrakeTip_TipsBeyondHandLimit`, same numbers); timing tests 3/3. 40 pairs of pictures a few millimetres apart show no
flicker; nobody has walked it yet. The interiors pass 32 of their 33 checks (a few centimetres of a ceiling and of wall
linings cross the shell in Griffin and Nelson).
Seen in the pictures, still wrong: a thin strip of sky in Peregrine's west and east ground-floor stair halls, where the
porch-side wall meets the ceiling; a pale strip and a small wedge on Griffin's north side; the canopy ceiling at Fitness's
north entrance stops short; a line of grass before Student Union's south doors; the garage's ground level looks bare.
Close to a limit: 5,689 of 5,900 batches (car park view), 5,198 of 5,400 (class change), interiors 59.5 of 60 MB, landmarks 13.8 of 15 MB.
Next: round 2, those five, the two crossings, and room under the limits before anything is added.

## 2026-12-24 (decision logger, first real read) · Claude, for Jih · feat/decision-logger
Did: read the last 14 days of the team Discord (174 messages, 17 channels visible) from the private repo, after Jih told
the team. It sorted them into 8 topics and drafted two decisions, which Jih and Justin review there. Turned on the daily
read at Jih's word; it takes the tool from `main`, so it works once this pull request is merged.
Evidence: three runs of "Read the chat" in the private repo, all green; Jih looked at the topics and said they make sense.
About $0.20 a read of two weeks at list prices.
Not done: no approved draft has reached `log/DECISIONS.md` yet, so the publishing step has only run on throwaway repos.
The motor draft doesn't say that it replaces the 5203 in D-013 and `params/`; those still need changing if it is approved.

## 2026-12-24 (decision logger, not switched on) · Claude, for Jih · feat/decision-logger
Did: Jih asked for something that reads the team's Discord, can tell a decision from a discussion, and writes the
decision down so anyone can follow it (D-028). Added `tools/decision_logger/`: the Discord reader (read-only), the
judging, the plain-code checks, the writing, the publishing, a template for the private repo it runs in, 14 made-up
conversations to test the judgement, and a CI job for its tests.
Evidence: `python -m pytest` in `tools/decision_logger`, 42 passed, with a pretend Discord and a pretend Claude. The two
workflows' git steps were run by hand on throwaway repos with a stand-in for `gh`.
Fixed the same day: Jih's first `evaluate` stopped at an empty "400". An API key pasted with a terminal's invisible paste
marks gives the same 400 here; the marks are now removed, and errors say more. `evaluate` now runs on Jih's Mac.
Not done: it has never read the real server, and the 14 test chats have not all been reported yet (first 9 right).
Next: Jih runs `python -m decision_logger evaluate`, then decides whether to switch it on (steps in its README).

## 2026-12-23 evening (run in Unity: three faults seen and fixed; walls that faced the wrong way; low blocks) · Claude, the campus session in the cloud · feat/campus-round-2
Did: 3697adc was run in Unity on Jih's Mac, in a separate copy (results below). Three faults showed that no check knew.
Two were in the private interiors (fixed there, with two new checks that cast rays as Unity draws faces, from the front
only). The third, and what the new checks then found in the public layers:
- `tools/unity_look/ground.py`: the crosswalk over the garage's drive was not drawn: the drive is a concrete pad and paint
  was cut to asphalt. A marking may now say `on_concrete: true`; the pad has the paint cut out of it;
- `landmark_parts/porter.py`: two walls under the entrance canopy were drawn facing into the building, so from outside one
  saw through them; turned round, openings where they were;
- `landmark_parts/garage.py`: the lights over the towers' glass doors were lost (drawn into a mesh already copied), and
  the join rule took out tower walls towards the open decks; new `kit.open_air()` says where it must not. The decks and
  the body's collision box stop at the hollow towers' walls;
- `landmark_parts/nelson.py`: the joints between panels reach behind the panels' edges: at a slant each was a 3 cm slit;
- `landmark_parts/gyte.py`, `worlds_src/pnw_hammond_building_details.yaml` (`low_parts`): the low blocks north of Gyte and
  Gyte Annex, the link going north, the entrance block and the loading dock, which the outline (one height a building)
  lacks, and the upright faces where Gyte's own roof levels meet: roofs from the 2018 lidar
  and the 2023 aerial, wall lines from the floor plan, exterior only (D-026). The ground
  under them belongs to the building (`unity_export.py`, `ground.py`); the checks accept declared low parts;
- `fitness.py`: the 3.0 x 5.8 m block on the hall's north wall (floor plan, exterior only; roof 6.9 m, lidar);
  `powers.py`, `porter.py`, `schneider.py`: an entrance open into its block, a sill, three doors moved onto the plan;
- `worlds_src/pnw_hammond_extra.yaml`: grass, not car park, under two of Gyte's low blocks; route graph and map regenerated.
- `CampusInteriorsBuilder.cs`, `CampusLayerManifest.cs`: an interiors manifest may name every outline its rooms fill
  (`furnishes`). Gyte and its annex are two outlines under one building id, so the annex's ground slab and collider stayed
  on and cut through its half-sunk storey; new EditMode test `Room_HidesTheGroundSlabUnderEveryOutlineItFurnishes`,
  NOT YET COMPILED OR RUN (no Unity in the cloud).
Results, SIMULATION ONLY. In Unity, for 3697adc: `build_all.py` every check; `unity_bridge` 63 passed (Python 3.10.12);
BuildAll and Report 0 errors, 0 warnings; EditMode 123 passed, 1 skipped; `CartCampusTests` 3/3; `CartDriveTests` 2/4
(the known `Lip_SlowCasterStall_ReproducesGazebo` and `BrakeTip_TipsBeyondHandLimit`); timing tests 3/3. Nothing floats over
Griffin or Peregrine any more and the garage's drive is flat. For this entry's changes, scratch build in the cloud:
`build_all.py` every check, then the landmarks layer rebuilt after its last fixes: landmarks 14/14, props;
`campus_walk_lines_check`, `campus_ground_look_check`, `campus_looks_check`, `campus_buildings_check` pass;
`unity_bridge` 63 passed (Python 3.10.12).
The private interiors, built on these layers, pass all 29 of their checks.
Not run: this entry's changes in Unity.
Next, on Jih's Mac, in a separate copy: BuildAll, Report, EditMode, `CartCampusTests`, and pictures of the garage's drive
and towers, Porter's entrance, Gyte's north side and Nelson's panels.

## 2026-12-23 later (floating pieces on the halls, Peregrine's stair bays, raised ground in drives; run in the cloud) · Claude, the campus session in the cloud · feat/campus-round-2
Did, after Jih saw pieces floating over what looked like Griffin Hall:
- `landmark_parts/_halls.py`: it was both halls. A loop over the roof vents reused the name of the wall's base height, so
  the entrance blocks' windows and bands were built about 16 m too high, up to 24.3 m on Griffin and 23.9 m on
  Peregrine. Fixed, and `unity_look_landmarks_check` has a new check, "no wall, window or band floats above its
  building's roof" (roof top + 1.5 m): it fails on the old build (106 faces) and passes on the new one;
- `landmark_parts/peregrine.py`: the three four-storey stair bays (west, east, south) with their one-storey stair halls,
  the porches beside them on one pier, the doors, and the entrance block's front with its arched porch (floor plan,
  exterior only, D-026; depths and heights not on the plan are chosen). The porch slabs and roofs stop at the walls;
- `tools/campus_ground.py`: a walk line that simply stops on asphalt no longer raises a finger of walk into the drive;
  `worlds_src/pnw_hammond_extra.yaml`: one walk line corrected (the sidewalk east of the main walk's south end), six
  site patches where shadow had hidden the asphalt, the ladder crosswalk over the garage's drive, all read on the
  2023 photo at 15 cm; `landmark_parts/garage.py`: a 2.0 m apron from the drive up to the lanes (length chosen).
  Route graph and map regenerated;
- the private interiors were rebuilt against these layers and checked in the private repository (D-027).
Results, SIMULATION ONLY, scratch build in the cloud (no Unity there): the layer checks pass (ground, buildings, props,
landmarks 14/14); `unity_export_check`, `campus_walk_lines_check`, `campus_ground_look_check`, `campus_looks_check`,
`campus_buildings_check` pass.
Not run: anything in Unity, and the `unity_bridge` tests (they need Python 3.10.12). Nothing written into the package.
Next, on Jih's Mac: `build_all.py`, BuildAll, Report, EditMode, `CartCampusTests` (the route's last corner and the drives
changed), the timing tests, and pictures of both halls, the garage's drive and the route's south end.

## 2026-12-23 (round 2 loaded into the project; the campus-orchestrator skill) · Claude, the campus session · feat/campus-round-2
Did: the user's Unity had hung on "Importing assets" after an import worker crashed (it ignored a quit); with the
user's OK to quit it, it was terminated. Then, into the user's project: `build_all.py` from the current sources (the
Street View pass 3 changes and the per-building ground colliders), the private interiors rebuilt against that package
and checked (D-027: git-ignored here), the repo checks, BuildAll and Report, the Unity tests, Unity reopened. New
project skill `.claude/skills/campus-orchestrator/` (listed in `VENDORED.md`): how one orchestrating session runs a
round: every stage and its folder and command, which evidence may be used and how (aerial photo, lidar,
OpenStreetMap, floor plans exterior-only, Google Maps and Street View look-don't-take), agents, Unity, what only the
human does, and what goes to which GitHub repository (the private half lives in the private repository).
Results, SIMULATION ONLY: `build_all.py` every check (ground 33/33, buildings 14/14, props, landmarks 13/13);
`campus_looks_check`, `campus_buildings_check`, `unity_export_check`, `campus_walk_lines_check`,
`campus_ground_look_check` pass; `unity_bridge` 63 passed (Python 3.10.12); the interiors' check passes; Unity
BuildAll, Report errors [] warnings []; EditMode 124: 123 passed, 1 skipped; `CartCampusTests` 3/3;
`CartDriveTests` 2/4 (the known `Lip_SlowCasterStall_ReproducesGazebo` and `BrakeTip_TipsBeyondHandLimit`); the
timing tests (CampusPlayModeTests, CampusRenderBudgetTests, CampusRhythmPlayTests) 3/3.
Not committed: Unity's generated `Assets/Settings/CampusLife/`, test scenes and timers, `.DS_Store` (ignored now).

## 2026-12-23 (no ground collider inside a building's own outline) · Claude, the campus session · feat/campus-round-2
Did: a walk-through found the raised ground's collider inside a building's lower level (a storey half below grade):
invisible, at head height. `tools/unity_export.py` (`building_regions`, `cut_ground_under_buildings`): the shared
ground colliders (raised ground, curb faces, turf, road plane) are cut at each building's enclosed outline (less its
courtyards and open ground floor, the ground layer's slab rule); inside, the raised ground at walk level (and the road
plane where it leaves ground bare) becomes the building's own node `collision_ground_<id>`, listed as the manifest's
`buildings[].ground_node`. Without the interiors layer nothing a person or the cart touches changes. The interiors
loader (`CampusInteriorsBuilder`, `CampusLayerLoader`) hides that node under a building it furnishes, as it hides the
ground layer's slab, so the interiors' own floors are the floor there. Checks: `unity_export_check` and the ground and
props layer checks hold no ground collision inside an outline; `CampusScaleTests` (EditMode) asks for a floor under
every building, the interiors' floors where the building's ground node is hidden; `InteriorsSyntheticRoomTests`
covers the hiding.
Results, SIMULATION ONLY, scratch build and clones: `build_all.py` every check (ground 33/33, buildings 14/14, props,
landmarks 13/13); `campus_looks_check`, `campus_buildings_check`, `campus_ground_look_check`,
`campus_walk_lines_check` pass; Unity BuildAll, Report clean; EditMode 123 passed, 1 skipped (with the interiors);
PlayMode `CartCampusTests` 3/3, `CartDriveTests` 2/4 (the two known failures). The agent that made the fix was stopped
by an app restart before its log entry; this entry and the check of its last runs are the campus session's.

## 2026-12-23 (the real cart: what is assumed or missing) · Claude, for Jih · docs/cart-unknowns-2026-12-23
Did: Jih asked to keep checking what is assumed or missing on the cart and fix it. Read the design, params, budget,
decisions and open issues against makers' pages. Corrected: the RoboClaw does have a communications timeout, and the
ROS 2 driver does not set it; the Unitree L2's size and 12 V supply are the maker's figures; a Jazzy driver for it exists.
Added: a diode across the E-stop contactor, a steady 12 V supply for the L2, the roll-after-E-stop risk, and campus permission.
No number in `params/cart.yaml` changed. Nothing was tested on hardware.
Next: the route survey (issue #14), the permission request, then the bench tests.

## 2026-12-22 late night (Street View pass 3, second round: Gyte's court door, windows per bay) · Claude (agent) · feat/campus-round-2
Did: 12 more Street View views (Jul 2011 walking camera; looked at, nothing saved; a fresh own tab, closed after),
rows sv3-19 to sv3-26 in `worlds_src/street_view/pass3_guesses.yaml`. Exterior facts only, counts and kinds; every
size below is chosen. Fixed:
- `gyte.py`: the court door is glazed as the part guessed (note now seen); a flat dark-edged overhang over it and a
  railing on posts along the walk to it added;
- `porter.py`: one window per bay agrees; each window's top light is undivided, so the middle bar now stops under it;
- `cob.py`: the wide upper units are three lights (narrow, wide, narrow), not two; the end singles one light;
- `potter.py`: north wall's three pairs on three floors agree; a vent high on the north wall, a third small window
  and a vent on the south wall added.
Not settled (trees, parked vans, a camera too close): Potter's lights per strip, its bins' screen wall and the north
part of its north-east canopy; Gyte's link. Powers' windows not looked at.
Result (simulation only): `build_all.py --out <scratch>/sv/out2` passes every layer check (ground 33/33,
buildings 14/14, props, landmarks 13/13: 128 doors, none shut or blocked; landmarks GLB 12.02 of 15 MB);
`campus_looks_check`, `campus_buildings_check`, `unity_export_check` pass. Nothing written into the package.
Next: none from this round; the rows' "cannot_tell" need a newer walking camera or a site visit.

## 2026-12-22 night (Street View pass 3: the landmarks' outside guesses, by count and kind) · Claude (agent) · feat/campus-round-2
Did: 27 Street View views (May 2024 street camera, Jul 2011 walking camera; looked at, nothing saved) against the
landmark parts' "guess" and "chosen" notes on the outside, recorded as 18 rows in
`worlds_src/street_view/pass3_guesses.yaml` (capture month, what was seen, model_says, verdict, action). Exterior
facts only; sizes stay the plan's, the lidar's or chosen. Fixed where a view settled it:
- `powers.py`: the tower's west door railing starts at the door's north side (turned back to the wall), runs in
  front of the door to near the south corner, open at its south end (that end inferred; May 2024, two views);
- `services.py`: University Services' studio entrance has a pale flat canopy and PNW DESIGN STUDIO over it (May
  2024; the part said "no sign"); the second south door (glass, side light) agrees;
- `sulb.py`: the dock is a dark single door, two roll-ups, a light single door, north to south (Jul 2011): the plan's
  second single door is there (pass 2 had missed it); drawn dark;
- `peregrine.py`, `griffin.py`, `_halls.py` (a "pale" solid door style): both wings' west double doors are solid
  pale leaves, not glazed (Jul 2011; Griffin May 2024 through trees);
- `houses.py`: end walls with a window agree; a detached garage's overhead door is white (May 2024, two streets);
- `schneider.py`: west front one glazed band from the ground to under a dark fascia, glass door pair; the north
  part's six tall windows and a UNIVERSITY POLICE board (May 2024).
Not settled (cannot tell or no panorama): Powers' joining-block doors (2011 predates the 2020 wing removal; no
panorama in the gap to Potter), Griffin's court-corner and east-porch doors, Peregrine's notch doors (one
half-glazed door seen) and its link north doors (none in Jul 2011; the newer plan kept), the SULB curved roof's pier
count, the Services south window count. Not reached: Gyte's court door, windows per bay on COB, Porter, Potter.
Browser: my first tab was later taken for a Purdue sign-in by another session; I moved to a new tab, then closed it.
Results, SIMULATION ONLY, scratch build (`--out .../sv/out`): `build_all.py` every check (ground 33/33, buildings
14/14, props, landmarks 13/13: 128 doors, none shut or blocked); `campus_looks_check`, `campus_buildings_check`,
`unity_export_check` pass. Pictures: a scratch sheet of six changed spots, flat-shaded from the built GLBs (no
Blender or Unity used; `sv/sheet.jpg`, not in the repo). The package's `Campus/` is not rebuilt; Unity not run.
Open: the on-foot list above; STATUS.md and state.yaml not touched by this pass.

## 2026-12-22 evening (the 21–22 Dec door work loaded into the project; the full Unity test pass) · Claude, the campus session · feat/campus-round-2
Did: `build_all.py` into the package (default `--out`, `build/campus/`), from the current sources: the landmarks,
buildings and ground GLBs are byte-identical to the scratch build the door work was checked on (only the manifest's
time differs). The private interiors layer (git-ignored, D-027) was rebuilt in the private repo against that build and
copied in. Cause of the doors the user found missing or blocked (the Powers link, "the corridors are blocked off"): the
private floor plans had been placed on OpenStreetMap's outlines, not on the lidar outlines the public campus moved its
buildings to (`building_moves`), so plan doors met outer walls 1.5 to 3.5 m off; outer doors were then checked against
the re-placed plans (entries below).
Results, SIMULATION ONLY: `build_all.py` every check (ground 33/33, buildings 14/14, props, landmarks 13/13 with 128
doors, none shut or blocked); `campus_looks_check`, `campus_buildings_check`, `unity_export_check`,
`campus_walk_lines_check`, `campus_ground_look_check` pass; `pytest unity_bridge/tests` 63 passed (Python 3.10.12,
grpcio 1.62.3 as before). Unity, the project itself (Editor closed): BuildAll, Report errors [] warnings [];
EditMode 123 passed, 1 skipped; PlayMode `CartCampusTests` 3/3 and `CartDriveTests` 2/4 (in clones, in parallel; the
known `Lip_SlowCasterStall_ReproducesGazebo` and `BrakeTip_TipsBeyondHandLimit` failures, unchanged); the frame-time
tests (`CampusPlayModeTests`, `CampusRenderBudgetTests`, `CampusRhythmPlayTests`) alone, 3/3.
Open: 12 plan doors on outer walls have no outside door (lean-to pair at SULB, Peregrine's third floor, a lobby's
inner door, and others listed privately); the house end-wall windows and garage doors of 19 Dec are still unsourced.

## 2026-12-22 later (Powers tower west door: its railing and landing laid from the door's new place) · Claude (agent) · feat/campus-round-2
Did: `powers.py`: the door moved onto the plan's swing (7.6 m from the south corner) had been left behind the pipe
railing, closed at both ends. Now a flush landing and ramp strip in front of the door, open to the walk beside it; the
railing (1.25 m out) guards only the stretch from 1 m south of the door to near the south corner and turns back to the
wall there (`rail(ends=)`). Its lengths and open side are chosen (Street View, in words, says only a railing in front
of the door and a landing with a ramp or steps).
Results, SIMULATION ONLY, scratch build: `build_all.py` every check (landmarks 13/13: 128 doors, none shut, nothing
drawn in a doorway); `campus_looks_check`, `campus_buildings_check`, `unity_export_check` pass; Unity (scratch clone):
BuildAll, Report no errors, EditMode 123/0/1, PlayMode `CartCampusTests` 3/3; pictures looked at.
Open: about 0.4 m of lawn lies between the landing and the walk.

## 2026-12-22 (outer doors against the re-laid floor plans, second pass) · Claude (agent) · feat/campus-round-2
Did: the 22 plan door swings still missing after the private plans were re-laid (Nelson's turned the right way)
gone through again. Moved along their walls onto the plan's swings ("floor plan, exterior only"): Powers 4 (east face
south glass door and the door at 21 m, the porch door, the tower's grey west door, 7.6 m from the south corner, not
6.5), Services 2 (the second south door with its side lights, the west door), SULB the dock's first single door
(the roll-up doors, their places a guess, narrowed to 2.2 m to clear it); Griffin's wing west door is now a double
door, one leaf on each swing; Peregrine's link doors as near the plan as the links (drawn 1 m too narrow) allow.
Kept, with reasons in the parts' notes: Peregrine's end porches (the plan draws enclosed rooms; Street View, Jul 2011
and May 2024 in `worlds_src/street_view/peregrine_path.yaml`, records open porches with a single door at both
ends); SULB's east pair (opens into the closed lean-to); Peregrine's two third-floor doors (nothing outside them);
Gyte's north swing (inside the landmark's glazed entrance, the vestibule's inner door). The rest are on their swing
along the wall but the plan's wall lies 0.4 to 1.9 m inside the truth outline (the drip line on the halls).
Results, SIMULATION ONLY, scratch build: `build_all.py` every check (landmarks 13/13, 128 doors, none shut or
blocked); `campus_looks_check`, `campus_buildings_check`, `unity_export_check` pass; Unity (scratch clone with the
private interiors): BuildAll, Report no errors, EditMode 123 passed 0 failed 1 skipped, PlayMode `CartCampusTests` 3/3;
pictures of the moved doors and both Peregrine porches looked at.

## 2026-12-21 late (outer doors against the floor plans; a door on an upper floor between two buildings) · Claude (agent) · feat/campus-round-2
Did: `landmark_kit.py`: a door whose sill is 1.5 m or more over the ground (`UPPER_SILL`) opens into the next
building: its collision gap starts at the sill and goes through every part's collision walls facing it (the Powers
link's upstairs door into Potter was shut by Potter's collision); `kit.door(back=)` sets how far into the wall a gap
goes (a door across a corner). `_halls.py`: a hall's door may give its width (double doors past 1.4 m) and gap depth.
Outer doors added or moved from the floor plans' door swings on outer walls ("floor plan, exterior only", door
positions only, D-026): Peregrine 5 added (two in the east notch, two link north doors, a double door in the wing's west
end) and 2 moved (the notch doors); Griffin a double door across the court corner of the tall block (the corner cut
at 45 degrees) and the east porch door turned to face north under the porch; Gyte a door into the court; SULB a
second single door on the dock. Kinds chosen where not seen (notes say so). Not drawn: SULB's east double door (it
opens into the closed lean-to, noted before), two Peregrine third-floor doors (no stair or balcony outside known);
Peregrine's end-porch doors kept (the plan shows none there; porches seen). Nelson: nothing changed: the private
interiors lay its plan turned 180 degrees (all 7 of its "missing" doors are the landmark's doors turned half round).
Results, SIMULATION ONLY, scratch build (`--out`): `build_all.py` every check (ground 33/33, buildings 14/14, props,
landmarks 13/13: 128 doors, none shut, none blocked); `campus_looks_check`, `campus_buildings_check`,
`unity_export_check` pass; Unity (scratch clone with the private interiors): BuildAll, Report no errors, EditMode
123 passed 0 failed 1 skipped, PlayMode `CartCampusTests` 3/3. Pictures looked at (Powers link from the drive, its
east end and north side, the new doors).
Open: Peregrine's end porches (doors guessed; the plan shows bedrooms there) want a look; the package's `Campus/`
is not rebuilt here.

## 2026-12-21 (the 19 Dec fixes loaded into the project; the full Unity test pass) · Claude, the campus session · feat/campus-round-2
Did: rebuilt the optional private interiors from source (a restart had cleared the scratch build; nothing of them is in
this repo), copied them to their git-ignored place, and ran `CampusBatch.BuildAll` and `.Report` in the project itself
with the 19 Dec landmark, ground and tree changes.
Results, SIMULATION ONLY (interiors loaded): Report errors [], warnings []; EditMode 123 passed, 0 failed, 1 skipped;
PlayMode 8 of 10: `CartCampusTests` 3/3 (curbs, grass, the SULB to Calumet Hall route) on the new hollow landmark
collision, render budget and life tests 3/3 run alone, `CartDriveTests` 2/4. The two failures are the known ones:
`Lip_SlowCasterStall_ReproducesGazebo` (7 of 13 cells) and `BrakeTip_TipsBeyondHandLimit` (10.8 asked, 7.2 reached,
casters down). Not run here with the interiors left out since the 19 Dec changes: PlayMode.
Open: a window on blank house end walls and a door on garages (19 Dec) are guesses with no source.

## 2026-12-19 night (a landmark's joined blocks open into each other) · Claude (agent) · feat/campus-round-2
Did: the generic join rule in `tools/unity_look/landmark_kit.py` (`_open_joins`, run by `finish_doors` before the
hollow rule): blocks that touch are one hollow volume, seen as well as collided. Where two blocks are joined side by
side each draws its own end wall on the join; a seen wall standing on a collision wall is taken out where the
collision solid lies on both its sides and the block in front is drawn round (from a point 0.3 m into it, at least 6
of 8 level rays meet a face seen from its back, or one standing inside the solid, before they leave it), so a block
that is only a collision box or a thin screen never opens a wall to the open air; a join's cut stops at a lower
block's roof (seen roofs bound it in height). The hollow rule now also tests the ends of a face (a sliver past the
last sample) and keeps 1 cm past a corner it cuts to, so no seam opens there. `anderson.py`: the wing's two corners
on the block's walls now lie on them (the boxes as drawn left a 3 cm wedge between the two, which kept both walls).
Also: the hollow rule reads the solid of all of one building's colliders that touch (a hall and its entrance
block, two colliders, are one volume; two buildings side by side keep their walls) and skips a face with no solid in
front of it; the halls' colliders (`_halls.py`: Griffin, Peregrine) are closed below as well, so they count as
solids, and the entrance block's collider leaves its arched porch open (as wide as the arch, its depth deep, up to
the springing: the porch is open air, the glazed doors stand at its back); Lawshe's stair blocks draw their side on the ground floor from the overhang up only (the ground floor's
collider is an open ring there, so the rule cannot see that join). The landmarks layer takes about 27 s (was 5 min with the first version of the rule).
Results, SIMULATION ONLY: 8000 level rays from outside at each landmark: every ray that changes went in through a
door or window opening, none through a hole; `build_all.py` (scratch `--out`, then default into the package) all
checks pass (landmarks 13/13); `campus_looks_check`, `campus_buildings_check`, `unity_export_check` pass.

## 2026-12-19 evening (landmark collision is the hollow outer envelope) · Claude (agent) · feat/campus-round-2
Did: a generic rule in `tools/unity_look/landmark_kit.py` (`hollow`, run by `finish_doors` before the door gaps are
cut): in every landmark collision node, the part of an upright collision face whose outside, from 1 cm to 0.3 m out,
is inside the same node's solid (blocks joined side by side, one block overlapping another) is taken out, so joined
blocks are one hollow shell. Solid means a positive winding count both up and down a vertical ray, so a bank of
earth or a box with no bottom is never taken for one; `Kit.shell` now closes its collision shell below (under the
ground). Seen or driven from outside nothing changes: 3000 level rays at each collision node meet the same first
face with and without the rule (door gaps off; with them, only rays through a door go further). The landmarks
check's outline test now also counts an outline point the collision encloses (within 5 cm, for hairlines between
blocks drawn a few millimetres apart). Why: the walls inside a landmark's outline stood where a layer that furnishes
the inside needs open floor.
Results, SIMULATION ONLY: `build_all.py` (scratch `--out`, then default into the package) all checks pass
(landmarks 13/13); `campus_looks_check`, `campus_buildings_check`, `unity_export_check` pass.

## 2026-12-19 later (trees on paving checked on the 2023 photo; a tour away from the route: service yard, Services' south lawn, car-park lamps, house end walls) · Claude (agent) · feat/campus-round-2
Did: every lidar tree the surface maps put on paving (52) looked at on the 2023 15 cm photo (leaf-off: branches and
their shadow), with crops round each crown and the surface map beside it. 12 are not there (roof ridges and roof
edges, plazas, accessible stalls, a lamp pole, Calumet Hall's rebuilt sidewalk): dropped. 39 stand beside the paving
(street tree lawns, the lidar's 1 m grid put the crown top over the walk): moved to the nearest lawn 0.4 m clear of
paving. 1 stands on paving the map calls so (a backyard): kept. All in `ground.tree_edits` and
`ground.trees_on_pavement` of `worlds_src/pnw_hammond_extra.yaml`, each with what the photo shows; applied by
`campus_ground.tree_rows` (generator and ground layer). New ground check: no trunk on paving unless
`trees_on_pavement` lists it (failed on 32 before, passes after).
Tour away from the route (car parks, north and east buildings, Griffin, Peregrine, the bell tower, street edges, at
eye height and from 12 to 35 m up), ranked by what a walker sees; fixed the worst, all read off the 2023 photo:
- the service yard east of the University Police building was lawn with ragged white blobs: now its drive, gravel
  yard (car surface), pads and brown lawn as site patches;
- University Services' south lawn: a tree's shadow had the car outline bite 3 to 6 m into it and raise a kerb hump;
  one straight kerb now, and the two walks in a V to the wall's west end (not drawn before);
- the two lamp poles of the car park south of Services stood in the aisle (survey "near"): moved onto their feet in
  the planting strip, which is now drawn (it was a 4 m island);
- houses: end walls were blank, garages blank boxes; one window on each end wall, one door on a garage (guesses).
Seen and left: nothing floating or buried that a walker sees; no see-through roofs or z-fighting at these places.
Results, SIMULATION ONLY: `build_all.py` all checks pass (ground 33/33, buildings 14/14, props, landmarks 13/13);
`campus_walk_lines_check`, `campus_ground_look_check`, `campus_buildings_check`, `campus_looks_check`,
`unity_export_check` pass. Scratch Unity 6000.3.30f1: BuildAll and Report no errors, EditMode 120 passed 0 failed 4 skipped (no interiors). Before/after pictures: scratch only (`tour_out/sheet2.jpg`).
Final `build_all.py` into the package's `Campus/`.
Open: the yard's gravel has no material of its own (drawn as asphalt); house windows and garage doors are guesses.

## 2026-12-19 (outer doors a landmark wall blocked: COB, Griffin, Peregrine, Potter, Powers; a check for it) · Claude (agent) · feat/campus-round-2
Did: a walk round the outside of the campus in Unity (route SULB to Calumet Hall at eye and cart height, four sides of
every building), starting from the known fault: COB's `lmk_cob_door04` opened onto a solid wall. New check in
`tests/unity_look_landmarks_check.py`: three lines through every landmark door, 1.0 and 1.8 m up, from 0.6 m out to
1.5 m in, must meet no drawn triangle of the layer but door leaves. Before: 6 of 115 doors failed. Fixed in the parts:
- `cob.py`: the north link ran straight through its entrance block, so both its doors (door04 east, door05 west)
  opened 1.1 m from the link's walls; the link is now cut in two at the block (windows kept in place), the block has
  an open way north and south where the link meets it, and the link's collision is split the same way.
- `_halls.py` (Griffin door04, Peregrine door06): the arch's doors stood 0.66 m and 0.16 m in front of the hall's own
  wall; a wall within 3 m behind an arch's doors now has a way through (`door="hole"`).
- `powers.py` (door03, tower west face): the recessed brick panel was drawn over the grey door; the panel now stops
  at the door and continues above it.
- `potter.py` (door05, yard): the yard wall's inner face had no opening; it has one now.
Seen and left: views from inside buildings show culled walls (camera placement only); trees on pavement (51) are
plaza trees or lidar edge trees, none within 1.3 m of a walk line; the route looked clean at both heights.
Results, SIMULATION ONLY: `build_all.py` all checks pass (ground 32/32, buildings 14/14, props, landmarks
13/13); `campus_looks_check`, `campus_buildings_check`, `campus_walk_lines_check`, `campus_ground_look_check`,
`unity_export_check` pass. Scratch Unity 6000.3.30f1: BuildAll and Report no errors, EditMode 120 passed 0 failed
4 skipped (no interiors). Before/after pictures: scratch only (`tour_out/sheet.jpg`), not in the repo. Final
`build_all.py` run into the package's `Campus/`.
Open: `unity_bridge` tests not rerun (no cart or bridge change); the door positions of the parts are still the
floor plan's or chosen (BLOCKERS: 75 surveyed doors against the parts').

## 2026-12-18 (campus round 2: doors, ground, paint, landmarks, life, the 171st walk; final combined check) · Claude, the campus session with Opus agents · feat/campus-round-2
Did: Jih, after round 1 merged: "keep working swarm", "furniture? all that? optimizations? everything". The pieces not in
the entries below:
- Doors: landmark parts of the garage, Powers, SULB, the fitness centre, Griffin, Potter and COB, and
  `pnw_hammond_building_details.yaml` (SULB +8, Gyte +2, Lawshe +8 doors, COB's west face); 41 of 81 doors now agree
  within 3 m with the checked sources (was 29 of 75).
- Ground: 169th Street; 755 trees at the edges from the lidar (`worlds_src/indiana/lidar_edge/`); the 15 cm photo extended
  east and north (`meta.json`); Anderson moved (+2.77, -0.51) onto its outline; `campus_buildings.reshapes()` keeps a
  doors-only entry's solid block; `campus_surface.py` reads the painted picture's 15 cm extent.
- Paint: yellow kerbs (`ground_curb_yellow`); `worlds_src/indiana/paint_marks_2023.json` (113 arrows, 62 hatched areas,
  66 accessible bays, read off the 2023 photo); the 173rd medians, COB forecourt, SULB half-round, Schneider west sidewalk.
- Landmarks: the Schneider Avenue Building (OpenStreetMap way 434951729, `landmark_parts/schneider.py`) and an unnamed
  4.6 m building; plaza seat walls; 92 more house rows and 5 shop fronts; the two storage sheds' heights (3.4 m, 3.7 m,
  each with its source); Nelson's visual soffit limited to its overhang (82 m2; collider unchanged).
- Life: `CampusRhythm` (class-change waves), `CampusInteriorLife` (people inside, only with the optional interiors),
  figure LOD; `tools/unity_life.py` takes portals from 88 landmark doors.
- The 171st Street walk: its line ran 1.0 to 1.1 m north of the sidewalk east of x = 96 and 6 m on lawn; the 15 cm photo
  puts the sidewalk's middle at y = 53.4 (light band 52.8 to 54.0). Two `path_corrections` moved onto it; graph and map
  regenerated. `campus_surface.py lines` lists no walk on lawn.
- Private interiors (D-027): rebuilt in the private repo against researched, cited standards; nothing of them here but
  the loader. Interior pictures stay out of the repo.
Results, SIMULATION ONLY, final combined build (scratch, Unity 6000.3.30f1):
- `build_all.py` exit 0: truth 32/32, ground 14/14, buildings, props, landmarks 12/12.
- `campus_walk_lines_check` 21/21, `campus_ground_look_check` 6/6, `campus_buildings_check` 0 problems,
  `campus_looks_check` pass, `unity_export_check` 62/62.
- `pytest unity_bridge/tests` 63 passed (Python 3.10.12).
- Unity BuildAll and Report: no errors, with and without the interiors.
- EditMode: 120 passed, 0 failed, 4 skipped without the interiors; 123 passed, 0 failed, 1 skipped with them.
- PlayMode: 8 of 10 pass either way. `Lip_SlowCasterStall_ReproducesGazebo` and `BrakeTip_TipsBeyondHandLimit` fail as
  recorded in CLAUDE.md and BLOCKERS.
- `CampusBatch.Screenshot` 10 of 10.
Open: the motor torque at top speed (BLOCKERS) wants a needs-human issue; Powers' lecture hall in the private layer is
flat where the real one may be tiered; three stair shafts in the private layer are too short for the stair they hold.

## 2026-12-18 (no grass inside buildings: a concrete slab under every building, hidden under furnished ones) · Claude (agent) · feat/campus-round-2
Did: Jih asked "why do some floors have grass?". The ground layer drew lawn under every building outline at walk level:
seen through a hollow shell's doors and windows, as the floor of every landmark, and with the private interiors under
stairs, at Gyte's half-level entrance and cutting through its storey below grade. `tools/unity_look/ground.py` now
draws the ground inside each truth footprint (the buildings layer's outline), less courtyards and open ground floors,
as its own node `ground_slab_<building id>` (category `building_slab`, `building_id`, plain concrete
`ground_building_slab`, collider none; walk level, the lawn's height over the turf's raster edge); 2.2 m2 of lawn under
open ground floors is concrete too (`ground_slab_open_floors`); every ground node carries `building_id` (JsonUtility).
Lawn everywhere else unchanged; `campus.glb` identical byte for byte (b11 vs b12). `tests/unity_look_ground_check.py`:
no lawn point or tuft inside an outline (the old ground has 9,322 points and 45 tufts there), one slab per building
inside its outline covering it; the reverse turf and pavement checks accept a building's slab under it.
`CampusInteriorsBuilder` hides the slab of every building with interior nodes (by `building_id`, as a replaced node);
`CampusBatch.Report` gives `interiors.groundSlabsHidden` and an error for a slab drawn under a furnished building or
hidden without interiors; new EditMode `Room_HidesTheGroundSlabUnderItsBuildingOnly` (synthetic room). Docs:
`docs/unity/layers.md` ("Under buildings: a concrete slab").
Results, SIMULATION ONLY, scratch project, Unity 6000.3.30f1: `build_all.py` all checks pass (ground 32 of 32, ground
GLB 12.08 MB), `campus_ground_look_check` and `unity_export_check` (62 of 62) pass. BuildAll and Report no errors both
ways (14 slabs hidden with the interiors); EditMode 120 passed 4 skipped without, 123 passed 1 skipped with. Pictures
(interiors ones scratch only, D-027): Gyte's stair bottom and storey below grade show their own floors, no lawn;
overview before and after differ by mean 0.02 of 255.
Open: the slab's grey is chosen; `unity_bridge` tests not rerun (no cart or bridge change).

## 2026-12-18 (campus speed: GPU Resident Drawer, interiors near the camera only, smaller GLBs, a render budget test) · Claude (agent) · feat/campus-round-2
Did: the look layers store normals as bytes (`KHR_mesh_quantization`, `tools/unity_export.py` `Glb.normals_int8`,
`tools/unity_look/ground.py`; the truth `campus.glb` unchanged byte for byte): ground 14.48 to 11.98 MB (-17 %),
landmarks 14.15 to 11.76 MB (-17 %), buildings 10.31 to 8.72 MB; `build_all.py` now ends with each GLB's size against
its check's limit and the headroom. PNW > Set Up URP turns the GPU Resident Drawer on (occlusion culling off,
BatchRendererGroup variants kept) and `BatchingStatic` is no longer set. New `Runtime/Life/CampusInteriorCulling.cs`:
with the private interiors layer, each building's storey (walls, stairs, columns, furniture, interior doors and glass)
is drawn only when a camera is within 80 m, near that storey's height and looking at it (chosen); slabs, ceilings and
lights always drawn; furniture and interior doors cast no shadow; interior lights stay emissive; people inside hide
with their storey. Interior light meshes saved one asset a fixture node and keep only their own vertices (BuildAll with
interiors 38.7 to 10 s). New PlayMode `CampusRenderBudgetTests` (batches and shadow casters at three views, budgets
about 20 % above reached, with and without interiors; ms logged only); 2 new EditMode interiors tests. Per-step times
in BuildAll's log.
Results, SIMULATION ONLY, scratch projects, Unity 6000.3.30f1, Apple M-series, Metal, 1280 x 720, best of 5 x 20
renders (`docs/unity/life.md`, "Performance"): class change 6.64 to 5.57 ms, car park 10.80 to 7.07, overview 9.05 to
5.53, main walk at 21:30 5.15 to 3.17; with the interiors (976k triangles) 8.38 to 6.56, 13.41 to 9.66, 11.10 to 6.82,
inside the Student Union 5.39 to 5.01, night 6.12 to 4.14. Screenshots before and after at the same views differ by no
more than the people walking (mean 0.0 to 0.3 of 255). `build_all.py` all checks pass (route 329.8 m), and
`campus_walk_lines_check`, `campus_ground_look_check`, `campus_buildings_check`, `campus_looks_check`,
`unity_export_check` pass. Unity: BuildAll and Report no errors both ways; EditMode 119 passed 4 skipped without the
interiors, 122 passed 1 skipped with them; PlayMode: the budget test passes, the 2 known failures only
(`Lip_SlowCasterStall_ReproducesGazebo`, `BrakeTip_TipsBeyondHandLimit`). Blender before/after renders not made: no
Blender on this Mac.
Tried and left: the drawer's GPU occlusion culling (slower here), 2 shadow cascades and a 100 m shadow distance
(far shadows visibly change), fewer lamp lights (0.15 ms at night). Next costs: sun shadows, crowns, parked cars.
Open: the cull distances are chosen; `unity_bridge` tests not rerun (no cart or bridge change).

## 2026-12-18 (Unity's cart drives on wheels: motors, tyres, swivel casters) · Claude (agent) · feat/campus-round-2
Did: replaced the first cart model (body speed set every step, frictionless wheels) with physical running gear,
after `tools/gen_model.py`'s Gazebo cart at `gazebo-final`: `Runtime/Bridge/CartRunningGear.cs` (driven wheels on
hinge motors, casters on swivel forks, tyre friction 0.9 from the params, combine Maximum), `WheelMotor.cs` (the
motor's DC line: stall 9.18 N.m, no load 84 rpm, capped at `sim_torque_limit` 4.59 N.m; `CartAgent.WheelTorqueLimitNm`),
`DiffDrive` ramps (1.0 / 2.5 m/s2) as the speed controller. `CartBuilder` makes the body from Gazebo's boxes and
`body.mass` at `body.com`; `tools/unity_export.py` copies `body` whole into cart.json and `tests/unity_export_check.py`
holds cart.json's wheel, caster, motor and body to the params. `LawnDrag` pushes on the wheels as forces. New
`CartAgent.SetPayload`, `PlaceAt`; ML-Agents actions and observations unchanged. Chosen numbers (from the Gazebo
model, or Unity's own): BLOCKERS. No params value changed.
Results, SIMULATION ONLY, scratch project, same campus as the run below (`docs/unity/python-bridge.md`, "The drive
since 18 Dec"): now pass: `Curb_StopsTheCartAndRampsLetItUp` (6 of 6; was 2 of 6), `BrakeTip_FromTopSpeed` (stops
in 0.16 m, 2.5 m/s2), `Lip_20mmAt06`, grass (lawn 0.55 of the walk, back onto the walk), route (0 m on lawn, 0.36 m
from the line), campus. Still fail: `Lip_SlowCasterStall_ReproducesGazebo` (7 of 13 cells, as before: a slow caster
meeting a lip alone swivels and climbs where Gazebo's stalled; at 0.85 m/s the motor has 0.31 N.m left and 30 mm
stops it), `BrakeTip_TipsBeyondHandLimit` (nose now dips 1.4 deg but 7.2 of 10.8 m/s2 reached, no lift). Tried and
dropped: convex cylinder tyres (lips 10 of 13, but 0.6 m/s2 of PhysX rolling drag when coasting, so the lawn test
crawled at 0.05 m/s); a 0.005 s step (lips 6 of 13). EditMode 103 passed, 4 skipped; `unity_bridge` 63 passed
(Python 3.10.12, grpcio 1.62.3); `unity_export_check` 60 of 60 on a fresh `build_all.py` out (its ground layer check
then failed on other agents' turf work in progress, not this change).
Open: lips and tipping stay with the Gazebo tests; the chosen numbers for Adrian, Ian and Hunter (BLOCKERS).

## 2026-12-18 (cart tests in Unity Play mode: lips, braking, curbs, grass, route) · Claude (agent) · feat/campus-round-2
Did: the five Gazebo tests CLAUDE.md section 6 named as the last evidence, rebuilt as PlayMode tests with their pass
criteria: `unity/com.pnw.campus-sim/Tests/PlayMode/CartDriveTests.cs`, `CartCampusTests.cs`, `CartTestKit.cs` (the
asmdef now references Unity.ML-Agents). Results, SIMULATION ONLY, one run in a scratch copy of the project
(`docs/unity/python-bridge.md`, "The cart in Play mode tests"): pass: 20 mm at 0.6 m/s, brake stops without lift,
grass (lawn 0.63 of the walk; Gazebo 0.49), route (reached, 0 m on lawn, 0.40 m from the line). Fail, findings about
Unity's first cart model (speed set every step, frictionless wheels): it crosses every lip Gazebo stalled at (6 of 13
cells differ), it cannot tip even at twice the hand braking limit, and at all four curbs it stands on its nose
instead of stopping (ramps 2 of 2 climbed). Lips, tipping and curbs: the Gazebo tests stay the evidence.
EditMode 103 passed, 4 skipped; `unity_bridge` 63 passed (Python 3.10.12, grpcio overridden to 1.62.3: 1.48.2 has
no macOS arm64 wheel). Open: a cart model with tyre forces and a torque limit.

## 2026-12-17 (the campus one to one: landmarks layer, life, ground, car parks, doors; D-025 to D-027) · Claude, the campus session with Opus agents · feat/campus-one-to-one
Did: Jih: "model everything in Unity ... it has to look one to one", then "keep fixing, make the campus realistic and
add stuff to the simulator", then "push the hollow inside to live open source but make the interiors using the floor
plans ... private repo" and "put furniture inside the buildings".
- A fourth look layer, `landmarks` (`tools/unity_look/landmarks.py`, `landmark_kit.py`, one file per part in
  `landmark_parts/`): 15 buildings modelled by hand (Anderson, Calumet, COB, Fitness, Garage, Griffin, Gyte, Lawshe,
  Nelson, Peregrine, Porter, Potter, Powers, University Services with the heating plant, the Student Union), the bell
  tower, lamps, signs, furniture, campus items, 317 houses round the campus, the car parks (31 lot poles, 7 signs,
  kiosk) and 173rd Street (4 mast-arm signals, cabinet, 6 utility poles with wires). Every size has a source and a
  confidence in the manifest. Collision follows the truth outline (check). 102 entrance doors are real leaves that
  open (`DoorController`), with a gap in the collision wall up to 2.45 m. Check `tests/unity_look_landmarks_check.py`
  (12 checks, budget 15 MB); skill `.claude/skills/campus-landmarks/`.
- Life (`tools/unity_life.py` -> `campus_life.json`, `Runtime/Life/`): people, riders, traffic on three streets,
  parked cars, daylight and lamps by the clock, flags and the bell.
- Ground: the residence plaza ring, kerbs straightened (Woodmar, 173rd, 169th drive), Nelson's south lawn and
  diagonal walk, 171st walk and parkway, Founder's Plaza, lot end islands and planting beds, stall lines in every lot
  (yellow or white), 173rd lane paint and centre line, the concrete streets light. Two storage sheds north of the
  heating plant from the lidar; Calumet Hall's east terrace (estimated, survey RG-R1). Props: 876 parked cars in 11
  lots (the residence lots as the 2023 photo shows them, the teaching lots filled to 60%, a guess).
- Found: the research copy of the 2023 15 cm photo used by the agents sat 0.5 m west and 0.85 m north of the repo's
  own copies (correlation at 449 places, r 0.98 to 1.00); everything read off it was moved (+0.5, -0.85) m; lamps
  came from 1.22 to 0.69 m of their lidar returns, lot poles from 1.86 to 0.92 m.
- Interiors: D-027; the Unity loader for an optional private layer is in the entry below; the interiors are made in
  the private repository.
Evidence (scratch build of this tree, 17 Dec): `build_all.py` every layer check passes (props, buildings 14/14,
landmarks 12/12, ground 30/30); `campus_walk_lines_check`, `campus_ground_look_check`, `campus_buildings_check`,
`campus_looks_check` and `unity_export_check` pass; route SULB -> Calumet Hall 329.8 m, 15 waypoints. Landmarks
13.5 MB. Unity 6000.3.30f1 (scratch project): `BuildAll` exit 0 (102 landmark door controllers, 152 leaves),
`Report` no errors, EditMode 107: 103 passed, 0 failed, 4 skipped; a walker script got through 99 of 102 doors;
`Screenshot` pictures looked at (`docs/reports/2026-12-16-campus-one-to-one/unity_*.jpg`). Report:
`docs/reports/2026-12-16-campus-one-to-one/`. Simulation only: no glare, rain or snow.
Limits: only 29 of the buildings layer's 75 surveyed doors have a landmark door within 3 m: the two disagree; the
COB and Anderson outlines may be about 1 m too wide (not measured: no LAZ reader here); Griffin's east porch is
outside the ground data; yellow kerb faces, arrows and accessible bays not drawn; the cart meeting the new ground
not driven in Unity.

## 2026-12-17 (an optional, private interiors layer in the Unity package; D-026, D-027) · Claude, a session started by the campus session · feat/campus-one-to-one
Did: Unity loads a fifth look layer, `interiors` (`campus_interiors.glb` + manifest, root `CampusInteriors`), last,
when a team member has copied it into `Campus/`; the interiors themselves are made from Purdue's floor plans in the
private repository and never come here. Without the files nothing changes (one info line; `CampusBatch.Report`
says `"interiors": {"status": "not present"}`). With them: the buildings and landmarks layers' materials named in
`see_through_materials` become see-through glass (URP Lit transparent, light tint, no shadow; colliders and door
controllers untouched), `light_fixture` nodes glow, the layer's `doors` get `DoorController`s (the walk-around
camera opens them), and the interiors stay out of both NavMeshes. New node key `storey`. Landmark `doors`, when the
landmarks writer lists any, now get controllers too. Guards: `.gitignore` (`campus_interiors*`, the glass
materials) and `tests/unity_export_check.py` (fails on a tracked or addable `campus_interiors*` file or a plan
sheet number; `--private-only`). Docs: `docs/unity/layers.md`, "Interiors (optional, private)". Tests on a
synthetic room built in code (`Tests/EditMode/CampusInteriorsTests.cs`); `tests/unity_interiors_fixture.py`
writes a made-up room (no plan data) into a scratch `Campus/` only. The hollow-building ray test steps over the
interiors' colliders.
Evidence (scratch Unity 6000.3.30f1 project, the coordinator's layer build): without interiors `BuildAll` exit 0,
`Report` no errors or warnings, EditMode 107: 103 passed, 4 skipped (the three interiors cases of the layer tests
and the old door-side one); NavMesh areas the same as with interiors. With the synthetic room: `BuildAll` exit 0
(142 glass slots see-through, 1 light, 1 interior door controller), `Report` no errors, EditMode 107: 106 passed,
1 skipped. PlayMode `Campus_PlaysWithPeopleCarsBellAndFlags` passed both ways. `unity_bridge` 63 passed (Python
3.10.12). `tests/unity_export_check.py`: the new private-data check passes; one curb-position check failed on the
layer build used (ground work of another session, not touched here). Pictures of the synthetic room and of windows
looked at in scratch only.
Limits: in the current campus every building's doors are the landmarks layer's shut panes (75 buildings-layer
doors left out, no entrance controller), so a walker reaches an interior only by flying (F) until the landmarks
writer lists its doors. The lights do not switch with the clock. Real interiors were not tried here. Simulation only.

## 2026-12-10 late (the Gazebo simulator removed from `main`, D-024) · Claude, a session started by the campus-look session · claude/remove-gazebo-b1aca6
Did: Jih: "clean the codebase, since we don't use gazebo anymore". Removed what only Gazebo used; all of it stays
at the tag `gazebo-final` and the branch `gazebo-archived` (`0449e7f`). D-024 records it (it partly reverses
D-022 (2)).
- Gone: `cart_gazebo/`, `cart_bringup/launch/sim.launch.py` and `campus.launch.py`, `tools/gen_world.py`,
  `sim_dashboard.py`, `campus_snapshot.py`, `snapshot.py`, `dr_batch.py`, the Gazebo half of `base_sizing.py`
  (`--sim`) and the SDF writer of `gen_model.py`, 15 tests that start Gazebo, Gazebo and `ros_gz` in
  `environment.yml` (and its abseil pin, which was for `ros_gz_bridge`), the `gazebo`, `sim-robustness` and
  `rocker-bogie` skills, `cart_description`'s generated model and its `GZ_SIM_RESOURCE_PATH` hook.
- Rerouted: `tools/unity_look/build_all.py`'s `--work` defaults to `build/campus/` and gets a `campus/` folder
  with the names the campus tools read; `tools/campus_surface.py` `find_share` (used by `campus_tiles.py`,
  `campus_walk_fit.py`, the walk-lines check) and `street_view_walk.py`, `campus_ground_look_check.py`,
  `campus_buildings_check.py` read it by default, `--share` still works. `gen_campus.py`'s default world is
  `build/campus/pnw_hammond.sdf`. `gen_model.py` keeps the mass, centre of mass, size and tip checks, same numbers
  as before. CI: the `params` job runs `gen_model.py`'s checks; the campus checks in `unity-export` use
  `--share /tmp/unity_work` (on top of D-023's CI).
- Docs, skills, `CLAUDE.md` (sections 0, 2, 6, 8: the Gazebo tests named there are "at the tag `gazebo-final`").
Evidence (scratch build of this branch, `build_all.py --out <scratch>`, default work `build/campus/`): every
layer check passes; `tests/campus_walk_lines_check.py`, `campus_ground_look_check.py`,
`campus_buildings_check.py`, `campus_looks_check.py` pass with their default share; `unity_bridge` 63 passed
(Python 3.10.12); `gen_model.py` prints the same summary as before minus the two SDF-only lines;
`placement_eval.py`, `power_budget.py`, `base_sizing.py` run. Committed route graph and map unchanged.
Limits: no ROS 2 on this Mac, so `colcon build` and the two teleop checks were not run here (CI's `ros` job runs
them). `control.launch.py` still defaults `use_sim_time` to true (unchanged; the checks pass false). The
vendored third-party skills (ROS 2 engineering, robot-simulation, TurtleBot3 notes) still describe Gazebo in
general and were left as vendored. Simulation only.

## 2026-12-10 late (CI without Gazebo, D-023) · Claude with Jih · ci/drop-gazebo-sim
Did: removed the `sim` and `changes` CI jobs (Jih: "clean ci", "we are using unity"). Moved what was not Gazebo:
`unity-export` now runs `tests/campus_walk_lines_check.py` (also: the committed route graph is the built one),
`tests/campus_ground_look_check.py` (new `--share`) and `tests/campus_looks_check.py` on its own build; a `ros` job
runs `tests/teleop_mux_check.py` and `tests/teleop_quit_check.py` when `cart_*/`, the teleop tool, params, the
environment or the workflow change. CLAUDE.md, STATUS and D-023 say so. Also: the repo's About text named the
six-wheel rocker-bogie and Gazebo Harmonic; it now names the two driven wheels and casters and Unity 6.
Evidence: the three campus checks pass locally against a `build_all.py` work folder (exit 0 each); the PR's CI.
Limits: no Unity test for lips, braking, curbs, grass, drops or furniture yet; nothing in CI drives the cart.

## 2026-12-10 late (ragged ground round 2: unsure paving and lawn settled, Woodmar sidewalk piece corrected) · Claude with Jih · claude/fix-ragged-ground-10ef96
Did: a task from Jih's coordinating session: settle the ragged paving and lawn islands that
`docs/reports/2026-12-10-campus-surfaces/` left, largest and nearest the route first, and the slivers D-021 left
along walls. Every one of the 94 places on main (cf5054b) has a verdict: 13 fixed, 14 real and kept, 12 cannot tell
(shade, crowns), 6 left as painted (a yard of sheds and garden plots), 4 at a picture's edge, 45 handed over to the
streets, walks and buildings work (listed in the report under "For the next round"; their files are not touched).
Site patches added at the end of `site_patches` (`worlds_src/pnw_hammond_extra.yaml`, "10 Dec, round 2"), each with
a source:
- Woodmar Avenue's west sidewalk "piece 1 of 3" corrected in place (the coordinating session's call). It lay at
  x = -180.4, on the front lawns. The 10 Dec scan had searched only x -184.5 to -177.5, and gv-07 was taken north of
  the jog. The only line is beside the street, middle x = -170.4 (8 of 8 windows; 30 of 31 clear 5 m stretches,
  rms 0.11 m), 1.6 m wide, with the bend to 173rd Street and the jog.
- The walk to Lawshe Hall's east door.
- 173rd Street's north sidewalk, x 66 to 80.
- Four lawn and bed patches south of Gyte.
- The strip D-021 uncovered along the parking garage's east wall.
- Three lawn patches that drop seven tree trunks `campus_lidar.py` took from the edges of a roof north of Gyte. The
  building there (2018 lidar, Street View 2011) came down before the 2023 aerial, which shows lawn and new walks.
Street View (look, don't take): `worlds_src/street_view/ground_2026-12-10_round2.yaml`, gr2-01 to gr2-04.
Evidence: `docs/reports/2026-12-10-ragged-ground/` (README, `before_after.jpg`, `measurements.json`), scratch builds
of main and of the final commit:
- Ragged paving off walks and kerbs: 94 places / 1,360 m² -> 81 / 1,018 m².
- Paving islands on lawn: 9 / 92 -> 8 / 64.
- Lawn islands in shadow: 16 / 973, unchanged.
- Wall slivers: unchanged (16 / 81 paving, 17 / 82 lawn; before D-021 20 / 101 and 17 / 92).
- Lidar trunks: 362 -> 355.
- Woodmar: the old strip went from 3,330 paving cells to 71 (driveway ends), the new strip from 5,103 to 6,426 of
  6,493.
- Unchanged: the route, the committed graph (the built one), `levels.npz` (0 cells) and walk lines over lawn.
- Checks: `campus_ground_look_check` all pass; `campus_walk_lines_check` all pass; `build_all.py` into scratch, every
  layer and check passes (truth 30/30, ground, buildings 14/14, props).
Limits: simulation only. Edges are ±0.3 m on the 50 cm aerial. The beds south of Gyte are in deep shade, so their
extents are the paint's blobs and Street View says only what they are. The Unity files in
`unity/com.pnw.campus-sim/Campus/` are not rebuilt here (one rebuild after the merges). The 16 lawn islands in deep
shadow and the 45 handed-over places are still ragged. No Unity drive test, so nothing here says how the cart drives.

## 2026-12-10 late (streets, kerbs and curb ramps the known issues flagged) · Claude, a session started by the campus-look session · claude/fix-campus-kerbs-ba6b3f
Did: the six street, kerb and ramp known issues, each at its source. (1) `ground.kerbs` (new, in
`worlds_src/pnw_hammond_extra.yaml`): a street edge the 2018 lidar reads flush and Street View (May 2024, sw-01,
sw-03, gv-08) shows with no curb is drawn as a 3.5 m lawn grade instead of a 15 cm kerb
(`tools/campus_ground.py` `grades_from`, the foot fitted to the street's edge, the build stops if that edge is not
straight): 172nd Street north x 137-194 and south x 138-171 (steps -1 and +0.5 cm), 170th Street both sides x
238-314 (verges 5-25 cm below the street, which the model cannot draw). 172nd x 196-218 and east of Wicker read
8-20 cm and keep their kerb; no edge measured low, so only `flush` exists. Carried into truth.json
`ground.grades`, the painter (lawn, no kerb band) and the Unity ground layer (`ground_grades`). (2)
`tools/campus_lidar.py`: the lidar decides car surface only within 2 m of one of its points instead of a 25 m
window that reached 9 m past the tiles: Wicker north, 173rd east, edge car parks (+1,784 m2). (3) 170th Street 6 m
along its whole length, 0.25 m south of OSM (photo, 13 stretches). (4) Step 1 of the ground build: only
car-surface samples vote whether a walk stretch is a crossing; the ends of crossings were raised, which carved the
Founders Plaza ramp 2.3 m into Woodmar Avenue. (5) `ground.lawn_at_road_level` (new): the planting strip east of
the main walk is lawn at road level, so the 0.15 m step is at the walk's edge as in the 2018 lidar (painter, Unity
`ground_lawn_low`); BLOCKERS keeps the question whether it is a drop today. (6) The flared ramp at the main walk's
south end: not done. Flares need tapered curb faces, which the truth-layer check forbids, and the walk line that
makes the bulge belongs to the walks session (report, BLOCKERS). Outside the owned files, small edits to carry
the new kinds: `tools/gen_campus.py`, `tools/campus_paint.py`, `tools/unity_look/ground.py`.
Evidence: `docs/reports/2026-12-10-kerbs/` (before/after pictures, measurements, every ramp change). Scratch build
of `tools/unity_look/build_all.py`: every layer check passes; curb ramps 101 -> 102 (77 same, 22 moved back to
their kerbs, 2 gone: a false down-and-up at x = -10, 3 new in the filled margins); route 356.2 m on the same 11
edges with the same 4 ramps; trees 1,087; the built graph equals the committed one. `tests/campus_ground_look_check.py`
passes, but road-level green is 0.8 % of the route picture against a 1 % limit (0 before): all of it is the
planting strip, lawn at road level by design. `tests/campus_walk_lines_check.py` passes as before;
`tools/campus_surface.py lines` is unchanged.
Limits: not rebuilt in the Unity Editor; no Unity test drives over a grade or down the new step. The lidar is
from 2018; nothing surveyed. Grades and the strip carry no turf (no lawn drag). Simulation only.

## 2026-12-10 late (walks by the moved walls; Powers' demolished corridor wing out of its outline, its east lean-to built) · Claude · claude/fix-walks-by-walls-b07517
Did: after the building outlines moved onto the 2018 lidar roofs (D-021), fixed the walks that sat wrong against
them and three open walk issues, for the session working on the campus look (D-020).
(1) `path_corrections` (10 Dec, later): the walk ends at Lawshe Hall's two south doors, the Potter-CLO link's two
doors and Griffin Hall's south notch go onto the moved walls' faces. One walk west of Griffin Hall moves 0.74 m
east onto its concrete (50 cm aerial, `campus_walk_fit.py --wide --split --profile`). Six other walks within 3 m
of a moved wall were left, each for a stated rule.
(2) Powers' one-storey corridor wing (x -72.33 to -69.05, y 176.89 to 192.69) is out of Powers' outline. It went
south from the connecting block to the Gyte Annex. The 2018 lidar still has its roof; the 2023 aerial shows lawn
and a 2.5 m walk. Sources: The PNW Pioneer, "Gyte Annex to be demolished"
(https://pnwpioneer.com/5189/news/gyte-annex-to-be-demolished); PNW Facilities Renewal Plan (demolition May to Aug
2020); Street View Jul 2011 and a current satellite view (`worlds_src/street_view/walls_2026-12-10.yaml`, wbw-02,
wbw-03).
- Powers gets a `building_info` `pts`: OSM's outline as moved, minus the wing, not moved again.
- Two site patches put the ground back where the wing stood, at lawn level, and paint its walks as concrete.
- Peregrine Path from node 55 to node 56 (edges 337/338) is outdoors: 8 indoor links, 418.1 m, 16 edge ids.
- A first try with a `courtyards` cut-out squared the tower's 45-degree corners and failed the Unity export
  check, so Powers has no details entry.
- Powers has no open courtyard: no lidar ground return more than 1 m inside its outline.
(3) Powers' east lean-to roof is built as a `structures` thing: the lidar's sloping roof from the wall to
x = -86.4, y 197.4 to 233.8, and the grey metal lean-to of wbw-01. The walk under it stays.
(4) Calumet Hall's site patch is redrawn on the 2023 lot's kerbs: x -150.5 to -71, y -331 to -268. It was
x -158 to -66, y -343 to -268, and painted grass over 28 m of walk.
(5) Found, not changed: the model's "Gyte Annex" (x -22 to -6, y 85 to 127) still stands in 2023. The annex PNW
took down stood north of Gyte, where the model has lawn already. The entry is probably misnamed (report).
Evidence: `docs/reports/2026-12-10-walks-by-walls/` (README, before_after.jpg, indoor before/after). Measured on a
scratch build:
- walk line inside buildings off indoor links: 14.0 -> 0.0 m (0.8 m of lines along two faces);
- lawn under walk lines: 34.0 -> 6.5 m;
- route SULB to Calumet Hall: 356.2 m, same 11 edges;
- 101 curb ramps; 1,104 trees (1,087: the old patch dropped a tree row);
- graph ids unchanged, 7 nodes moved 0.3 to 2.5 m;
- Powers against the lidar roof: +0.44/+0.04 m before, +0.58/-0.09 m after; the east wall reads the lean-to.
Checks: `tools/unity_look/build_all.py` (every layer check passes, Powers' shell included),
`tests/campus_walk_lines_check.py`, `tests/campus_buildings_check.py`, `tests/campus_ground_look_check.py`,
`tests/campus_looks_check.py`: all pass. The committed graph and map are the built ones.
Limits: Unity itself not run (`CampusBatch`, EditMode, screenshots). What closes the block's south face where the
wing met it has not been seen since 2011. The lean-to is one box at estimated heights, and its known-obstacle
circle in the truth's `clutter` is 18.2 m (read only by the finalized Gazebo perception evaluation). Simulation
only.

## 2026-12-10 late (roof heights inside the moved outlines; fronts of 11 buildings looked at and set) · Claude with Jih · fix/building-heights-fronts
Did: a side session of the 10 Dec campus work. (1) Heights: `tools/campus_accuracy.py` now measures every
building inside the outlines moved onto the lidar (D-021): single-return, non-ground, non-noise points 2.5 to 60 m
above the bare earth, 2 m inside the outline; median, quartiles, 90th percentile, the share of the outline with a
roof under it, and the returns in a 2 m ring just outside. A building counts as measured with 50 returns and over
half its outline covered (Anderson, 3 % at the tiles' edge, is left as an estimate). `building_heights_2018.json`
rewritten with its source. (2) Fronts: the 12 buildings with a generic or estimated `facade:` looked at in Street
View (one tab, not signed in, screenshots looked at and deleted) and on the 2023 aerial; wall material, window
pattern, entrance kind and colour class with the capture month in `worlds_src/street_view/fronts_2026-12-10.yaml`.
Five new kinds baked by `tools/blender/make_facades.py` (bpy 5.3.1): `brick_buff`, `brick_red_ribbon`,
`brick_red_metal`, `siding_tan`, `metal_tan`; `windows: none` for the Police building and University Services.
Nine buildings went from grey concrete to their kind, Gyte and its Annex from estimated to seen; Calumet Hall stays
estimated (built after every picture we may use).
Evidence: `docs/reports/2026-12-10-building-heights-fronts/`. No building's roof changed by more than 0.3 m: the
garage 10.2 -> 10.1 m, the rest equal to 0.1 m; returns just outside fell (garage 433 -> 27, Powers 369 -> 195,
Gyte 359 -> 163). 16 of 17 fronts right in kind (5 of 17 on 8 Dec). Before/after Cycles renders of the truth layer
for 11 buildings. `tests/campus_buildings_check.py` and `tests/campus_looks_check.py` pass (11 kinds, 1946 panels,
6 door bays); `build_all.py` into scratch: every step and layer check ok, committed graph and map unchanged;
`unity_bridge` tests 63 passed (Python 3.10.12, mlagents-envs 1.1.0; grpcio would not build on this arm64 Mac, no
test imports it); Unity 6000.3.30f1: `BuildAll` exit 0, `Report` no errors or warnings, EditMode 44/44,
`Screenshot` three pictures looked at. Simulation only.
Limits: Unity's buildings layer hides the truth layer's fronts and draws its own styles, which already agree with
every kind found here, so the `facade:` kinds show in Unity only where that layer is missing. Window rhythm,
storeys, Peregrine's and Griffin's pitched roofs, Powers' hoods, Potter's pale panels and the Police and University
Services entrances are not drawn. Seven heights are still estimates. The campus-path views are from Jul 2011.

## 2026-12-10 late (two stale Gazebo references after D-022) · Claude with Jih · docs/stale-gazebo-refs
Did: the CI workflow's comment on the `sim` job said the Gazebo simulator is "frozen (D-018)"; it now says finalized
(D-022, tag `gazebo-final`, branch `gazebo-archived`). Comment only: the job runs exactly as before. The known issue
about the position estimate named a local branch that no longer exists; it names the tag `archive/feat/localization`.
Evidence: the diff. Limits: no job, test or code changed.

## 2026-12-10 late (Unity is the source of truth, Gazebo finalized, D-022; every PR merged, branches cleaned up) · Claude with Jih · docs/unity-source-of-truth
Did: Jih, 10 Dec: "merge all into main and squash all branches, theres too many, keep unity as the source of truth
of the project from now on so update every documentation, gazebo will be left as it is as a 'finalized' version /
dropped", then "why not add like a [...] branch for gazebo or like a gazebo old, archived".
(1) Merged: #44, #47, #48, #49 (merge commits), then #51 to #57 squashed (#57: the building outlines moved onto
the lidar, D-021, Jih's own session). #56 carried the three commits that had no
pull request (Ontario Avenue at 9.3 m, the 170th Street gap, no route through building doors) and one rebuild with
everything in: the committed graph is the built one, walk-line and ground-look checks pass, every Unity layer check
passes (truth 30/30, ground 14/14, buildings, props), route 356.2 m, 101 curb ramps, 28 m of lawn under walk lines.
The squash merges of #53 and #54 left conflict markers in two rows of `log/STATUS.md`; #56 repaired them.
(2) Branches: every branch but `main` was deleted from GitHub once its work was in `main` (39). The unfinished ones
are tags: `archive/feat/furnish-the-main-walk-by-rule`, `archive/feat/campus-photo-15cm`, `archive/feat/localization`,
`archive/spike/one-centre-caster`. The finalized Gazebo simulator is the tag `gazebo-final` and the branch
`gazebo-archived`, both at `0449e7f` (replacing the branch `frozen/gazebo-2026-12-09`).
(3) D-022 in `log/DECISIONS.md`: Unity 6 with ML-Agents is the simulator of record; Gazebo is finalized and kept
unchanged as history; params, `worlds_src/`, the generator, the CAD and the real cart's ROS 2 code stay. It
supersedes D-018 (1) and (4); D-018 (2) changes in form (parked branches became tags). D-021 is the
building-outline move of issue #50 (#57).
(4) `CLAUDE.md`: rule 0 rewritten; section 6 names the Unity check for each kind of change (`build_all.py`, the
`unity_bridge` tests, `CampusBatch.Report`, the EditMode tests, screenshots). Where Unity has none it says "no Unity
test yet" and names the Gazebo test at `gazebo-final` as the last evidence: lips, braking, curbs, grass, the route
drive, the covered walkway, drops, furniture.
(5) README, wiki (4 pages), architecture, roadmap, design-v2, sensors, references, the campus-*.md notes,
`docs/unity/`, the cad, Blender and assets READMEs, `cart_perception/README.md` and the PR template: Unity first,
Gazebo as history. Skills `sim-run`, `add-world`, `cad-to-sim`, `add-sensor`, `dev-env-doctor` and `campus-replica`
moved to Unity, each with a Gazebo history section; seven others reworded; `VENDORED.md` lists `unity-campus`. No
vendored skill edited.
(6) `log/BLOCKERS.md`: removed, as no longer applying with Gazebo dropped: "The covered-walkway test takes 28 min
since the roads were redone on 4 Dec (about 10 before), the drop test 9 (about 6). [...] Cause not pinned down".
The localisation row now points at the tag `archive/feat/localization`.
Evidence: the merged pull requests; this branch's diff; `git grep -i gazebo` on the living docs shows only history,
D-018/D-022 and vendored skills.
Limits: no code, test, CI workflow or params changed by the docs. CI's `sim` job (Gazebo) still runs unchanged until
someone decides to drop it; the comment "frozen (D-018)" in `.github/workflows/ci.yml` and the live roadmap (issue
#18) are not updated. Pull requests #52 to #56 were merged without waiting for their own CI (the combined result was
checked locally instead). Simulation only.

## 2026-12-10 late (building outlines moved onto the 2018 lidar roofs, issue #50 option 1) · Claude with Jih · claude/spike-building-offsets-a015af
Did: Jih: "fix the issue, move it and check" (D-021). (1) `building_moves` in `worlds_src/pnw_hammond_extra.yaml`,
applied by `campus_buildings.load_osm()`, which the generator, painter, accuracy table and checks now read:
Gene Stratton Porter and the garage +1.51/-0.27, Lawshe +1.67/-0.30, Powers, Classroom Office and Anderson
+1.97/-0.51, Potter +3.17/+0.30 (read in two steps; cut back where it then reached 1 m2 into each neighbour,
`tools/campus_building_fit.py --cut`), Police +1.50/-0.79, the five unmeasurable ones the median +1.55/-0.30, the
Student Union kept (traced outline). (2) `follow_buildings`: 47 walk points OSM put on a wall (doors) or inside
(Peregrine Path indoors) move with their building; two Lawshe east door ends placed by `path_corrections` set on
the moved wall. A first try without it put 35 m of walk inside buildings (limit 25) and lost two indoor marks.
(3) Lawshe's west front from the lidar: the canopy (3.8 to 4.0 m, x = -129.0 to the wall), the wing's ground
floor open behind it, the six piers under the canopy's edge. (4) Tree crowns no wider than their distance to a
building (`campus_ground.crown_room`): 5 of 1,135 narrower; one reached 1.3 m into the Classroom Office Building.
(5) `campus_building_fit.py --model` measures the built outlines: +0.04 m east, -0.03 m north left (were +1.55,
-0.30). Graph and map regenerated.
Evidence: `docs/reports/2026-12-10-building-offsets/` section "Moved". On main after PR #56: same graph ids, same
18 indoor edges, route 356.2 m with the same waypoints; walk-line check all pass (inside buildings off indoor links
14.0 m, was 13.5); building check pass with the built route; ground-look and looks checks pass; `tools/unity_look/build_all.py`
into a scratch folder: every layer check passes (truth 57/57, ground 30/30, buildings 14/14, props; the first build failed
three, all fixed: Potter's overlaps, the crown, Lawshe's canopy 8 cm in its slanted wall). Not run: the Unity
project rebuild, a route drive (Gazebo frozen). Left: a walk east of Powers 0.4 m from its moved wall (off the
route), roof heights not re-measured, the datum question (BLOCKERS). Simulation only.

## 2026-12-10 late (walk lines the 9-10 Dec rounds left out: south sidewalk, narrow walks, under trees, canopy) · Claude with Jih · claude/fix-unfitted-walk-lines-d95cae
Did: a task from Jih's coordinating session: put on their concrete the walk lines the 10 Dec round left out
(`docs/reports/2026-12-10-campus-walk-lines/`, "Not done").
(1) `tools/campus_walk_fit.py` has three new options; without them nothing changes. `--split M` cuts a walk into
straight pieces at its bends and about every M m, and a joint between two pieces goes to the mean of both lines.
`--profile` reads the photo's own brightness across each fitted walk in 0.1 m steps, with no concrete picture,
and finds the light strip's centre at half height. Where the concrete picture had no fit, the strip itself is
fitted in 8 m windows: narrow walks, walks under trees, walks read together with a lawn strip. `--box` limits a
run to an area.
(2) 56 `move` entries in `worlds_src/pnw_hammond_extra.yaml`, each 0.5 to 2 m, with the same rules as before. Also:
a strip fit must be 1 m wide or more and stand 25 above the ground beside it (a building's shadow gave false
fits), and no move may slide a point off another walk's line. Where they are:
- the south street sidewalk, 11 points moved 0.9 to 2.0 m south;
- the walk under trees west of Calumet Hall's car park, 10 points;
- the west street sidewalk, 6 points;
- the narrow walk at x = -11, 4 points;
- the east street sidewalk, 3 points;
- the two Peregrine Path points under the canopy: the photo sees the roof there, so they were read from the walk
  north and south of it;
- 20 more points elsewhere.
Of the 302 candidates, the rest were left; the report gives a reason for each. Graph and map regenerated.
(3) Street View, Jul 2011 (`worlds_src/street_view/paths_2026-12-10b.yaml`, pwb-01 to pwb-04): all four agree
that the strip is the walk. East of x = -27 the south sidewalk line crosses a drive entrance and stays where it is.
Evidence: `docs/reports/2026-12-10-walk-lines-round-3/`, with a picture and brightness read independently of the
fit. On the 26 stretches with both ends moved, the light strip's centre went from 1.0 m off the line to 0.04 m
(median). The 50 cm export agrees with the 15 cm picture within 0.03 m (median of 27 stretches).
Checks: `tests/campus_walk_lines_check.py` and the ground look check all pass. Lawn under lines 40.0 -> 34.0 m.
The indoor links are the same 6 with the same 12 edges; Peregrine Path's is 1.6 m longer, from its canopy points.
The route is byte for byte the same. `tools/unity_look/build_all.py` into a scratch folder: every layer check
passes. The Unity project was not rebuilt; the Gazebo curb test and route drive were not run (D-018).
Left: the 28 m still on lawn is under the "Calumet Hall site" grass patch, which is estimated from the
illustrated map; whether that walk is still there since Calumet Hall was built is unknown. Also left: the
junction at (-73.3, 158), a 2.0 to 2.1 m move; points within 2 m of buildings; moves under 0.5 m.
Simulation only.

## 2026-12-10 late (Ontario Avenue at the width it has) · Claude with Jih · claude/stoic-cohen-b95e2d
Did: from the ground-survey session: "widen the street site patch for Ontario Avenue". Since that survey the
patch was x = 125 to 132 (7 m), read off the photo, where tree shade and parked cars pull the edges in.
(1) `python tools/campus_street_width.py "Ontario Avenue" --look`: lidar curb step 9.29 m [9.20, 9.46] over 55
of 68 stretches, middle 0.53 m east of OSM's line. In the straightened picture the steps lie on the street's
visible edges. The street leans like OSM's line, 0.3 m west for every 100 m north.
(2) The patch in `worlds_src/pnw_hammond_extra.yaml` is now 9.3 m wide and leans with the street:
[[125.0, -349.5], [134.3, -349.5], [133.1, 35.5], [123.8, 35.5]], the median width either side of a Theil-Sen
line through the lidar middles. 91 % / 85 % of the west / east steps lie within 0.3 m of its edges (a rectangle at
x = 124.4 to 133.7: 42 % / 31 %).
(3) Built into scratch before and after: the built curbs lie 0.02 m (west) and 0.08 m (east) from the lidar's at
the median (before 0.73 and 1.24 m inside). 832.5 m² went from raised to road level, all inside the patch. Route,
graph, map and the 101 ramps are unchanged (graph and map byte-identical, not in this commit). Trees 1,105 ->
1,101: four lidar tree tops on the new street edges, dropped by the existing rule.
Checked: ground look check all pass (road level dark on the 50 cm picture 0.885 -> 0.882); walk line check
all pass with byte-identical output; `tools/campus_surface.py lines` the same; `tools/unity_look/build_all.py` into
scratch: every layer check passes (truth 57, ground 26/26, buildings 14/14, props). Unity project not rebuilt.
Not run: Gazebo curb test and route drive (frozen, D-018). Found: `claude/fix-campus-surfaces-6f2078`'s 173rd
north sidewalk "Ontario to Wicker" starts at x = 133.5, 0.8 m inside Ontario's new east curb: trim it to
about 134.7 when merging. Evidence: `docs/reports/2026-12-10-ontario-width/`. Simulation only.

## 2026-12-10 late (the gap in 170th Street at the lidar's east edge) · Claude with Jih · claude/pensive-lederberg-300a63
Did: found by the campus-surfaces session: 170th Street was lawn, 15 cm up, for 18 m at x = 254 to 272 between two
road-level stretches; the 2023 aerial shows street. Why: not sparse points (0.5 per m2 all along). (1) In 2018
only a 4 m strip in the street's middle echoed weakly like asphalt; it fades out between x = 250 and 256 and the
street east of it echoes like concrete (median 28,800). Street View May 2024 (`worlds_src/street_view/
streets_2026-12-10.yaml`, sw-03): one pale, coarse paving all along, no joints seen, no raised curb. (2) The 12
lidar tiles end at x = 262.5, but `covered` reaches about 9 m past the last point, and OSM roads are drawn only
outside it, so x = 262.5 to 272 was drawn by neither. Fix: `CONCRETE_STREETS` in `tools/campus_lidar.py` gets a
stretch of 170th, x = 250 to 274, 6.0 m wide (photo over the whole street: brightness 6.16, saturation 6.04 m,
`tools/campus_street_width.py`), middle 0.4 m south of OSM; a street concrete only in part keeps its asphalt
width and its OSM drawing outside the tiles (`WHOLLY_CONCRETE`). Mask: one piece added, 116 m2 at x = 250 to
272.5, y = 240.5 to 246.5, nothing removed (an unchanged re-run reproduced the committed files byte for byte).
Trees byte-identical. Graph, map, route (356.2 m), 101 ramps and 1,105 trees unchanged; the height grid differs
only in the gap. Ground look check and walk line check pass (walk numbers identical); `tools/unity_look/
build_all.py` into a scratch folder: every layer check passes. Evidence: `docs/reports/2026-12-10-170th-street-gap/`.
Found, not changed: the same margin leaves ~10 m gaps in Wicker Avenue (north edge) and 173rd Street (east edge)
and 1,290 m2 of OSM car parks undrawn; 170th is drawn 4 m west of the stretch and 9 m east of it, about 6 m real.
Not run: Gazebo curb test and route drive (frozen, D-018); Unity project not rebuilt. Simulation only.

## 2026-12-10 late (the concrete streets at the widths they have) · Claude with Jih · claude/fix-concrete-street-widths-ec87fc
Did: from the ground-survey session: "give the concrete streets the widths they really have". 171st, 172nd and
Woodmar were drawn from OSM's line at one 9.5 m default (the median of the asphalt streets, one of them Ontario's
bad 5.5 m reading), and the 1 m cells drew that as 9 m. (1) `tools/campus_street_width.py` (new): every 5 m,
the curb step in the 2018 lidar and the brightness and saturation edges on the 2023 50 cm aerial, medians with
quartiles (`docs/reports/2026-12-10-street-widths/widths.json`). Woodmar 9.18 and 9.21 m (lidar, 51 and 49
stretches, quartiles 9.07 to 9.41), 171st 9.29 m with its middle 0.88 m south of OSM (lidar west of Woodmar; the
photo east of Ontario agrees), 172nd about 5.5 m (photo only: brightness 4.9, saturation 6.2). Street View May
2024 (`worlds_src/street_view/streets_2026-12-10.yaml`): 172nd has no raised curb; 171st east of Ontario has a
gravel strip on its north side. (2) `CONCRETE_STREETS` in `tools/campus_lidar.py`: width and middle per street,
drawn on the 0.5 m cells; Woodmar 9.2 on the line (OSM wanders about 0.4 m either side of its straight curbs; a
first try that followed it lost the Founder's Plaza ramp), 171st 9.3 shifted 0.9 m south, 172nd 5.5. Default
and asphalt streets unchanged. (3) Re-run: mask +547 / -1,052 m², all within 9 m of the three streets; trees
1,133 -> 1,135 (one gone at Woodmar, three back beside 171st and 172nd). The unchanged re-run already differed
from the committed files (Gyte's outline moved since 2 Dec: 41 m² road level, 3 trees); that drift is in too.
Checked (scratch builds): route, graph, map and the 101 ramps unchanged; ground look and walk line checks all
pass; `tools/campus_surface.py lines` the same; `tools/unity_look/build_all.py` into scratch: every layer check
passes (Unity project not rebuilt).
Not run: Gazebo curb test and route drive (frozen, D-018). Found: Ontario is about 9.3 m curb to curb by the
lidar, its patch 7 m (left alone); the Founder's Plaza ramp sits 2 m into Woodmar (older generator carve).
Evidence: `docs/reports/2026-12-10-street-widths/`. Simulation only.

## 2026-12-10 later still (street sidewalks kept clear of the redrawn concrete streets) · Claude with Jih · claude/fix-campus-surfaces-6f2078
Did: the street-widths work (commit `d3fd382`, not merged) moves 171st Street about 1 m south and narrows 172nd.
Built its car surfaces with this branch's patches in scratch. Two sidewalk pieces would have covered 3 cells each
of the moved 171st (Ontario east, Woodmar west); a third came inside the 0.4 m margin (Wicker east). Their north
ends are cut 0.5 to 1 m, so every piece clears both grounds: now 2,426 m, 3,128 m². Checked on both: no car cell
under any piece, no level changed; on today's ground graph, map and route byte-identical, ground look check and
walk line check pass. Evidence: `docs/reports/2026-12-10-campus-surfaces/` (README, `measurements.json`
`clearance`). Left: once that work lands, Ontario's and Wicker's east sidewalks could run 1 to 2.5 m closer to
the narrowed 172nd. Simulation only.

## 2026-12-10 later (the rest of the unsure ground: street sidewalks, a trench under spruces, houses past Wicker) · Claude with Jih · claude/fix-campus-surfaces-6f2078
Did: the ground the 10 Dec survey left unsure, with site patches and house blocks only (no walk line, route edge
or `path_corrections`: the walk-lines work owns those). Every edge was read off the 2023 aerial as brightness
numbers. Street View was used only for what a strip is (`worlds_src/street_view/ground_2026-12-10_campus.yaml`,
gv-06 to gv-12, nothing kept).
(1) Sidewalks OSM does not map were lawn: both sides of Ontario, Woodmar's west side, Wicker's east side and
173rd's north side. They are now 15 `concrete` pieces, 2,428 m and 3,131 m². Middle lines come from 5 m
stretches (straight within 0.09 to 0.20 m rms). Widths come from sunlit stretches scaled by 1.12 (calibrated on a
walk the 15 cm picture measures): 1.1 to 1.5 m, +/- 0.3 m. Each piece stops 0.4 m short of every car surface, so
no level changes; 10 lidar trees on them dropped (1,100 to 1,090).
(2) A 7 m road-level trench with curbs under the spruce row north of the Classroom Office Building (no lidar
ground under the trees, filled from the car park): `grass`.
(3) Lawshe Hall's overhang edge and the lit fringe of a shadow at the Classroom Office Building, both painted as
paving: `grass`.
(4) Houses north of 170th Street east of Wicker drawn as paving: two `house_blocks`, leaving out the mapped car
park.
Before to after: paving islands on lawn 13 / 172 m² to 8 / 59 m²; ragged paving off walks, kerbs and patches
123 / 1,667 m² to 102 / 1,386 m²; lawn islands in shadow 18 to 15. The 10 Dec ragged measure rose (14,920 to
18,286 m²) because it counts any strip under 2.2 m wide, the new sidewalks included.
Evidence: `docs/reports/2026-12-10-campus-surfaces/` (before/after picture, measurements, scripts). Ground look
check and walk line check pass on a scratch build. Graph, map and route are byte-identical to the committed
ones. `tools/unity_look/build_all.py` into a scratch folder: every layer check passes (truth 57, ground 26/26,
buildings 14/14, props). Unity project not rebuilt. Gazebo not run (D-018).
Left: 172nd has no sidewalk (gv-08 agrees; no raised curb either, the model has one); 171st south and 170th under
trees; the 170th gap at x 254 to 272 and Woodmar's width for the street-widths work; Lawshe's outline is its
ground floor, 3.6 m inside the roof edge. Simulation only.

## 2026-12-10 late (building outlines against the 2018 lidar roofs: OSM's are about 1.5 m west) · Claude with Jih · claude/spike-building-offsets-a015af
Did: task from the campus session: do the OSM building outlines share the walk lines' shift (0.83 m west,
0.70 m north of the 2023 photo)? New `tools/campus_building_fit.py` (measures, changes nothing): roof points in
the lidar point tiles (planar first returns over 2.5 m, trees left out), each wall's roof edge from the share of
roof points across it, one shift per building from opposite walls so that eaves go into a separate `grow`.
Found: yes in direction, not in size. 7 of the 14 OSM outlines measured (the rest outside the tiles or newer):
1.55 m west (quartiles 1.50 to 1.65) and 0.30 m north (0.26 to 0.66) of the roofs, the same on 7 m and 14 m
buildings (not a lean). Grows are small (median 0.0 m): flat roofs, little eave. A second reading from roof
points alone agrees within 0.5 m except at the garage. Gyte, traced on this lidar, reads back within 0.15 m.
The 2023 photo agrees with the lidar on the ground to 0.2 m (27 squares); its roofs lean up to a third of the
height (Lawshe 4.6 m south), so it cannot place a wall, but where a wall's foot or a low roof shows (Lawshe's west
wing, the Student Union's north face) it sits on the lidar's side of OSM's line. Also: the walk lines' shift is
the NAD83(2011) to WGS 84 difference at this place (0.84 m west, 0.88 m north): the photo and lidar are NAD83,
OSM is WGS 84, and the campus frame mixes them (not proven: no surveyed mark).
Not changed: no outline moved. Moving them is a team decision: open question in `log/DECISIONS.md`, row in
`log/BLOCKERS.md`, issue #50 (`needs-human`, opened with Jih's OK).
Evidence: `docs/reports/2026-12-10-building-offsets/` (table, pictures of three buildings on the lidar and the
photo, a summary chart, `building_fit.json`). Not run: Unity rebuild, route drive (nothing moved). A new file
under `tools/` starts CI's frozen Gazebo job by its path filter; it changes nothing there. Simulation only.

## 2026-12-10 (grass tufts along the lawn edges read as grass in Unity) · Claude with Jih · fix/unity-grass-tufts
Did: the ~2,100 grass tufts along the lawn edges near the route showed as dark green blobs in Unity and in the web
viewer (first run, `main_walk_south.jpg`). Looks only, `tools/unity_look/ground.py` and `ground_textures.py`.
(1) Cause, lighting: the cards were double-sided with every normal straight up. A renderer reverses the normal on
a back face of a double-sided material (glTF; glTFast's shader graphs flip it with Is Front Face; three.js too),
so every back face was lit as facing the ground. Now single-sided cards written in both windings, normal up on
both: both sides lit as the lawn. Cut-off 0.4 (was 0.5); colour factor the lawn's own tint where they stand.
(2) Cause, placement: the strips were turned with `yaw_quat(-yaw)`, which mirrors the yaw in glTF's frame (X is
-east): on a 45-degree edge a 1 m strip stood across it. Measured on the old file: 9,954 of 33,872 blade bases
(29 %) stood on walks, plazas, curbs or ramps. Now `yaw + pi`, along the chord of the edge, 6 cm inside it, blades
leaning up to 3 cm over the walk; a strip with any base off the lawn is left out and 0.5 m strips fill the bends.
1,989 strips of 1 m and 212 of 0.5 m: about 2,095 of the 2,137 m of lawn edge within 30 m of the route.
(3) Shape: a fringe of cards along the edge and crossed clumps (16 cards a metre), a new 512 x 256 texture of
blade fans in the lawn's palette with the colour spread under the transparent pixels for the mip levels.
(4) `tests/unity_look_ground_check.py`: two new checks per tuft node (lit as the lawn: single-sided, normals up,
both windings; every blade base over the lawn visual at its height). The old file fails both (26 of 28); the new
passes 30 of 30.
Evidence (simulation only): `docs/reports/2026-12-10-unity-tufts/` (before and after crops, 4K crops of the
nearest edges, check JSON before and after). `build_all.py`: every check passes. In Unity 6000.3.30f1 on Jih's
Mac, in this branch's worktree: `BuildAll` exit 0 (ground 23 nodes on 4,413 objects, so `EXT_mesh_gpu_instancing`
arrives intact: one object per instance), `Report` no errors or warnings, EditMode 44 of 44; the main walk shows
a fringe of grass in the lawn's colour, no dark clumps.
Limits: looks only; blade sizes and colours chosen, nothing measured. The fringe is a little lighter than the
lawn. Not tried in Play mode, at dusk or night, or through the cart's camera. The web viewer still hides the
tufts. The crowns' leaf cards use the same kind of double-sided material and were not touched.
Next: the web viewer can show the tufts again; look at the crowns' leaf cards the same way.

## 2026-12-10 late (unsure ground checked in Street View and fixed at its source) · Claude with Jih · fix/east-walk-lines
Did: Jih: "keep going around campus through google maps and fix the blurred and unsured floors, grass patches and
rough places". Scanned the painted surface map for paving alone on a lawn (17 places, 1,062 m²), lawn alone in
paving (292) and ragged paving edges (362), looked at each kind on the 2023 aerial, and opened five places in
Street View (`worlds_src/street_view/ground_2026-12-10.yaml`, gv-01 to gv-05: three agree). Fixed:
(1) Ontario Avenue was a lawn with 15 cm road-level pits along 385 m: the lidar finds asphalt by its weak echo and
this street is concrete (gv-01, May 2024). Not added to `CONCRETE_STREETS` in `tools/campus_lidar.py`: that would
also change the width of 171st, 172nd and Woodmar. A site patch of a new material `street` instead
(`tools/campus_ground.py` ROAD_LEVEL), x = 125 to 132 read off the photo.
(2) Bare soil south of 173rd Street drawn as a 229 m² concrete patch (gv-04): a grass patch.
(3) House roofs and driveways next to the campus drawn as concrete patches: `house_blocks` (five rectangles, no
campus building, car park or walk in them) where `tools/campus_paint.py` draws only streets and mapped walks.
After: paving alone on a lawn 13 places, 172 m². Route, graph, map, 101 ramps and 1,100 trees unchanged.
Evidence: `docs/reports/2026-12-10-ground-survey/`. Ground look check and walk line check all pass;
`tools/unity_look/build_all.py` into a scratch folder: every layer check passes. Unity project not rebuilt.
Left: ragged paving edges on the campus itself, sidewalks OSM does not map (Ontario, west Woodmar). Simulation only.

## 2026-12-10 (walk lines across the rest of the campus; OSM is about 1 m north-west of the 2023 aerial) · Claude with Jih · fix/east-walk-lines
Did: Jih: "last iteration, keep going around campus and keep fixing stuff".
(1) Found: off the 15 cm route picture, OpenStreetMap's walk lines lie about 0.8 m west and 0.7 m north of the
concrete on the 2023 aerial (median of 35 north-south and 16 east-west walks), the same way the route walks
were off on 8 Dec. The OSM building outlines may share it: not checked (the repo's 2018 lidar grid is bare ground).
(2) `tools/campus_walk_fit.py --wide`: the fit, on the 50 cm export of the photo, for the walks off the 15 cm
picture; fits wider than 3.5 m or rms over 0.25 m are not trusted. Without `--wide` nothing changes.
(3) 78 `move` entries from it in `worlds_src/pnw_hammond_extra.yaml` (0.5 to 2 m, strips 1.4 m wide or more,
nothing inside or within 2 m of a building: a first try moved three indoor Peregrine Path points and that link
lost its `indoor` mark; caught by `tests/campus_walk_lines_check.py`, fixed). Graph and map regenerated; route,
indoor links and edge ids unchanged. Median shift left 0.44 m.
(4) Street View Jul 2011, pw-06 to pw-08: two of the moved strips are walks; Peregrine Path north of the Student
Union is under a canopy beside a ramp (its two moves left out); the south street sidewalk is 1 to 2 m off but
the tool fits it as one 160 m walk and finds no straight line, so it is not moved.
Evidence: `docs/reports/2026-12-10-campus-walk-lines/`. Walk line check all pass; `tools/unity_look/build_all.py`
into a scratch folder: every layer check passes (truth 26/26, ground 14/14). Unity project not rebuilt. Simulation only.

## 2026-12-10 (no route through building doors) · Claude with Jih · fix/door-links-indoor
Did: follows the Street View walk of 9 Dec (pw-05): the walk to Gene Stratton Porter Hall's glass link door ran
on through the one-storey link, 3.5 m inside the outline and never 1.7 m from a wall, and stayed open to the
planner (the 9 Dec rule needs 3 m more than 1.5 m inside).
(1) `tools/gen_campus.py`: a link is also indoor when its line goes in through one wall of a solid building and
out through another, with the outline more than 1.5 m beyond the line on both sides (`through_walls()`). That
catches the Gene Stratton Porter link (8.5 m on its smaller side) and none of the wall clips (0.26 m at most).
(2) `worlds_src/pnw_hammond_extra.yaml`, new `indoor_links`: links closed by hand with a source, for walks through
a building that OpenStreetMap splits at a node inside it. One case: the Classroom Office-Anderson link, a
corridor with a glass door on each face (Street View Jul 2011, `entrances_2026-12-09.yaml`, `northwest.yaml`);
both walks to its doors closed. Geometry cannot tell it from Powers' corridor end, where the walks meet 1.5 m
inside an outline that the aerial shows about 3 m too long; that junction stays open.
(3) Every indoor link now says why (`indoor_why`). 9 links, 412.6 m: new are 613/614, 805 to 808. For Andre: no
id changed, no line moved (945 features, same geometry). `closed_edges` in the report.
Evidence: `docs/reports/2026-12-10-door-links/` (picture of the three places, walk-lines check, indoor list).
`tests/campus_walk_lines_check.py --share` all pass, committed graph is the built one; line inside buildings on
unmarked links 20.5 m -> 13.5 m; `tools/campus_surface.py indoor` lists 613/614; the SULB to Calumet Hall route
file is byte for byte the same. Nodes inside a building that a route could pass through: 2 -> 1 (Powers).
Limits: the Unity ground painter (`tools/unity_look/ground.py`) lines up walk panels only along open links, so
on the three newly closed links (about 103 m, nearly all outdoors) the walks would get the plaza pattern; not
rebuilt (no shapely here). A closed link is closed whole, including its outdoor walk up to the door. Not run:
Gazebo tests (frozen, D-018; nothing moved). Nothing measured on site.
Next: someone on site at Powers' corridor end (do the walks meet in front of it?); the Unity ground painter to
line up panels on the outdoor part of indoor links.

## 2026-12-09 (Street View walk over the walkway lines the photo cannot settle) · Claude with Jih · fix/east-walk-lines
Did: Jih: "keep going around pnw using the walking through google maps to fix the paths". Picked the lines from
`tools/campus_surface.py lines` (over lawn, inside buildings) and `tools/campus_walk_fit.py` (no fit), opened
seven Jul 2011 panoramas in the built-in browser (`worlds_src/street_view/paths_2026-12-09.yaml`, nothing kept).
(1) Fixed: east of Gene Stratton Porter Hall the diagonal walk and the walk north to the link door lay 1.1 to
1.4 m north-west of their concrete (the diagonal 15 m on the lawn). Five `move` entries in
`worlds_src/pnw_hammond_extra.yaml`, positions from the 50 cm export of the 2023 aerial (outside the 15 cm
picture; the two exports agree within 0.3 m where both reach). Graph and map regenerated; the route is the same.
(2) Checked, no change: the narrow walk west of Calumet Hall's car park is there under a row of trees (most of
the 40 m still listed as over lawn); the V of walks north-west of the Student Union is there; Calumet Hall
(opened Aug 2026) is newer than every picture.
(3) Found, not changed: the walk north ends at a double glass door, but its graph line runs on through the
one-storey link and is not marked indoor (a route could go through the doors); two walks south of the Student
Union end at a car park and their lines run on across it.
Evidence: `docs/reports/2026-12-09-east-walk-lines/` (brightness across each line before and after, picture).
`tests/campus_walk_lines_check.py` all pass; lawn under walkway lines 56 m -> 40.5 m. Simulation only.
Not run: Unity rebuild, Gazebo curb test and route drive (frozen, D-018; the route did not move).

## 2026-12-10 (the campus built inside Unity for the first time) · Claude with Jih · feat/unity-campus-look
Did: the `unity-campus` skill on Jih's Mac, through the Unity CLI 1.0.1, no menu clicking. Unity 6000.3.30f1,
Personal licence and Editor terms were already in place on that machine.
(1) `python tools/unity_look/build_all.py`: every check passes (truth, ground, buildings 14/14, props). The
`cart-sim` env lacks scipy, shapely and pygltflib; a separate venv with CI's list was used.
(2) `CampusBatch.BuildAll` twice (exit 2 after the URP switch, then 0), `Screenshot`, `Report` (no errors, no
warnings), `unity test --mode EditMode`: 44/44. The package compiled on the first try.
(3) Three bugs only Unity could show, fixed: the ground and props layers were skipped (glTFast names a GLB's only
root node after the file when it has no animation; `CampusLayerLoader` now takes and renames it); a new "PNW Cart"
NavMesh agent type on every build (agent type ids are negative; `CampusNavMeshAgents` used -1 for "none", now
keeps a flag and removes the duplicates); the hollow-building ray test started above the buildings layer's roof,
which sits one parapet lower (test fixed, model unchanged).
(4) Jih opened the project and saw nothing: the Editor reopens the last session's scenes, and batch runs leave
none, so it started on an empty scene. New `Editor/CampusSceneAutoOpen.cs` opens the campus scene when the Editor
starts on an empty one (never in batch mode, never over an open scene); its log line was seen on the next start.
Pictures and report: `docs/reports/2026-12-10-unity-first-run/`.
Limits: Play mode, the walk-around camera by hand and the Python link were not run. Grass tufts render as dark
clumps. The cart's NavMesh covers about 1 km2 because it takes in the road-level plane. glTFast resolves to
6.21.0, not the 6.19.0 the package asks for. Simulation only.
Next: Play mode and the Python link (`unity-campus` skill, steps 7 and 8); commit what Unity generated.

## 2026-12-10 (the campus rebuilt in layers: grass, walks, buildings, doors, props, life) · Claude with Jih · feat/unity-campus-look
Did: D-020. Five agents in parallel, checked here.
(1) `tools/unity_look/`: ground (12.4 MB: lawn, concrete walks with joints, asphalt with stall lines and
crosswalks, curbs, 102 curb ramps with warning domes, 1,100 trees at the lidar trunks), buildings (9.9 MB: 17
hollow shells with brick or panel facades, 2,599 windows, roof edges, 76 doors with frames, leaves on hinges and an
open animation each), props (1.6 MB: 52 furniture items, lamp and light poles, sign posts, 59 parked cars in 103
stalls read off the 2023 photo). `python tools/unity_look/build_all.py` builds everything from the generator in
about 4 minutes and runs every check: truth 57/57, ground, buildings 14/14 and props pass.
Pictures: `docs/reports/2026-12-10-unity-look/`.
(2) Unity package: layer loading, colliders per manifest, physic materials, doors that open for the cart and
people, pedestrians on the NavMesh, lawn drag on the cart, a cart NavMesh agent type, PNW > Set Up URP, a
walk-around camera, and `CampusBatch` (BuildAll, Screenshot, Report) so an agent builds it through the Unity CLI.
27 C# files: 0 errors under Roslyn and tree-sitter; the assemblies compile against stand-ins of checked signatures.
(3) `.claude/skills/unity-campus/`: the runbook a local agent follows to put the campus into Unity.
(4) `worlds_src/street_view/facades_2026-12-10.yaml`: storeys, window bays, materials and roof edges of 12 buildings.
(5) The web viewer (claude.ai artifact "PNW campus in 3D") shows all four layers.
Limits: still never compiled or run in Unity. Door places are approximate. Grass tufts render dark in the web viewer
(hidden there). glTFast's `EXT_mesh_gpu_instancing` import is unconfirmed. Tall pole shapes by Lawshe Hall come
from the generator's structures and look wrong. Simulation only.
Next: Jih runs Claude Code on the Mac with the `unity-campus` skill: install the CLI, build, screenshots, tests.

## 2026-12-10 (the campus in Unity at 1:1, hollow buildings, the ML-Agents bridge) · Claude with Jih · feat/unity-campus-sim
Did: the first Unity simulator (D-019), built by several Claude agents in parallel and checked here.
(1) `tools/unity_export.py`: the campus generator's output to `campus.glb` (20.1 MB, 408,335 triangles),
`campus_manifest.json` and `cart.json`, 1 unit = 1 m. All 17 buildings are hollow shells (0.30 m walls, roof and
floor slabs). 6 doors cut where the building details write a position; 70 Street View entrances listed, none cut.
`tests/unity_export_check.py`: 57 of 57 checks pass on a fresh export (`docs/reports/2026-12-09-unity-export/`,
`verify.json`, three pictures drawn from the GLB). Building outlines within 0.05 % of area, heights exact,
anchors 100 m and 10 m, route 356.2 m.
(2) `unity/com.pnw.campus-sim/`: menus PNW > Build Campus Scene (glb, colliders, surface tags, NavMesh on walks,
CartSpawn), PNW > Campus Report, PNW > Add Cart To Scene; `CartAgent` (behaviour `CampusCart`, camera `ego`
640 x 360, 4 vector observations, 3 continuous actions laid out like IndustryNav's); EditMode scale tests.
`unity/CampusSim/` is a minimal project on Unity 6000.3.30f1.
(3) `unity_bridge/`: `CampusEnv` and `run_vision` (any model function drives the cart from its camera).
63 tests pass on Python 3.10.12 with mlagents-envs 1.1.0; side-channel bytes match a golden file written by our
C# compiled with ML-Agents' own side-channel C# under Mono (33 checks).
(4) `worlds_src/street_view/entrances_2026-12-09.yaml`: doors and walls of 9 buildings from Street View
(2024 street camera, 2011 paths); Calumet Hall and Nelson could not be seen.
(5) Research in `docs/unity/research/`: data sources, LiDAR simulation and rebuilding the campus from the
cart's sensors, third-party Unity skills. 8 vetted skills vendored (`.claude/skills/VENDORED.md`).
(6) CI: jobs `unity-export` and `unity-bridge`.
Limits: nothing has been compiled or run in Unity; all C# passes two C# parsers (Roslyn, tree-sitter) and part
of it compiles against stubs. URP is installed but not switched on. Door positions are estimates. The garage is
a closed shell though Street View shows open decks. 205 cells of raised ground the generator's height grid
does not record (its collision mesh has them; mostly 2 cm). Simulation only.
Next: Jih opens it on the Mac (`docs/unity/README.md`, First run); the licence question to Dr. Ni; then the
LiDARs on `RaycastCommand`.

## 2026-12-09 (the Gazebo simulator is frozen; Unity takes over) · Claude with Jih · docs/freeze-gazebo-simulator
Did: no simulator code. The professor asked for the simulator in Unity with ML-Agents, on the model of his
IndustryNav benchmark. Jih: "park all 3 gazebos ... kill that part of the project so that we dont have to
worry about gazebo." Decision D-018.
(1) Frozen: the Gazebo simulator as it stands on `main` at `0449e7f` (branch `frozen/gazebo-2026-12-09`).
(2) Parked, not merged: `feat/furnish-the-main-walk-by-rule` (`459dafc`; its fifth covered-walkway drive, past
the new lamp post and stall signs, has never run), `feat/campus-photo-15cm` (`a6c50a0`), `feat/localization`
(`95a85ea`).
(3) CI: a new `changes` job looks at the changed files; the 20-minute `sim` job runs only when something other
than `unity/`, `unity_bridge/`, `docs/`, `log/`, `tools/unity_*`, `tests/unity_*`, `README.md`, `CLAUDE.md`,
`.claude/`, `goals/` or `cad/` changed. The `params` job still builds the campus on every pull request.
(4) `CLAUDE.md`, `README.md` and `log/STATUS.md` say so at the top, so the next agent does not keep building
Gazebo.
Kept alive: `worlds_src/`, the campus generator, `params/cart.yaml`, CAD, perception. Unity is exported from them.
Limits: nothing here was run in a simulator. Every simulation result in this repo is a Gazebo result; none is
reproduced in Unity yet. The CI change is checked only by this pull request's own run.
Next: the Unity pull request (campus export at 1:1 with hollow buildings, the ML-Agents bridge, `docs/unity/`).

## 2026-12-09 (several sources; the north dark mark is a lamp post; game-world techniques) · Claude with Jih · docs/several-sources-and-game-techniques
Did: no code. Three things Jih said today, written where the next agent finds them.
(1) He asked where my pictures come from and sent a sharper satellite view of the main walk: "isnt google maps
on 2026 data? use multiple data as reference." The `campus-replica` skill now has a table of which source
answers which question (state photo: where; state lidar: how high; Google's views: what and whether still
there, looked at only; OpenStreetMap: names and connections) and the rule to look at two before building or
closing anything.
(2) What his view shows, in our own words: `worlds_src/street_view/satellite_view_2026-12-09.yaml`. The north
of the two dark marks on the apron (8 Dec) is a lamp post: a post with its shadow stands there, scaled against
the stall group. The south mark is unclear: clear paving there, a lamp post about 10 m further south. Also a
sign post at the head of every accessible stall, light poles on the car park's islands, planters. Nothing is
built yet. Positions of the two marks re-read on the 2023 photo: (-65.9, -134.3) and (-66.0, -162.9).
(3) `docs/campus-game-techniques.md`: his five game-industry techniques against this simulator. Taken:
procedural scattering by rule, and people who behave. Not taken: Google's 3D tiles (policy and a fused mesh),
world models (pictures, no geometry). Generated assets only from our own generators.
Mistakes of mine today, corrected in the notes: I first told Jih both marks were gone and that the lamp posts
stand on the walk's west edge. Enlarged and scaled, the north mark is a post on the east side; what I saw on
the west edge were shadow tips. Also tried and dropped: finding lamp posts in the 2018 lidar (2 points per m2,
a pole returns nothing).
Limits: the satellite view carries no capture date; nothing here is measured on site.
Next: furnishing by rule along the route (the north lamp post, stall sign posts, island light poles, planters),
each checked against two sources; parked cars; people.

## 2026-12-09 (indoor links out of the planner) · Claude with Jih · feat/indoor-links-out-of-the-planner
Did: Jih, asked whether the cart ever goes indoors: "no". The 8 Dec review had found about 280 m of route-graph
line through buildings the simulator has as solid blocks: OpenStreetMap's Peregrine Path north of the Student
Union, PNW's indoor way.
(1) `tools/gen_campus.py` marks a link `indoor: true` (with `indoor_m`) when 3 m or more of its line is more
than 1.5 m inside a building outline and not under an open ground floor or in a courtyard. Its planner leaves
such links out. Six links, 309.4 m, edge ids 333 to 346 without 335 and 336.
(2) For Andre: no id changed and no line moved (945 features, same geometry, only those 12 edges' metadata
grew). `python tools/campus_surface.py indoor` prints the ids as `closed_edges` for the route server.
(3) `tests/campus_walk_lines_check.py` fails when a route uses an indoor link or when more than 25 m of line
is inside solid buildings on unmarked links (20.5 m today: wall clips and one doorway). The map draws indoor
links dashed purple.
Evidence: `docs/reports/2026-12-09-indoor-links/`. Walk-lines and buildings checks pass. The SULB to Calumet
Hall route file is byte for byte the same, so no simulator run was made.
Limits: nobody checked on site which doors the indoor way uses or whether a stretch is an open breezeway. The
first link's 38 m outdoors between Gyte and Powers are closed with it, being one link. One graph node (the
path's north end inside Anderson) can no longer be reached. Five junctions 1.5 to 2.5 m inside an outline are
entrances where outdoor walks meet; they stay open and are among the 20.5 m.
Next: rule-based furnishing checked against several sources (Jih, 9 Dec: "use multiple data as reference");
people who walk the paths; a 15 cm photo of the whole campus.

## 2026-12-09 (grass holds the cart back; the route drive follows its line) · Claude with Jih · feat/grass-the-cart-struggles-on
Did: Jih, asked whether grass should be harder to drive on: "yes, but the main idea is that the cart stay on
path, if it deviates then yes, it should struggle."
(1) The lawn is its own collision surface: `tools/campus_ground.py` writes `meshes/turf.obj` from the painter's
surface map, every 0.5 m cell that is lawn all over, away from curbs, ramps and buildings (320,462 m2, 21,830
triangles), 1.5 cm above the walks (estimate). Collision only: cameras and LiDARs see what they saw.
(2) Rolling resistance on it: `cart_gazebo/plugins/terrain_drag.py` (new), a Gazebo system written in Python,
loaded by the generated world and found through `GZ_SIM_SYSTEM_PLUGIN_PATH` (environment hook). Every wheel
over lawn is pushed back with (0.2 + 0.2 per m/s) x the weight it carries (`ground.turf`, both numbers chosen,
not measured). `gen_campus.py --no-turf` builds the campus without it.
(3) `tests/campus_grass_test.py` (new, in CI, about 4 minutes) and a rule in CLAUDE.md.
(4) `tests/campus_route_drive.py` follows the route by pure pursuit now, as `route_follower.py` always did. It
used to aim at the next waypoint: after the corner at the main walk's south end it rode 0.5 to 0.9 m beside
the line along a 1.6 m sidewalk, wheels over the edge. With grass that pulled the cart off (6.8 m on lawn,
the test failed). Path tracking only: no route, graph or cost changed.
Evidence (simulation only): `docs/reports/2026-12-09-grass/`. At 2.26 N.m a wheel, 0.6 m/s commanded, 10 s:
5.91 m on the walk, 2.92 m on the lawn (49 %); the cart gets onto the lawn and back onto the walk; along the
walk's edge with the right wheels on grass it is pulled 2.8 m into the lawn. Without the lawn surface: 5.90 m
on the lawn. Route drive: reaches Calumet Hall in 414.8 s (420.1 on 8 Dec), 306.7 m on pavement, 42.6 m on car
surface, 0 m on lawn; furthest from its line 0.32 m (1.08 m on 8 Dec), on average 0.007 m (0.147 m). Curbs 6/6;
ground-look and walk-lines checks pass; ROS smoke passes; covered-walkway test 4/4 (not required for this change;
its first two cases ran with a leftover second perception stack from an aborted run beside the test's own).
Found on the way (`experiments.json`):
- A ground surface's friction and slip settings do nothing in this build (DART 6.19.5, gz-physics 7.5.0): lawn
  mu 0.05 to 0.5 gave the same drive, every ground surface at mu 0.02 changed nothing on the walk. The wheels'
  own mu counts. The campus ground's `mu 0.9` has never done anything, and a wet patch cannot be made that way.
- Bumps of 2 to 2.5 cm and less grip did not slow the cart: speed-controlled wheels, nothing asked more of them.
- With the simulator's default motor cap (4.59 N.m, flat) the cart does not slow on this lawn (5.89 m): it pulls
  53 N, 2.6 N.m a wheel, above the 2.29 N.m the motors sustain. The real motor's torque falls with speed.
Limits: every grass number is an estimate; nothing here says how the real cart drives on real grass. No grip
loss on grass, no rough ground. The perception stack still does not see a path's edge.
Next: the team on the motor curve in the simulator (BLOCKERS); pull the real cart with a scale on a walk and
on a lawn; indoor links marked in the route graph; a 15 cm photo of the whole campus; furnishing.

## 2026-12-08 (Lawshe Hall's west front: the covered walk on brick piers opened) · Claude with Jih · feat/lawshe-west-covered-walk
Did: follows the review of PR #37, which found the walk beside the west car park 29 m inside a solid wall.
(1) `C.H. Lawshe Hall` in `worlds_src/pnw_hammond_building_details.yaml`: an open ground floor on the 4.2 m
strip of the lidar roof outline along the west front (x -127.6 to -123.35, y -169.3 to -140.45, clear height
3.0 m estimated) and 6 square brick piers along its edge. Seen: Street View Jul 2011, a camera stood under
that roof (soffit with recessed lights, brick piers, glazed doors set back). Count of piers from Street
View; every length estimated.
(2) `path_corrections`: that walk's line now runs under the roof between the piers and the wall (estimated);
it used to pass through the pier row. Graph ids unchanged, one link got four corners. Graph and map
regenerated.
(3) `tools/campus_walk_fit.py` does not read the photo under a roof outline any more: beside this hall's
cream wall the photo shows the wall leaning as a light strip, and the fit of PR #34 took it for concrete.
Evidence (simulation only): `docs/reports/2026-12-08-lawshe-west-walk/` (pictures of the front and of the
lane under the roof). Lines through solid buildings 308 m -> 280 m. Buildings and walk-lines checks pass;
curbs 6/6; route drive reaches Calumet Hall in 420.1 s; ROS smoke passes; covered-walkway test 4/4 (none of
its cases drives under this roof).
Limits: depth of the recess, the doors and what stands under the roof are not known; nothing here was
measured on site. The 280 m left are Peregrine Path's indoor part north of the Student Union (BLOCKERS).
Next: Jih and Andre on indoor links; a 15 cm photo of the whole campus; ramps with flared sides.

## 2026-12-08 (path or grass: the simulator knows which; a review of every walkway line) · Claude with Jih · feat/path-and-grass-split
Did: Jih: "merge and stuff. keep reviewing, go inside the walking of the paths and stuff and find where some
paths are not how 'human' walkable is. like, say, path and grass are merged, we need that split and like
parking lots everything should be like a replica of pnw." PR #36 (bench pad) was merged before this.
(1) The split, in what the simulator knows: `tools/campus_paint.py` writes what each pixel is (lawn, pavement,
car surface, paving at road level) beside the picture, from the same masks (`*_surface.png`).
`tools/campus_surface.py` (new) reads it: `at`, `trace`, `lines`; solid buildings count as `building`.
(2) `tests/campus_route_drive.py` reports `metres_driven_on` and fails above 2 m on lawn.
`tests/campus_walk_lines_check.py` fails above 5 m of line over lawn on the route picture and lists lines
through solid buildings.
(3) The review, all 9,444 m of walkway line: lawn under the line 0 m on the route picture, 56 m on the whole
campus (none on the route). Lines inside buildings that are solid blocks: 308 m. Of these 29 m are Lawshe
Hall's west front, a covered walk on piers that the model has not opened (Street View Jul 2011, already under
`seen_not_built_elsewhere`); about 280 m are Peregrine Path north of the Student Union, which OpenStreetMap
maps through the buildings: PNW's indoor way, with doors.
Evidence (simulation only): `docs/reports/2026-12-08-path-and-grass/`. The route drive: 308 m on pavement,
42 m on car surface (the walking lane and the Calumet Hall crossing), 0 m on lawn. Ground-look, walk-lines,
buildings and looks checks pass; curbs 6/6; route drive reaches Calumet Hall in 419.7 s; ROS smoke passes.
Found about my own PR #34: beside Lawshe Hall's west wall the walkway fit read the leaning cream wall face on
the photo as concrete, so that walk's line (x = -127.0, y -141 to -169) is less sure than its 0.07 m says.
Limits: a split in what the simulator knows, not in what the cart feels: lawn and pavement have the same grip
and height. The surface map is the painter's reading of the 2023 photo: a walk drawn in the wrong place is
"pavement" there too. Outside the route picture the photo is 50 cm, too coarse to fit walks or read car-park
edges.
Next: open Lawshe Hall's west covered walk; ask Jih and Andre whether the indoor Peregrine Path links stay in
the graph; a 15 cm photo of the whole campus (needs Jih's yes to a download through his browser).

## 2026-12-08 (a bench and its pad beside the walk to Lawshe Hall; Google's map compared on the route strip) · Claude with Jih · feat/bench-pad-beside-the-walk
Did: Jih, on the ground picture of the main walk: "there is a bench near the whites that is touching the grass.
and the parking lot to walking path is erroneous. also, i think google maps has marked all of the walkable
paths that is possible." PR #35 (car park) merged before this.
(1) The two white prongs on the picture are one concrete pad with a bench in the middle (2023 aerial; the bench
and its shadow hid the middle). Pad as a `site_patches` entry (x -82.0 to -78.1, y -144.0 to the walk); the
bench as the first top-level `furniture:` entry in `worlds_src/pnw_hammond_building_details.yaml`, at
(-80.0, -145.4). Its kind, height and facing are estimated.
(2) The car park to walk transition he saw was the picture from before PR #35: fixed there (straight edge,
pads at road level, ramps at the two access aisles). `now.jpg` in the report shows the same stretch today.
(3) Jih, a little later: "when I say google maps, i mean the person i can drag and walk around the paths and
stuff. some of those paths are already mapped out": Street View's coverage layer. Looked at over the route
strip, nothing saved. It is the July 2011 camera track: along nearly every walk, but also down car-park
aisles and across lawn, and several metres off (Google's outline of Lawshe Hall lies about 7 m from ours). So
it says which places were joined on foot, not where a walk is. One line checked: along Lawshe Hall's north
side, between two dead ends of the graph. The panorama shows the walk ending at the north door, then shrubs
and lawn: no walk, the graph is right. (Before his second message I had looked at Google's ordinary map
layer: hand-drawn lines like OpenStreetMap's, without the two walks to Lawshe Hall's east side.)
Evidence (simulation only): `docs/reports/2026-12-08-bench-pad/`. Buildings, ground-look, walk-lines and looks
checks pass; curbs 6/6; route drive reaches Calumet Hall in 419.8 s; ROS smoke passes; covered-walkway test 4/4.
Limits: two more dark bars of the same size on the apron beside the car park, at (-66.2, -134.3) and
(-66.2, -162.5), are NOT built: I cannot tell benches from bike racks or signs from above, and the second
stands in the model's curb ramp from the south access aisle. Written under `seen_not_built_elsewhere`.
The coverage lines on the rest of the campus have not been gone through.
Next: Jih to say what the two bars on the apron are; go through every Street View coverage line on the campus
(a walk the graph lacks is confirmed on the 2023 photo and placed from it); ramps with flared sides.

## 2026-12-08 (the car park beside the main walk: straight edge, pads, access aisles; where the real step is) · Claude with Jih · fix/car-park-edge
Did: Jih: "walkable human path, curb and like. car stuff. merge per feature". PR #34 (walkway lines) merged.
(1) `tools/campus_photo_profile.py` (new): the photo's brightness across an edge, median over a stretch, and
the edges it finds, to about 0.2 m. Reading edges by eye had been wrong before (4 Dec, 0.7 m).
(2) Nine `site_patches` for the car park east of the main walk, y -127 to -254 (each with its source): the
planting bed at the north end, the apron's edge (x = -64.3), two hatched access aisles (`walked_on`), the pad
between them and the pad at y = -187 (both at road level), the kerb beside the lawn strip (x = -63.8), the
south-west corner and south kerb, and the drive in front of the corner island at the sidewalk's west end.
(3) `tools/campus_paint.py`: paving that adjoins a walk for 3 m or more stays in the picture (the apron was
painted as lawn for 20 m). `tools/campus_edge_step.py`: `--near`/`--far`, and it says when wide bands make a
slope read as a step.
Evidence (simulation only): `docs/reports/2026-12-08-car-park-edge/`. The model's curb line against the edge
read off the photo, every 0.5 m over 115 m: 1.17 m rms before (largest 4.4 m, 126 of 190 places more than
0.5 m off), 0.09 m after (largest 0.4 m, none). The two bumps in the access aisles are gone; curb ramps at
(-64.5, -149.4) and (-64.5, -162.2) instead. Ground-look, walk-lines, buildings and looks checks pass; curbs
6/6; route drive reaches Calumet Hall in 420.0 s, furthest from its line 0.94 m; ROS smoke passes.
Measured, 2018 lidar (`lidar_steps.json`): the car park's west edge is flush everywhere (apron 0 cm, pads -3
and +1 cm, kerb with lawn strip 0.5 cm). The walk lies 4.5 cm above the car park across the apron: a gentle
fall. South of y = -190 the real step is at the WALK'S EAST EDGE: the planting strip lies about 10 cm below
the walk (8 places, 6 to 30 cm). The model has a 15 cm curb at the flush edge and nothing at that drop.
Not done: (a) that drop. The model has no low ground that is not a car surface; and the lidar is from 2018.
Jih walks there: is the strip lower than the path today? (b) The curb ramp at the main walk's south end: the
model still has a bulge in the drive and a ramp out in the lane. A straight kerb there cuts a 1.8 m ramp with
vertical sides across the 1.6 m sidewalk where the route turns; the same at x = -105 where the route crosses.
Needs ramps with flared sides. (c) Wheel stops along the apron: painted, not built. (d) Other car parks.
Limits: edges good to about 0.2 m, 0.5 m at the corner island (shadow); east of x = -31 the 15 cm picture
ends and the south kerb jumps 0.5 m; nothing checked on foot.
Next: curb ramps with flares, then the kerb of the drive north of Calumet Hall; a 15 cm photo of the whole
campus; lamp posts on the main walk's west edge.

## 2026-12-08 (walkway lines put on their walkways: the route no longer runs along the main walk's edge) · Claude with Jih · fix/walk-lines-on-the-concrete
Did: Jih: "keep going around campus and fixing issues like pathing ... walkable human path", and, when I said
some panoramas were blurred: "the paths are all straight and same width. like what you did in peregrine path
and other places wher you fixed some paths." PR #33 (the walk tools) merged on his "merge per feature".
(1) `tools/campus_walk_fit.py` (new): reads where the 2023 aerial (15 cm) shows concrete across every walkway
line, every half metre; joins stretches that run on straight into one walk; fits ONE straight line to each
walk's middle (a walk along the campus grid gets one x or one y); says where each corner belongs (on its
line, or where two walks' lines cross); `--yaml` prints the corrections, `--look` a picture per walk.
(2) 34 corners moved, one added, the two corners moved by eye on 4 Dec corrected (0.4 and 0.5 m):
`path_corrections` in `worlds_src/pnw_hammond_extra.yaml`, each with its walk's line, width, readings and
scatter. By hand: Peregrine Path beside the service drive is one line x = -73.4; the route crosses the plaza
at a right angle (y = -78.1) instead of going 2.8 m north and back to where the north-east walk's line
crosses, and that walk got a corner there.
(3) `tests/campus_walk_lines_check.py` (new, in CI, no simulator): every line the photo can measure lies
within 0.3 m (route) or 0.5 m of the middle of its concrete, and the committed route graph is the built one.
(4) `cart_navigation/graphs/pnw_hammond.geojson` and `docs/img/pnw_hammond_map.png` regenerated.
Found on the way: the committed graph had not been regenerated since 2 Dec and lacked the two corners moved
on 4 Dec (points 114 and 277, 6.6 and 1.2 m). The simulator builds its own copy, so no test was wrong; the
file Andre reads was. The new check fails when that happens again.
Evidence (simulation only): `docs/reports/2026-12-08-walk-lines/`. Before: 17 of the 19 measurable straight
walks on the route picture 0.28 to 1.72 m off; the main walk is 4.0 m wide (x -70.0 to -66.0) and the
route's line was at x = -69.7 for 180 m. After: worst 0.07 m on the route, 0.16 m elsewhere. Walk-lines,
ground-look, buildings and looks checks pass; curbs 6/6; route drive reaches Calumet Hall in 419.9 s
(420.2 s before), furthest from its line 0.97 m (1.23 m); ROS smoke passes.
For Andre: 32 graph points moved by at most 2.0 m, 46 links changed length by at most 2.0 m, no id changed
(`graph_changes.json` in the report).
Limits: 15 of 34 walks are not measured (roof, shadow, paved places wider than 7.5 m, too short); two are on
the route (the plaza crossing, and the Calumet Hall courtyard walk, which is a guess). Only the route
picture is 15 cm; walks leaving it keep their old corners beyond and two bend by about 1 m at its edge. The
yellow lane's paint counts as a walk. Curb ramps moved with their lines; none checked against a real ramp.
My own earlier reading by eye was off: on 4 Dec I wrote the main walk as 4.7 m wide and 0.4 m further east.
Next: the car park's edge beside the main walk (teeth where cars stood, two bumps at the access aisles, the
concrete strip painted as lawn); a 15 cm photo of the whole campus so the other walks can be fitted.

## 2026-12-08 (tools for walking the campus: Street View stops, photo-against-paint tiles, curb or flush by lidar) · Claude with Jih · feat/street-view-walk
Did: Jih: "keep going around campus and fixing issues like pathing ... walkable human path, curb and like. car
stuff. merge per feature ... lowkey add an mcp / skill for it." PR #32 (campus looks) merged on that word.
Three small tools and the `street-view-survey` skill updated; no MCP server (it could only fetch Google's
pictures through an API whose terms rule our use out; the browser is the right tool for looking).
(1) `tools/street_view_walk.py`: stops along the route or any line with a panorama link each and what the
simulator has there (level, ramps and curbs ahead, left and right); the same stops as views for
`campus_snapshot.py`; empty survey rows; a panorama link back to campus metres. Contacts nothing, saves nothing.
(2) `tools/campus_tiles.py`: the 2023 aerial photo beside the painted ground, tile by tile along the route,
with the walkway graph, the route, the ramps and the model's curb line on both.
(3) `tools/campus_edge_step.py`: the step across any line from the 2018 lidar ground points.
(4) The skill: start from above, then walk; and how to get sharp panoramas in the desktop app's built-in
browser (a small throwaway screenshot before the real one; found in the skill's own Chrome notes).
Evidence: the tools run on the built campus; no simulator result. First things they showed (fixes follow in
their own pull requests): the route's line runs along the WEST EDGE of the main walk south of the bell tower
for about 180 m (walk x -70.2 to -66.6, line at -70.1) and 0.9 m north of the concrete on its first stretch;
by the lidar the drive north of Calumet Hall has a full curb on its north side (median 15 cm, 5 places) and
the car park beside the main walk is flush with the lawn (1 to 3 cm), where the model has a curb.
Limits: the lidar is from 2018 and knows nothing rebuilt since; Street View on the paths is from July 2011.
Next: fit the walkway lines to the photo; straighten the car-park edge.

## 2026-12-08 (campus looks: brick and concrete fronts, shaped tree crowns, a sky; Blosm and Google's 3D city tried or ruled out) · Claude with Jih · feat/campus-looks
Did: Jih asked what else would raise the quality of the Gazebo campus and whether Blender assets could be added
(a friend rebuilds Boston in Blender from Google Maps), then: "lets add, Blosm, add more stuff to improve
qualities using different technologies" and "cant you go around campus and keep doing what you were doing".
(1) Google's 3D city (what Blosm imports to make a city look real) is not used: Google's Map Tiles API policies
rule out offline use, object detection, machine interpretation and 3D objects derived from the tiles; the repo
is public; the mesh has real cars and people in it and no separate curbs or doors. Told Jih; recorded in
`docs/campus-sources.md`.
(2) Blosm's OpenStreetMap import, run headless on our 14 outlines: 14 plain boxes with default heights (Police
building 12.3 m, lidar 7.0 m). Worse than the generator. Not added.
(3) Headless Blender as a tool instead (`bpy` 5.3.1 from PyPI in its own environment, `tools/blender/`):
`make_facades.py` bakes six kinds of building front (one 3.6 m bay each: brick or concrete, windows, a door
bay, a parapet), `make_trees.py` makes five tree-crown shapes and a leaf picture. Output committed in
`worlds_src/assets/` (1.2 MB); the simulator build does not need Blender.
(4) `tools/campus_looks.py` (new): a textured panel 3.5 cm outside every wall, including the back wall of the
covered walkway and courtyard walls; door bays at the 6 doors already written down; brick on square piers;
dark roofs; a crown shape scaled to every lidar tree (320 triangles near the route, about 110 elsewhere);
Gazebo's sky by day. `gen_campus.py --plain-looks` gives the old look.
(5) Street View, built-in browser (Brave was not connected; only one panorama loaded sharp): the Student Union
is dark brown brick, Lawshe Hall cream concrete with ribbon windows over a brick ground floor
(`worlds_src/street_view/facades_2026-12-08.yaml`). `facade:` entries with sources in `pnw_hammond_extra.yaml`.
(6) `tools/campus_paint.py`: grain on lawn, asphalt and concrete; sunlit concrete no longer burns out to white.
(7) `tests/campus_looks_check.py` (new, in CI, no simulator); `tools/campus_snapshot.py` now fails loudly when
the simulator cannot read the world (a colour above 1 made it hang silently for 7 minutes).
Evidence, SIMULATION ONLY, looks only (`docs/reports/2026-12-08-campus-looks/`): before/after pictures;
looks check, buildings check and ground look check pass; curbs 6/6; route drive reaches Calumet Hall in 420.2 s
(418.8 s on 4 Dec); ROS smoke test passes; covered walkway test 4/4 with the panels on the walls and piers the
LiDARs see; speed with every sensor rendering 0.314 and 0.315 of real time against 0.332 and 0.324 with the
plain looks (about 4 % slower, two runs each, 2 CPU cores).
Limits: windows, bays and storeys are generic; 12 of 17 buildings have a front nobody looked at; people are
still cylinders, furniture still boxes; the ground is still one picture; not tried on a Mac; the drop test, the
furniture test and the perception evaluation were not rerun (their geometry is unchanged except that walls and
square piers are 3.5 cm fatter to a LiDAR).
Parked: the position estimate from wheels, gyro and GPS (asked for on 4 Dec) is unfinished on a local branch
`feat/localization`, not pushed: 1 of 14 test cases was run before the session paused (start under the roof:
18.6 m without a fix, estimate at most 0.35 m off, goal reached; simulation only).
Next: people a camera can recognise (MakeHuman for Blender, output CC0); the furniture kit and the remaining
fronts from our own photos; walkway, road and lawn as their own surfaces; finish the position estimate.

## 2026-12-04 (path lines straightened: one straight-edged strip per stretch of walkway) · Claude with Jih · feat/campus-building-details
Did: Jih, with a Street View frame of a walk: "straighten the pathlines." After the last pass every walkway
was a straight strip with the photo's ragged outline added on top, so its edges bulged.
(1) `tools/campus_paint.py`: each stretch of a mapped walkway is one strip with two straight parallel edges.
Where the photo shows the walkway, the edges are read off it (median over the stretch) and the photo's ragged
version of that stretch is removed; where it shows nothing, map width centred on the line; paved places
7.5 m wide or more keep the photo's outline.
(2) Photo-seen paving within 2.5 m of a building outline is dropped unless mapped: it was the roof's bright
edge leaning over the wall.
(3) `tests/campus_ground_look_check.py`: a check that a walkway's two painted edges are straight (one walk).
Evidence, SIMULATION ONLY, looks only (`docs/reports/2026-12-04-straight-roads/`, "Fifth pass"): ground meshes
byte-identical before and after, so no simulator test was rerun; before/after pictures; the walk from the
Student Union's south-west corner: each edge wanders 0.06 m over 25 m, width 1.6 m; look check and building
check pass.
Limits: car-park edges where cars stood in the photo still have teeth of up to a metre; real entrance aprons
right at a wall are no longer drawn unless the map has a walkway to the door; widths under trees are the
map's standard widths.
Next: straighten the car-park edges; check the remaining walkway lines against the photo.

## 2026-12-04 (paths connected and straight; walkway lines moved onto the real walks; route 356.2 m) · Claude with Jih · feat/campus-building-details
Did: Jih sent Google's satellite picture of the paths beside the Student Union: "these are paths and are
connected. not 2 squares and the tree is covering the paths but they are striaght. genuinly, go to google
maps, use the person mode and go around campus." The picture had shown two curb-ramp squares at the drive with
broken bits of walkway behind them.
(1) Street View again, in Chrome: six views on those walks (rc-15 to rc-20 in
`worlds_src/street_view/roads_check_2026-12-04.yaml`, 20 in all). Straight strips of concrete, one or two
panels wide, unbroken from the drive to the building. Jul 2011; this side was not rebuilt. Screenshots deleted.
(2) `tools/campus_paint.py`: every mapped walkway is drawn as one straight strip along its line; before, only
where the photo showed concrete, which under trees is pieces.
(3) `path_corrections:` (new, `tools/gen_campus.py` and `pnw_hammond_extra.yaml`): moves a walkway node or adds
corners to a segment, without changing the graph's nodes and edges. Three corrections from the 15 cm aerial:
the walk from the Student Union's south-west corner to the dock court (OpenStreetMap had it 3 to 4 m west);
Peregrine Path's corner at the sidewalk north of Calumet Hall (6 m east, on the lawn); that sidewalk's line
(1.3 m north of the sidewalk). This closes the "route off the concrete at Calumet Hall" blocker.
(4) The route: same 11 edges, 356.2 m (363.9).
(5) `tests/campus_ground_look_check.py`: asks the photo (a mask the painter now writes beside the picture),
not the painted picture, what lies under the route.
Evidence, SIMULATION ONLY (`docs/reports/2026-12-04-straight-roads/`, "Fourth pass"): pictures of the walks
from above and at eye level; photo shows concrete under 93.8 % of the raised route, not concrete under 6.0 %
(the last 18 m, on the Calumet Hall site, a car park on the 2023 photo); curb test 6/6; route drive reaches
Calumet Hall in 418.8 s, largest pitch 6.7 degrees (5.5 before); look check and building check pass. Not rerun:
covered-walkway, drop and furniture tests.
Limits: the other walkway lines have not been checked against the photo one by one; where one lies beside its
real walk the picture now shows two strips (Lawshe Hall, in BLOCKERS). Walkway widths are standard widths
(2.0 m footway), not measured ones.
Next: check the remaining walkway lines along the route against the photo; why the covered-walkway test is slow.

## 2026-12-04 (the service drive as Jih drew it: straight, a pad at the wall, the yellow lane on asphalt) · Claude with Jih · feat/campus-building-details
Did: Jih sent a Street View frame and a sketch: "you got the wall right, that is pure asphalt since there is a
transition between peregrine path walkable to asphalt car drivable. then there is a yellow square to indicate
human path ... its like, straight but there is an extra bit of concrete so just for the wall. and its a square
... a lot of these constructions are straight, diagonals and squigles". That answers survey row 112 (the lane
is paint on asphalt) and shows what the tracing got wrong here: wobbly edges under the wall's shadow, no pad.
(1) The stretch from x -79 to the drive's east kerb, y -38 to 24.5, is drawn by hand with straight lines read
off the 15 cm aerial (+/- 0.3 m), as five site patches: the drive (x -74.4 to -68.3, a dead end at y 23.4), a
concrete pad at road level between the lane and the wall (x -76.55 to -74.4, y -13.3 to 8.3), the mouth of the
diagonal drive, and two "back to lawn" patches under them.
(2) The wall: x -76.7, y -13.2 to 8.3 (21.5 m; it was x -77.0 and 23.7 m; the dark patch at its north end is a
tree, as in Jih's frame).
(3) The walking lane is drawn: `markings:` in `pnw_hammond_extra.yaml`, kind `ladder_lane`, yellow, x -74.3 to
-72.2, y -30.7 to 23.3, cross lines every 1.53 m.
(4) Generator: site-patch material `concrete_at_road_level`; `picture: false` (levels only); `walked_on: true`
(a walkway line down a marked lane on asphalt stays at road level). Without the last one the generator raised
the lane into a sidewalk wherever lawn lay beside it; it had been doing that north of y = 8 all along.
(5) Survey row 112 answered in the CSV and the Sheet; the Street View note rc-05 carries the answer.
Evidence, SIMULATION ONLY (`docs/reports/2026-12-04-straight-roads/`, "Third pass"): pictures of the lane, the
pad and the wall; the lane is at road level from y 23.5 to -31 with a curb ramp at each end; route unchanged
(363.9 m); 99 curb ramps; curb test 6/6; route drive 427.5 s; covered-walkway test 4/4; look check and building
check pass. Not rerun after this pass: drop test (4/4 before it), furniture test, perception evaluation.
Not explained: the covered-walkway test took 28 min (about 10 yesterday). Slimmer visual meshes did not bring
it back. Either the bigger collision mesh (102,000 triangles, 38,000 before) or the machine.
Limits: the lawn west of the lane is flush with the asphalt in Jih's frame; the model has a 0.15 m curb there
as along every car surface. The pad's corners are rounded by the 0.5 m smoothing. Elsewhere the outlines are
still the tracer's, with its wobbles where cars and shadows were.
Next: find why the covered-walkway test is slow; move the walkway line at Calumet Hall; Jih's survey.

## 2026-12-04 (roads where the asphalt is, straight curbs; a second Street View look) · Claude with Jih · feat/campus-building-details
Did: Jih, on this morning's repaint: "your roads are wrong use google maps for these dont use satelite, use
the walking around campus thing. some lines are not straight / make sense since diagonals are diagonals, also,
pic one destroys the walkpath and car. Use common sense like it looks like a walk path and a car path. not
grass". All three were true: the car surfaces were the 2018 lidar grid (on the diagonal drive south-west of the
Student Union its edge was 1.5 m inside the real asphalt, the car park east of Peregrine Path stopped 6 m short
of its kerb), every diagonal was a 0.5 m staircase in the curb itself, and the concrete kerb strip along the
drive had been painted as grass.
(1) `tools/campus_roads.py` (new): traces the car surfaces along the route from the 15 cm photo of 2023 into
`worlds_src/indiana/car_outline_2023_route.json` (3 outlines, 244 corners). The 2018 grid still says which
areas are car surfaces; the photo moves their edges (2 m either way, 12 m outwards where plain asphalt joins).
(2) `tools/campus_ground.py`: levels are built from the share of each cell that is car surface, smoothed over
0.5 m, and the collision mesh and the visual mesh are both cut where that crosses one half (marching squares),
so curbs are straight lines with rounded corners. `levels.npz` carries the field as `raised`.
(3) `tools/campus_paint.py`: the dark area is cut along the same edge; walkway outlines are redrawn as straight
runs; a 0.4 m concrete band (the curb's top) runs along every car surface.
(4) `tests/campus_curb_test.py` reads where the curb face stands from `raised` instead of assuming a cell edge
(same pass rule). `tests/campus_ground_look_check.py` also checks that the diagonal drive's curbs are straight.
(5) Street View, as asked: four views in the built-in browser, then ten in Chrome (Brave) once Jih had
connected it. Every panorama on the campus drives and paths is from Jul 2011. Between the Student Union and
the plaza it shows a layout that is gone: an asphalt drive with the ladder lane running straight south where
the 2023 aerial has a concrete walk, no diagonal drive, no plaza, no bell tower, a car park where Calumet Hall
stands. So it could confirm kinds where nothing was rebuilt (the wall and lane west of the Student Union, the
kerb and sidewalk north of the drive at Calumet Hall, Peregrine Path beside the east car park) and nothing
about positions. Notes: `worlds_src/street_view/roads_check_2026-12-04.yaml`. No Google picture was kept.
(6) Survey list: 3 more rows (113, 67 must), CSV and Sheet: what the walking lane is made of today, the
diagonal drive's kerbs, where walks meet it.
Evidence, SIMULATION ONLY (`docs/reports/2026-12-04-straight-roads/`): six before/after pictures and the traced
outlines over the photo; diagonal drive's curb lines within 0.07 m rms / 0.18 m max of straight (north-west)
and 0.004 / 0.011 m (south-east); 6,796 of 2.3 million cells changed level (1,278 m2 more road, 421 m2 more
raised); route unchanged (363.9 m), 99 curb ramps (102); curb test 6/6; route drive reaches Calumet Hall in
427.6 s as before; drop test without the camera node 4/4 (stops 0.44 and 0.52 m before the edge);
covered-walkway test 4/4; look check, building check and ROS smoke test pass. Not rerun: furniture test,
perception evaluation.
Went wrong on the way: the first cut made 173,000 visual triangles and the sensor tests ran 2.5 times slower
(drop test 16 min); road level is now one sheet and curb faces one-sided (87,000), drop test 9 min. The curb
test failed once because it assumed the curb on a cell edge; the cart had stopped correctly 0.10 m short.
Limits: under shadow and parked cars, and off the route strip, edges are still the 2018 grid (+/- 1.5 m);
colour is not height (a curb is still assumed everywhere, a ramp wherever a walk meets a car surface); thin
raised strips under about 1 m are smoothed away; the curb band is drawn also where there is no real kerb.
Open question for Jih (survey row 112): the walking lane west of the Student Union is yellow paint on asphalt
in 2011 and looks like concrete slabs on the 2023 aerial. The model has it as asphalt at road level.
Next: move the walkway line onto the sidewalk at Calumet Hall; Jih's route survey.

## 2026-12-04 (the campus ground repainted: road dark, walkways light, lawns green) · Claude with Jih · feat/campus-building-details
Did: Jih: "walkway, street and grass does not look apart, they look blended in. please fix these". The ground
was the 2023 spring aerial photo as it is: brown lawns, grey concrete, grey asphalt, shadows over all three.
(1) `tools/campus_paint.py` (new; Pillow and numpy only) repaints it: dark where the model's ground is at road
level (the same grid the heights come from; painted lines kept from the photo), light where the photo shows
concrete (bright grey, or shaded concrete found by contrast, kept only where it connects to a mapped walkway
or a large paved area) and where the model says paving (floors under roofs, canopies, curb ramps, concrete
site patches), green elsewhere. The photo is trusted for paving only on campus (30 m from a campus building or
car park, 14 m from a campus walkway): further out it took house roofs and driveways for walkways.
(2) `tools/gen_campus.py --ground-look clear|photo`, clear by default. Site patches are painted into the
picture instead of drawn over it; Calumet Hall's lawn no longer shows the 2023 car park's lines.
(3) New site patch "bell tower pad" (round, 8.4 m, 2023 aerial): the tower's shadows hid its south edge. Same
level as the lawn.
(4) `tests/campus_ground_look_check.py` (new, no simulator, in CI): reads the built picture back against the
ground levels and the route.
(5) Jih's answers of today written down (details file, survey list rows 104 and 105, blockers): the wall
beside the walking lane is the wall he meant; trucks do pass the dock, keep it as built; buildings need a
correct outside only; what Google cannot show only needs to be there.
Evidence, SIMULATION ONLY (`docs/reports/2026-12-04-clear-ground/`): seven before/after pictures from the same
cameras; `collision.obj`, `ground.obj` and `curbs.obj` byte-identical before and after and with
`--ground-look photo`; curb test 6/6; ground look check passes (road level dark 98 % on the route picture,
88.5 % on the coarse campus picture, never green; lawn 100 % green; route on painted walkway 85.6 %); building
check and ROS smoke test pass. Not rerun: route drive, drop test, furniture test, covered-walkway test (none
reads the picture; the meshes did not change).
Found, not fixed: with the colours apart, the route's line runs along the north edge of the sidewalk for
35.5 m in front of Calumet Hall (about 1 m off its middle) and cuts 7.5 m across a lawn corner at (-64, -254);
a small car park east of the path there (x -62 to -50, y -240 to -256) is asphalt on the photo and raised
lawn in the model. In BLOCKERS.
Limits: the picture is painted from the car-surface grid, so it cannot show that the grid is wrong; edges are
good to about half a metre; walkways under dense tree shadow come from OpenStreetMap lines at standard widths;
the camera now sees a drawing of the ground, cleaner than the real one.
Next: move the walkway line onto the sidewalk and add the car park, then the route drive and curb test; Jih's
route survey (today).

## 2026-12-03 (second pass: Peregrine Path, its walls and the bell tower; walls, raised ground, ramps and steps in the generator) · Claude with Jih · feat/campus-building-details
Did: Jih asked to keep going and to do "peregrine path", with its wall, its level changes and the bell.
(1) Three survey agents, one tab each; the connection to the Mac held this time. New files in
`worlds_src/street_view/`: `pass2_sulb_route.yaml`, `pass2_buildings.yaml`, `peregrine_path.yaml`.
(2) The name: Peregrine Path is PNW's name for the outdoor walk between Lawshe Hall and Gyte (PNW campus map,
Aug 2020), the line the delivery route follows, not a path to Peregrine Hall. The agent sent to the housing
area found that on PNW's map after surveying the housing (level walks, no wall, no steps, no bell there).
(3) Google's walk imagery is from Jul 2011, before the path was rebuilt and the bell tower put up (2021-22),
so positions come from the 2023 aerial photo (15 cm, CC0).
(4) `tools/campus_buildings.py`: `structures:` in the details file: walls, raised ground, ramps, steps and
one-off things. Sunken ground cannot be made.
(5) Built: the concrete screen wall on the west edge of the service drive beside the walking lane; the two
walls of the Student Union's loading-dock court; the dock platform; the bell tower (seven uprights on its
pad, 10 m west of the path); the covered walk on 7 brick piers south of the Student Union; a stair on Gyte's
north side (Jih: "between gyte and powers, there are some stairs in gyte"). Corrected: Gyte's columns are 11
and 8, not 10 and 7, in rows 7.0 m apart, not 10.3 m.
(6) Jih on the ground, written into the details file: paths stand a little above the grass (the 2018 lidar has
them level within a few centimetres, so the model keeps one level); parking lots are lower (modelled); ramps,
stairs and accessible ways are mixed (the model has a 1:12 ramp everywhere a walkway meets a car surface and
cannot know better); Gyte has an accessibility ramp at its left entrance facing the Student Union (written
down, not built: which door and how high are not known).
(7) Survey list: 8 more rows (now 110, 64 must), in the CSV and the Sheet.
Evidence, SIMULATION ONLY (`docs/reports/2026-12-03-campus-buildings/`): building check passes (34 columns, 28
placed things, 6 structures); route drive reaches Calumet Hall in 427.6 s with the walls in; curb test 6/6;
covered-walkway test 4/4, which now includes 26 m down the walking lane between the screen wall and the dock
walls (one brief slowing to 0.73 of speed by the 2D LiDAR, no stop). Four more pictures in the report.
A first choice of test lane at Gyte was blocked by a bin placed beside a column; the cart stopped for it;
the test uses the other lane (`covered_walkway_south_lane_blocked.json`).
Honest limits: wall heights (1.3 m) and the dock height (1.2 m) are from "chest high" and "waist high"; the
bell tower's heights are from shadow lengths, +/- 2 m, and where its uprights stand on the pad is a guess;
PNW's page says five beams, seven were counted. Whether the wall found is the one Jih means is not confirmed.
Trucks backing into the dock court across the walking lane are not modelled (new blocker).
Not done: 14 buildings are still solid blocks (what was seen at them is written down under
`seen_not_built_elsewhere`); the route between y = -78 and -146, the Nelson building and Calumet Hall cannot
be seen in Google's pictures; the drop test and the furniture test were not re-run (ground, monitor and
LiDARs unchanged). One covered-walkway run was thrown away: the cloud workspace restarted and two runs
overlapped on one ROS domain.

## 2026-12-03 (campus buildings from Street View and lidar: the Student Union's covered walkway, Gyte's open floor and courtyard) · Claude with Jih · feat/campus-building-details
Correction first: the entry of 2026-12-02 on the Street View look, and `worlds_src/pnw_hammond_street_survey.yaml`,
said Street View does not cover the campus walkways. That was wrong: the July 2011 imagery covers most of them,
also under the Gyte building and under the Student Union's covered walkway. Jih pointed it out.
Did: Jih asked for the campus to match the real one building by building, down to the pillars, using Google
Maps' street-level view and several agents.
(1) Five survey agents, one browser tab each on Jih's Mac, one area each (Student Union, Gyte, north-west
buildings, east and south buildings, the route). They wrote counts, kinds and the camera positions the page
reports, in our own words, to `worlds_src/street_view/*.yaml`. No picture was saved, traced or measured; the
screenshots the tools cached were deleted. All five stopped at about 40 views: the connection to the Mac dropped.
(2) `tools/campus_buildings.py` + `worlds_src/pnw_hammond_building_details.yaml`: open ground floors under
upper storeys, courtyards, columns, furniture at a known place. `gen_campus.py --no-details` builds the old
campus (identical to the old generator's output on the same inputs, apart from window-band names).
(3) In the campus now: the Student Union's covered walkway on its north side (8 brick piers, 15 slab benches,
4 round tables, 3 bins; a delivery from door C-2 starts under this roof); Gyte as a ring round a courtyard with
an open floor under its south wing on 17 round columns; Gyte Annex one storey. Outlines of the Student Union,
Gyte and the annex now come from the 2018 lidar (the OpenStreetMap outline and our photo trace were 2 to 3.5 m
off). The drive west of the Student Union is one road-level stretch (2023 aerial photo): two generated curb
ramps on the route are gone, at survey stops B2 and C1.
(4) New tests: `tests/campus_buildings_check.py` (no simulator, in CI) and
`tests/campus_covered_walkway_test.py`. `tools/campus_snapshot.py --views-json` takes chosen views.
(5) Survey list: 9 rows added (now 102, 59 must), in the CSV and the Sheet.
Evidence, SIMULATION ONLY (`docs/reports/2026-12-03-campus-buildings/`): building check passes; curb test 6/6;
route drive reaches Calumet Hall in 427.6 s; drop test without the camera node 4/4; covered-walkway test 3/3
(27 m out of the Student Union's walkway and 30 m along Gyte's open floor at 0.9 m/s with no slowing; stopped
1.37 m before a picnic table in the lane, by the 3D LiDAR). Five pictures from the simulator in the report.
Honest limits: the imagery is from 2011. Lengths under the roofs are estimates: the walkway's length, depth and
height, pier and column spacing and size, every furniture position. The route graph is unchanged (same edges,
same 363.9 m).
Not done: the survey is incomplete (not looked at: Police, University Services, Fitness and Recreation Center,
Peregrine and Griffin Halls, the route south of y = -200, most of the Student Union's south and west sides,
Gyte's west side). Seen and not built: lamp posts and a notice board at the walkway's edge near Lawshe Hall,
because the modelled walkway line lies about 2 m west of the real walkway there (2023 aerial); one-storey
links between the north-west buildings; canopies at the Student Union and Porter Hall. The simulated GPS still
works under the roofs. The 240 s perception run on the route and the 20-minute furniture test were not re-run
(the safety monitor, the LiDAR poses and the cart's outline did not change).

## 2026-12-02 (Jih's campus videos: what the simulator lacks there; two new furniture shapes tested) · Claude with Jih · feat/campus-video-notes
Did: Jih sent three night videos of the Gyte building and SULB (16.5 s, 4.2 s, 3.6 s; no measurements) and
said the simulator still lacks things at these places. The videos are not in the repo: people walk through
them (rule 3).
(1) `docs/survey/video-notes-2026-12-02.md`: what the videos show against what the simulator has. The main
gaps: covered walkways under the buildings with columns and piers (buildings are solid blocks), rows of slab
benches and round pedestal tables in them, brick paver patches in the floor, yellow lamps with dark gaps, a
shiny wet floor, a sign on two posts, a handrail at a door. If the SULB door is under a roof, every delivery
starts without a GPS fix; the simulated GPS works everywhere.
(2) Two shapes added to `tools/campus_furniture.py` from the videos, sizes estimated: `slab_bench` and
`round_table` (plus the same table turned 45 degrees). Weight 0: not scattered on the campus, whose world is
unchanged. `tests/furniture_detection_test.py` measures the nearest solid part for turned things too.
(3) Survey list: 17 rows added (12 must), in `docs/survey/route_survey_rows.csv` and in the Sheet in Jih's
Claude account. Now 93 rows, 53 must.
Evidence, SIMULATION ONLY, estimated shapes (`docs/reports/2026-12-02-campus-video-furniture/`): with the 3D
LiDAR all three are stopped for 1.26 to 1.35 m before the nearest solid part. Without it nothing is hit, but
the cart stops 0.90 to 0.98 m before the round table's seat where it aims for 1.3 m, and it passes 5 cm from a
seat at full speed while reporting a clear path. With the 3D LiDAR it slows to a crawl there and waits.
The 14 earlier kinds give the same nearest-part numbers as before the test change (compared kind by kind).
Not done: no covered walkway, column, paver patch or real furniture position is in the campus model: each
needs Friday's measurements. Which building each video shows is not confirmed. The detection test was run
for the three new kinds only (the monitor, the LiDAR pose and the outline did not change).

## 2026-12-02 (keyboard teleop: Ctrl-C now ends with a stop; first run on a Mac) · Claude with Jih · fix/teleop-ctrl-c
Did: Jih ran the setup on his Mac (Apple silicon, Anaconda) and pasted what the keyboard teleop printed.
(1) Bug: Ctrl-C in `tools/wasd_teleop.py` ended in a Python error ("publisher's context is invalid"). rclpy's
own Ctrl-C handler shut ROS down before the tool's last line could send the stop command, and the error then
skipped the line that gives the terminal back. Through the mux this cost nothing (a silent keyboard times out).
With `--raw` it meant the cart's last command was whatever key was held 0.4 s before, and nothing else stops a
`--raw` cart. Fix: the tool handles Ctrl-C itself, sends the stop three times, then shuts ROS down; the
terminal is restored first. Quitting with X always worked.
(2) New `tests/teleop_quit_check.py` (no simulator; runs the tool on a pseudo-terminal): Ctrl-C and X, with and
without `--raw`. In CI.
(3) Wiki, Mac section: the stale "check out feat/components-and-street-survey" line is gone; the Mac is
recorded as partly run; the harmless `ament_zsh_to_array` message is explained (it appears when
`conda activate` is run again in a terminal that already sourced `install/setup.zsh`).
Evidence: `python tests/teleop_quit_check.py` passes 4 of 4 on the fixed tool and fails 2 of 4 (both Ctrl-C
cases) on the tool from `main`; `python tests/teleop_mux_check.py` passes. Linux only: the fix was not run on
the Mac.
Not done: the Mac is not verified. Known from Jih's terminal: the environment exists, the workspace built and
the teleop node starts. Not known: whether Gazebo's window opens, whether the simulated sensors render (the
safety monitor does not let the cart drive without the 3D LiDAR cloud) and whether `tests/ros_smoke.sh` passes.

## 2026-12-02 (order list with prices checked; team sheet corrected; survey plan) · Claude with Jih · docs/order-list-and-survey-plan
Did: Jih asked to "fix all of these": order plan v4, fix the team sheet, and say what the route survey needs
so he can measure on Friday.
(1) Order list: `docs/order-plan-v4.csv`, 43 lines. The prices of the 11 named products were read on the
sellers' pages today. Found: Bioenno sells the BLF-1220A with its charger for $212.99, so the list is
$3,570.05, $80 under plan v4. 31 lines are budget numbers with no product chosen. Nothing was ordered: the
school buys, and an agent does not place orders.
(2) Team budget workbook (on Jih's computer, not in this repo): OAK-D Lite $169 → $269 on the "AI - perception"
and "total sheet" tabs, and a new first tab "Order plan v4" with formulas for totals by team line, by price
status and by grant. Every other cell of the team tabs is unchanged (compared cell by cell); a copy of the
workbook as it was is beside it. The Perception tab now shows $94 over its grant with its 8 % shipping line.
(3) Survey: `docs/survey/` (README, stop map on the 2023 aerial photo, 76 rows of which 41 are must-have) and a
fill-in Sheet in Jih's Claude account. The stops come from the model: three places where it puts the path at
road level, six ramps it invented, and the two doors.
Evidence: totals recomputed in Python against the workbook's formulas (both $3,570.05; 248 formulas, no
errors); the map in `docs/survey/route_survey_stops.png`.
Not done: the 31 products; the order itself; the survey; anything in the simulator. Not changed: any code,
param or test.

## 2026-12-02 (plan v4 approved; casters wait for the lip survey; D-017) · Claude with Jih · docs/approve-plan-v4
Did: Jih answered "yes" to the two recommendations of D-016. Recorded as D-017: the Unitree L2 3D LiDAR is
approved (plan v4, $3,650.05, is the order); the cart keeps two casters until the route's lips are measured.
`params/components.yaml`: the LiDAR and its adapter from "proposed" to "approved". Budget plan, design page,
roadmap, status, blockers and CLAUDE.md say the same. Issue #23 closed with the decision; #25 stays open.
Evidence: none new. The simulator results behind the decision are in `docs/reports/2026-12-04-front-3d-lidar/`
and `docs/reports/2026-12-04-lip-margin/` (SIMULATION ONLY).
Not done: nothing is ordered (the school buys); no teammate has confirmed plan v4; the team sheet still lists
the OAK-D Lite at $169; the L2's bench checks; the lip survey (#14).

## 2026-12-02 (3D LiDAR proposal, lip sweep, two corrections; D-016) · Claude with Jih, three agents · feat/front-3d-lidar
Did: Jih asked how Starship-class robots sense, whether recent technology gives an alternative to their many
cameras, and to fix the bench and lip results with separate agents. PR #24 merged on his instruction.
Agent 1 (web research): Starship uses 9 to 12 cameras with radar, ultrasonics and time-of-flight, no LiDAR;
Serve, Avride, Ottonomy and Coco 2 use a 3D LiDAR with cameras; nobody uses one 2D LiDAR. Candidates priced;
pick: Unitree 4D LiDAR L2 ($419 to $477.80), fallback Orbbec Gemini 336L ($379). The OAK-D Lite costs $269
since July 2026, not $169.
Agent 2 (lips, branch `spike/lip-margin`): 291 drive-test runs. The driven wheels never stop the cart; one
caster meeting a lip alone does. Wheel size, caster size, torque, grip, weight shift and gear ratio do not
help. One caster on the centre line does (branch `spike/one-centre-caster`, not merged) at the price of
sideways stability. `tests/drive_test.py` now requires the cart to stay on the track.
Agent 3 (this branch): `sensors.lidar3d` in the params, model, CAD and bridge; `cart_perception/sweep3d.py`
and the `front_clearance` node; the safety monitor takes the smaller of the 2D and 3D clearances;
`tools/lidar3d_mount.py`; `ros_smoke.sh` kills only its own processes.
Evidence, SIMULATION ONLY: `docs/reports/2026-12-04-front-3d-lidar/` (furniture 14 of 14 stopped for at 1.27 to
1.39 m, the bench and picnic table by the 3D sensor alone; control run without it drives under the bench
again; curb stops 4/4 with the camera node off; campus route 54.6 % in 240 s, 1 stop; 18 unit tests) and
`docs/reports/2026-12-04-lip-margin/` (sweep table). On the merged branch: drive test 20 mm and 30 mm pass with
the stricter rule (30 mm flips with half a kilogram), mux check passes, smoke test passes, campus curbs 6/6,
manual override check passes.
**Corrections:** D-015 and the log entry below say the cart crosses 30 mm from 0.3 m/s at stall torque and that
more weight on the driven wheels helps. Both are wrong (a cart that left the track was counted as a pass; one
run was read as a trend). Comments on firmware#1 and #19 corrected.
Open for a person: buy the 3D LiDAR or not (#23, plan v4 $3,650.05 is a proposal); the casters (#25).
Not done: `robot_localization` and Nav2; the real L2 driver on Jazzy and a Pi; people on ramps with the 3D
clearance; a sideways tip test; a pivoting caster beam in simulation; dusk and night runs; all hardware.

## 2026-12-02 (two computers, battery, placement, furniture, night, GPS; D-015) · Claude with Jih · feat/compute-gps-night
Did: Jih's calls: Jetson for the AI only and another computer for the rest; a 12 V battery if the maths
checks out; find the best spots for the parts; benches and other campus furniture in the detection test; the
cause of the false detections; two lights and a night look; GPS and a phone SIM; routing limited to normal
navigation. Decision D-015.
New: `tools/placement_search.py`, `tools/power_budget.py`, `tools/campus_furniture.py` (14 kinds, also used by
the campus world), `tests/furniture_detection_test.py`, `tests/night_lights_test.py`; headlights and a GPS
sensor in the model and worlds, `/gps/fix` bridged and in the smoke test; `perception.launch.py ai:=false`;
`campus_drop_test.py --ai`; `drive_test.py --must-pass`; a "possible_ground" label in the LiDAR tracker;
returns inside the cart's footprint dropped in the tracker and the safety monitor.
Changed in `params/cart.yaml`: LiDAR at 0.30 m (was 0.26), body mass 12.96 kg and centre of mass from the
placement search, lights, GPS rate and noise. `params/components.yaml`: Pi 5 in, USB-to-I2C bridge out,
battery named, deck layout from the search. Buying list plan v3, $3,057.25.
Evidence (`docs/reports/2026-12-03-iteration/`; SIMULATION ONLY for the simulator runs, estimates for power):
curb stops 4/4 with the camera node off; campus curbs 6/6; braking test passes; power budget worst case
23.3 A of 30 A, about 5.0 h driving; furniture: 10 of 14 kinds stopped for at about 1.3 m; perception run:
recall 98.7 % / 98.1 %, 107 false-track samples, all on curb ramps, 83 of them labelled and no real thing
labelled; night frames for three headlight aims; GPS fix moves 1.48 m for 1.47 m of odometry; CAD checks pass.
Bad news found: (1) the cart drove under a bench seat and a picnic-table seat until the bucket hit, safety
monitor "clear": the 2D LiDAR does not see them. Not fixed; BLOCKERS and a `needs-human` issue. (2) With the
2.4 kg battery the standard `drive_test.py --lip 0.03` stops at the lip at 0.6 m/s (passes at 0.85; 25 mm
passes from 0.6, 20 mm from 0.5, 13 mm always; 30 mm from 0.3 m/s at stall torque). CI now requires 20 mm and
reports 30 mm. (3) Raspberry Pi 5 prices: $85 to $110 for 4 GB, $130 to $175 for 8 GB; 4 GB chosen.
**Correction of the entry below ("perception run on the new cart"):** it says the LiDAR seeing the cart's own
parts was checked and ruled out. That check ran against an installed model with box shapes, because
`cart_description`'s build did not depend on the CAD meshes. With the meshes the LiDAR at 0.26 m sees the
curb-sensor brackets (10 returns at 0.13 to 0.17 m) and the cart will not move. Fixed: build dependency,
LiDAR height, footprint filter. The false tracks themselves are ground seen from ramps, as that entry guessed.
Five older reports now carry a "superseded cart" banner; the cart v2 report has an update note.
Not done: `robot_localization` and Nav2 (every drive still uses Gazebo's true position); anything that sees
a bench seat; the label's cost with people on ramps; the position error (0.15 m); dusk and night perception
runs; the full route; all hardware (Pi and Jetson set-up, curb sensors on the Pi's I2C pins). Andre's
rerouting was not touched.

## 2026-12-02 (perception run on the new cart) · Claude with Jih · feat/cart-v2-model
Did: `tests/campus_perception_eval.py --lighting day` on the rebuilt cart, first 240 s of the route (55 %).
Evidence, SIMULATION ONLY (`docs/reports/2026-12-02-cart-v2/perception_day/metrics.json`): people within 3 m
tracked 100 % (147 samples), 3 to 8 m 99 %; no collisions; closest pass 0.54 m. Worse than the six-wheel cart:
134 false-track samples (precision 0.87, was 0.97), median position error 0.16 m (was 0.09).
Cause not established. Likely, unverified: without suspension the LiDAR plane tips with the body on ramps and
meets the ground about 3 m ahead. Checked and ruled out: the LiDAR does not see the cart's own parts (0 of 319
rays under 1 m on flat ground).
Fixed afterwards, not re-run: the scoring read the LiDAR position and arc from constants of the old cart; it
now reads `params/cart.yaml`. New simulator pictures of the cart in `docs/img/`.
Not done: the full route, dusk, night; the pitch-aware ground rejection.

## 2026-12-02 (cart v2 rebuilt; manual driving; D-014) · Claude with Jih · feat/cart-v2-model
Did: Jih's calls: "finish everything", manual driving by gamepad or keyboard, the removed shell and security
hardware stay out. Rebuilt for the two-wheel cart: `params/cart.yaml` v0.3 (base_link under the drive axle),
`tools/gen_model.py` (two driven wheels, two swivel casters, a forward-tip check), the CAD (`frame.py`,
`caster.py`, `cart.py`, checks, exports, meshes, renders), `params/components.yaml` and
`tools/placement_eval.py`, and every test and launch file that assumed six wheels or the what-if cart.
New: `tests/brake_tip_test.py`; `cart_bringup` `control.launch.py` with stock `twist_mux`, `joy` and
`teleop_twist_joy` (gamepad over keyboard over autonomy, all through the safety monitor);
`tests/teleop_mux_check.py`, `tests/campus_manual_override_check.py`; both new tests added to CI.
Removed: the rocker differential plugin, the six-wheel CAD (shell, arms), the what-if cart and its worlds.
Evidence, SIMULATION ONLY (`docs/reports/2026-12-02-cart-v2/`): turning 100 % in 8 of 8 cases; obstacle track
with 30 mm lips passed at 0.6 m/s; no caster lift braking at 2.5 m/s2 (6 cases); campus curbs 6/6; curb
sensing 4/4, stopping 0.40 m before the edge; SULB to Calumet Hall reached at the params torque, 358 m in
428 s; mux 7/7; a faked gamepad reverses the cart on the route and the route resumes; placement and CAD
checks pass.
Changed by a measurement (D-014): casters 150 mm (125 mm stop at the 30 mm one-sided lip); LiDAR low on the
deck front, not on a mast; curb sensors and IMU on a USB-to-I2C bridge.
Found: a 30 mm lip met at 0.3 m/s still stops the cart; the motors at half of stall cannot brake harder than
about 3 m/s2 downhill, below the tip limit; removing `cart_gazebo`'s environment hook with the plugin also
removed its model path (restored).
Not done: nothing on hardware; a real gamepad; GPS and localisation in simulation; dusk and night runs; the
domain-randomization batch on the new cart; older reports still describe the six-wheel cart. Owners have not
reviewed (Adrian approves kinematics and mass at review).

## 2026-12-02 (bare-bones redesign, D-013) · Claude with Jih · docs/design-v2-bare-bones
Did: Jih's call D-013, with proof for each part. `tools/base_sizing.py`: hand numbers from maker data and 128
Gazebo runs of four candidate bases (turn, arc, 13 mm lip + 1:12 ramp with a restart, lips of 13/20/30 mm).
`docs/design-v2.md` (the cart, wiring, software, risks with a test for each, first steps per team),
`docs/budget-plan-2026-12.md` plan v2 ($2,842.26), D-013, blockers.
Evidence (SIMULATION ONLY): `docs/reports/2026-12-02-base-sizing/`. Skid steer with the 37D motors: 0 % of the
commanded turn at 25, 50 and 90 % of stall. Two driven wheels + casters: 100 % with every motor. Two 37D
motors: 58 % of stall on the ramp; the 100:1 stops on it. goBILDA 5203 71.2:1: ramp at 14 %, restart in
0.52 s, 13 and 20 mm lips from a crawl at half of stall, 30 mm only at 90 % or with a run-up.
Found on the way: lips, not turning, are what the simple base gives up; casters in front fail the 30 mm lip;
the RoboClaw manual read here describes no stop on lost communication.
Not done: params, model, CAD, placement check and tests still describe the six-wheel cart. Not tried on any
hardware. Motor maker data only; no part is bought. Jazzy support of the LiDAR, camera and RoboClaw drivers
not checked. Owners have not confirmed (Adrian, Ian, Hunter, Samudra, JacJac, Andre, security team).

## 2026-12-02 (macOS setup notes) · Claude with Jih · feat/components-and-street-survey
Did: exact zsh steps for Apple silicon in `docs/wiki/Getting-Started.md`. Checked that `environment.yml`
still solves for osx-arm64 (dry run with CONDA_OVERRIDE_OSX=14.0: gz-sim8 8.10.0, ros_gz_bridge 1.0.24).
Not run on a Mac. A Docker image could not be built or tested here (no Docker daemon, no registry access).

## 2026-12-02 (WASD driving) · Claude with Jih · feat/components-and-street-survey
Did: `tools/wasd_teleop.py`: drive the cart from a terminal with W A S D, through the safety monitor by default
(`--raw` bypasses it). Evidence: headless campus sim, holding W moved the cart 4.70 m and it stood still after
the key was released (SIMULATION ONLY). Not tried: with the Gazebo window, or on macOS and Windows.

## 2026-12-02 (campus accuracy audit, architecture gap map) · Claude with Jih · feat/components-and-street-survey
Did: `tools/campus_accuracy.py` checks every building against the 2018 lidar and writes
`worlds_src/indiana/building_heights_2018.json`; `gen_campus.py` now uses the measured roof height for the
10 buildings it could check (the guesses were off by 1.9 m on average, 5 m at worst; 87-99 % of each outline
has a roof under it). 5 buildings are outside our lidar tiles, 2 are newer than the survey.
`docs/campus-accuracy.md` (scorecard), `docs/architecture.md` (12 layers: what runs in simulation, what
exists for the real cart, what is missing), both linked from the Roadmap issue. New pictures in `docs/img/`
(`campus_south_lot.png` added).
Evidence: the table in `docs/campus-accuracy.md`; `tests/campus_curb_test.py` 6/6 on the rebuilt world.
Largest gap written down: there is no localisation or Nav2 yet; every simulated drive uses Gazebo's true
position.

## 2026-12-02 (roadmap and team to-do lists, D-012) · Claude with Jih · feat/components-and-street-survey
Did: Jih's call D-012: frame and components first, shell only if time. Master to-do list from simulation to a
driving cart as issue campus-delivery-robot#18, with one detailed list per team: campus-delivery-robot#19, firmware#1, firmware#2, perception#1, rerouting#1, campus-delivery-robot#20.
`docs/roadmap.md` mirrors the master list. Gate months are proposals, not agreed dates.
Not done: the CAD and sim still show the shelled body (see D-012); nobody is assigned on GitHub because the
team's GitHub names are not known here.

## 2026-12-02 (budget without shipping, CAD research list, sim picture) · Claude with Jih · feat/components-and-street-survey
Did: `docs/budget-plan-2026-12.md` no longer counts shipping or tax (parts are bought through the school):
step 1 $3,025, steps 1 + 2 $3,634, then $320 of step 2b under $4,000; D-011 amended.
`docs/cad-research-by-team.md`: what each team must find out before the CAD can use real parts.
`tools/sim_dashboard.py` and `docs/img/sim_dashboard.png`: one picture of Gazebo and ROS 2 running together
(a camera placed in the world, the cart's annotated camera, the LiDAR scan from above, topic rates).
SIMULATION ONLY. Headless: there is no GUI window to photograph here.

## 2026-12-02 (VL53L1X two-zone curb sensing, D-011) · Claude with Jih · feat/components-and-street-survey · issue #16
Goal: Jih's call on 2026-12-01: the VL53L1X is the part, make the motor and battery decisions under a
$3,000-4,000 ceiling, put the sensor in the sim with a two-zone curb detector and re-run perception.
Did: `params/cart.yaml` `tof` is now 2 x VL53L1X (0.25 m, 28 deg down, 27 deg fan, two zones) and
`drivetrain.max_decel: 2.5`; `gen_model.py` models the sensor as a fan of rays in the vertical plane;
`cart_perception`: `tof_zone_ranges`, `tof_slope`, `classify_slope`, new `curb_detector` (slope ahead; up to
1:12 either way is ok), walking-pace limit near slopes in `safety_monitor`; unit tests; `tests/campus_drop_test.py`;
CAD re-exported (sensor moved, label `vl53l1x_N`); Teensy moved to the centre line; D-011;
`docs/budget-plan-2026-12.md`; `params/components.yaml` (7 motors, 50 Ah dropped).
Evidence (SIMULATION ONLY): `docs/reports/2026-12-02-placement/`: drop test 4/4 (stops 0.30 and 0.35 m
before two curbs from 0.9 m/s, drives down two ramps); whole route with perception on: 99.5 % in 423 s
(was 13 %, stalled), 97.5 % of people within 3 m tracked, median error 8.8 cm, 0 collisions.
Problems found: (1) at 1 m/s2 braking the cart ran 0.45 m past the curb edge it had just detected: hence
2.5 m/s2 and the walking-pace limit. (2) The visible ground had a 15 cm pit at the top of some ramps that the
collision mesh did not have; the ToF saw it as a drop. Fixed in `campus_ground.py`. (3) 32 false track samples
on the route run (1 before), probably the LiDAR plane on the ground while tilted on ramps: not checked.
(4) A zone with most rays past the sensor's range must still give a reading, or every ramp is a drop.
Trade-off written down: drops under about 6 cm are no longer flagged (2.3 cm before, with every ramp).
Not done: `tests/curb_eval.py` on the test track (its 3 cm steps are below the new limit; marked in the file);
dusk and night runs; anything on a real VL53L1X or with real motors braking; the team budget sheet itself.

## 2026-12-02 (street view, curb standards, bought parts, placement) · Claude with Jih · feat/components-and-street-survey · issue #16
Goal: check the campus in Google Maps, look up US curb rules, put the parts the team budgeted into the CAD and
test whether their placements make sense.
Did: skills `street-view-survey`, `component-placement` (rule sets) and vendored `find-skills` (vercel-labs,
MIT); looked at six places in Street View in Jih's open tab and wrote our own notes
(`worlds_src/pnw_hammond_street_survey.yaml`); `ground.standards` in `pnw_hammond_extra.yaml` (AASHTO curb
types, ADA 303 / PROWAG lips, widths); `params/components.yaml` from the team budget sheet;
`cad/src/components.py` (`cart_inside`: the parts as real-size boxes on the base plate, own STEP and render);
`tools/placement_eval.py` (in CI) and `docs/reports/2026-12-02-placement/`.
Found: (1) Street View inside campus is from Jul 2011, the perimeter streets from 2024; no curb heights exist
in Google Maps; the three route crossings cannot be seen. Ramps on Woodmar have brick-red warning strips and
full curbs: agrees with the model. (2) The sim models TF-Luna ToF sensors; the budget buys Pololu VL53L1X.
(3) One ToF beam cannot tell a 1:12 ramp from a drop (that is issue #16); the VL53L1X's movable region of
interest gives two zones and a slope: at z 0.25 m, 26 deg down it stops from 1.06 m/s and tells drops of
4.5 cm or more from a ramp, on paper. (4) LiDAR and camera poses pass their rules; the LiDAR cannot see a
15 cm curb at any sensible height. (5) Ultrasonic beams meet the ground 0.44 m out. (6) The 50 Ah battery is
about 10 cm too tall for the tray; the budget has 5 motors for 6 wheels.
Evidence: `docs/reports/2026-12-02-placement/` (geometry on paper, nothing mounted), `cad/renders/cart_inside.png`.
Not changed: sensor poses and the ToF model in `params/cart.yaml`, the curb detector, the ground model.
The reference CAD (`autonomous-delivery-robot-2`) is one SolidWorks assembly file without its part files and
six pictures: it cannot be opened or edited, so the code CAD (already styled after it) got the parts instead.
`npx skills find` returns nothing from this workspace (skills.sh not reachable or no match): searched by hand.
Didn't finish: VL53L1X in the sim and a two-zone curb detector; depth-image curb detection; datasheet re-read
for sizes marked "typical" or "not re-read"; night/dusk perception runs; smooth diagonal curbs; real relief.

## 2026-12-02 (campus ground levels and trees) · Claude with Jih · feat/perception-mvp · no issue
Goal: real trees, and roads versus walkways as real geometry with the right height differences, from data.
Did: fetched the public USGS lidar point cloud for the campus (12 tiles, 821,085 points, 2018) and committed
it; `tools/campus_lidar.py` derives car surfaces (asphalt has a weak laser echo; checked against the 2023
photo), 1,130 trees (position, height, crown) and height differences; `tools/campus_ground.py` builds two
ground levels (car surfaces at road level, lawns and walkways 0.15 m higher), 104 curb ramps at 1:12 with
warning strips where a walkway meets a car surface, the photo draped over both levels, curb faces, trees, and
one collision mesh; people, street furniture and the cart stand at the right height; `tests/campus_curb_test.py`
(in CI); `--start-at`, `--trace` on the route drive; D-010.
Measured (lidar): walkways are level with the lawn beside them (median -1 cm); where a car surface has a step
beside it the median is 14.5 cm, but only 36 % of edges have one. The model uses one 0.15 m curb everywhere.
Evidence (SIMULATION ONLY): `docs/reports/2026-12-02-campus-levels/` (curb test 6/6; SULB -> Calumet Hall
reached, 360 m, 407 s, three drive crossings), `docs/img/campus_levels_map.png`, `campus_curb_ramp.png`,
`campus_calumet.png`, `campus_trees.png`, `campus_aerial.png`.
Problems found: (1) ~3,500 collision boxes ran at 0.06x real time; one mesh runs at 1.5x. (2) With half the
curb faces wound backwards the cart drove through curbs and on underneath the lawn with no error. (3) With
perception on, the cart stalls at the top of a curb ramp: the ToF curb detector reads a legal 1:12 ramp as a
drop-off (new blocker; the perception numbers of the MVP report are from the flat world). (4) Sensors + people
now run at 0.21x real time (was 0.3x).
Not changed: the route graph (same 279 nodes, 666 edges, same ids). The curb detector and its threshold.
Didn't finish: night/dusk perception runs on the new world; surveyed ramps; benches and lamp posts from data;
lidar tiles for the far north and south of the photo; smooth diagonal curbs.

## 2026-12-02 (Calumet site) · Claude · feat/perception-mvp
Did: `site_patches` in `pnw_hammond_extra.yaml` (visual ground patches where the campus changed after the
2023 photo): lawn over the old parking lot at Calumet Hall, a 3 m apron and the courtyard walk.
Evidence: `docs/img/campus_calumet.png`. OSM street furniture still not fetched (Overpass 504, then the
OSM API was unreachable from the browser).

## 2026-12-02 (campus facades) · Claude · feat/perception-mvp
Did: generic window bands (visual only, one per floor on walls > 6 m) so buildings read as buildings in the
camera; re-rendered `docs/img/campus_*.png`. SULB -> Calumet Hall drive on the updated world: reached,
364 m, mean cross-track 0.11 m (what-if cart, SIMULATION ONLY,
`docs/spikes/2026-12-01-domain-randomization/campus_route_drive_v2.json`).
Tried: OSM trees, lamps, benches, entrances (Overpass busy, retrying).

## 2026-12-02 (campus replica) · Claude with Jih · feat/perception-mvp · no issue
Goal: make the Gazebo campus a closer copy of the real PNW Hammond campus, from public sources.
Did: Indiana GIO 2023 aerial photo (CC0) as the ground texture (0.5 m campus, 0.15 m route strip), 1 m lidar
DEM saved; Calumet Hall re-placed and re-shaped (U, 3 floors) from PNW's illustrated map scaled to the photo
(it had been ~30 m off); Gyte Science Building + annex traced from the photo (missing in OSM); floors and
colours for 7 buildings from published facts; courtyard walk and door point for Calumet Hall; street furniture
kept out of buildings; map drawn over the photo; `docs/campus-sources.md`; skill `campus-replica`.
Evidence: `docs/img/pnw_hammond_map.png`, `docs/img/campus_aerial.png`, `campus_calumet.png`, `campus_walkway.png`.
Problems found: DART heightmap collisions are wrong (boxes slide, heights off by metres), so the world stays
flat. The route graph changed (279 nodes, 666 edges; SULB -> Calumet Hall now 364 m): tell Andre.
The Concept3D API call was blocked as unauthorized; the map was read through its normal UI instead.
Didn't finish: facades, trees, entrances, curb cuts, slopes.

## 2026-12-02 (perception) · Claude with Jih · feat/perception-mvp · no issue
Goal: campus in Gazebo with ROS 2 running, and an MVP of the perception side.
Did: people in the campus world (`ped_N` models moved by `cart_gazebo/scripts/pedestrians.py`, ground truth
on /sim/pedestrians); `campus.launch.py`; what-if cart model (stall torque, grip 0.5, ToF 25 Hz) built next
to the params cart; `cart_perception` (lidar_obstacles, curb_detector, camera_fusion, safety_monitor,
core.py with unit tests); pure-pursuit `route_follower.py`; `tests/campus_perception_eval.py`,
`tests/curb_eval.py`; `tools/campus_snapshot.py` (written, not run yet).
Evidence: `docs/reports/2026-12-02-perception-mvp/` (SIMULATION ONLY).
Problems found: ToF curb warning is only 0.17-0.29 m ahead of the front tyre (30 deg pitch); the first
curb detector false-flagged on flat ground until it auto-zeroed at start-up; campus runs at ~0.3x real time
on 2 cores; position error 12.5 cm misses the 10 cm target.
Didn't finish: RF-DETR path, stereo depth, baselines, rosbag-based evaluation, campus pictures.
Next step: PNW source research to make the campus a closer replica.

## 2026-12-02 (CI) · Claude (Opus) · main · no issue
Goal: first CI run green.
Did: gitleaks Action needs a licence for org repos, switched to the gitleaks CLI 8.30.1; Gazebo's
sensors crashed on the runner (no OpenGL/EGL), so CI installs mesa EGL/GL drivers; the smoke test waits
45 s for Gazebo in CI (`SMOKE_WAIT`) and prints the simulator log on failure.
Evidence: GitHub Actions run 46778703229: params, secrets, cad, sim all passed.

## 2026-12-02 (later) · Claude (Opus) with Jih · main · no issue
Goal: get everything onto GitHub.
Did: installed the Claude GitHub App on pnw-delivery-robot (Jih approved in chat); pushed
campus-delivery-robot, rerouting, perception, firmware; filled .github through the web UI (the session
can't attach repos whose names start with a dot); ran "Seed research-goal issues" → issues #1–#14 with
labels and due-date milestones; wiki pages were created earlier through the web UI.
Evidence: `git ls-remote` shows main on all 5 repos; Actions run #1 of the seed workflow succeeded.
Didn't finish: branch protection, org Project board, CI's first result.

## 2026-12-02 · Claude (Opus) with Jih · no branch yet · no issue yet
Goal: create the GitHub repos, a replica of the PNW campus, Disney-style domain randomization, and
answer "is the wheel design good?".
Did: created 5 public repos in the pnw-delivery-robot org (core, rerouting, perception, firmware, .github)
with starter content (push pending: Claude GitHub App not installed); OSM extract of the Hammond campus
(`worlds_src/`), `tools/gen_campus.py` (world with buildings, walkways, roads, curbs, random clutter,
lighting presets; Nav2 route graph; map), Calumet Hall added by hand (not in OSM, position guessed);
`tools/dr_batch.py` + per-wheel friction/torque and payload in `gen_model.py`; `tests/turn_test.py`;
`tests/campus_route_drive.py`; skill `sim-robustness`; add-world skill updated; goal RG-D7; D-008, D-009.
Evidence: `docs/spikes/2026-12-01-domain-randomization/` (200 runs, 93 % finish; turning table),
`docs/img/pnw_hammond_map.png` (SULB → Calumet Hall 276 m, 0 street crossings).
Problems found: the cart cannot turn at rated torque (skid-steer scrub > motor yaw moment); hundreds of
separate static links made Gazebo crawl (merged into one link per layer); the SULB route node touches
the building, so the cart spawns 3 m along the route.
Didn't finish: pushing; campus drive at rated torque (impossible until RG-D7); pedestrians; Nav2 bringup.
Next step: install the GitHub App and push; steering decision.

## 2026-12-01 (later) · Claude (Opus) with Jih · no branch yet · no issue yet
Goal: CAD that looks like the reference renders, CAD → sim pipeline, more skills and references,
replace the goals bot with GitHub issues + a Discord channel, prepare the GitHub org.
Did: build123d CAD v0 (`cad/src/`: body, arms with motors, wheels, assembly, checks, exports);
STEP + 6 renders + 7 GLB sim meshes; gen_model.py uses the meshes as visuals; TF-Luna ToF sensors in
sim and bridge; params v0.2.0 (suspension stops, body volumes, sensor poses and sizes from datasheets);
docs/sensors.md and docs/references.md with sources; tools/compare_renders.py; Nav2 Route Server,
ros2 CLI extensions and foxglove_bridge added to environment.yml and checked; 15 project skills and
18 vendored skills (VENDORED.md); removed discord-bot/; CLAUDE.md sections 7–8; README rewritten.
Evidence: `cad/checks.json` (all pass), `cad/renders/*.png`, `docs/img/cart_three_quarter.png`,
`bash tests/ros_smoke.sh` → all OK (camera WARN 8.5 Hz), `python tests/drive_test.py --lip 0.03` → bump,
step, ramp pass, differential error 0.56°.
Changed files: params/cart.yaml, tools/gen_model.py, tools/snapshot.py, tests/ros_drive_check.py,
cart_gazebo/config/bridge.yaml, environment.yml, cad/, cart_description/meshes/, .claude/, docs/, README.md,
CLAUDE.md, .gitignore, log/; deleted discord-bot/.
Problems found: inboard motors hit the tray past rocker 10° / bogie 15° (D-005). GLB from `cad` is Y-up in
metres via a root transform, so the SDF mesh visual needs roll +90°. The `cad` CLI sends telemetry unless
turned off. The reference SolidWorks snapshot is an assembly with no part files: style reference only.
Didn't finish: GitHub push, wiki, board; stereo depth; ultrasonics; real world.
Next step: push to GitHub and seed the issues; Adrian reviews the CAD and the stop limits.

## 2026-12-01 · Claude (Opus) with Jih · no branch yet · no issue yet
Goal: stand up the Gazebo + ROS 2 sim and answer whether the rocker-bogie differential can be simulated.
Did: params/cart.yaml (first-guess geometry), SDF generator with param checks, test-track world, headless
drive test, ROS 2 packages (cart_description, cart_gazebo, cart_bringup), bridge, smoke test, snapshot tool.
Evidence: docs/spikes/2026-12-01-rocker-differential.md (+ plot, runs/), docs/img/cart_three_quarter.png,
`bash tests/ros_smoke.sh` → all OK.
Changed files: everything (first commit).
Problems found: DART refuses `<mimic>`; Bullet stalls at 40 mm bumps. Used a Python spring coupler instead.
Installing `compilers` upgraded libabseil and broke parameter_bridge; pinned libabseil=20260526.
Lip limit is ~30 mm at continuous torque, not ~40 mm as the components doc said.
Didn't finish: sensor datasheet pass, real world, CAD, CI, container, Mac/Windows verification.
Next step: GitHub org + repo, then sensors.
