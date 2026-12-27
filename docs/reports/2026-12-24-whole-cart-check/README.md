# Will the cart really move, and stop? The whole-cart check

> **Later (25 Dec):** the 5.5 % below does not hold. The two simulators had different trips; on the same trips more fail. See [the failure-rate report](../2026-12-25-failure-rate/README.md).

**Yes, on paper it drives, turns and climbs. It is not ready to build, and it does not yet stay still on a ramp when you press the E-stop.**

Everything here is **simulation or hand calculation. Nothing has been built, bought or tested.** Asked for by Jih on 24 Dec 2026: check the numbers with several tools, and
use the idea Disney uses for its robots: put small mistakes into the simulator on purpose, because a real cart is never perfect.

## What was done

1. Seven separate reviews of the cart as drawn: numbers, two physics simulators, strength, building, failures, sources ([details](details/)).
2. The cart was changed.
3. The old and the new cart drove the same random trips, about 14,000 runs. In every run the cart itself had something wrong: a weak motor, one caster too high, a late message, a bad GPS spell,
   wind, one slippery wheel ([24 kinds](sims/imperfections.yaml)). MuJoCo, a top-view model and Drake were used by two agents who did not see each other's work.
4. The final version drove 493 new trips it had never seen.

## How it did

![How much imperfection it can take](fig_size_sweep.png)

| Trips that failed | First drawing | After the changes | Plus level casters and ignoring bad GPS | Plus rules: no strong wind, leaves, snow |
| --- | --- | --- | --- | --- |
| MuJoCo, all 24 kinds at the size we expect | 84 % | 20 % | 9 % | 5.5 % |
| Second check, harsher mix | 98 % | 40 % | not run | 25 % without storms and wet leaves |

In MuJoCo's last check none of the failures was the cart tipping, running away or missing a commanded stop: it left its line by more than 0.5 m or stood still. The second check saw tipping in about 3 % of the
fixed cart's runs and rolling away in 3 %, with harder pushes and gusts. **These percentages belong to our made-up mix of trouble, 51 of 71 ranges are guesses. They show what matters, not how often a real trip will fail.**

## Problems, worst first

| # | Problem | How we know | State |
| --- | --- | --- | --- |
| 1 | **E-stop on a ramp.** With the power cut, nothing brakes: 3.6 m in 5 s on 1:12 | both simulators and by hand | Relays that join the motor leads through a resistor slow it to 8 to 15 cm/s but **do not hold it** ([wiring draft](wiring.png)). Holding needs a brake that locks without power ([proposal](details/brake.md)). It is **now drawn on both wheels** ([picture](../2026-12-24-cad-sensor-mounts/drive_side.png)) and on paper holds a loaded cart on 1:12 with 1.86 times what is needed (27.51 kg since D-032; the aim was 2), power off. If the brakes lose their 24 V the motors stop too. Since the fourth round the drawing also has a relay that clamps the brakes when the Raspberry Pi hangs, and a sensor for each brake coil ([wiring](details/wiring.md), section 12); the program for them is written but not connected ([`cart_base/`](../../../cart_base/README.md)). Not bought, not tested, its length is a guess: **open until tests 0a and 13 pass** |
| 2 | **It drove on when blind.** No command or no sensor data did not mean stop | read in the code, reproduced | fixed in software, in its own pull request; the motor driver still needs its own timeout |
| 3 | **No room to steer.** At 0.77 m/s the motors were already at their limit | both simulators | fixed: 0.55 m/s, 0.60 at most |
| 4 | **Ice, packed snow, wet leaves**: no grip | simulation | rule: do not drive |
| 5 | **The motor's shaft may bend** in a hard sideways skid; its steel is unpublished | by hand and FEA | test 0 before buying the second side |
| 6 | **One caster too high** lifts a drive wheel: 28 % failed at 3 mm or more, 8 % under 1.5 mm | simulation | rock test and washers, now in the build guide |
| 7 | **GPS without a fix** pulls it off the path: 58 % of those trips failed, 14 % of the rest | simulation | open: ignore positions that are not fixed, drive slowly by wheels and gyro |
| 8 | **A push at the top**: 34 to 79 N (3 to 8 kg) held at the mast tips it | by hand | cargo low and to the rear; do not lean on the mast |
| 9 | **A lip from standstill**: one caster at 20 mm with 5 kg at the rear is stuck in Drake (0 of 24); rolling at 0.3 m/s it passes (95 of 96) | simulators disagree with the hand sum | measure the route's lips; test with a 20 mm board |
| 10 | **Heat**: a closed lid is about 29 K above the air | by hand | lid has slots and a fan hole (draft) |
| 11 | **Battery nearly empty** plus friction: stuck | simulation | stop driving below about 11.5 V under load (chosen) |
| 12 | Purdue's approval, route survey, a rear light for Indiana's law at night | read | open |

Also fixed in the drawing: battery straps that missed the battery, a lid that could not come off, a rear mast with unproven brackets (factor 0.9 to 1.3, now 4.0), an assembly step that was impossible, missing screws and washers.

## What Disney really does

Checked in [their paper](https://arxiv.org/pdf/2501.05204): they first **measure** their motors on a bench, then vary gear play, joint offsets, noise and shoves around those measurements. Their robot learns from it. Ours does not learn, so for us it is an
exam for the drawing and the controller. The lesson that carries over: measure real parts, put the numbers in, run again.

## Measure these first

1. **Motor torque per amp**: arm on the wheel hub pressing a scale, 2, 4 and 6 A. Pass: 5.0 N·m at 6 A, both motors within 10 %.
2. **Weight and balance**: a scale under each wheel. Pass: 23 kg or less empty (D-032), balance point 0.115 m behind the axle on paper: write down the real one and put it in the params, the tipping sums hang on it.
3. **Drag and grip**: pull it with a luggage scale, dry and wet. Pass: rolls at 2.5 kg or less, grips at 0.45 of its front weight or more.
4. **Delay**: film a light and the wheel at 240 pictures a second. Pass: 0.12 s from command to wheel.
5. **Straight line**: 10 m, then a 4 m square. Pass after correction: 0.10 m off.

Then tests 0 to 13 in [tests.md](../2026-12-24-cad-sensor-mounts/tests.md). The numbers go into `sims/imperfections.yaml`.

Before spending or driving: [parts and cost](details/parts_and_cost.md), [permission and law](details/approval.md), [weather card](details/weather_card.md).

## Limits

- The two simulators share guesses, so agreeing does not prove them right. Tyre softness is unknown and nearly doubled the failures when changed.
- Not simulated: people and obstacles, sensors seeing things, reversing, motor heat, a shaped kerb ramp.
- Unity's lip test asks for 0.85 m/s; the cart is now limited to 0.60, so those cells no longer test what they say. Not run here.
- The scripts in `sims/` are what the agents ran, kept for repeating, not polished; file paths inside need changing.
