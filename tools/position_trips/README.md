# Quick trips for the position program

**Simulation only.** The [trip exam](https://github.com/pnw-delivery-robot/campus-delivery-robot/pull/121) needs a quarter of an hour for a trip, because the programs run in real time. This drives the
position program alone, about ten times faster than real time on each core, so a change can be tried on forty trips in ten minutes.

```bash
python tools/position_trips/run.py --seeds 0-39 --on          # the exam's kind of trips; without --on: as the program starts by default
python tools/position_trips/run.py --attacks --on             # 124 planted faults: GPS that creeps away, a cart pushed aside, spinning wheels, a drifting gyro
python tools/position_trips/run.py --wide 9000-9047 --on      # every number that nobody has measured, drawn anew over a wide range for each trip
```

It takes the campus, the sensors, GPS, the people and the cart's body from the exam's folder `exam/` (`--exam` says where, until pull request 121 is merged) and needs the exam's environment
(`exam/setup.sh`). `--repo` drives the position program of another checkout, `--out FILE.jsonl` keeps every event.

**What it leaves out:** ROS, Nav2, the safety monitor and the stops for things in front. Nav2 and `route_feed` are replaced by a cart that steers by the place it believes and by a copy of `route_feed`'s
rules about the position. Lips from 13 mm and shoves are taken out, because they are other questions. So it finds faults; only the exam says how many trips arrive. Use seeds under 7100 or over 9000
here: 7100 to 7199 are the exam's, and those from 7200 on are for confirming a fix.

| File | What it does |
| --- | --- |
| `run.py` | the command |
| `cases.py` | draws the trips, the wide ranges and the planted faults |
| `drive.py` | drives one of them and judges it: arrived, called a person, or **LOST without knowing it** (sure while more than 1 m off, the exam's rule) |
