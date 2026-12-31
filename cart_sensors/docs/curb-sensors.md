# Curb sensors: `tof`

**Not tested on hardware. No part is bought.** The tests use pretend sensors.

Reads the two Pololu 3415 boards (ST VL53L1X) on the front rail. Each looks at a near and a far spot on the ground, 0.37 and 0.62 m ahead of it. `curb_detector` works out from the two whether
the ground ahead falls away.

> **Try one outdoors before the big order.** ST itself calls this chip ["an indoor sensor, or at least a shade sensor"](https://community.st.com/imaging-sensors-49/has-anyone-tested-the-vl53l1x-to-measure-pastures-pointing-down-outdoors-with-sunlight-from-14-to-93-6-klux-5607).
> Somebody who pointed three of them at grass in the sun got useful readings a third of the time, in short mode too. Then our cart stands still: a spot that sends no light back counts as a drop. That is safe, but it is no delivery.
> The two boards cost $46. An hour with them on sunny concrete and asphalt tells whether another sensor is needed. **What they have to reach is in the next chapter.**

| Topic | What |
| --- | --- |
| `/tof/left`, `/tof/right` | `sensor_msgs/LaserScan` with two ranges in m: near, far. About 18 pairs a second with pretend sensors, stamped with the time when the near one's measurement began. `inf`: no light came back |
| `/tof/state` | One line for people: `left=ok right=ok`, or why a side is silent |

```bash
ros2 run cart_sensors tof --ros-args -p measure_flat:=true                # first, once: the cart still on a flat floor, 10 s
ros2 run cart_sensors tof
cd cart_sensors && python -m pytest -q test                               # no ROS needed
python tests/tof_node_check.py                                            # the real program with pretend sensors, curb_detector and safety_monitor; needs ROS 2
python cart_sensors/test/edge_at_an_angle.py                              # sums: does it stop in time
```

| File | What it does |
| --- | --- |
| `vl53l1x.py` | One chip: its registers, one measurement |
| `tof_core.py` | Starts both, asks them in turn, decides what may go out, corrects for how they sit |
| `i2c_bus.py`, `reset_pins.py` | The Pi's side: the I2C wires and the two reset wires |
| `tof_node.py` | The ROS program |

## The sun test: pass or fail

Sensor 0.25 m above the ground, looking down 28 degrees, as on the cart. Full sun around noon, nobody's shadow on the two spots. One run of five minutes each on pale concrete, dark asphalt and wet ground, and one on the
same concrete in the shade to compare:

```bash
ros2 run cart_sensors tof --ros-args -p measure_flat:=true -p seconds:=300.0        # says "sees well enough here: yes" or "NO"
```

| Both spots, near at 0.45 m and far at 0.67 m | Pass | Why |
| --- | --- | --- |
| good readings | **99.5 of 100 pairs with both spots good**, which is 17.9 of the 18 pairs a second that the cart gets while driving. For each spot by itself: 0.25 % lost at most | two lost pairs among three count as a drop. At 0.5 % the cart stops for nothing about once in a ten-minute trip, at 1 % some four times, at 2 % seventeen times |
| tremble (one standard deviation) | **10 mm at most** | with 15 mm it takes a legal ramp for an edge about twice a trip |
| the distance, compared with the shade | within 10 mm | more tilts what the cart believes about the ground |

By sums, with losses that come by chance. If they come in bunches, as under moving leaves, each bunch is one stop. While it measures, the program looks at four spots in turn, so it makes some 4.5 rounds a second and not 18; the shares are the same.
Another sensor has to reach the same numbers: a near and a far distance for each side, at least ten pairs a second.

## Nobody drives before the flat floor was measured

The program sends nothing until it knows what each sensor reads on a flat floor. Bracket, board and chip each turn the view by some degrees, and 3 degrees make a 9.5 cm edge look like 7. `measure_flat`
also finds out which way round the board sits. It prints one line for `params/cart.yaml`, under `sensors.tof`:

```yaml
    flat: {left: top 0.447 0.667, right: top 0.447 0.667}
```

`top` is the part of the receiver that sees the near spot. A board that sits askew, distances that do not fit the drawing, a bracket that looks more than 4 degrees too
far up or down, and a floor whose middle does not lie between its two ends are refused.

**It cannot see everything: stand where the floor is flat from the wheels to a metre ahead, for both sensors.** Ground 3 cm lower, or a 1:12 ramp that begins 10 cm ahead, is still taken for flat. Together with
a bracket that sits 3 degrees off, 6 cm lower is too.

**Measure again after every knock; nothing tells you that it is needed.** By sums, a bracket that was knocked 5 degrees down still sees a 12 cm edge come, but a cart that is switched on right before one gets `ok`.

## What stops the cart

| What happens | What the program does | `/cmd_vel` is zero after (run with the real stop programs, 0.4 m/s) |
| --- | --- | --- |
| an edge of 10 cm | sends what it sees | about 0.1 s |
| no light comes back: too dark, too bright, too far | `inf` | about 0.1 s |
| a sensor dies, or the wires hang | three failures in a row, then "no ground" twice, then silence and a new start every second | 0.02 to 0.17 s |
| it answers but never measures | the same after three times 0.06 s | 0.18 to 0.23 s |
| **the very same numbers again and again** | the same after five, light and noise included | 0.2 s |
| **dirt: a spot that looks 5 cm too high while the cart rolls a metre** | silence. Needs `/odom` | after 1.2 m of way |
| the chip lost its power for a moment and forgot everything | found at the next question; a new start | as a dead one |
| the program dies | nothing | 0.4 s |
| the Pi is too busy to fetch the answers in time | those readings are lost, the sensor is not started anew, and the state says that it was the computer | 0.4 s after the last good one |

A single question without an answer costs one reading and stops nothing. One wrong bit does the same, except in the answer to "are you ready" before a measurement and to "which part do you use": then that sensor
starts anew and the cart stands for some 3 s. After each new start the first ten rounds are thrown away, so a stuck sensor does not get its old numbers out once a second.

## The third one, in the middle (drawn, not programmed)

`params/cart.yaml`, `sensors.tof.middle`: on the front of the 2D LiDAR's stool, straight ahead, as high and as steep as the other two. It closes the strip between them (a quick simulation: 1 of 180 holes missed, no kerb).

- **Wires, a proposal the wiring task has not looked at:** 3.3 V, 0 V, SDA and SCL spliced into the right sensor's cable, because the splitter's five ports are full. Reset: GPIO19, pin 35, which nothing uses. Not pin 24: that one stays empty on purpose.
- **Address:** 0x2C. The other two move to 0x2A and 0x2B; nothing else is on this bus.
- **What the programs still need, all of it stop code:** `tof_core.OWN` and `tof_node.PINS` a third side; `curb_detector` a third state, its own drop and "silent" for it; `safety_monitor` must stop when the middle one is silent, as for the others.
  `measure_flat` once for three. The two programs that make readings up (`exam/`, `tests/false_stops/`) a third ray fan.
- **Buy it after the sun test** (test 7a, with the first two). If those fail in the sun, this one would too, and their fallback needs the money.

## What it does not see

- **Turning on the spot beside an edge** is not covered. An edge met almost along it is, in this drawing: each sensor looks 18 degrees outward, so its near spot lies 2 cm outside the middle of the tyre and its far one 6 cm outside
  the whole cart. By sums, at 0.55 m/s and with the braking `cart_perception` assumes (nobody has measured it), the cart stands 0.44 m before a 10 to 15 cm edge met square on, and further from it at every other angle. Looking straight ahead it stood 0.47 m before,
  0.12 m at 70 degrees off square, and at 75 and beyond a tyre went over. The price: a drop that runs along the path closer than about 10 cm to the tyre stops the cart, and so may a wall or a hedge that close.
- **A hole in the casters' track, until the programs know the third sensor.** Turned outward, the two views leave a strip in the middle of the cart that nobody looks at, up to about 23 cm to each side, and the casters roll in it (15 cm).
  With these two alone the simulated cart drove into 32 of 180 holes 30 to 40 cm wide, 1 of 180 looking straight ahead. **So nobody may drive with turned sensors before the third one is read.**
- **Dirt in the first metre**, dirt without `/odom`, and dirt that happens to read like flat ground with a little tremble.
- **A window of a building or a reflector far below** (over 1 m deep): from some 2.3 m on a strong echo can come back as a short distance ([ST community](https://community.st.com/imaging-sensors-49/vl53l1x-uld-short-range-behaviour-when-target-is-located-outside-of-measurement-range-39377)). Ground
  would have to throw enough light back over 4.5 and 6.5 m; ST's reach is a third of that.

## Choices

1. **One measurement at a time.** The chip could go on by itself while we move its view for the next one. Then a program that is a few ms late takes the far spot for the near one, and the answer does not tell.
   [It happened to others](https://forum.pololu.com/t/vl53l1x-multisensor-with-two-zones-each/24867). So the chip stands still while its view changes, and the view is read back with each answer.
2. **16 x 6 receiver pads for each spot, not the smallest part of 4 x 4** that the placement study took. With 4 x 4 ST reaches [0.45 m on dark grey](https://www.pololu.com/file/0J1506/vl53l1x.pdf) (table 9), and the far spot is 0.67 m away. With 8 x 8 it is 1.19 m.
3. **20 ms for a measurement.** With 15 ms far things more often came back as near ones (same thread as above).
4. **Our own reader.** No ROS 2 driver we found reads two zones. The chip's register numbers and start settings come from ST's driver as Adafruit's library carries them (`adafruit-circuitpython-vl53l1x` 1.2.9, MIT); nothing has to be installed.

## Wiring

I2C on the Pi's pins 3 and 5, 400 kHz (`dtparam=i2c_arm_baudrate=400000`). Reset wires (XSHUT): left GPIO25, pin 22; right GPIO18, pin 12 (GPIO12, pin 32, until 31 December: that pin now belongs to the rear sensors' serial port and would put 3.3 V on an input that takes 2.8). Both chips start with the same address, so the program switches both off and wakes them one by one.
**The Pi must never drive a reset wire high:** that input is not level shifted and the board pulls it up to 2.8 V itself ([Pololu](https://www.pololu.com/product/3415)). The program only pulls it low or lets go.

The tilt sensor on the same wires can hold them up; the page of `imu` recommends another wire for it. This program works with either.

## The first hour with the real parts

1. **Pull the film off both sensors.** `i2cdetect -y 1` shows `29`.
2. On a flat floor, cart still: `measure_flat`. It says how much light comes back (under 1 the chip sees nothing), how much is lost and how much it trembles. Note the numbers.
3. **The sun test above.** This decides whether the sensor stays.
4. Put the line into `params/cart.yaml`, start `tof`: `/tof/state` says `left=ok right=ok` within 2 s, `ros2 topic hz /tof/left` about 17.
5. Cover the left one: `/perception/safety` says `drop-off`, `/perception/curb` says `left=drop`. The same on the right: are left and right the right way round?
6. Pull one plug, then both: the cart stops, the state says why. Put them back: `ok` after 2 s.
7. Let it stand for ten minutes: how often does the state change? A living sensor should never be called stuck.
8. Motors on, wheels in the air: does it still say `ok`?
9. Push the cart by hand to a real curb, square on, at 45 degrees and almost along it (5 and 10 degrees), motors off: at what distance does `drop` come? It must come before the tyre reaches the edge.
10. `top` on the Pi. Here it took 8 % of one core of a cloud computer, the pretend sensors included.

## Guesses in it

How long a start takes on top of the 20 ms (4 ms), that a measured but unchecked state is number 19, how much a living sensor trembles, 1.2 degrees from pad to pad, and all numbers of light in the pretend sensor.
