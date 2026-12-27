# The cart's log: why did it stop?

The cart writes down what it was told, by whom, and why it stopped. It starts with `control.launch.py`; you do nothing.
**Tested with made-up messages and the real ROS 2 recorder on a cloud computer (26 Dec 2026), not on the Pi or the cart.**

## Plug in a laptop and read it

1. Connect the laptop to the cart: a network cable to the Pi, or the cart's own Wi-Fi. Neither is set up yet. `ssh cart@cart.local`
   must work once; `cart` and `cart.local` are examples, use the names given to the Pi.
2. Once per laptop: `pip install mcap-ros2-support` (no ROS needed).
3. In the repo on the laptop:

```
python tools/read_log.py --from cart@cart.local
```

It copies the newest log into `cart_logs/` and prints it, for example (a made-up drive):

```
  since start  time      what happened
       0:00.0  14:00:00  now the cart drives itself
       0:02.0  14:00:02  STOPPED by the safety monitor: no fresh data from the 2D LiDAR.
       0:03.0  14:00:03  nobody drives: the sensor is back; self-driving waits for Start on the gamepad (or R on the keyboard)
1 stop. The last one, 0:02.0 after the start: STOPPED by the safety monitor: no fresh data from the 2D LiDAR.
```

Creeping with a dead LiDAR (`docs/drive-by-hand.md`) shows up as "a person creeps the cart along WITH A SILENT LIDAR", each time.

`--list` shows which logs there are. `python tools/read_log.py cart_logs/0007_...` prints an older one you already have. The `.mcap` files also open in Foxglove.

## What is in it

The list is `cart_bringup/config/log_topics.yaml`: commands before and after the safety monitor, its reason, stop and drop flags, who
drives and which pad may, and the warnings of all programs. Wheel speed, GPS, battery and motor faults are on the list too, but no
program on the cart sends them yet.

**Never in it:** camera pictures, LiDAR points, or the tracks of people around the cart (`CLAUDE.md` rule 3). GPS says where the cart
was, not who was there. Do not commit logs to the repo.

## Limits

| | |
| --- | --- |
| size | about 75 MB an hour, measured with every topic on the list sent at its expected rate |
| kept | the newest 2 GB, about 27 hours; the oldest files are deleted. At least 2 GB of the disk stay free |
| one file | 10 minutes or 50 MB |
| power cut | what was written up to about 2 seconds before survives, and a cut file still reads. Tried by killing the programs, not by pulling a plug |
| disk full, logger hung or dead | the cart drives on. Sending a message took at most 6 ms with the logger running, hung, killed, or its disk full. It is started again by itself |

The time of day can be wrong: a Pi without a clock battery starts at an old date until it finds the internet. The time since the start is right.

Without the logger: `control.launch.py log:=false`. Checks: `tests/test_cart_log.py`, and with ROS 2 `tests/cart_log_check.py`.
