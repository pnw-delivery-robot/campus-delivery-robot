# Mechanical + mechatronics, round 3: lips and tipping

**Verdict.** Cart changes alone do not reach 5 %. One change clearly pays: two small anti-tip wheels ahead of the drive axle cut dangerous trips from 4.7 to 1.7 % (simulator 1) and 3.7 to 2.0 % (simulator 2). Failed trips stay at 16 % and 10 %; bigger casters and a rocking beam change lip jams by less than the noise. Simulation only.

## 1. Is the lip physics right?
**Hand model** (`hand_lip.py`). A 150 mm caster on an edge needs a push of 0.93 x its load at 20 mm, 1.33 x at 30 mm. Skewed, one caster climbs alone and on a stiff frame carries both casters' 90 N, so the far drive wheel must give 69 N (20 mm) to 99 N (30 mm) against 36 to 50 N of grip. From rest it stops at 10 to 15 mm skewed. At 0.55 m/s the cart's 3.6 J (0.8 J lost at the edge, 1.8 J to lift) carries it over 20 to 25 mm.

**Simulator 1** (`lipA.py`, clean carts, controller_b) says the same. Tallest lip passed, mm:

| Grip, speed | Square | 15 deg | 30 deg |
|---|---|---|---|
| 0.5, 0.55 m/s | 25 | 25-30 | 15-20 |
| 0.7, 0.55 | 25-30 | 30 | 25 |
| 0.7, 0.30 | 20-25 | 20-25 | 15-20 |

Tyre shape, time step and contact stiffness move it by at most one 5 mm step. **Simulator 1 is right; the jam is physics, not a contact artefact.** Drake: the referee's runs agreed; not re-run.

**Simulator 2** now has a fitted caster law (`simB.py`, `FIX["fit"]`): tallest lip = (19 + 30 (grip - 0.5) + 24 (speed - 0.3) - 0.4 (skew - 15)) x radius / 75. It is one step too strict in about 8 of 36 cells; baseline stuck rose 3 to 8 of 300 (simulator 1: 14, which includes drive wheels stalling at the lip). Radius scaling is assumed.

## 2. Changes explored (limit 22.0 kg, now 21.20; prices assumed)
| Change | kg | $ | Result | Breaks |
|---|---|---|---|---|
| Anti-tip wheels 22 mm up | +0.22 | 30 | caught lips over 22 mm, 3 trips in 200 | rejected |
| Same, x 0.120, 32 mm up (Q1) | +0.22 | 30 | forward push held 47 to 57 N at 0.7 m; tips 10 to 8 | nothing |
| **Same on arms, x 0.200 (Q5)** | +0.30 | 40 | 92 N; tips 10 to 3 and 11 to 5 | length 0.680 to 0.760, bumper |
| Rocking beam | +0.45 | 40 | stuck 7 to 4, tips 8 to 10 of 200 | side push 62 to 54 N |
| 200 mm wheelchair casters | 0 | 60 | stuck 4.9 % against 4.7 % | pins to 0.130, mount higher |

Not simulated: sprung casters, wider tyres, battery moved, lips backwards. Pneumatic 200 mm casters weigh about 3 kg more: over the limit.

## 3. Paired trips, controller_b, seeds 60000-60299, 300 each
Per cent ok / asked for help / failed / dangerous.

| Package | Simulator 1 | Simulator 2 (fitted lips) |
|---|---|---|
| As drawn | 73.7 / 5.3 / 16.3 / 4.7 | 79.3 / 7.0 / 10.0 / 3.7 |
| Q1 | 76.0 / 4.3 / 15.3 / 4.3 | 80.3 / 6.0 / 10.7 / 3.0 |
| **Q5** | 76.3 / 6.0 / 16.0 / **1.7** | 81.7 / 6.3 / 10.0 / **2.0** |
| Q6 = Q5 + beam + 200 mm | 76.0 / 4.0 / 15.3 / 4.7 | 83.7 / 3.7 / 9.0 / 3.7 |

Causes of 300 (as drawn, Q5, Q6). Simulator 1: off path 28, 24, 26; stuck 14, 18, 9; tipped 10, 3, 8. Simulator 2: off path 21, 20, 19; stuck 8, 8, 4; tipped 11, 5, 7.
Same trip, Q5 against as drawn: 18 rescued, 8 newly failed (simulator 1); 7 and 2 (simulator 2). Q6: 19 and 16 in both. Any small change flips about one trip in six, so under 3 points is noise.
Size 2, simulator 1 only, 150 trips: as drawn 52.0 failed, 14.7 dangerous; Q5 59.3 and 7.3.

## 4. Recommendation: Q5
- Two free wheels, 50 mm across, 20 mm wide, fixed axle, no swivel: axle at **x +0.200, y +-0.170, z 0.057**. 32 mm of air: a 30 mm lip passes with 2 mm spare; they touch at 9 deg nose-down.
- Arms of 6.35 mm 6061 from the front lower rail (x 0.130, z 0.185), each good for the whole cart, about 420 N.
- Footprint front 0.145 to 0.225. **Proposal:** envelope length 0.680 to 0.760 m. Inside 0.680, Q1 gives a quarter to half of the gain.
- Casters stay 150 mm, shimmed to 0.5 mm. No beam: it trades lip jams for sideways tips.
- Left over: sideways and backward tips (four in ten); lips, which need speed and a square approach from steering.
- Costs: 21.50 kg; the arms meet an ankle first, so the foam moves onto them; at the foot of a 12 % ramp 8 mm stays under the wheels.

**A real test must confirm:** boards of 20 and 25 mm, square and 25 deg off, at 0.3 and 0.55 m/s, dry and wet; a luggage scale pulling the mast forwards, 47 N without and 92 N with the wheels; a 30 mm board and the steepest ramp foot pass under them; one caster's weight.

## Limits
Four of my processes ran for a few minutes instead of two. Simulator 2's anti-tip wheels are a moved tipping edge. Product pages found, not read.

Sources: [wheelchair caster](https://www.zoro.com/carman-karman-c81b-716-8-x-1-x-04-in-front-caster-with-bearing-black-c81b-716/i/G804139965), [pneumatic caster](https://zoro.com/albion-8-x-2-rubber-pneumatic-swivel-caster-no-brake-loads-up-to-210-lb-16sf08227s/i/G700719728), [anti-tipper](https://www.zoro.com/two-ten-innovations-safe-t-mate-wheelchair-front-anti-tipper-device-pr-sm-011/i/G206629361/), [sprung casters](https://www.mcmaster.com/products/casters/application~shock-absorbing/). Files: `me3/`.
