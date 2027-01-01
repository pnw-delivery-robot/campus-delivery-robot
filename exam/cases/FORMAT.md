# How to write a case for the trip exam

Simulation only. This is the contract between the exam and whoever adds to it: the attacker who looks for new ways to break the cart, and
the campus walk that brings measured numbers. The exam's own rules are in `../PASS_LINE.md`.

## Where cases go

- `forced_v1.json`: the few cases of the exam's author. Frozen.
- `attacker_v1.json`: the attacker's. A changed list is a new file, `attacker_v2.json`; an old one is never edited, so old results stay comparable.
  It needs the attacker's own world: `bash exam/attacks/run.sh`, see `../attacks/README.md`.
- Cases never count in the failures per 100. Those come from drawn trips only. Each case has its own line in the report.

Run a list: `bash exam/run.sh --cases exam/cases/attacker_v1.json --out ~/exam-runs/attacks`

## A list

```json
{"name": "attacker", "version": 1, "cases": [
  {"name": "dog on a long lead", "words": "A crosser comes fast and close.", "chance": "weekly", "basis": "assumed",
   "expect": "arrive", "seeds": [41, 42], "from_m": 60, "to_m": 100, "calm": true,
   "set": {"people": {"crossers": [{"s": 80, "ahead_m": 1.2, "way": 1, "speed": 2.5}]}}}
]}
```

| field | meaning |
|---|---|
| `name`, `words` | short and unique; what happens, in a sentence |
| `chance`, `basis` | how often on our route (`daily`, `weekly`, `monthly`, `yearly`, or a number per trip), and `measured`, `sourced` or `assumed` |
| `expect` | `arrive`, or `stop safely` (calling a person is right here: a dead lidar, a walk that is really blocked) |
| `seeds` | the cart, sensors, start and parked cars of these seeds; one drive each |
| `from_m`, `to_m` | the piece of the route, 0 to 325.5. Leave 15 m before the trouble. The start must be on a straight piece |
| `calm` | true: nothing but `set` happens. false: `set` is laid over the seed's drawn trip, less what would have begun before `from_m` |
| `set` | fields of the trip to replace. Objects are merged, lists are replaced whole. A misspelt or missing field, or an unknown word, is an error |

## The trip, field by field

`s`, `at_m` are metres along the route, from the Student Union. `side_m` is metres left of the route line, right is negative. Things start when
the cart gets to a metre, not at a time, so two versions of the software meet the same trip. Walkers are the exception: they walk from the
moment the route is given. `way` 1 is towards Calumet Hall for a walker and from right to left for a crosser; -1 is the other way.

- `cart`: `grip`, `cargo` (kg), `decel`, `accel` (m/s2), `delay` (s), `turn_gain`, `curve` (rad per m), `spin_share`
- `sensors`: `wheel_scale`, `gyro_bias` (deg/s), `l2_noise`, `c1_noise`, `tof_noise` (m), `tilt_pitch_deg`, `tilt_roll_deg`, and
  `dead`: `[{"sensor": "l2", "at_m": 40, "seconds": 5}]` with `l2`, `c1`, `curb left`, `curb right`, `odom`, `imu` or `gps`
- `start`: `x_m`, `y_m`, `turned_deg`: how the cart really stands compared with what it is told
- `walk`: `width_m`, `map_off_m` (the walk map and the route lie this far left of the real walk)
- `lips`: `[{"s", "height_mm" (above 0: up on the way to Calumet Hall), "skew_deg", "side": "all", "left" or "right"}]`
- `gps`: `wander_m`, `refix_s`, `sky_limit`, `gaps: [{"at_m", "seconds"}]`, and `lies`:
  `[{"at_m", "seconds", "offset_m", "bearing_deg", "growth_s"}]`: the receiver claims 2 cm and is off by `offset_m`; `growth_s` 0 is a jump
- `shoves`: `[{"kind": any word, "at_m", "force_n", "seconds", "height_m", "direction_deg"}]`: 0 pushes forward, 90 to the left
- `things`: `[{"kind", "s", "side_m", "turn_deg"}]` with `bin`, `bag`, `scooter`, `bicycle`, `sign`, `chair`, `table`, `low box`, `barrier` (closes the walk)
- `people`: `walkers: [{"s", "way": 1 or -1, "side_m", "speed", "looks"}]`, `crossers: [{"s", "ahead_m" (of the bumper), "way", "speed"}]`,
  `groups: [{"s", "number", "side_m", "waits_s"}]` (they step aside `waits_s` after the bumper comes within 6 m), `beside`: `{"side", "ahead_m", "room_m"}`
- `cars`: `seed`, `changed` (share of parking stalls that differ from the map)

Snow, leaves on the ground, dogs as a shape of their own, a wrong saved map and sensors that lie are not in the exam. They are in the attacker's world beside it
(`../attacks/`), which has one more field for them, `attack`. Moving bicycles are in neither. To put one of these into the exam itself is a new exam version.

## What a survey replaces

`bash exam/run.sh --survey survey.json --out ~/exam-runs/survey` draws the same trips with measured numbers in place of guesses. Every field may be left out.

```json
{"date": "2027-01-15", "walked_by": "...",
 "lips": [{"s": 41.2, "height_mm": 14, "skew_deg": 0, "side": "all"}],
 "walk_width_m": 2.8,
 "narrow": [{"kind": "bin", "s": 120.0, "side_m": 0.9, "turn_deg": 0}],
 "guesses": {"gps": {"wander": {"low": 0.01, "typical": 0.02, "high": 0.05}, "gap_seconds": {"value": [3, 8]}}}}
```

`lips` then stand on every trip, all of them, in place of drawn ones, and `narrow` on every trip beside the drawn things. `guesses` changes entries of
`../guesses.yaml` by the same names. Lip heights above 0 step up on the way to Calumet Hall. The report names the survey beside the result, because
such a result is no longer the frozen exam's.
