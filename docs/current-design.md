# The current design: the cart and how it sees

**This is the newest design, and it is not ready to build.** It exists as drawings, sums, program tests and simulations. Nothing has
been bought, made, weighed or tried on hardware. State of 30 December 2026: redrawn to cost 3,500 USD in all.

![The cart as drawn on 30 December 2026](../cad/renders/cart_iso.png)

## The cart

Two driven wheels in front, two swivel casters behind, an open aluminium frame and a plastic box on top for the cargo. The two small
wheels at the very front hang above the ground and only touch it when the cart tips forward.

| | On paper |
| --- | --- |
| Size | 757 x 554 x 868 mm |
| Price | 3,410 USD of 3,500, with the lab's tools ([shopping list](parts-list.csv)) |
| Weight | 20.6 kg empty, limit 23.0 kg ([D-032](../log/DECISIONS.md)); up to 5 kg of cargo on top of that |
| Drive wheels | goBILDA, 192 mm, rubber on a plastic core, no air |
| Rear casters | 6 in, rubber |
| Motors | 2 x goBILDA 5204 ([D-030](../log/DECISIONS.md)) |
| Stopping | the motors slow it, or the red button cuts their power; then a spring brake clamps each drive wheel |
| Speed | 0.55 m/s when it drives itself, never over 0.60 |
| Driving time | about 1.8 hours on the flat |

**[The cart, explained](cart-explained.md) has the rest:** how it drives, stops and gets its power, why each part was chosen, how sure
we are of each, and what is left before anyone builds it. The numbers come from [`params/cart.yaml`](../params/cart.yaml); if a page
says something else, the params are right.

### Why it is not ready to build

- **Nobody has measured the brake**, and the whole drive side is drawn around it. Its hub must be filed to go on our shaft.
- **The motor shaft may bend.** The wheel sits straight on it, and goBILDA does not say how much sideways load it takes.
- **The brakes hold the full cart on a steep ramp just twice over, with nothing to spare.** Tipping forward with badly placed cargo is above our aim now, because of a foam block in the front of the box.
- **The remote stop is only on paper:** a circuit board and its place are drawn, nothing is built or tried by radio.
- **It fails too often in simulation:** 15.8 % and 11.2 % of hard 12 m tests, and the goal is under 5 %. Slab edges over 20 mm can stop it, over 15 mm
  from a stand, and a hard push by a person tips it ([failure rate](reports/2026-12-25-failure-rate/README.md), [the drawing of 30 December](reports/2026-12-30-cad-buy-once/tipping_and_edges.md)).
- **The weight is a sum.** About 2.6 kg of it is guessed.

The full list is in [the cart, explained](cart-explained.md#not-ready-to-build-what-is-left), and the bench tests that settle it are in
[tests.md](reports/2026-12-24-cad-sensor-mounts/tests.md).

## How it sees and stops

| Sensor | Where | What it is for |
| --- | --- | --- |
| RPLIDAR C1, a flat LiDAR | 0.30 m up at the front | legs, bins, posts and walls, over the front 230 degrees |
| Unitree L2, a 3D LiDAR | 0.80 m up on the front post, looking down | benches, tables and other things the flat one misses |
| 2 x VL53L1X, short-range sensors | front corners, 0.25 m up | curbs and drops |
| no camera in the first build | its place, 0.445 m up on the same post, stays free | saying what a thing is |

Every command to the motors goes through one program, the safety monitor. It can slow or stop the cart. The camera can never cancel a
stop.

| Situation | What the program does |
| --- | --- |
| A sensor or the commands go silent | It tells the motors to stop within 0.3 to 0.55 s. A silent LiDAR means stop: the cart does not drive on with the camera. One exception: a person may creep it home at 0.2 m/s with a button held, as the lookout ([how](drive-by-hand.md#the-lidar-is-dead-creep-home)) |
| A silent sensor comes back | It lets a person drive again. Driving itself waits until someone presses Start ([driving by hand](drive-by-hand.md)) |
| Something is in front | It slows down, then stops |
| Very close to a curb | It sees the drop, and only lets the cart back away |
| Something close beside it, or a curb | It slows down, then refuses the turn or curve that would bring the cart onto it. Low and overhanging things count too |
| Backing towards something it has passed | It slows down, then stops: it remembers what stood there ([how](../cart_perception/README.md#never-onto-something)) |
| Someone walks in from the side | It stops if they would meet within 1.8 s. This needs wheel speeds, which nothing sends yet |

**What is proven:** the code tests pass, and silent sensors stopped it in the real robot software (ROS 2) on a computer. In simulation, 6 of 200
curb runs drove off the edge before these rules and none after.

**What is not:**

- It has never run on a cart, and how hard the real cart brakes is assumed.
- In simulation it still stops for nothing 21 to 58 times per 100 m with people beside it, depending on how noisy the sensors are guessed to be. Three
  rules against it were tried on 30 December and thrown away, because each missed something real ([report](reports/2026-12-30-false-stops/README.md)).
- No sensor looks behind the cart: it does not see whoever steps in there. Two ultrasonic sensors for that are drawn and programmed, not bought. Glass, and things under 8 cm, it does not see at all.

The details are in [its README](../cart_perception/README.md). How a person drives the cart: [driving by hand](drive-by-hand.md). How to
find out why it stopped: [the cart's log](cart-log.md).

## Where else to look

[The design page of 2 December](design-v2.md) has the reasons behind the simple cart, the list of software, and the risks. Its wiring is
older than the drawing: use [wiring.md](reports/2026-12-24-whole-cart-check/details/wiring.md).
