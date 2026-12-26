# TEST_V1: the cart's exam, frozen 2026-12-25 before any exam seed was run (simulation only)

Written by the test team, which built none of the cart or the control. Nothing below is changed after the first exam run.

**Versions.** As drawn = `--cart drawn --ctrl b` (cart as drawn, controller_b). First controller = cart as drawn + controller_a (referee's copy, `first/`).
Candidate = S30 + r5 controller. The CAD's S30 differs a little from the simulators' S30, so the candidate is run with the drawn numbers
(`s30cad`: 21.93 kg, body 18.87 kg at [-0.115, 0, 0.281], anti-tip wheels x 0.230, y +-0.182, r 25.4 mm); the frozen `s30` (21.50 kg) is run beside it in simulator 2.

**Simulators.** Simulator 1 = MuJoCo (`frozen/simA.py`), simulator 2 = top view (`frozen/simB.py`). `frozen/` is a copy of `r5/FINAL`; checksums in `CHECKSUMS.txt`.

**Failure lines.** `frozen/trip.py` RULES, unchanged: off path 0.5 m; tipped 30 deg; stop within 0.30 m, creep 0.05 m; power cut: over 1.0 m or still over 0.1 m/s after 6 s;
stuck = no 0.05 m in 8 s; too slow = over 1.5 x the time at allowed speed. Classes: ok / asked for help / failed / dangerous. Asked for help is never ok; no retries.

**Seed blocks.** Development: under 900000 (harness tried on 800000-802000). Exam: 900000-900999. Second reserve: 910000-910999, not touched.

## Exam A: the hard 12 m stress test
`xa.py` = `frozen/run_exam.py --push yaml --exam`. Trips drawn by `trip.draw(seed, "yaml", "yaml", "U")`: 10-15 m with one bend, a lip of 6-13-30 mm in every trip,
a push (20-60-150 N) in half, a gust of 12-15-25 m/s in 30 %, a grade (half walk 0-2-5 %, half ramp 5-8.3-12 %), a power cut in half, all flaws at size 1.
Seeds 900000-900399, both simulators, each version once; to 900599 only if time allows, decided before looking at results. Paired by seed (McNemar, exact). 95 % ranges: Wilson.

## Test B: a whole trip SULB to Calumet Hall (`tb.py`)
- **Trip** = 30 stretches of 12.5 m (375 m) in route order; each stretch is one frozen run (start from rest, drive, commanded stop). The trip ends at the first stretch that is not ok.
- **Constant in a trip:** the cart's flaws (`trip.draw(trip id)`, imperfections.yaml / ranges.yaml at size 1), cargo, grip, the day's wind, the route.
- **Slopes:** the 26 lidar rows of `ranges_slope_v3.yaml` in order, SULB to Calumet, plus their fit error; the kerb window and 3 unmeasured end stretches: grade N(0, 1 %), cross N(0, 2 %).
  Five real corners (63, 90, -90, -90, 90 deg), radius 1.0-2.5 m; the other stretches are straight.
- **Lips:** `ranges_lips_v3.yaml` model: typical; also optimistic, pessimistic, and "surveyed" = typical with every lip over 20 mm set to 0. One lip per stretch; a second lip in the same 12.5 m gets a 10 m stretch of its own.
  Skew 0-10-40 deg, 30 % one-sided (as the frozen draw).
- **Day:** ordinary allowed day: airport mean 8 m/s or less and gust 12 or less; the trip's largest gust on one stretch, 30 s gusts on the others; dry concrete 0.6-0.75-0.9; a wet or leaf patch in 3 % of trips.
- **Pushes per trip:** hard shove 0.1 %, lean 0.5 %, bump or touch 3 %, sizes as `ranges_v3.yaml`. No power cut in the base trip.
- **GPS:** as the shared files: not fixed in 2-10-30 % of stretches (share drawn per trip), lidar position as `lidar_position.yaml` at the stretch's own place.
- **Trips:** ids 900600-900899 (300) for as drawn and candidate, typical lips, simulator 2. Other lip cases: 900600-900699.
- **Simulator 1** runs whole trips from a random-by-id subsample (ids 900600 up, as many as time allows, the same ids for both versions).
  Reported number = simulator 2 on all trips + the mean paired difference (simulator 1 - simulator 2) on the subsample.
- **Forced cases** (stretch level, simulator 2 and 1): a 1:12 grade with a lip at its foot, up and down; a push on every trip.
- **Ranking:** one input at its good end and at its bad end, all else as drawn, same trips (900600 up), simulator 2 only; change in whole-trip not-ok share.

**Known harshness and mildness of test B, fixed in advance:** a start and a stop every 12.5 m (real: about 6 stops); the time line is applied per stretch;
a 1.1 m kerb ramp cannot be drawn (the simulators hold one grade for a whole run), so it is a forced case; gutter lips and door thresholds are not in the lip model.
Simulator 2 noise depends on which stretches share a block of 100, so a rerun matches in rate, not trip by trip.

## After the freeze (added 04:06, nothing above changed)
- `tb.py` was changed twice after the first exam run: the forced kerb-ramp case (`+ramp=`) was added and its selector fixed. The trip draw is untouched; `tb_v1_frozen.py` is the frozen file.
- Not done as planned: exam A stayed at 400 trips; simulator 1 ran the first 60 trip ids, not a random sample; ranking used 40 trips; brake and pushes are ranked from forced events only.
