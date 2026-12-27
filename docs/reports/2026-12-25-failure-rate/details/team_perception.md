# People, obstacles and position from the lidars (perception team, 24 Dec 2026)

**Simulation only. Nothing here was measured on a real cart or a real sensor.** The stop decisions come from the repo's own code. People, sensor faults and the mix of encounters are made up, and people never look or dodge.

## Verdict
As written, the cart is not ready near people or kerbs: it touched something while moving in 10.8 % of 2,800 random encounters, can drive off a kerb it already stopped at, and stops for nothing about 30 to 40 times per 100 m in our noisy sensor mix. Small code changes cut this to 6.0 % on fresh trips, kerb falls to none seen, false stops to 5 to 7. The lidars can give a position on two thirds of the route, not on open lawn.

## 1. People and obstacles
800 fresh encounters, the same ones before and after the changes:

| | Before | After |
| --- | --- | --- |
| **Cart moving when it touched** | **84 (10.5 %)** | **48 (6.0 %)** |
| of these, cart's part above 0.25 m/s | 45 | 22 |
| Not counted above: they walked into a cart that stood or crept | 118 | 121 |
| Person walking across | 15 of 163 | 5 of 163 |
| Stepping out from behind something | 14 of 106 | 5 of 106 |
| Child or dog | 20 of 177 | 13 of 177 |
| Bicycle crossing | 20 of 56 | 17 of 56 |
| Kerb drop | 3 of 37 | 0 of 37 |
| Turning on the spot | 22 of 87 | 14 of 87 |

44 were cured, 8 are new. An earlier version ran on 2,000 other encounters (10.9 % to 6.2 %) but made kerbs worse (2 to 9 of 102), which led to finding 1.

False stops per 100 m of clear path (10 runs each): empty lawn 42 to 4.6; people passing beside 29 to 7.0.

### Findings, worst first
1. **Unsafe: drives off a kerb.** If the cart stands with the edge less than about 0.5 m ahead, both spots of a curb sensor see the lower ground. That looks flat, so the code says "ok" and drives on. Fix: also check the height of the near spot (8 cm). 6 of 75 falls became 0 of 75. File: `curb_detector_v2.py`.
2. **Unsafe: looks only straight ahead.** Nobody walking in from the side counts until inside the cart's width plus 15 cm. Fix: use the tracker's speeds to look 2.2 s ahead, along the curve asked for.
3. **Unsafe, slow: blind behind.** The rear corner swings 0.6 m round the axle at up to 0.24 m/s. Software cannot see there. Ideal rear sensing to 1.3 m cut contacts from 11 to 4 of 66. Until then, a person watches every turn on the spot.
4. **Stops the cart: empty lawn looks like a dead lidar.** Fewer than 10 returns means "no data". Fix: read the full circle and count the cart's own frame as the sign of life.
5. **Stops the cart: ground noise looks like an obstacle.** From about 2.6 cm of 3D lidar noise. Raising the height limit from 8 to 10 cm removed it in the 5 runs tried. Cost: things 8 to 10 cm high are no longer seen.
6. **Late data counts as fresh.** Age is taken from arrival, not from measurement. Fix: subtract the distance driven since.
7. **At an edge the cart may still turn** a wheel over it. Fix: no turning at a drop.

What code cannot cure: at 0.55 m/s the cart needs 0.7 to 1.1 s to stand still. Someone stepping out 1 m away, or a bicycle, is faster. Slowing at blind corners is the next thing to try.

`safety_monitor_v2.py` is a trial: its time stamps and position input must be adapted to ROS. The curb patch fits as it is; 64 of 65 tests pass, the last fails without the patch too (it needs the whole repo).

## 2. Position from the lidars
![Route coloured by position accuracy](team_perception/route_lidar_accuracy.png)

| | Fix available | Along, 68 % | Across, 68 % | Path with rarely a fix |
| --- | --- | --- | --- | --- |
| Both lidars, map recorded on the path | 57 % | 0.18 m | 0.12 m | 26 % along, 30 % across |
| Small lidar alone, same map | about 10 % | 0.13 m | 0.12 m | 83 to 86 % |
| Both, our campus drawing as the map | 55 % | 0.41 m | 0.37 m | 24 to 26 % |

- The longest gap is 35 m of open lawn (110 to 145 m). On the last 30 m the hall ahead gives distance but not sideways position.
- About 1 fix in 25 (along) is more than 0.5 m wrong, and the matcher does not know it. The filter must compare each fix with wheels and gyro.
- **No such software exists yet.**
- Model for the steering teams: `lidar_position.yaml`.

## 3. Only a real test can settle
Lidar noise and lost data in sun; curb sensors on dark asphalt; dark clothes and glass; a cardboard person pushed across the path; a real kerb at several angles.

## 4. Assumed by us
Encounter mix; data 0.05 to 0.5 s late; 0.12 to 0.35 s from decision to wheels; 3D lidar noise 1 to 4 cm; 0.5 to 2 % lost curb readings; 5 cm error in a recorded map; lidar range by surface, 15 to 25 m (large) and 6 to 10 m (small). Speeds, braking and sensor positions come from `params/cart.yaml`.
