# Lips: what lets the cart cross 20 to 30 mm slowly? (2026-12-04)

**SIMULATION ONLY** for everything measured in Gazebo (DART, rigid tyres, a flat wheel torque cap, no motor
heating, no steering correction). The hand numbers are estimates. Nothing here was tried on hardware.
Branch `spike/lip-margin`. Runs made on 2026-12-02 (UTC). Data: `sweep.json` (291 runs), `proposal_tests.json`.

## What was asked

The standard track test stops at a 30 mm lip at 0.6 m/s (D-015). The cart slows to 0.5 m/s on ramps and near
edges, where gutter lips are. Question: what is the cheapest change that lets it cross a 30 mm lip slowly?
Levers to try: drive wheel diameter, caster diameter, wheel torque, tyre grip, approach speed, gear ratio.

## What came out

1. **The driven wheels never stopped the cart.** In all 291 runs (simulation only) the driven wheels climbed
   every lip they met. 184 runs did not cross, all for the same reason: **the left caster at the one-sided
   bump.** In 154 the cart stayed there. In 25 the caster got over, but the cart had been turned and missed
   the step. In 5 it was still turning or creeping when the time ran out.
2. **No lever from the brief fixes the slow cases** (simulation only). Bigger drive wheels, 200 mm casters,
   more torque, more or less grip, more weight on the driven wheels, another gear ratio: none crosses 25 or
   30 mm at 0.3 m/s, and none crosses 20 mm at 0.3 m/s on the track. Only speed works: 20 mm from 0.5 m/s,
   25 mm from 0.6, 30 mm from 0.85.
3. **Why:** the frame is rigid and stands on four wheels. When one caster starts up a lip, the cart rocks onto
   three wheels. That caster then carries half the cart's weight, and the driven wheel on the same side
   carries almost nothing (about 14 N of 160 N, hand number). The cart loses the push it needs.
4. **One caster on the centre line instead of two crosses every case** (simulation only): 20, 25 and 30 mm at
   0.1, 0.3 and 0.5 m/s, 15 of 15 runs empty, 6 of 6 with wet-tyre grip, 5 of 6 with 5 kg in the bucket.
   This was not a lever in the brief. It was added as a diagnostic after point 1.
5. **"30 mm passes at stall torque from 0.3 m/s" is not a real pass** (simulation only). The cart needs about
   6 s at stall to get its caster over, leaves the bump turned about 13 degrees, clips a corner of the step
   and drives beside the ramp. `drive_test.py` looks only at how far along x the cart got, so it prints "passed".

## Recommendation: one caster on the centre line (a proposal, Adrian decides)

Replace the two swivel casters (at y = +/-0.155 m) by one caster of the same size on the centre line. It is
the only change found that crosses 30 mm slowly in the simulator, and it is the cheapest: one caster fewer.
It is a kinematics change, so it is a proposal. It is applied in this branch only, in its own commit, so it
can be dropped.

If the team keeps two casters, change nothing and set the rule: **a lip over 13 mm that one caster can meet
alone is impassable below 0.5 m/s** (20 mm needs 0.5 m/s, 25 mm needs 0.6, 30 mm needs 0.85; simulation only).
Do not buy 250 or 260 mm drive wheels for this, and do not count on stall torque.

### What the proposal costs

| | Two casters (today) | One centre caster (proposal) |
| --- | --- | --- |
| Top speed, no load | 0.88 m/s | 0.88 m/s (no change) |
| Force at the tyre at the torque cap | 45.9 N per wheel | 45.9 N per wheel (no change) |
| Mass, empty | 16.36 kg | 15.66 kg |
| Weight on the driven wheels | 62 % | 64 % |
| Forward-tip limit, loaded, down a 1:12 ramp (need 3.75 m/s2) | 5.13 m/s2 | 4.76 m/s2 |
| Sideways tip angle, empty (hand number) | 40 degrees | 28 degrees |
| Sideways tip angle, 5 kg at the bucket rim (hand number) | 32 degrees | 20 degrees |
| Envelope (limit 680 x 560 x 875 mm) | 635 x 540 x 850 mm | 635 x 540 x 850 mm |
| Price | 2 casters, $40 (estimate) | 1 caster, $20 (estimate) |

Other costs:

- **Sideways stability is the real price.** There is no sideways tip test in the repo. The angles above are
  hand numbers from the centre of mass and the line between a driven wheel and the caster.
- A bump under one driven wheel still turns the cart, as it does today: 0.06 to 0.32 m sideways on the step,
  against 0.04 to 0.49 m for today's cart in the runs that crossed (simulation only, no steering
  correction). With 5 kg in the bucket one run at 30 mm and 0.5 m/s was turned off the step. A path
  follower would steer back. That is not tested.
- The generator and the CAD always build a mirrored pair. In this branch the one caster is written as two
  half-weight casters in the same place. A real change needs a "one caster" option in `tools/gen_model.py`
  and `cad/src/`, and a cross member for the caster. The CAD was not re-exported.
- Not run on the proposal: every test with sensors or the campus world, `placement_search.py`,
  `power_budget.py`, the CAD checks.
- An option that keeps four wheels was not simulated: the two casters on a cross beam that pivots in the
  middle. It needs generator work first.

### The four checks asked for, on the proposal (simulation only)

| Check | Result |
| --- | --- |
| `python tools/gen_model.py` | prints `param checks: ok`. 15.66 kg, 64 % on the driven wheels, tip limits 6.07 / 5.59 / 4.76 m/s2 |
| `python tests/drive_test.py --lip 0.03 --must-pass` (0.6 m/s) | exit 0. Bump, step and ramp passed, x = 12.57 m. Stayed on the track: at most 0.32 m off line on the step, 0.56 m on the ramp |
| `python tests/drive_test.py --lip 0.03 --speed 0.3 --seconds 55 --must-pass` | exit 0. Bump, step and ramp passed in 44.3 s, x = 12.55 m. At most 0.13 m off line on the step, 0.26 m on the ramp |
| `python tests/brake_tip_test.py` | exit 0, `{"passed": true}`. Six cases at 2.5 m/s2: no caster lift, stops in 0.17 to 0.23 m. What-if at 6.0 m/s2 down the ramp with 5 kg at the rim: nose down 2.1 degrees, no lift |

Each check was run once. Full output: `proposal_tests.json`.

## Why the cart stops: hand numbers

A caster that meets a lip must be pushed over it. The push it needs grows with the lip. The push the driven
wheels can give is limited by their grip (0.9 times the weight on them) and by the torque cap.
Slow approach, no help from speed, cart empty:

| Case | | 13 mm | 20 mm | 25 mm | 30 mm |
| --- | --- | --- | --- | --- | --- |
| Two casters, **one** caster on the lip | push needed | 47 N | 68 N | 85 N | 107 N |
| | push available at half of stall | 67 N | 64 N | 62 N | 59 N |
| | push available at stall | 82 N | 79 N | 76 N | 73 N |
| Two casters, both on the lip together | push needed | 47 N | 68 N | 85 N | 107 N |
| | push available | 82 N | 79 N | 76 N | 73 N |
| One centre caster | push needed | 42 N | 61 N | 76 N | 95 N |
| | push available | 82 N | 79 N | 77 N | 74 N |

With one caster of two on a 30 mm lip, that caster carries 80 N, the right driven wheel 66 N and the left
driven wheel 14 N. The left wheel has no grip left and the right wheel is at its torque cap.

How far to trust this:

- The first row agrees with the simulator: 13 mm crosses, 20 mm and more stop at 0.3 m/s.
- The hand numbers leave out sideways forces. For `share68` and `c200` they say 20 mm should just cross
  with one caster on the lip. The simulator says it stops. The simulator is the harsher of the two here.
- For the centre caster the hand numbers say: 20 mm crosses from rest, 25 mm is on the edge, **30 mm does not
  cross from a true standstill.** The simulator crossed 30 mm at 0.1 m/s. These two do not agree, and the
  test cannot start the cart against a lip. So "30 mm from a standstill" is **not established**.
- Real pneumatic tyres squash by millimetres and a real frame twists a little. Both keep some weight on the
  unloaded wheel. The rigid simulator overstates the loss. How much is not known.

## The levers, one by one (simulation only)

Cells in the tables below read "runs that crossed the bump and the step, of runs made".

- **Drive wheel diameter (250, 260, 300 mm).** No gain at 0.3 m/s. At 0.5 m/s the 260 and 300 mm wheels also
  cross 25 mm; the 250 mm wheel does not. The motor is unchanged, so top speed rises (1.10, 1.14, 1.32 m/s
  with no load) and the force at the tyre falls (36.7, 35.3, 30.6 N per wheel at the cap, against 45.9 N).
  The 1:12 ramp with 5 kg needs 1.5, 1.5 and 1.9 N.m per wheel (16, 17, 20 % of stall; 12 % today; hand
  numbers). The deck stays level without other changes: the frame is placed from the ground, not from the
  axle. Only `footprint.x_max` must follow a 300 mm wheel. The forward-tip limit and the envelope still pass
  (4.98, 4.96, 4.79 m/s2; 635 or 655 mm long). The 300 mm tyre reaches the LiDAR's scan plane (0.30 m) inside
  its 230 degree arc, so the LiDAR would see the cart's own tyres. The 250 and 260 mm tyres stay 50 and 40 mm
  below it.
- **Caster diameter (200 mm).** No gain in any cell, alone or with 260 mm wheels, 6.9 N.m or the frame moved
  forward. The generator needs the frame 35 mm higher for it (casters must fit under the frame) and the
  caster pins 25 mm closer to the centre line. The mast was shortened 35 mm to stay inside the envelope. The
  forward-tip limit falls to 4.87 m/s2.
- **Wheel torque cap (5.5, 6.9, 9.18 N.m).** 5.5 N.m changes nothing. At 6.9 N.m the caster gets over 20 mm at
  0.3 m/s after about 2 s, at 9.18 N.m over 20, 25 and 30 mm after about 2, 5 and 6 s (9, 16 and 20 s at
  0.1 m/s). At 0.5 m/s the same happens at 25 mm (6.9 N.m) and at 25 and 30 mm (9.18 N.m). Each time the
  cart is turned by the bump and misses the step, so none counts as a crossing.
- **Tyre grip.** Set in the params file (`wheel.friction`, `caster.friction`); the ground stays at 0.9.
  Grip 1.2 changes nothing. Grip 0.6 (wet) lets the caster over 20 mm at 0.3 m/s and 25 mm at 0.5 m/s, with
  the cart turned off the track both times.
- **Weight on the driven wheels (68 %, the frame 33 mm further forward).** No gain at 0.3 or 0.5 m/s. The
  forward-tip limit falls to 4.49 m/s2. (D-015 found it brings back 30 mm at 0.6 m/s. Not re-run here.)
- **Gear ratio.** The 99.5:1 gives 6.53 N.m at half of its stall and 60 rpm: 0.63 m/s on 200 mm wheels, under
  the 0.80 m/s service speed, or 0.82 m/s on 260 mm wheels. It behaves like the 6.9 N.m case. The 50.9:1
  (3.35 N.m, 117 rpm) behaves like today's cart in these cells. Neither changes the picture.
- **Approach speed.** Today's cart, two runs each: 20 mm crosses from 0.5 m/s, 25 mm from 0.6, 30 mm only at
  0.85. This matches D-015. At 25 mm and 0.6 m/s the cart crossed both lips and then drifted off the side of
  the ramp in both runs.
- **Payload.** With 5 kg in the bucket today's cart behaves the same (one run per cell).

## The torque lever: what the motor and the RoboClaw would have to deliver

Motor current, from the maker's 0.25 A with no load and 9.2 A at stall, taken as a straight line (the same
assumption as the base-sizing report):

| Wheel torque | Share of stall | Current per motor | In the simulator, with the caster at the bump |
| --- | --- | --- | --- |
| 4.59 N.m | 50 % | about 4.7 A | held until the run ends (45 s): the cart does not get over |
| 5.5 N.m | 60 % | about 5.6 A | the same |
| 6.9 N.m | 75 % | about 7.0 A | about 2 s for 20 mm; never for 25 and 30 mm |
| 9.18 N.m | 100 % | 9.2 A | 2 to 6 s at 0.3 m/s, 9 to 20 s at 0.1 m/s |

- **RoboClaw 2x30A:** its published rating is 30 A continuous and 60 A peak per channel. 9.2 A is inside the
  continuous rating. The controller is not the limit.
- **Battery:** two motors at stall plus the rest is 23.3 A against the 30 A BMS (`tools/power_budget.py`).
  A full battery is 14.4 V, so stall current is higher unless the RoboClaw's current limit is set to 9.2 A.
- **Motor:** goBILDA publishes stall torque and stall current for the 5203 and **no continuous torque, no
  duty cycle and no time allowed at stall**. Nothing published covers 2 to 20 s at 75 to 100 % of stall.
  At stall each motor turns about 110 W into heat. The 25 % rule in `params/cart.yaml` is Pololu's, for
  Pololu's motors. This needs a bench test (Ian, Hunter).
- A cart held at a lip keeps pushing at its cap until something stops it. The motor driver should have a
  stall timeout whatever is decided here.

## Parts looked up (2026-12-02)

- **10 in (254 mm) pneumatic wheels near $15:** they exist as hand-truck wheels: $19.99 at Tractor Supply,
  about $6 in a 2024 Harbor Freight members' coupon (today's price not checked). They have a 5/8 in bearing
  bore and turn freely on an axle. They have no hub to drive them.
- **10 in pneumatic wheels with a drive hub:** SuperDroid sells a pair with shafts, welded hubs and bearings
  for $87.10 (8 mm bore for a D shaft) or $80.32 (12 mm bore). That is $40 to $44 a wheel, not $15. One
  listing page says the 8 mm set is no longer sold. The goBILDA motor has an 8 mm REX shaft (7 mm across the
  flats); whether the 8 mm D bore fits it is not established.
- **goBILDA hub:** the Hyper Hub with an 8 mm REX bore is $7.99. No 10 in pneumatic wheel that bolts to its
  16 mm pattern was found. An adapter plate would be a made part.
- **8 in (200 mm) pneumatic swivel casters:** $49 to $55 each, against $20 in the budget. Their overall height
  is 10 in (254 mm). The frame would have to rise about 70 mm, not the 35 mm used in the simulator.
- **Gear ratios, goBILDA 5203, all $54.99:** 50.9:1 (117 rpm, 68.4 kg.cm), 71.2:1 (84 rpm, 93.6 kg.cm),
  99.5:1 (60 rpm, 133.2 kg.cm), 139:1 (43 rpm, 185 kg.cm), 188:1 (30 rpm, 250 kg.cm). All 9.2 A at stall.
  The maker lists the motor at 486 g; `params/cart.yaml` has 0.45 kg ("typical, not weighed").

## What turned out different from the brief or the repo

- "At 9.18 N.m, 30 mm passes at 0.3 m/s": the test prints a pass, but the cart missed the step and the ramp
  (three runs), or stayed at the bump (one run). See point 5 at the top.
- `drive_test.py` and its `--must-pass` judge by x only. A cart that leaves the 2 m wide track passes.
  This report counts a crossing only when the caster went over the bump and the cart stayed within 0.70 m of
  the centre line on the step. A check on y belongs in the test itself.
- The track puts the one-sided bump first. A cart that stops there never reaches the full-width step, so the
  test says nothing about a full-width lip met square by today's cart at low speed.
- The same case does not always end the same way. The test sends its command on wall-clock time. Cases near
  a limit were run two or three times; the cells show how many crossed.
- Drive wheel diameter was the first lever in the brief. The driven wheels were never what stopped the cart.

## Not established

- A start from a true standstill against the lip. The test has no such option; 0.1 m/s stands in for it.
- Whether today's cart crosses a full-width lip slowly when both casters meet it together. The hand numbers
  say 20 mm yes, 25 and 30 mm not from rest.
- Sideways tipping of the three-wheel cart in the simulator. No such test exists.
- How much of the stop is the rigid simulator (rigid tyres, rigid frame). No hardware.
- Why 200 mm casters do not help in the simulator although the hand numbers say they should, a little.
- Any published limit for the goBILDA motor near stall. None was found.
- A driven 10 in pneumatic wheel near $15. None was found.
- Payload and wet grip on the proposal: one run per cell only.
- The real lips on the route (issue #14). The ADA maximum is 13 mm, which today's cart crosses at any speed.

## The full sweep (simulation only)

Each case is today's two-caster cart with the named change. `c1...` cases have one centre caster.
Torque is capped at half of stall (4.59 N.m) unless the case says otherwise.
"caster stuck at the bump" means the left caster at the one-sided bump.
"turned by the bump, missed the step" means the test printed a pass but the cart was off the track.

### At 0.1 m/s (the stand-in for a standing start)

| Case | 20 mm | 25 mm | 30 mm |
| --- | --- | --- | --- |
| `base`: today: 200 mm wheels, 150 mm casters, 71.2:1, half of stall | 0 of 1: caster stuck at the bump | 0 of 1: caster stuck at the bump | 0 of 1: caster stuck at the bump |
| `t9.18`: torque cap 9.18 N.m (stall) | 0 of 1: still moving at x = 6.40 m when the time ran out | 0 of 1: still moving at x = 5.71 m when the time ran out | 0 of 1: still moving at x = 5.13 m when the time ran out |
| `c1`: ONE 150 mm caster on the centre line (not in the brief: a diagnostic) | 1 of 1 | 1 of 1 | 1 of 1 |
| `c1_share68`: one centre caster + frame 33 mm further forward | 1 of 1 | 1 of 1 | 1 of 1 |
| `c1_c200`: one 200 mm centre caster, frame 35 mm higher | 1 of 1 | 1 of 1 | 1 of 1 |

### At 0.3 m/s

| Case | 20 mm | 25 mm | 30 mm |
| --- | --- | --- | --- |
| `base`: today: 200 mm wheels, 150 mm casters, 71.2:1, half of stall | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `w250`: 250 mm drive wheels | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `w260`: 260 mm drive wheels | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `w300`: 300 mm drive wheels | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `c200`: 200 mm casters, frame 35 mm higher | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `w260_c200`: 260 mm wheels + 200 mm casters | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `t5.5`: torque cap 5.5 N.m (60 % of stall) | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `t6.9`: torque cap 6.9 N.m (75 % of stall) | 0 of 3: turned by the bump, missed the step | 0 of 3: caster stuck at the bump | 0 of 3: caster stuck at the bump |
| `t9.18`: torque cap 9.18 N.m (stall) | 0 of 3: turned by the bump, missed the step | 0 of 3: turned by the bump, missed the step | 0 of 3: caster stuck at the bump; turned by the bump, missed the step |
| `mu0.6`: tyre grip 0.6 on all four wheels (wet) | 0 of 2: turned by the bump, missed the step | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `mu1.2`: tyre grip 1.2 on all four wheels | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `share68`: frame 33 mm further forward: 68 % of the weight on the driven wheels | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `c200_share68`: 200 mm casters + frame 33 mm further forward | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `c200_t6.9`: 200 mm casters + 6.9 N.m | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `g99`: 99.5:1 gearbox (60 rpm), half of its stall = 6.53 N.m, 200 mm wheels | 0 of 2: turned by the bump, missed the step | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `g99_w260`: 99.5:1 gearbox + 260 mm wheels | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `g51`: 50.9:1 gearbox (117 rpm), half of its stall = 3.35 N.m | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump | 0 of 2: still moving at x = 2.36 m when the time ran out; still moving at x = 2.38 m when the time ran out |
| `c1`: ONE 150 mm caster on the centre line (not in the brief: a diagnostic) | 2 of 2 | 2 of 2 | 2 of 2 |
| `c1_share68`: one centre caster + frame 33 mm further forward | 2 of 2 | 2 of 2 | 2 of 2 |
| `c1_c200`: one 200 mm centre caster, frame 35 mm higher | 2 of 2 | 2 of 2 | 2 of 2 |
| `base_p5`: today's cart with 5 kg in the bucket | 0 of 1: caster stuck at the bump | 0 of 1: caster stuck at the bump | 0 of 1: turned by the bump, missed the step |
| `c1_p5`: one centre caster, 5 kg in the bucket | 1 of 1 | 1 of 1 | 1 of 1 (then drifted off the side of the ramp) |
| `c1_mu0.6`: one centre caster, tyre grip 0.6 (wet) | 1 of 1 | 1 of 1 | 1 of 1 |

### At 0.5 m/s

| Case | 20 mm | 25 mm | 30 mm |
| --- | --- | --- | --- |
| `base`: today: 200 mm wheels, 150 mm casters, 71.2:1, half of stall | 2 of 2 | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `w250`: 250 mm drive wheels | 2 of 2 | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `w260`: 260 mm drive wheels | 2 of 2 | 2 of 2 | 0 of 2: caster stuck at the bump |
| `w300`: 300 mm drive wheels | 2 of 2 | 2 of 2 | 0 of 2: caster stuck at the bump |
| `c200`: 200 mm casters, frame 35 mm higher | 2 of 2 | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `w260_c200`: 260 mm wheels + 200 mm casters | 2 of 2 | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `t5.5`: torque cap 5.5 N.m (60 % of stall) | 2 of 2 | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `t6.9`: torque cap 6.9 N.m (75 % of stall) | 2 of 2 | 0 of 2: turned by the bump, missed the step | 0 of 2: caster stuck at the bump |
| `t9.18`: torque cap 9.18 N.m (stall) | 2 of 2 | 0 of 2: turned by the bump, missed the step | 0 of 2: turned by the bump, missed the step |
| `mu0.6`: tyre grip 0.6 on all four wheels (wet) | 2 of 2 | 0 of 2: turned by the bump, missed the step | 0 of 2: caster stuck at the bump |
| `mu1.2`: tyre grip 1.2 on all four wheels | 2 of 2 | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `share68`: frame 33 mm further forward: 68 % of the weight on the driven wheels | 2 of 2 | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `c200_share68`: 200 mm casters + frame 33 mm further forward | 2 of 2 | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `c200_t6.9`: 200 mm casters + 6.9 N.m | 2 of 2 | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `g99`: 99.5:1 gearbox (60 rpm), half of its stall = 6.53 N.m, 200 mm wheels | 2 of 2 | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `g99_w260`: 99.5:1 gearbox + 260 mm wheels | 2 of 2 | 2 of 2 | 0 of 2: caster stuck at the bump |
| `g51`: 50.9:1 gearbox (117 rpm), half of its stall = 3.35 N.m | 2 of 2 | 0 of 2: caster stuck at the bump | 0 of 2: caster stuck at the bump |
| `c1`: ONE 150 mm caster on the centre line (not in the brief: a diagnostic) | 2 of 2 | 2 of 2 | 2 of 2 |
| `c1_share68`: one centre caster + frame 33 mm further forward | 2 of 2 | 2 of 2 | 2 of 2 |
| `c1_c200`: one 200 mm centre caster, frame 35 mm higher | 2 of 2 | 2 of 2 | 2 of 2 |
| `base_p5`: today's cart with 5 kg in the bucket | 1 of 1 | 0 of 1: caster stuck at the bump | 0 of 1: caster stuck at the bump |
| `c1_p5`: one centre caster, 5 kg in the bucket | 1 of 1 | 1 of 1 | 0 of 1: turned by the bump, missed the step |
| `c1_mu0.6`: one centre caster, tyre grip 0.6 (wet) | 1 of 1 | 1 of 1 | 1 of 1 (then drifted off the side of the ramp) |

### At 0.6 m/s

| Case | 20 mm | 25 mm | 30 mm |
| --- | --- | --- | --- |
| `base`: today: 200 mm wheels, 150 mm casters, 71.2:1, half of stall | 2 of 2 | 2 of 2 (then drifted off the side of the ramp) | 0 of 2: caster stuck at the bump |

### At 0.85 m/s

| Case | 20 mm | 25 mm | 30 mm |
| --- | --- | --- | --- |
| `base`: today: 200 mm wheels, 150 mm casters, 71.2:1, half of stall | 2 of 2 | 2 of 2 | 2 of 2 |

### What each case does to the cart

| Case | Wheel torque cap | Force at the tyre at that cap, per wheel | Top speed, no load | Mass | On the driven wheels | Forward-tip limit, worst case (need 3.75) | Length x width x height | Tyre top below the LiDAR plane | Param checks |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `base` | 4.59 N.m | 45.9 N | 0.88 m/s | 16.36 kg | 62 % | 5.13 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |
| `w250` | 4.59 N.m | 36.7 N | 1.1 m/s | 17.36 kg | 64 % | 4.98 m/s2 | 635 x 540 x 850 mm | 50 mm | ok |
| `w260` | 4.59 N.m | 35.3 N | 1.144 m/s | 17.36 kg | 64 % | 4.96 m/s2 | 635 x 540 x 850 mm | 40 mm | ok |
| `w300` | 4.59 N.m | 30.6 N | 1.319 m/s | 18.36 kg | 66 % | 4.79 m/s2 | 655 x 540 x 850 mm | 0 mm | ok |
| `c200` | 4.59 N.m | 45.9 N | 0.88 m/s | 16.96 kg | 60 % | 4.87 m/s2 | 660 x 540 x 850 mm | 100 mm | ok |
| `w260_c200` | 4.59 N.m | 35.3 N | 1.144 m/s | 17.96 kg | 62 % | 4.72 m/s2 | 660 x 540 x 850 mm | 40 mm | ok |
| `t5.5` | 5.5 N.m | 55.0 N | 0.88 m/s | 16.36 kg | 62 % | 5.13 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |
| `t6.9` | 6.9 N.m | 69.0 N | 0.88 m/s | 16.36 kg | 62 % | 5.13 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |
| `t9.18` | 9.18 N.m | 91.8 N | 0.88 m/s | 16.36 kg | 62 % | 5.13 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |
| `mu0.6` | 4.59 N.m | 45.9 N | 0.88 m/s | 16.36 kg | 62 % | 5.13 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |
| `mu1.2` | 4.59 N.m | 45.9 N | 0.88 m/s | 16.36 kg | 62 % | 5.13 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |
| `share68` | 4.59 N.m | 45.9 N | 0.88 m/s | 16.36 kg | 68 % | 4.49 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |
| `c200_share68` | 4.59 N.m | 45.9 N | 0.88 m/s | 16.96 kg | 66 % | 4.29 m/s2 | 660 x 540 x 850 mm | 100 mm | ok |
| `c200_t6.9` | 6.9 N.m | 69.0 N | 0.88 m/s | 16.96 kg | 60 % | 4.87 m/s2 | 660 x 540 x 850 mm | 100 mm | ok |
| `g99` | 6.53 N.m | 65.3 N | 0.628 m/s | 16.36 kg | 62 % | 5.13 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |
| `g99_w260` | 6.53 N.m | 50.2 N | 0.817 m/s | 17.36 kg | 64 % | 4.96 m/s2 | 635 x 540 x 850 mm | 40 mm | ok |
| `g51` | 3.35 N.m | 33.5 N | 1.225 m/s | 16.36 kg | 62 % | 5.13 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |
| `c1` | 4.59 N.m | 45.9 N | 0.88 m/s | 15.66 kg | 64 % | 4.76 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |
| `c1_share68` | 4.59 N.m | 45.9 N | 0.88 m/s | 15.66 kg | 71 % | 4.1 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |
| `c1_c200` | 4.59 N.m | 45.9 N | 0.88 m/s | 15.96 kg | 63 % | 4.39 m/s2 | 660 x 540 x 850 mm | 100 mm | ok |
| `base_p5` | 4.59 N.m | 45.9 N | 0.88 m/s | 16.36 kg | 62 % | 5.13 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |
| `c1_p5` | 4.59 N.m | 45.9 N | 0.88 m/s | 15.66 kg | 64 % | 4.76 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |
| `c1_mu0.6` | 4.59 N.m | 45.9 N | 0.88 m/s | 15.66 kg | 64 % | 4.76 m/s2 | 635 x 540 x 850 mm | 100 mm | ok |


Notes on the last table: the `c200` cases stand 35 mm higher (frame, bucket, centre of mass). `base_p5` and
`c1_p5` show the mass without the 5 kg. "Param checks" is `check()` in `tools/gen_model.py`: envelope,
wheel clearances, 50 to 80 % on the driven wheels, forward-tip limit at least 3.75 m/s2.

## Reproduce

```
export MAMBA_ROOT_PREFIX=/opt/mamba && eval "$(/opt/mm/bin/micromamba shell hook -s bash)" && micromamba activate ros
source install/setup.bash                                    # ROS and Gazebo environment
python docs/reports/2026-12-04-lip-margin/sweep.py --list    # the cases
python docs/reports/2026-12-04-lip-margin/sweep.py --out /tmp/lipsweep --reps 2 --speeds 0.3 0.5
python docs/reports/2026-12-04-lip-margin/sweep.py --out /tmp/lipsweep --reps 2 --speeds 0.6 0.85 --only base
python docs/reports/2026-12-04-lip-margin/sweep.py --out /tmp/lipsweep --reps 1 --speeds 0.1 --only base c1 c1_share68 c1_c200 t9.18
python docs/reports/2026-12-04-lip-margin/sweep.py --out /tmp/lipsweep --reps 3 --speeds 0.3 --only t9.18 t6.9
python docs/reports/2026-12-04-lip-margin/sweep.py --out /tmp/lipsweep --summarize   # sweep.json and tables.md
# one case by hand:
python tests/drive_test.py --lip 0.03 --speed 0.3 --seconds 55 --torque 9.18 --csv /tmp/run.csv   # then read y in the CSV
# the proposal's checks (this branch):
python tools/gen_model.py && python tests/drive_test.py --lip 0.03 --must-pass
python tests/drive_test.py --lip 0.03 --speed 0.3 --seconds 55 --must-pass && python tests/brake_tip_test.py
```

`sweep.py` writes temporary params files and calls `tests/drive_test.py`; it changes nothing in the repo. It
starts every case from the two-caster cart, whatever `params/cart.yaml` says about casters. One run takes
10 to 20 s on a free machine. The sweep ran with other simulations on the same two cores, two at a time.

## Sources

- goBILDA 5203 71.2:1 (price, 486 g, 9.2 A stall, no continuous rating on the page):
  https://www.gobilda.com/5203-series-yellow-jacket-planetary-gear-motor-71-2-1-ratio-24mm-length-8mm-rex-shaft-84-rpm-3-3-5v-encoder/
- goBILDA 5203 99.5:1: https://www.gobilda.com/5203-series-yellow-jacket-planetary-gear-motor-99-5-1-ratio-24mm-length-8mm-rex-shaft-60-rpm-3-3-5v-encoder/
- goBILDA Yellow Jacket list (ratios, speeds, stall torques, prices): https://www.gobilda.com/yellow-jacket-planetary-gear-motors/
- goBILDA Hyper Hubs, 16 mm pattern: https://www.gobilda.com/hyper-hubs-16mm-pattern/
- RoboClaw 2x30A, 30 A continuous and 60 A peak per channel: https://www.pololu.com/product/3684/specs and
  the Basicmicro data sheet https://www.superdroidrobots.com/docs/roboclaw_datasheet_2x30A.pdf
- SuperDroid 10 in pneumatic wheel and shaft sets: https://www.superdroidrobots.com/store/product=1131 (8 mm bore),
  https://www.superdroidrobots.com/product=1260 (12 mm bore)
- 10 in hand-truck wheels: https://www.tractorsupply.com/tsc/product/pneumatic-wheel-410-350-4-3551979 ,
  https://go.harborfreight.com/coupons/2024/10/182977-30900
- 8 in pneumatic swivel casters: https://www.zoro.com/casterhq-8x25-swivel-pneumatic-caster-4-ply-250-lbs-capacity-air-fi-cb-spc82/i/G8989959/ ,
  https://www.acehardware.com/departments/hardware/cabinet-and-furniture-hardware/casters/5035933
- Motor data and the 25 % rule as used in the repo: `docs/reports/2026-12-02-base-sizing/README.md`
