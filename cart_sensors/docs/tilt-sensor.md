# Tilt sensor: `imu`

**Not tested on hardware. No part is bought.** The tests use pretend devices.

Reads the Adafruit BNO085 on the deck and says how the cart leans and turns.

| Topic | What |
| --- | --- |
| `/imu` | `sensor_msgs/Imu`, frame `imu`, 100 a second, stamped with the time of the measurement. Orientation in the cart's axes (x forward, y left, z up). Its yaw has no north, starts at 0 with the chip and drifts slowly (0.5 degrees a minute, maker): use differences only. Turning rate with I2C only (over the serial wire its covariance begins with -1: "not there"). Acceleration has gravity in it |
| `/imu/state` | One line for people: `ok`, or why nothing goes out |

```bash
ros2 run cart_sensors imu                                                 # over I2C, as the wiring is drawn
ros2 run cart_sensors imu --ros-args -p reader:=rvc -p yaw_left:=1        # over one serial wire, /dev/ttyAMA3
ros2 run cart_sensors imu --ros-args -p measure_level:=true               # the tilt zero, 5 s standing still on a flat floor
cd cart_sensors && python -m pytest -q test                               # no ROS needed
python tests/imu_node_check.py                                            # the real program with pretend chips, needs ROS 2
```

| File | What it does |
| --- | --- |
| `imu_core.py` | Decides which readings may go out, and turns them into the cart's axes |
| `imu_rvc.py` | The chip over one serial wire ("UART-RVC") |
| `imu_i2c.py` | The chip over I2C |
| `imu_node.py` | The ROS program: opens, publishes, tries again every second |

**When it is silent.** Nothing goes out when the chip does not answer, a message is broken or late, a number is impossible, the tilt does not agree with
gravity, it leans over 45 degrees (the cart has fallen over, or the board sits another way than `chip_deg` says), or it turns faster than any cart (3 degrees and 360 degrees a second). After a restart of the chip or of the program it stays silent for 0.6 s,
because yaw begins at a new zero and everybody who takes differences must see a gap. The wheels' program stops `/odom` without `/imu`, and
the safety monitor stops the cart without `/odom`. `cart_position` by itself keeps the last tilt for ever.

**The same numbers again and again.** A running counter shows that the chip lives, so a repeated message is dropped at once. If the counter runs and every number stays
exactly the same for 1.0 s, it is silent too. Orientation may repeat for minutes on a cart that stands still (steps of 0.01 degree). The acceleration
should not: its step is 0.001 g on the serial wire and 0.0004 g on I2C, and a sensor of this kind trembles by about one such step. That is our estimate, nobody measured it.
`measure_level` prints the longest repeat it saw. If that is over 0.2 s, raise `FROZEN` before the cart drives. 

**What it cannot see.** Gravity says nothing about yaw, so a yaw that is wrong with a good tilt goes out as `ok`:

- **Yaw that counts the wrong way round** (serial wire only). The maker's own program gives a yaw that falls when the chip turns left; which way the serial mode counts is written nowhere
  we found. With the wrong sign the cart takes a left turn for a right one. The wheels' program notices only turns that are quicker than about 0.1 rad/s, after some 35 degrees, and then goes on.
  So over the serial wire `imu` stays silent until somebody has turned the board by hand and starts it with `yaw_left:=1` or `-1`.
- **A yaw that stands still** while the rest trembles (serial wire: there is no gyro to compare with). The wheels' program notices turns that are quicker than about 0.2 rad/s.
- **A board turned on its place** (x arrow to the back or the side, `chip_deg` not set): yaw is right, roll and pitch are swapped or have the wrong sign. Lying flat nothing shows. Step 4 below does.
- **A tilt that is off by up to 14 degrees**, by warmth or a knock: under that, gravity is taken for a curve or a push. Measure the tilt zero again after a knock.

**Settings.** `pose` comes from `sensors.imu` in `params/cart.yaml`. Two lines can be added there once they are known: `level_deg: [roll, pitch]` from
`measure_level`, over 5 degrees refused, and `chip_deg: [roll, pitch, yaw]`, how the chip's own axes lie on the cart. Now both count as 0: the chip's x arrow points forward and its
z up. In the data sheet's figure 4-1 the chip's dot is at the far left corner, x runs to the right and y away from you: compare with the arrows printed on the board.

## Which wire: the serial one

The drawing puts the chip on I2C with the two curb sensors. The program does that, but the maker's own papers speak against it:

- *"If the BNO085 is polled and it has no data to send it will stretch the clock until it has data to send"* ([data sheet](https://github.com/slgrobotics/bno08x_ros2_driver/blob/main/docs/BNO080_085-Datasheet.pdf) 1.17, 1.2.2.2): while it
  does, the curb sensors get no answer either. The line that would tell us when to ask (INT) is not wired, and neither is the reset line.
- The Pi 5 has another I2C part than older Pis (a Synopsys one in the RP1 chip), so [Adafruit's warning](https://learn.adafruit.com/raspberry-pi-i2c-clock-stretching-fixes) about the Pi's stretching fault is not about it. But its Linux driver
  calls a wire that is held for 10 ms stuck ([source](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/drivers/i2c/busses/i2c-designware-master.c)), and 10 ms is just how long this chip may hold it. We found nobody who measured the two together.
- The serial mode is made for small robots on wheels, speaks by itself, has a sum in every message, and a dead chip cannot hold up the curb sensors. Price: no turning rate, and yaw in steps of 0.01 degree.

The change, for whoever keeps the wiring: the IMU cable's blue wire goes from the hub's SDA to the **Pi's pin 21** (GPIO9, receive); the yellow one (SCL) goes away; red and black stay. On the
board, the solder jumper **P0** is closed, or P0 is wired to 3.3 V. In the Pi's `config.txt`: `dtoverlay=uart3-pi5`, which makes
`/dev/ttyAMA3` ([pin table](https://deepbluembedded.com/raspberry-pi-5-pinout-datasheet-schematic/)) and also takes pin 24. Both are free in the wiring files of 30 December. **Not pin 10**, as this page said first: since
that day's drawing pins 8 and 10 carry the motor commands.

**Is its heading good enough without the turning rate? Yes, in simulation.** 24 whole trips with each, the same made-up walks, GPS errors and sensor errors: the cart lost its place in 6 with the serial
wire and in the same 6 with I2C, and in 7 with a perfect sensor. In the middle trip its heading was within 1 degree for 95 % of the way, with both. What would spoil it is one thing the maker
warns of: the chip can take a slow, steady turn for its own error. In our worst guess of that, 4 of 4 trips lost their place (tried with the serial wire; I2C uses the same chip). Step 7b below looks for it.

With I2C as drawn: set the bus to 400 kHz (`dtparam=i2c_arm_baudrate=400000`; Adafruit found that it works best). At 100 kHz the chip alone takes most of the bus.
After each full set the program leaves the bus alone until 6 ms after that set began, and it sets the bus's timeout to 30 ms for everybody on it.

## Why our own reader

1. Ready-made for ROS 2 there is `bno08x_driver` ([bnbhat](https://github.com/bnbhat/bno08x_ros2_driver), and [slgrobotics'](https://github.com/slgrobotics/bno08x_ros2_driver) fork, which its author runs on Jazzy): 0.1.0, Apache-2.0, never released for Jazzy, I2C only. It stamps with the time of arrival, waits 2 s before it notices a dead chip and does not say that the chip restarted.
2. Adafruit's Python library (`adafruit-circuitpython-bno08x`, MIT, last changed December 2026) needs Blinka, waits up to 5 s inside a call, gives the last reading again when nothing new came, and notes itself that it keeps the oldest of a batch.
3. Freezing at the last value is the one thing that must not happen here, so we would have to check every byte again anyway. The serial message is 19 bytes, and our two readers use nothing but Python's own library.

## The first hour with the real board

1. Look for the printed axes. Decide `chip_deg`. With the serial wire: P0 closed before power.
2. Serial: `stty -F /dev/ttyAMA3 115200 raw && timeout 1 cat /dev/ttyAMA3 | xxd | head` shows `aaaa` every 19 bytes. I2C: `i2cdetect -y 1` shows `4a`.
3. Start `imu`. `/imu/state` says `ok` within 2 s, `ros2 topic hz /imu` 100.
4. **Nose up by hand: pitch goes negative. Left side up: roll goes positive. Turn left: yaw grows.** On the serial wire the maker's text and the maker's example disagree about pitch and roll. We follow the example (`imu_rvc.py`).
   **Which way yaw counts on the serial wire is a guess**, and no program will notice if it is wrong. Start with `yaw_left:=1`. If yaw falls when you turn the board left, it is `-1`. Then write it into `params/cart.yaml` as `sensors.imu.yaw_left`.
   If roll or pitch is wrong, correct `_message` there, or `chip_deg`. Until all three are right, nobody drives.
5. Lean it by 30 degrees each way for 5 s: still `ok`. If it says that the tilt does not agree with gravity, step 4 was wrong.
6. Bolt it down. Flat floor, nobody touches the cart: `measure_level`. Turn the cart round on the same spot, once more. The middle of the two goes into `level_deg`: that takes the floor's own slope out.
7. Leave it still for ten minutes and read yaw before and after. Over 5 degrees is worth a look.
   **7b.** Then turn the cart by 90 degrees, evenly, in a minute and a half: about 1 degree a second. Yaw has to say 90, within 3. Do it to the left and to the right. Less means that the chip took the turn for its own error: tell the team before it drives by itself.
8. Motors on, wheels off the ground: still `ok`? How much do roll and pitch tremble?
9. Pull its plug while it runs: `/imu` stops, the state says why, the cart stops. Put it back: it returns by itself, after 0.6 s of silence or more.
10. I2C only: run the curb sensors at the same time for an hour. Count their missed readings and look for `controller timed out` in `dmesg`.
11. `top` on the Pi: here it took 3 % of one core of a cloud computer over the serial wire.

## Guesses in it

The 6.6 ms from movement to message (the maker's figure for I2C, taken for the serial wire too), the limits for jumps (3 + 360 degrees a second) and for gravity (2.5 m/s2 over a second), the 1.0 s above, and that the
serial counter begins at 0 after a restart. That Adafruit's board has the crystal which the serial mode needs is not something we read; Adafruit sells and documents it for that mode.
