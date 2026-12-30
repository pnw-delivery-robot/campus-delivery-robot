# Load test for the Raspberry Pi 5

**Not tested on hardware.** So far this ran on cloud computers only: [what came out](../../docs/ideas/2026-12-30-pi5-load.md).

One question: can one Raspberry Pi 5 run every program of the cart at once, and still stop it in time? On the Pi, with its cooler on, a
64-bit system, `gcc`, 9 GB free, and nothing else open:

```bash
git clone https://github.com/pnw-delivery-robot/campus-delivery-robot && cd campus-delivery-robot
bash tools/pi5_load/run.sh
```

The first time it installs the software and works out a trip's sensor data; plan an hour or more for a slow memory card and network. Then it takes 15 minutes and
prints PASSED or NOT PASSED with a table. No lidar, motor, GPS or Jetson is needed. The result is also in `~/pi5-load/`, as `result.md`.

**Put it where it will sit:** the same case or none, the same cooler, the cart's own 5 V converter if it is there. A weak supply shows up as "too little voltage".

## What it does

It plays a whole trip from the Student Union to Calumet Hall (325 m, 15 minutes, 35 people on the way) to the real programs: both lidars, curb sensors, wheels,
IMU and GPS at the rates of `params/cart.yaml`. While Nav2, the position, routing, the logger, the stop programs and the motor loop all run, it
plants an obstacle 0.4 m ahead every few seconds and takes the time until the safety monitor says zero.

| File | What it is |
| --- | --- |
| `limits.yaml` | the pass line, written before the first run. Nothing is judged by any other number |
| `run.sh`, `run.py` | the command; starts everything, waits, stops everything |
| `verdict.py` | holds a run against `limits.yaml` |
| `player.py` | plays the sensors in place of their drivers and plants the obstacles |
| `watch.py`, `meter.py` | who said what when; processor, memory and heat, once a second |
| `motor_loop.py` | the 20 Hz loop of `cart_base` with a pretend RoboClaw: nothing on main joins it to ROS yet |
| `everything.launch.py` | the cart's own launch files together, and the Route Server |
| `paths/` | where the cart went on the trips: `whole_trip.npz` arrives, on `lost_place.npz` the cart loses its place and calls a person |
| `record_path.py`, `make_recording.py` | make such a path with the trip exam (`exam/`), and work out the sensors' data from it |
| `slow_cores.c` | takes a share of every core away, on a cloud computer only |

## On a cloud computer

It shows memory well and speed badly. As root, `--cloud --slow 0.5 --memory-mb 3400` halves every core and holds the programs to what a 4 GB board has left.
A result from there is an estimate and never a result of the Pi.

Two options try out what helps when a computer is too slow: `--stops-first` gives the stop programs priority over the rest, and `--leave-out lidar_obstacles`
goes without a program. They say so in the result: a run with them says nothing about the cart as it is on `main`.

## What it cannot show

The real drivers of the L2, C1, GPS and RoboClaw, the radio link of the pad, a camera, vibration, and a summer day. The stop itself also needs the wheels
to brake: the limits only cover the time until the command.
