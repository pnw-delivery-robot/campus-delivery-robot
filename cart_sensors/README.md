# cart_sensors: the programs that send what the real cart's sensors say

**Not tested on hardware. No part is bought.** The tests use pretend devices.

Each sensor has a page of its own in the folder `docs` beside this file: what its program sends, how to start it, what it guesses, and what to do in the first
hour with the real part.

| Program | Sensor | Sends | Its page in `docs` |
| --- | --- | --- | --- |
| `imu` | tilt sensor, Adafruit BNO085 | `/imu` | tilt-sensor.md |
| `tof` | two curb sensors, Pololu 3415 (ST VL53L1X) | `/tof/left`, `/tof/right` | [curb-sensors.md](docs/curb-sensors.md) |
| `gps` | GPS receiver, Quectel LG290P | `/gps` | gps.md |
| `near` | two ultrasonic sensors that look back, DFRobot SEN0591 | `/near/ranges` | [near-sensors.md](docs/near-sensors.md) |

One rule for all of them: a program that does not know says nothing on its topic, and says why on its own state topic (`/imu/state`, `/gps/state`, `/tof/state`, `/near/state`). None gives the
last value again. `tof` says "no ground" twice before it falls silent, because that stops the cart sooner.

```bash
cd cart_sensors && python -m pytest -q test                               # no ROS needed
```
