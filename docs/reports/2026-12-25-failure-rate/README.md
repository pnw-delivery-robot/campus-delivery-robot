# How often does the simulated cart fail, and what would fix it?

**Simulation only. Nothing here is evidence about the real cart.** Asked for by Jih on 24 Dec: keep going until the failure rate is a good number. It is not there yet.

![Failure rate](failure_rate.png)

Last test: 25 Dec, on fresh trips nobody tuned on. "24 Dec cart" has the better steering of that day.

- **Hard test** (12 m, a lip in every trip, a shove in half of them): failed or dangerous 22.2 % and 17.8 % with the 24 Dec cart, 15.8 % and 11.2 % now (simulator 1 and 2). The goal is under 5 % in both.
- **Whole route** (375 m, Student Union to Calumet Hall): about 32 of 100 trips do not arrive without help (40 with the 24 Dec cart). With every tall lip fixed first, 15 (27).
- **Two things nobody has measured decide the rest.** Lips over 30 mm stop this cart. And every number assumes that the GPS drops out for 10 s at a time: with 5 s gaps all 60 test trips arrive in both simulators once the tall lips are fixed, with 20 s gaps at most 10 of 60; the rest stop and ask for help.
- **No simulated whole trip was dangerous,** because hard shoves are rare in it (an assumption). When one is forced, the cart can still tip.

An earlier 5.5 % (24 Dec) does not hold. The two simulators had different trips then, and simulator 1's were easier. A referee gave both the same trips and failure lines and fixed a tyre bug in simulator 2 ([details](details/referee.md)).

## What helped, what did not

| Change | Result in the hard test |
| --- | --- |
| Two small wheels in front of the drive wheels | dangerous trips about halved; **kept** ([drawing](../2026-12-25-anti-tip-s30/README.md)) |
| Frame 30 mm further forward on the axle | more grip for lips; clear gain in both simulators; **kept** |
| Second steering version, quicker return to the path | gain in both; **kept** |
| Better steering in GPS gaps, and stopping before a lip marked as too tall | fewer failures on whole trips; **kept** ([details](details/r7.md)); it drives up to 7.4 m without GPS |
| Four driven wheels with a rocking axle | crosses lips up to 45 mm, but 24 kg, about $370 more and 1.8 h of driving; **waits for the lip survey** (Jih's choice, 25 Dec; [details](details/r6_climb.md)) |
| Rocking caster mount, bigger casters, sprung casters | no gain beyond the noise |
| Backing off and trying a lip again | worse: the tyres already spin |
| Lidar for finding the position | no gain in the hard test, where shoves and gusts push the cart off its path; not tried on the whole route |
| Braking or rolling with a shove | tips stay the same |

## What to measure first

1. **The lips on the route**, with a ruler: [one-page sheet](lip_survey_sheet.md).
2. **How long the GPS drops out along the route**, with the cart's own receiver: walk the route and log "fixed" or not, and the time. Also whether it ever says "fixed" while the position is wrong.
3. Everything else (delay, tyre grip, weak motor, caster weight, cross slope) was inside the noise.

More steering work on guessed gaps would only fit the guess, so it stops here until 2 is known.

The route itself is flatter than we assumed: no stretch over 5 % in the 2018 lidar over 10 m, but it leans about 4 % sideways ([details](details/team_slopes.md)).

## What the red team found ([details](details/red.md))

- The test could not see a dead brake: it watched 6 s after a power cut. Watched for 60 s since, with working brakes: no cart rolls.
- GPS never lies in the test. With a fix that is 1 m wrong, only 3 of 100 trips are fine; most ask for help.
- The proposed new wheel-speed check is slower on a reversed encoder than the old rule. A combined check that also cuts motor power is now in `cart_base/`, checked by a second session; nothing uses it yet.
- Still missing: people and dogs in front, a child sitting on the cart, stairs and walk edges, leaves, snow.

## Rules for the next rounds

The test is frozen ([`details/TEST_V1.md`](details/TEST_V1.md)). A change counts only on paired trips, with its uncertainty. Whoever builds a change does not approve it. The red team's [forced cases](inputs/forced_cases.json) run every round.
All ranges with their sources are in [`inputs/`](inputs/). The steering tested here exists only in the simulators; the cart's own software does not have it yet. The simulators and raw results are in the project files, not in this repo; file names in `details/` refer to that folder.
