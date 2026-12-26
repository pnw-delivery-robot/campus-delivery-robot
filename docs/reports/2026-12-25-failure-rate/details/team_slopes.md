# Route: how steep is it really?

**Verdict: the long climbs over 5 % in the simulator are not on this route.** In the 2018 laser survey no 12 m stretch reaches 5 %; the steepest is 3.7 %. The simulator draws a climb over 5 % in 25 % of runs and holds it for the whole run. **Sideways lean is not milder:** every trip meets about 4 %.

![Slope along the route](team_route/slope_along_route.png)

## Measured (2018 lidar, 330 m, outdoors)

| Share of metres steeper than | 2 % | 5 % | 8.3 % |
|---|---|---|---|
| 10 m window | 7.3 % | 0 | 0 |
| 3 m window | 15.5 % | 0.1 % | 0 |
| Simulator, runs | 79 % | 51 % | 26 % |

- **Climbs over 2 %** (10 m window): 2.0 % of metres going out, 5.3 % coming back.
- **Steepest:** the first 17 m by SULB, 3.7 % over 12 m and 4.5 % over 3 m. A climb coming back.
- **Height:** Calumet's end is 1.3 m lower.
- **Lean:** 65 % of the unchanged straight metres exceed the 1:48 rule. From 158 to 285 m it always leans east, 1.7 to 4.5 %.

## From rules, not measured

- **Kerb ramps at 1:12.** The campus model draws them. The lidar shows no step where it puts two (17 m, 57 m).
- **One real kerb**, about 9 cm, at 302 m, north of Calumet Hall. A ramp there is unmeasured; at 1:12 it would be 1.1 m long.

## Weak points

- **1 m windows are noise:** 1.5 cm scatter, 0.5 to 1.8 points per m². Short ramps can be missed.
- **27 % is out of date:** 57 to 118 m was rebuilt; Calumet Hall's end is new. Its door ramp, if any, is unknown.

## What to do

1. Test team: draw from `ranges_slope_v3.yaml`. Simulators not rerun.
2. Keep the forced case "1:12 for 1 to 2 m, lip at its foot". If that ramp exists, every trip meets it.
3. Steering: test 127 m of steady lean.
4. Someone with a phone level: the 302 m kerb first, then Calumet's plaza and door, then the lean at 190 and 236 m.

Script: `team_route/slopes.py`.
