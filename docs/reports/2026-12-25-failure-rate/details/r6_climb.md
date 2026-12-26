# r6: which change gets the cart over 25-45 mm lips? Simulation and hand sums only.

**Verdict.** No passive tweak does it. Driving all four wheels does, if one axle can rock. On dev route stretches that cart passes 29 of 30 lips of 30 mm and over; today's passes 14. Cost: 2 kg over the 22 kg limit, about $370, a redrawn base, slower corners.

## 1. By hand (`hand.py`; grip 0.5)
- On an edge a pushed wheel needs load x tan(phi), cos(phi) = 1 - lip / radius; a driven wheel needs load x tan(phi - 27 deg).
- With two driven wheels nothing pushes the drive axle: from rest it stops at 10 mm, whatever the casters. Only speed carries it further.
- Four driven wheels from rest: 38 mm (69 at grip 0.75), 28 on a 1:12 ramp.
- Anti-tip wheels at a 45 mm lip lift the drive wheels 8 mm: 1.3 J needed, 1.1 J on hand at 0.3 m/s.

## 2. Simulator 1, own rig on the frozen contact and motor numbers (`rig.py`, 6 A)
Clean: 120 cells (25-45 mm; skew 0, 15, 30 deg; flat, 1:12; grip 0.75, 0.5; 0.3, 0.6 m/s). Flawed: 4 carts, 128 runs.

| Concept | kg | Clean ok | Flawed ok | Tallest lip, grip 0.5, 0.3 m/s |
|---|---|---|---|---|
| Today (S30) | 21.93 | 36 | 24 | under 25 |
| a. Anti-tip wheels off / 47 mm up / 100 mm / ramp skid | 21.2-22.2 | 37 / 36 / 38 / 30 | | under 25 |
| a. 200 mm casters | 22.0 | 44 | | under 25 |
| a. 250 mm soft casters (real ones: 3.6 kg each) | 27+ | 55 | 30 | under 25 |
| b. Four driven, four motors, stiff frame | 23.6 | 87 | | 45 square, 25 skewed |
| **b. Same, rear axle rocks** | **24.0** | **118** | **121** | **45; ramp 35-45** |
| f. Four driven, two motors + belts, rocking | 22.7 | 112 | 104 | 40-45; ramp 30-45 |
| c. Six wheels, rocker, middle drive | 23.4 | 60 | | 30 square |
| d. Rear drive, 200 mm casters or omni wheels leading | 22.0-22.4 | 64, 51 | 47 | under 25 |
| e. Mid drive, sprung casters both ends | 22.6 | 75 | 59 | 25-30 |

- **The anti-tip wheels are not today's blocker**: removing them changes one cell of 120. A skid is worse: it lifts the drive wheels.
- b at 50, 60, 70 mm: 14, 9, 7 of 16 cells.

## 3. Whole-route test B, simulator 1, dev trips 800000-800059, controller r5 (`tb6.py`)
Every stretch with a lip of 20 mm or more, plus the corners of every third trip, paired. 250 mm casters (63 stretches): 43 against 47.

| Cart | Lip stretches ok | Cured / new | Corners ok |
|---|---|---|---|
| Today | 89 of 111 | | 95 of 95 |
| **Four driven, four motors, rocking axle** | **107 of 111** | 21 / 3 (p 0.0003) | **81 of 95** (14 too slow) |
| 200 mm casters, anti-tip 47 mm up (107 stretches) | 80 against 85 | 1 / 6 (p 0.13) | 95 of 95 |

Today / four driven: 20-25 mm 58 / 56 of 59; 25-30 mm 17 / 22 of 22; 30-35 mm 10 / 13 of 13; 35-45 mm 4 / 10 of 11; over 45 mm 0 / 6 of 6.
Trips with every sampled stretch ok: 28 against 36 of 46 (14 cured, 6 new).

## 4. What the four-wheel cart costs
- **Turning.** Torque is in hand (peak 5.8 A at grip 0.9), but it turns at half the rate asked (0.20 of 0.40 rad/s): the tyres scrub, and the controller was not retuned. Two motors + belts do not turn at grip 0.9: rejected.
- **Tip.** Wheelbase 0.40 m: 78 N at 0.6 m fore and aft (today 143 and 104), about 100 N sideways (82-86).
- **Mass and money.** 24.0-24.4 kg. Two motors $57 each, two wheels $40 each, two brakes $33 each, a second RoboClaw (price not read), plates: about $370.
- **Redraw.** Rails, four drive plates, pivot, deck, battery and sensor positions. About 0.62 m long.
- **Brakes.** Four hold 84 N against 42 N.
- **Driving time.** About +29 W: 2.4 h to about 1.8 h. Four motors need about 4.5 A each to stay under 30 A: not simulated.

## 5. Recommendation
- **Cheap change now: no hardware.** Keep S30 and its anti-tip wheels; buy no bigger casters. Survey, then wedge or avoid every lip over 25 mm. Cross known lips square at 0.6 m/s: worth 10 mm clean.
- **Bigger redesign if the survey shows a lip over X = 30 mm that cannot be wedged or avoided:** four driven wheels, four of the locked motor, one axle or side rocking. More motors and more than 22 kg are proposals for the team.

## What could be wrong
- Corner failures may be tuning; scrub rests on a simple friction law.
- Stiff tyres, square lips: rounded real lips help every cart.
- The rig's flaws are my own draw; in test B the rear motors copy the front duty.
- Masses are catalogue sums. Over 45 mm: six stretches. A smoke run briefly made a third process.

Sources: [motor](https://www.gobilda.com/5204-series-yellow-jacket-planetary-gear-motor-71-2-1-ratio-80mm-length-8mm-rex-shaft-84-rpm-3-3-5v-encoder/), [wheel](https://gobilda.com/wasteland-wheel-192mm-diameter-72mm-width), [10 in caster](https://www.globalindustrial.com/p/10-swivel-caster-flat-free), [RoboClaw](https://www.basicmicro.com/RoboClaw-2x15A-Motor-Controller_p_10.html) (not read). Files: `r6_climb/`.
