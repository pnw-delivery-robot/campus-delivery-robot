# What was added after the freeze, and why

Written on 30 December 2026 (UTC). `PASS_LINE.md` is as it was. **Simulation only.** What came out:
[the report](../../docs/reports/2026-12-30-false-stops/README.md).

## missed.py has luck in it

It compares two drives. As soon as one version stops for nothing and the other does not, the carts are in different places when somebody steps in,
and a late false stop can save a cart that saw nobody. How much that is worth was measured with main against itself, only the sensor noise drawn
anew: **main "misses" 9 of the 196 moving cases that main catches, and gains 14** (seeds 0 to 39). So 0 misses cannot be reached for what moves,
not even by changing nothing. For things that stand still and for edges the 0 stands.

## same_readings.py

The new version drives, and the old one hears every message at the same moment. Counted is how long the old one says stop for something that is
really there while the new one lets the cart roll. More than 0.1 s, one turn of the 2D lidar, is `LATER`. A stop counts as real only for its own
reason: a drop-off needs an edge, an obstacle something in front, and the second of waiting after a false stop is not seeing.

**The line: 0 drives LATER, apart from drives in which the old version's reason is shown to be noise, each named and traced.**

Neither test is enough alone. The first version had 1 of 280 drives LATER ("cuts in from beside", seed 2: main stopped for ground noise on the other side of the
cart), and still fell to attackers with cases of their own. So the attack belongs to the verdict.

The rule for people beside took more than the three tries that `PASS_LINE.md` allows, all on building seeds. It was thrown away anyway.

## New cases

`FOUND_STILL` and `FOUND_EDGES` in `cases.py`: a stake and a bottle beside a hole, and a dark slot. Whoever tries again starts with
`--cases "stake beside a hole,bottle beside a hole,dark slot 15 to 20 cm long"`, and adds the four that the report names.

## The frozen programs were tidied once

The repository's quality check wants shorter functions, so `rig.py`, `missed.py` and `cases.py` were split into smaller ones. 105 of 105 pairs
gave exactly the same numbers before and after. The first sums are in commit 4fe0d19; `frozen.sha256` holds the newest.

## The curb sensors look where params/cart.yaml turns them

31 December: `world.py` read a curb sensor's place and how far it looks down, and not how far it is turned to the side. Now it does. With a turn of 0 nothing changes, to the last digit. `outward.py` compares turns on
kerbs, holes, walls and posts, `route.py` on the route itself: [the report](../../docs/reports/2026-12-31-curb-sensors-outward/README.md). They took seeds 0 to 7, 100 to 107 and 200 to 219 of their own.

Seeds that are used up: 0 to 999, 5000 to 5039, 6000 to 6119, 7000 to 7039 and 8000 to 8999.
