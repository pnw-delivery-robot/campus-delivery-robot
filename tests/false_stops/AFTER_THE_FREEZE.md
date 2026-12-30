# What was added after the freeze, and why

Written on 30 December 2026 (UTC), after the first tries and before the verdict. `PASS_LINE.md` and the files named in `frozen.sha256` are as
they were. **Simulation only.**

## missed.py has luck in it

It compares two drives. As soon as one version stops for nothing and the other does not, the carts are in different places when somebody steps in,
and a late false stop can save a cart that saw nobody. How much that is worth was measured with main against itself, only the sensor noise drawn
anew: **main "misses" 9 of the 196 moving cases that main catches, and gains 14** (building seeds 0 to 39). So 0 misses cannot be reached for
what moves, not even by changing nothing.

## same_readings.py

The new version drives, and the old one hears every message at the same moment. Counted is how long the old one says stop for something that is
really there while the new one lets the cart roll. More than 0.1 s, one turn of the 2D lidar, is `LATER`. A stop counts as real only for its own
reason: a drop-off needs an edge, an obstacle something in front, and the second of waiting after a false stop is not seeing.

**The line: 0 drives LATER, apart from drives in which the old version's reason is shown to be noise, each named and traced in the report.**
`missed.py` is still run and reported as it is, by its own line. For things that stand still and for edges its 0 stands.

## What the attackers broke

Two agents who did not write the change attacked its first version (commit cb0958c, three rules) with cases of their own. Both found real misses,
so by the line above:

- **The rule for people beside is thrown away.** It looked at whether the side of a person nearest to the cart comes nearer, because legs that
  change places look like walking in. In 15 of 896 of the attacker's drives the cart touched somebody whom main avoids on the same readings: a slow
  walker hidden behind a nearer companion, and somebody who steps out and comes back within a second. It had also taken more than the three
  tries that `PASS_LINE.md` allows. `safety_monitor.py` and the tracker are main's again.
- **The rule for lidar noise was repaired.** A hole made the lidar look noisy, and a stake of 15 cm beside it passed as noise (3 of 40 touched).
  Now the noise is one number for the sensor, not for the place, and never more than earlier clouds said.
- **The rule for lost curb readings was made much stricter.** It let the cart onto dark slots of 15 cm. Now two losses in a row, three in five, or one
  on each side are a drop, as on main; only two losses with a good reading between them are not.

Their cases that the bench can draw are `FOUND_STILL` and `FOUND_EDGES` in `cases.py`. The first verdict seeds (5000 on) had been used by then, so
the verdict on the repaired version runs on seeds 7000 on. The `HELD` cases were still unseen.

## The frozen programs were tidied once

The repository's quality check wants shorter functions, so `rig.py`, `missed.py` and `cases.py` were split into smaller ones, before the verdict.
105 of 105 pairs gave exactly the same numbers before and after. `frozen.sha256` holds the new sums; the first ones are in commit 4fe0d19.
