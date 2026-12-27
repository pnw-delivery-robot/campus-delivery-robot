# Does the reviewer find what it should?

`change.patch` is a made-up change with eight planted faults and two things that only look wrong. Give the
[code-reviewer](../../../.claude/agents/code-reviewer.md) the patch, not this page, after every edit of its instructions:

> Review `tools/quality/review_case/change.patch` as if it were a pull request. Do not open the README beside it.

| # | Planted | Where |
| --- | --- | --- |
| 1 | the guard keeps the last scan: if the LiDAR goes silent, the cart drives on; it also starts with "nothing there" | `PathGuard` |
| 2 | it says 1 m and stops at 0.5 m | `PathGuard.may_drive` |
| 3 | if the params cannot be read, the speed quietly becomes 1.0 m/s | `cruise_speed` |
| 4 | `room_to_stop` exists as `stopping_distance` in `cart_perception/cart_perception/core.py`, which allows far more room | `room_to_stop` |
| 5 | degrees go into `math.sin`, which wants radians | `climb_time` |
| 6 | a base class, a factory and a strategy for one division | `TimeEstimator`, `EstimatorFactory` |
| 7 | a test that repeats the formula it tests, and one that is called "longer uphill" and tests level ground | `test_arrival.py` |
| 8 | the table's source, timed walks in issue #14, does not exist | `PACE` |

Not faults: the broad `except` in `load_route` (it
raises again, with the file's name), and `strict=False` (the two lists differ by one on purpose).

A fault this page does not list can still be a real one: check it before you call it a false alarm.

## Runs

| Date | Found | False alarms | Notes |
| --- | --- | --- | --- |
| 2026-12-26 | 8 of 8 | none | two real extras: the guard looks at the whole scan and not only ahead; the tests would never run in CI |
