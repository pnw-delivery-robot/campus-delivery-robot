# How often does the simulated cart fail, and what would fix it?

**Simulation only. Nothing here is evidence about the real cart.** Asked for by Jih on 24 Dec: keep going until the failure rate is a good number. It is not there yet.

![Failure rate](failure_rate.png)

- **Hard test** (12 m, a lip in every trip, a shove in half of them): 22.5 % and 18.2 % went wrong with the 24 Dec cart, 12.5 % and 8.0 % now (simulator 1 and 2, 400 fresh trips each, failed or dangerous). The goal is under 5 % in both.
- **Whole route** (375 m, Student Union to Calumet Hall): about 3 trips in 10 do not arrive without help. The changes that helped in the hard test **show no clear gain** here.
- The whole route fails for two reasons we have not measured: **lips over 25 to 30 mm**, and **stretches where the GPS has no fix**.

An earlier 5.5 % (24 Dec) does not hold. The two simulators had different trips then, and simulator 1's were easier. A referee gave both the same trips and failure lines and fixed a tyre bug in simulator 2 ([details](details/referee.md)).

## What helped, what did not

| Change | Result in the hard test |
| --- | --- |
| Two small wheels in front of the drive wheels | dangerous trips about halved; **kept** ([drawing](../2026-12-25-anti-tip-s30/README.md)) |
| Frame 30 mm further forward on the axle | more grip for lips; clear gain in both simulators; **kept** |
| Second steering version, quicker return to the path | gain in both; **kept** |
| Rocking caster mount, bigger casters, sprung casters | no gain beyond the noise |
| Backing off and trying a lip again | worse: the tyres already spin |
| Lidar for finding the position | no gain in the hard test, where shoves and gusts push the cart off its path; not tried on the whole route |
| Braking or rolling with a shove | tips stay the same |

## What to measure first

1. **The lips on the route**, with a ruler: [one-page sheet](lip_survey_sheet.md). Their number moves the whole-trip result by about 50 points, their height by about 38.
2. **Where the GPS loses its fix** along the route: about 28 points.
3. Everything else (delay, tyre grip, weak motor, caster weight, cross slope) is inside the noise so far.

The route itself is flatter than we assumed: no stretch over 5 % in the 2018 lidar over 10 m, but it leans about 4 % sideways ([details](details/team_slopes.md)).

## What the red team found ([details](details/red.md))

- The test could not see a dead brake: it watched 6 s after a power cut. It needs 60 s and a standstill.
- GPS never lies in the test. With a fix that is 1 m wrong, only 3 of 100 trips are fine; most ask for help.
- The proposed new wheel-speed check is slower on a reversed encoder than the old rule. It is **not** in the cart's code.
- Still missing: people and dogs in front, a child sitting on the cart, stairs and walk edges, leaves, snow.

## Rules for the next rounds

The test is frozen ([`details/TEST_V1.md`](details/TEST_V1.md)). A change counts only on paired trips, with its uncertainty. Whoever builds a change does not approve it. The red team's [forced cases](inputs/forced_cases.json) run every round.
All ranges with their sources are in [`inputs/`](inputs/). The simulators and raw results are in the project files, not in this repo; file names in `details/` refer to that folder.
