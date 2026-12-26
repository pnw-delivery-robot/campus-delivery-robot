# The current design: the cart and how it sees

**This is the newest design, and it is not ready to build.** It exists as drawings, sums and simulations. Nothing has been bought,
made, weighed or tried on hardware. As of 25 December 2026 it sits in two open pull requests, so `main` still holds the version before it:

- The cart: [pull request 73](https://github.com/pnw-delivery-robot/campus-delivery-robot/pull/73)
- Seeing and stopping: [pull request 74](https://github.com/pnw-delivery-robot/campus-delivery-robot/pull/74)

![The cart as drawn on 25 December 2026](img/cart_design_2026-12-25.png)

## The cart

Two driven wheels in front, two swivel casters behind, an open aluminium frame and a bucket on top. The two small wheels at the very
front hang 32 mm above the ground. They only touch it when the cart tips forward.

| Part | Current design | On `main` today |
| --- | --- | --- |
| Size | 760 x 554 x 868 mm | 645 x 540 x 851 mm |
| Weight, empty | 21.9 kg by our sums, just under the 22.0 kg limit | 17.0 kg by our sums |
| Cargo | up to 5 kg in a 30 L bucket, no lid | the same |
| Drive wheels | goBILDA Wasteland, 192 mm, solid rubber | 200 mm with air, no product chosen |
| Motors | 2 x goBILDA 5204, 71.2:1 (D-030) | the same |
| Wheel support | two goBILDA bearing blocks per wheel, the outer one inside the hollow wheel, on cut aluminium plates | two bearing blocks per wheel, no product chosen |
| Brakes | a spring brake on each wheel. It clamps when the power is cut | none |
| Casters | 150 mm swivel, 0.36 m behind the drive axle | 150 mm swivel, 0.39 m behind |
| Tipping forward | the two small front wheels, and a foam bumper | nothing |
| Top speed | 0.60 m/s, 0.55 m/s when it drives itself | the same |
| Driving time | about 2.4 hours, because the brakes need power to stay open | about 4.2 hours with the 3D LiDAR |
| Drawings to make it from | cut files, print files and a parts list | none |

The CAD thread is already on the next version: stronger front wheels, other casters, corrected wiring. It is not on GitHub yet, so it is
not described here.

### Why it is not ready to build

- **The motor shaft may bend.** The wheel sits straight on it, and goBILDA does not say which steel it is. If it is soft, a hard sideways skid is too much.
- **The brake's length and grip are assumed.** The whole drive side is drawn around 32 mm.
- **The small front wheels are too weak for a hard shove.** They are rated for 356 N, and a shove can give 550 to 1,000 N for an instant.
- **It fails too often in simulation:** 15.8 % and 11.2 % of hard 12 m tests, and the goal is under 5 %. Lips over 30 mm stop it.
- **The weight is a sum,** partly from guessed parts, and there is almost nothing left under the limit.

The bench tests that settle these, cheapest first, are written down in
[tests.md](https://github.com/pnw-delivery-robot/campus-delivery-robot/blob/cad/sensor-mounts/docs/reports/2026-12-24-cad-sensor-mounts/tests.md).
The strength sums are in [proof.md](https://github.com/pnw-delivery-robot/campus-delivery-robot/blob/cad/sensor-mounts/docs/reports/2026-12-24-cad-sensor-mounts/proof.md),
and the failure tests in [their report](https://github.com/pnw-delivery-robot/campus-delivery-robot/blob/cad/sensor-mounts/docs/reports/2026-12-25-failure-rate/README.md).

## How it sees and stops

| Sensor | Where | What it is for |
| --- | --- | --- |
| RPLIDAR C1, a flat LiDAR | 0.30 m up at the front | legs, bins, posts and walls, over the front 230 degrees |
| Unitree L2, a 3D LiDAR | 0.80 m up on the front post, looking down | benches, tables and other things the flat one misses |
| 2 x VL53L1X, short-range sensors | front corners, 0.25 m up | curbs and drops |
| OAK-D Lite camera | 0.445 m up on the same post | saying what a thing is. This part has never run |

Every command to the motors goes through one program, the safety monitor. It can slow or stop the cart. The camera can never cancel a
stop. What pull request 74 changes:

| Situation | On `main` today | With pull request 74 |
| --- | --- | --- |
| A sensor or the commands go silent | The cart can keep its last speed | It stops within 0.3 to 0.5 s |
| Already very close to a curb | The sensors can read the lower ground as flat | It sees the drop, and only lets the cart back away |
| Someone walks in from the side | Only what is already ahead counts | It stops if they would meet within 1.8 s. This needs wheel speeds, which nothing sends yet |

**What is proven:** 110 code tests pass, and simulated runs went better (6 of 200 curb runs drove off the edge before, none after).
**What is not:** it has never run on the real software or on hardware, and it still stops for nothing about 75 times per 100 m.
Nothing looks behind the cart. The details are in
[its README](https://github.com/pnw-delivery-robot/campus-delivery-robot/blob/feat/stop-on-silence/cart_perception/README.md).

## Where the details are

`main`'s version, with wiring, software and risks: [design-v2.md](design-v2.md). When the two pull requests merge, the "on `main` today"
columns here go away.
