# Mechanical + mechatronics, round 4: weight onto the drive wheels

**Verdict.** Goal NOT met. Frame 30 mm forward on the drive axle plus round 3's anti-tip wheels (S30): failed + dangerous 25.0 to 17.9 % (simulator 1) and 19.4 to 13.1 % (simulator 2) on 800 paired trips, no more tips than Q5. 60 mm tips more. Hard pushes dominate what is left. Simulation only.

## 1. Hand map (`hand4.py`; 2.5 kg cargo, grip 0.6, pushes at 0.6 m)
| Frame forward, mm | 0 | 30 | 60 | 90 |
|---|---|---|---|---|
| Load per caster, N | 44.6 | 39.7 | 34.1 | 27.5 |
| 25 mm skewed lip from rest, far drive wheel needs / has, N | 82 / 44 | 73 / 47 | 63 / 50 | 50 / 54 |
| Forward tip push without / with anti-tip wheels, N | 64 / 142 | 53 / 143 | 42 / 144 | 31 / 145 |
| Braking that lifts the casters, level / 1:12 down with 5 kg forward, m/s2 (limit 2.2) | 5.7 / 3.7 | 4.7 / 2.8 | 3.7 / 1.9 | 2.8 / 0.9 |

Backward (104 N) and sideways (82 to 86 N) tips do not move. Past 30 mm, normal braking downhill puts the nose on the anti-tip wheels.
Clean carts in simulator 1 (`lip4.py`): 60 mm gains one 5 mm step on skewed lips, two on an 8 % climb, and loses up to one on square lips: standing-still sums overstate the gain.

## 2. Simulator 2's lip law
Tallest lip's tan(phi) now scales with ((drive load - weight down the slope / grip) / caster load, relative to as drawn) ^ 0.5; exponent 1 gave two to three times simulator 1's response. Not ok of 400 with the law off / 0.5 / 1: as drawn 66 / 68 / 80; S30 44 / 44 / 48.

## 3. Screen, 200 paired trips (seeds 100000-100199, controller_c)
Failed + dangerous, simulator 1 / 2: as drawn 48 / 35; Q5 41 / 27; S30 34 / 25; S60 38 / 26; S90 36 / 24.
Added to S60, rescued / new in simulator 1, simulator 2:
- 15 % grippier drive tyre (ASSUMED; no such 192 mm product found): 6 / 3, 7 / 0 (p 0.02).
- Sprung casters 8 N/mm: 5 / 3, not modelled.
- Side anti-tip wheels (x -0.330, y +-0.250; by hand 85 to 95 N): 3 / 4, 3 / 0.
- Trail 60 mm: 5 / 4, 3 / 1. 200 mm casters: 3 / 3 in both.

None beats noise in simulator 1.
Hand only: sprung anti-tip wheels absorb 0.3 J of a 7 J pitch: rejected. Caster pins fit only out to 0.165. Skid ahead of a caster: not run.

## 4. Final, 800 paired trips (seeds 100000-100799, controller_c)
Per cent ok / asked for help / failed / dangerous.
| Package | Simulator 1 | Simulator 2 |
|---|---|---|
| As drawn | 74.8 / 0.2 / 19.5 / 5.5 | 80.2 / 0.4 / 13.0 / 6.4 |
| Q5 | 78.0 / 0.6 / 19.0 / 2.4 | 84.1 / 0.5 / 11.2 / 4.1 |
| **S30** | **81.6 / 0.5 / 15.0 / 2.9** | **86.5 / 0.4 / 9.0 / 4.1** |
| S60a (anti-tip axle at +0.200) | 83.2 / 0.4 / 12.8 / 3.6 | 87.5 / 0.4 / 6.5 / 5.6 |

Rescued / new: S30 against as drawn 67 / 10 and 57 / 7; against Q5 46 / 18 and 24 / 6 (all p < 0.01). S60a against S30: 30 / 18 (p 0.11), 24 / 16 (0.27).
Dangerous: S30 against Q5 2 / 6 (p 0.29), 1 / 1. S60a against Q5 2 / 12 (0.01), 2 / 14 (0.004); anti-tip wheels out at y +-0.240 do not cure it (29 to 27 of 800).
Controller_b, as drawn to S30: 52 to 29 of 200 (simulator 1), 63 to 42 of 400 (simulator 2).

## 5. Where S30 still fails (failed + dangerous of trips)
| | Simulator 1 | Simulator 2 |
|---|---|---|
| Lip to 13 mm | 34 of 246 (14 %) | 19 (8 %) |
| 13-20 mm | 63 of 354 (18 %) | 47 (13 %) |
| 20-30 mm | 46 of 200 (23 %) | 39 (20 %) |
| No push | 44 of 416 (11 %) | 37 (9 %) |
| Push under 30 N.m | 7 of 87 (8 %) | 7 (8 %) |
| 30-50 N.m | 25 of 155 (16 %) | 13 (8 %) |
| Over 50 N.m | 67 of 142 (47 %) | 48 (34 %) |
| Climb over 5 % | 65 of 203 (32 %) | 49 (24 %) |
| None of these three | 23 of 368 (6.3 %) | 15 (4.1 %) |

**Measure first:** how often and how hard the cart is really shoved: over 50 N.m is drawn in 18 % of trips and makes 47 % of failures. Then lips on climbs over 5 %. Lip height alone matters least.

## 6. Recommendation: S30 (x from the drive axle)
- Motor plates 30 mm rearward on the frame: frame x -0.440 to +0.160; caster pins x -0.360, y +-0.155; bucket x -0.420 to -0.020; mast x -0.450; battery centre x -0.050.
- Anti-tip wheels as Q5: 50 x 20 mm, axle x +0.230, y +-0.170, z 0.057 (32 mm of air).
- 21.50 kg; footprint -0.475 to +0.255; envelope 0.760 as Q5 proposed.
- Real tests: Q5's list; a stop down the steepest ramp with 5 kg at the bucket's front; scales under each caster (39.7 N).

## Limits
The 800 trips include the 200 screening trips. 60 mm with arms left on the frame: 200 trips only. Fit in CAD not checked. Simulators keep the GPS antenna where it was. Seeds 900000+ untouched.

Sources: [Wasteland wheel](https://gobilda.com/wasteland-wheel-192mm-diameter-72mm-width), [sprung casters](https://www.mcmaster.com/products/casters/application~shock-absorbing/) (page not read).
