# Exam: how often does the cart fail? (test team; simulation only)

**Verdict.** In the hard 12 m test the candidate beats the cart as drawn but still fails or is dangerous in 8 to 13 % of runs. On a whole trip SULB to Calumet Hall about 3 trips in 10 do **not** arrive, and the candidate is no better than as drawn. Nearly all of it is lips and unfixed GPS, both unmeasured. Not evidence about the real cart.

Frozen first: `exam/TEST_V1.md`. Exam seeds ran once; reserve 910000-910999 untouched.

## A. Hard 12 m stress test (seeds 900000-900399, harsh yaml values, 400 paired runs)

Per cent (95 % range). Candidate = S30 with the CAD's numbers (21.93 kg) + r5.

| Version | Simulator | ok | help | failed | dangerous |
|---|---|---|---|---|---|
| As drawn + first controller | 1 | 69.0 | 1.0 | 23.2 | 6.8 |
| | 2 | 72.2 | 2.0 | 19.0 | 6.8 |
| As drawn + controller_b | 1 | 73.5 | 4.0 | 14.5 (11-18) | 8.0 (6-11) |
| | 2 | 76.0 | 5.8 | 12.2 (9-16) | 6.0 (4-9) |
| **Candidate** | 1 | 85.2 (81-88) | 2.2 | 10.0 (7-13) | 2.5 (1-5) |
| | 2 | 90.2 (87-93) | 1.8 | 5.0 (3-8) | 3.0 (2-5) |

- Paired against controller_b, failed + dangerous: cured 50, new 10; and 44, 3 (p under 0.0001). Dangerous: 22 cured, 0 new; 14 and 2.
- The simulators' own S30 (21.50 kg): 13.2 and 8.8 %, no different (p 0.5).
- Left: off path 17 and 9, stuck 16 and 7, tipped 5 and 12.

## B. Whole trip, 375 m, 30 stretches in a row (trips 900600-900899)

Lidar grades and lean, five corners, typical lips, ordinary allowed day, sourced pushes, flaws fixed per trip. The first stretch not ok ends the trip.

| Version | Estimate | ok | help | failed | dangerous |
|---|---|---|---|---|---|
| As drawn | simulator 2, 300 trips | 64.3 (59-70) | 2.0 | 33.7 (29-39) | 0 (0-1) |
| | simulator 1, 60 of them | 50.0 | 18.3 | 31.7 | 0 |
| | **corrected (two-phase)** | **66 (49-84)** | 19 (9-29) | 15 (0-31) | 0 |
| Candidate | simulator 2, 300 trips | 63.0 (57-68) | 5.0 | 32.0 (27-37) | 0 (0-1) |
| | simulator 1, 60 of them | 63.3 | 8.3 | 28.3 | 0 |
| | **corrected (two-phase)** | **71 (55-87)** | 10 (2-18) | 19 (4-33) | 0 |

- **Candidate against as drawn: no gain shown.** Simulator 2, 300 paired trips: 23 cured, 27 new (p 0.67). Simulator 1, 60 trips: 17 cured, 9 new (p 0.17).
- The simulators agree on the rate, not the trip: they differ on 21 of the candidate's 60.
- Run time a trip: simulator 2 about 4 s, simulator 1 about 22 s.

| Lips on the route (simulator 2, 100 trips) | As drawn, not ok | Candidate, not ok |
|---|---|---|
| Optimistic | 14 % | 21 % |
| Typical (300 trips) | 36 % | 37 % |
| Surveyed: every lip over 20 mm wedged or avoided | 13 % | 23 % |
| Pessimistic | 94 % (79 trips) | 95 % |

**Why trips end** (candidate, simulator 2, 111 trips): stuck at a lip 66, off path 20, help 15, stopped short 10.
- A lip over 30 mm fails in 71 % of stretches, 25-30 mm in 7 %, lower in under 1 %.
- A stretch with GPS not fixed fails in 3 % against 0.03 % when fixed: why 23 % still fail on a surveyed route.

**Forced events** (candidate, that one stretch; 300 and 100 runs):

| Event | Simulator 2: not ok / dangerous | Simulator 1 |
|---|---|---|
| Bump, 20-90 N | 1.3 % / 0 | |
| Lean, 20-150 N for 1-10 s | 51 % / 17 % | |
| Hard shove, 200 N | 76 % / **74 % tipped** | 55 % / **45 % tipped** |
| 1:12 climb, 13 mm lip | 0 | 2 % |
| 1:12 climb, 20 mm lip | 6 % | 10 % |
| 1:12 descent with lip; power cut | 0 | |

Zero dangerous trips only means such pushes are rare in the draw (0.6 %, assumed): about 0.15 % of trips end tipped.

## Which measurement matters most
Candidate, simulator 2, 40 paired trips, one input at each end. Not ok, per cent.

| Rank | Input | Good end | Bad end | Change |
|---|---|---|---|---|
| 1 | Number of lips on the route | 22 | 72 | 50 |
| 2 | Lip heights (share over 25 mm) | 28 | 65 | 38 |
| 3 | GPS bad spells (2 or 30 % of stretches) | 28 | 55 | 28 |
| 4 | Command latency (10 or 120 ms) | 35 | 50 | 15 |
| 5 | Tyre grip (0.9 or 0.6), motor weakness | 35-38 | 48-50 | 12 |

Cross slope and gust 10; caster weight and height, pushes, brake: under 8. Rank 4 and below are inside the noise (p over 0.1).

**So: walk the route with a ruler first, then log GPS fix along it.**

## Limits
- A start and stop every 12.5 m (real: about six). The kerb ramp is held for a whole stretch. Gutter lips and thresholds are not modelled.
- Simulator 2 has no wheel-speed check.
- Brake looks harmless only because the route is flat and the watch lasts 6 s.
- Not as planned: exam A stayed at 400; simulator 1 ran the first 60 trip ids; `tb.py` gained the ramp case after the freeze.

Files: `exam/` (`exam_tables.txt`, `examA_summary.csv`, `testB_trips.csv`, `ranking.csv`, `a/`, `res/`, `tb.py`, `xa.py`, `analyse.py`, `frozen/`).
