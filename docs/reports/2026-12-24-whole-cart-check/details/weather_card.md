# Weather card: drive or not?

Look at it before every trip. **One "no" means: do not drive.** On paper only, never tried. "Chosen" = our own careful guess.

| Check | Drive only if | Where the number comes from |
| --- | --- | --- |
| Air | 0 to 26 °C | 0: the 2D LiDAR's and the Jetson's lower limits. 26: heat sum below |
| Fan in the lid | you hear and feel it | chosen |
| Wind | under 15 mph, gusts under 25 | chosen; the weather service's wind advisory starts at 30, gusts 45 |
| Rain, fog, drizzle | none now, none forecast for the trip, path dry | chosen: several parts have no water rating |
| Snow, frost, ice | none on the route | chosen: too little grip in the simulation |
| Leaves, gravel | path clear, no wet leaves on ramps | chosen, same reason |
| Light | 30 min after sunrise to 30 min before sunset | chosen: no rear light yet |
| Strong sun | the 2D LiDAR passed a test at noon | its data sheet: up to 40 klux; full sun can be brighter |
| Coming in from the cold | dry, no water drops on it | chosen |

## What the makers say

| Part | Works at, °C | Water |
| --- | --- | --- |
| 2D LiDAR, RPLIDAR C1 | -10 to 40, switch on at 0 or more | IP54, splashes |
| 3D LiDAR, Unitree L2 | -10 to 50 | IP54 |
| Camera, OAK-D Lite | up to about 40 | none found |
| **Jetson kit** | **0 to 35** (its maker's forum) | none |
| Raspberry Pi 5 | no number found | none |
| Motor controller | -40 to 100 | water drops damage it |
| Battery | -10 to 60; **never charge below 0** (another model of the same maker) | |
| GPS board | -40 to 85 | none |
| E-stop (a sister type); relays | -40 to 70; -25 to 55 or wider | IP66; none |
| Motors, brakes, converters, headlights, IMU, curb sensors, K6 | **nothing read** | |

Read in data sheets, manuals and shop pages through a summariser.

## Heat under the lid (hand sum)

The Jetson may not get air above 35 °C, and the air under the lid is warmer than outside.

| Fan | Warmer by, at most | So outside at most |
| --- | --- | --- |
| 15 cubic feet a minute | 5 °C | 30 °C |
| **8, dirty filter** | **9 °C** | **26 °C: used above** |
| 3 | 20 °C | 15 °C |
| stopped | 37 °C | below 0: **do not drive** |

Assumed: 32 W of heat, 42 at the peak, 3 W of sun. The fan is not chosen. The Jetson's program should also stop the cart when it gets too hot; that is not written.
