# How we test, and what a simulation can tell us

**No test has been run on a real cart, because no cart is built.** Everything that passes today passed on a computer. This page says
which of those tests get repeated on real parts, how, and with what pass line, and which ones never will.

The words for how sure we are (idea, calculated, simulated, bench, real) are in [how the robot works](how-it-works.md#how-sure-are-we).

## Do the simulation tests become real tests?

**Some of them, about a dozen.** The simulator runs hundreds of cheap tests to find the few that matter, and those few are repeated by hand
on real parts. A pass in simulation never counts as a pass in real life. Closing that gap is what engineers call *sim-to-real*.

It works in both directions. A real test gives a number, such as how hard the brakes grip. That number goes into
[`params/cart.yaml`](../params/cart.yaml), the simulation runs again, and the next real test starts from a better guess
(*system identification*, or *calibration* when it is the campus that gets measured).

### These carry over

"Paper" is a sum or a drawing. The full instructions for the numbered tests are in
[tests.md](reports/2026-12-24-cad-sensor-mounts/tests.md), those with an S or a W in
[wiring.md, section 9](reports/2026-12-24-whole-cart-check/details/wiring.md). None has been done.

| Question | On the computer today | The real test | Pass line |
| --- | --- | --- | --- |
| Does the brake hold a wheel? | paper: 2.0 times what a loaded cart needs on a 1:12 ramp | test 0a: both brakes, a wheel and a luggage scale | no slip under a 2.1 kg pull at the tyre, dry and wet |
| Does the motor's shaft bend? | paper only | test 0: pull the wheel sideways, 11 then 22 kg | the rim wobbles less than 0.2 mm more than before |
| Does it stop when the computer hangs? | code tests with a pretend motor controller | test 13 and W 7b, wheels in the air: freeze the Pi's program, then pull its pulse wire | motors stop within 0.5 s, brakes clamp within 1.7 s, and it stays stopped |
| Does it stop when the motor controller's cable falls out? | code tests with a pretend motor controller | W 7, wheels in the air: unplug the serial link while driving slowly | stops within 0.5 s |
| Does the stop button stop it on a ramp, and hold it? | simulated in the two failure simulators, and paper | test 13: a 1:12 ramp, with a rope on the cart | from 0.6 m/s it stops within 0.35 m, then moves under 5 mm in 10 minutes |
| How hard a shove tips it? | paper: pulled forward at the mast, the casters lift at 35 N, and it goes over the front wheels at 82 N. Simulated: from the side, a steady 60 to 85 N (6 to 9 kg) at the box's rim tips it | test 14, forward only: a luggage scale on the mast, brakes on | within 20 % of 35 and 82 N |
| Does it get over a lip? | simulated: up to 20 mm when rolling, 15 mm from a stand | test 15: a 20 mm board, at 0.3 and 0.55 m/s, square and at 25 degrees | at 0.55 m/s it gets over every time. At 0.3 m/s it may stop: write down which runs did |
| Do the curb sensors see a curb? | simulated in Gazebo: 4 of 4 stops | test 7: roll it to a real curb by hand | steady within 18 mm on the flat, and a clear jump before the wheels reach the edge |
| Does a dead gamepad stop it? | code tests with a pretend gamepad | the checks at the end of [driving by hand](drive-by-hand.md#must-be-tried-on-real-hardware-before-anyone-relies-on-this) | as written there |
| Does it see a bench or a table? | simulated in Gazebo with a perfect sensor: 14 of 14 kinds | a plank at seat height, in sun and at night ([roadmap](roadmap.md), gate 2) | it stops. **No distance written yet** |
| Does it stop when a sensor goes silent? | code tests: told to stop within 0.3 to 0.55 s | unplug each sensor in turn, wheels in the air | **not written yet** |
| Does it know where it is? | simulated with a made-up lidar, wheels and GPS: within 0.5 m in 45 of 47 runs | record one drive along the route with the 3D LiDAR and a GPS receiver, then run the position program on the recording | **not written yet** |
| Does it drive the whole route? | simulated in Unity, empty campus, told its true position; and 2 of 2 times with Nav2 finding its own position in a light simulator. With everything that can go wrong, 32 of 100 in [the trip exam](reports/2026-12-30-trip-exam/README.md) | SULB to Calumet Hall with a person beside it (gate 5) | ten runs in a row without a touch |

### These need a measurement, not a test

Two guesses decide most simulated failures. Measuring them does more than any new simulation.

| What | We assume | How to measure it |
| --- | --- | --- |
| Lips in the concrete on the route | their heights are guessed from published surveys of other sidewalks | two people, a ruler and about an hour: [the sheet](reports/2026-12-25-failure-rate/lip_survey_sheet.md) |
| How long GPS drops out | 10 seconds at a time | walk the route with the cart's own receiver and write down when the fix is lost. The receiver is not bought |

Once it rolls, five more numbers go straight into the simulator, each with a pass line: motor strength, weight and balance, drag and grip,
delay, and driving straight ([the list](reports/2026-12-24-whole-cart-check/README.md#measure-these-first)).

### These do not carry over

| Simulation test | Why it stays on the computer |
| --- | --- |
| Hundreds of slightly broken carts, and the 15.8 % and 11.2 % failure rates | Nobody can build 400 broken carts. The rates compare two designs with each other. They do not predict how often the real cart fails |
| Hard shoves until the cart falls | Too dangerous near people. Test 14 measures the same thing slowly, with a scale and someone holding the mast |
| How grass slows the cart | The numbers were chosen, not measured. The real cart should not be on grass |
| Crowds in a class change | The people are invented. Real people get counted, not simulated |
| Anything about the LiDARs, curb sensors or position in Unity | Unity has none of these sensors yet |
| Every percentage | A percentage from a simulator is never quoted as the real cart's |

### In what order

1. **Loose parts on a table:** tests 0a, 0, 1, 2, 2b and 9, before the big orders.
2. **The stop circuit on a small power supply:** stages S0 to S8. The battery comes last.
3. **Wheels in the air:** cables, hanging computer, silent sensors, gamepad.
4. **On the floor with a rope:** the stop button on the flat, then on the ramp.
5. **A board, then a curb,** at walking pace with one person ready to catch it.
6. **The route,** with a person beside it and a hand on the stop.

A step starts only when the one before it passes. If a real result disagrees with the simulator, the simulator is wrong: fix its number and
run it again.

## Our simulators, and what each is for

| Simulator | What it is good for | What it cannot say |
| --- | --- | --- |
| **Unity**, the simulator of record (D-022) | the campus at 1:1: the route, curbs, ramps, grass, braking | anything about sensors. Slow lips and hard tipping still fail their own tests |
| **MuJoCo and our own top view** | the failure tests, in both, so that one simulator's mistake shows; the tipping study of 30 December used MuJoCo only | the frozen test's versions are not in this repo, and their steering is not the cart's own software |
| **A light simulator for [`cart_navigation`](../cart_navigation/README.md)** | the real Nav2, safety monitor and position program, with a made-up lidar, wheels, GPS and people | anything about a real LiDAR or real GPS. It is not in this repo |
| **The trip exam's own simulator** ([`exam/`](../exam/README.md)) | the whole trip in real time with the cart's real programs: slab edges, shoves, GPS gaps and lies, moved cars, people | how often those things happen here: every number of them is a guess |
| **SUMO** | people walking between classes | how many people there really are |
| **Gazebo**, finished in December | history. For seeing and stopping it is still the only evidence | nothing about Unity |

## How we keep a test honest

| In plain words | What to look up | Where it is done | Its weak spot |
| --- | --- | --- | --- |
| Write the pass line before the run | pre-registration | [the ideas template](ideas/TEMPLATE.md) | the oldest ideas had none |
| Freeze the test, and keep some trips back that nobody tuned on | held-out test set | [the frozen test](reports/2026-12-25-failure-rate/details/TEST_V1.md) | one frozen test only. It did show that an earlier 5.5 % failure rate was wrong |
| Compare two designs on the same trips | paired comparison | [the failure tests](reports/2026-12-25-failure-rate/README.md) | the steering it compares exists only in the simulators |
| Try many slightly broken carts instead of one perfect one | domain randomization | [the ranges](reports/2026-12-25-failure-rate/inputs/ranges_v3.yaml) | the ranges that matter most are guesses, and it has never run in Unity |
| Fixed situations: a curb, a ramp, the route | scenario tests | [the Unity cart tests](unity/python-bridge.md#the-cart-in-play-mode-tests) | they run by hand on a Mac, not in CI |
| Run the cart's own code against pretend sensors | software-in-the-loop | [`teleop_mux_check.py`](../tests/teleop_mux_check.py), [`test_silence.py`](../cart_perception/test/test_silence.py) | in this repo: stopping, gamepad, motors, wheel sensors, GPS, tilt and curb sensors, and the whole trip in [`exam/`](../exam/README.md). We wrote the pretend parts ourselves, so a data sheet that we read wrongly passes too |
| Someone who did not build it tries to break it | red teaming | [what they found](reports/2026-12-25-failure-rate/details/red.md) | so far AI agents only, no teammate |
| Whoever builds a change does not approve it | independent review | [the goal](GOAL.md) | GitHub does not enforce it |
| List how each part can fail | FMEA | [failure list](reports/2026-12-24-whole-cart-check/details/failures.md), [wiring faults](reports/2026-12-24-whole-cart-check/details/wiring.md) | from 24 December, and several rows are out of date |

Two methods are worth adding when there are parts: measuring one motor, wheel and brake and putting the numbers in the simulator, and
running the real Pi and motor controller against a pretend world (*hardware-in-the-loop*). The second also shows whether a Pi 5 is fast
enough.

## We test, we do not train

Disney's walking robots learned to move in simulation (*reinforcement learning*), with friction, weight and pushes changed at random
so that the skill survives the real world. **Our cart's driving is not trained.** We run the same rules on many broken carts to see where
they fail. That finds problems, but it does not fix anything by itself.

What is worth copying is that Disney [measured single motors on a bench first](https://arxiv.org/html/2501.05204v1) and used those
numbers in its simulator. We have measured none yet.

## Testing the AI

The AI that helps a stuck cart is tested in simulation only, and it is not in this repo. An AI is scored on fixed cases next to a plain
script, because the script may do as well: when Claude was asked why the cart had stopped, [both got 24 of 24](ideas/2026-12-25-ros-mcp.md).
If simple rules choose as well as the AI, the cart does not need the AI.

## Which check to run after a change

[`CLAUDE.md`, section 6](../CLAUDE.md) lists the check for each kind of change. CI runs most of them on every pull request.
