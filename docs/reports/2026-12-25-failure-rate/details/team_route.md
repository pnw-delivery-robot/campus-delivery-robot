# Route: how high are real lips?

**Verdict: per trip it comes out WORSE than our guess.** We gave each run one lip of 6-13-30 mm. Published counts say a typical 375 m walk has about six lips over 13 mm and two over 20 mm. The tallest is about 25 mm in the middle case. Our route is not measured.

| Chance of at least one lip | over 13 | over 20 | over 25 | over 30 mm | tallest, middle case |
|---|---|---|---|---|---|
| Our guess | 71 % | 25 % | 6 % | 0 | 16 mm |
| Trip, optimistic | 59 % | 23 % | 10 % | 4 % | 14 mm |
| Trip, typical | 91 % | 71 % | 51 % | 31 % | 25 mm |
| Trip, pessimistic | 100 % | 100 % | 99.5 % | 96 % | 44 mm |
| 30 s run, typical | 18 % | 7 % | 4 % | 2 % | |

For a **30 s run** the guess is too harsh in the typical case.

**The same lips are there every day.** The route either has a bad lip or it does not. If it has one, the cart meets it on every trip until it goes round it or the lip is fixed.

## Where the numbers come from

| Place | Lips over 13 mm per km | over 25 mm |
|---|---|---|
| Illinois campus, marked accessible routes (frost) | 6 | |
| Long Beach, laser | 12 | 2.4 |
| Raleigh, laser | 13 | 1.0 |
| Burgaw NC, on foot | 44 | 5.7 |
| Illinois campus, all walks (frost) | 52 | |

**Rules (ADA):** 6 mm vertical, 13 mm if bevelled, no lip at a kerb ramp's foot, thresholds 13 mm (19 at existing doors).

## Weak points

- No frost-climate survey gives heights over 25 mm; that tail comes from warmer cities. Over 30 mm is extrapolated.
- How many lips the wheels meet (50, 75, 100 %) and how they cluster are assumed.
- The Illinois campus rate joins two documents.
- **Not found:** gutter lip heights, door threshold heights, robot data, frost movement. Gutter lips are not in the table and would make it worse.

## What to do

1. Walk the route: `team_route/lip_survey_sheet.md`. The repo's own 113-row survey (issue #14) is still empty.
2. Simulators: use `ranges_lips_v3.yaml` and say whether a run stands for 30 s or a trip.
3. Steering: store measured lips on the map; meet them square and at speed, or go round.
4. Mechanical: 13 mm "fine" holds when rolling. Your hand sum stops a skewed cart from rest at 10 to 15 mm.

Links to every source are in the yaml. Script: `team_route/lips.py`.
