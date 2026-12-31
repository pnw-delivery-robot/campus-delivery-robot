# Ultrasonic sensors behind the cart: `near`

**Not bought, not tested on hardware.** Picked on 31 December 2026 in simulation: [the report](../../docs/reports/2026-12-31-never-onto-things/README.md). The tests use pretend sensors.

Nothing else on the cart looks straight back: the 3D LiDAR looks forward and down, the 2D one is hidden by the frame. Two DFRobot SEN0591 (a DYP A22) sit on the
rear top cross rail under the cargo box, 15 cm left and right of the middle, 35 cm up, and look straight back. Where exactly: `sensors.near` in `params/cart.yaml`.

| Topic | What |
| --- | --- |
| `/near/ranges` | `sensor_msgs/Range`, one for each sound, about 16 a second for both together. `header.frame_id` is `near_1` (left) or `near_2`, its number on the wires. `inf`: no echo |
| `/near/state` | One line for people: `near_1=ok near_2=ok`, or why one is silent |

```bash
ros2 run cart_sensors near --ros-args -p give_address:=2      # once, for the right one, alone on the wires: from the factory both are number 1
ros2 run cart_sensors near
cd cart_sensors && python -m pytest -q test/test_near.py      # no ROS needed
python tests/near_node_check.py                               # the real program with pretend sensors, needs ROS 2
```

| File | What it does |
| --- | --- |
| `near_core.py` | What goes over the two wires: the question, the answer, its sum, who is asked next |
| `near_node.py` | The ROS program: opens the port, publishes, tries again every second |

**What the safety monitor does with it** (`sensors.near.fitted: true` in `params/cart.yaml` switches it on). An echo says how far, not in which direction, so the thing
is taken to stand anywhere on that arc. The cart slows down and stops before it when it backs up or swings its tail there. An echo never frees what a LiDAR saw.
A sensor that says nothing for 0.6 s, or the same number while the cart rolls 10 cm (ice, a loose cable in front of it), means "nobody looks there", not "free": the cart still backs up,
at 0.2 m/s at most, and stops for what it remembers. Every sensor gets its settings before the first question and again after each silence.

**What it misses.** Drop-offs. Things under about 15 cm close behind. Boards that stand slanted send the sound away. Thin poles and thick cloth answer weakly: car makers warn of both. A sensor
with snow, ice or mud on it may say "no echo". So wipe both and **hold a hand in front of each before each trip**: until a sensor has heard something since it was switched on, it counts for
nothing and the cart backs at 0.2 m/s at most.

**Wires.** RS485: both sensors on the same two wires (white A, yellow B), red 5 V, black 0 V. A 3.3 V converter (Waveshare TTL TO RS485 (C)) sits at the Pi's pins 32 (send) and 33 (receive), with
`dtoverlay=uart4-pi5` in `config.txt`. Pin 32 resets the right curb sensor today, so that wire moves to pin 12 first and `tof` starts with `reset_right:=18`.

## Guesses to settle in the first hour with one real sensor

1. **What does it say to open air?** The maker prints no number for "no echo". The program takes 65533 and everything from 1.6 to 3.2 m for it; any higher number is a fault and makes it silent. If it is 0, the program stays silent, which stops nothing and frees nothing.
2. **Does it hear people?** 0.1 to 0.7 m, dry and wet: somebody in a thick winter coat, a child, a dog, a 4 cm pole. Two of three readings must be right, or it does not go on the cart.
3. How wide is the cone for a leg at 0.3 m and at 0.6 m? The code takes 30 degrees to each side.
4. Closer than 2 cm: what does it say? The outline that the cart keeps free ends 4 cm behind the sensor.
5. Does the asphalt answer? Stand on rough ground and read for a minute: nothing under 0.7 m may come.
6. Does the converter turn round by itself between sending and listening? Its page shows only two data pins, so it must, but does not say it.
7. Weigh it with its cable.
