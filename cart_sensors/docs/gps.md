# GPS: `gps`

**Not tested on hardware. No part is bought.** The tests use pretend devices.

Reads the Waveshare board with the Quectel LG290P receiver on USB and says where the **antenna** is on the campus map. `cart_position` knows
where the antenna sits on the cart and takes that into account.

| Topic | What |
| --- | --- |
| `/gps` | The antenna in campus metres, frame `map`, 5 a second, stamped with the time of the measurement. Variance under 0.1 m² only when it is known to centimetres: that is what `cart_position` leans on |
| `/gps/fix` | Latitude and longitude as the receiver gave them, with its own estimate, nothing shifted. The cart's logger writes it down |
| `/gps/state` | One line for people, once a second: `fixed 0.02 m, 24 satellites, corrections 1.2 s old`, `no corrections: plain 1.10 m, 20 satellites`, `silent: no fix` |
| `/gps/corrections` (in) | RTCM 3 messages for the receiver, as `std_msgs/UInt8MultiArray`: only whole ones with a right sum go through. Or `/rtcm` as `rtcm_msgs/Message` when that package is installed |

```bash
ros2 launch cart_sensors gps.launch.py port:=/dev/serial/by-id/usb-1a86_...      # `ls /dev/serial/by-id` shows the name
ros2 launch cart_sensors gps.launch.py port:=... record:=walk.nmea               # and keep every byte in a file
ros2 launch cart_sensors gps.launch.py replay:=walk.nmea                         # the file in place of the receiver, at its own pace
cd cart_sensors && python -m pytest -q test                                     # no ROS needed
python tests/gps_node_check.py                                                  # the real program with a pretend receiver, needs ROS 2
```

Give the port by its name under `/dev/serial/by-id`: the motor board is a `/dev/ttyACM` too, and which one is 0 can change. The program writes nothing
to a port before a GPS receiver has spoken on it.

**When it claims centimetres.** All of these: RTK fixed; the receiver's own estimate 0.10 m or less; corrections under 20 s old; 5 s without a jump (a place
that moves faster than 2 m/s) and without a hole of over a second, because a place that comes back fixed under trees may come back wrong; and the map's offset was checked on campus (below). Anything else gets a variance of 0.25 m² or more.
**When it is silent.** No fix, the same sentence or the same place again, more than 0.5 s late, another town, a lost cable. The cart gets along on lidar and wheels
for a while; a frozen place would hurt it.
**The Pi's clock may be wrong.** The receiver writes the UTC time of each measurement, and the program learns from the quickest fixes how the two clocks lie to
each other. If the Pi's clock agrees with UTC to 0.3 s, a fix gets its true age; if not, a guessed delay of 0.1 s (at 0.55 m/s that is 6 cm). What
waited in a busy computer is dated right both ways. If all fixes come more than 0.5 s later from some moment on, nothing claims centimetres until they are quick again. Two things it can't see: fixes
that came late from the start, and a Pi's clock that is 0.1 to 0.3 s wrong. The second dates them wrong by as much: 0.2 s is 11 cm at 0.55 m/s.

## Which place is "the same place": two traps

1. **The map's metres are a little short.** The campus map takes 110574 m for a degree north; here it is really 111065 (0.44 % more), and 0.15 %
   more to the east. That is 1.35 m between the Student Union's door and Calumet Hall's, 2.5 m at the map's southern edge. The program does **not** correct this: photo, lidar and walks went onto the map by the same formula, so
   the same latitude and longitude is the same spot. Correcting it here alone would put the cart up to 1.35 m off. The other side of
   it: wheels and lidar measure true metres, so on the map they seem to run 0.44 % too far going south. `cart_position` learns that as wheel scale. A saved 3D map
   must be made in the map's metres (from GPS by this formula), not in true ones.
2. **Two ways to count latitude and longitude, 1.33 m apart here.** Photo and lidar are NAD83(2011) products. So are the coordinates of Indiana's InCORS stations
   ([its list](https://incors.in.gov/Station%20Coordinates%20and%20RTCM%20ID%20Numbers%20(NAD83%202011).pdf) says "NAD83 (2011) Epoch 2010.0"), and a
   receiver with corrections counts like its base station. Without corrections, or with corrections by satellite, it counts in WGS 84, and the program adds 0.995 m
   east and 0.885 m south (1 January 2027; it grows by 1.7 cm a year). `corrections_in:=itrf` is for base stations that count in ITRF or WGS 84, as many private ones do.

**Nobody has checked either on campus.** The photo's own service moved its picture by 0.45 and 0.9 m within ten days (`worlds_src/indiana/meta.json`), so the map itself may be
off. Until the check is done the program adds 0.9 m of doubt on each axis, nothing claims centimetres, and `cart_position` **does not use GPS at all**.

## The check on campus (ten minutes at the corners, once corrections work)

Three corners that the 2023 photo shows sharply, read off it to about 0.2 m. In the open, but trees stand 5 to 15 m from corner 1:

| Corner | On the map: east, north (m) | Roughly at |
| --- | --- | --- |
| 1. The long walk south of the Student Union, where the walk along that building's south wall branches off east: the corner of the lawn north of it | -72.05, -35.70 | 41.584020, -87.474959 |
| 2. The long walk's south end at the drive: the red bumpy plate's corner on the lawn side, at its west end | -71.45, -260.30 | 41.581989, -87.474952 |
| 3. 55 m west of corner 2, along the drive: the lawn's south-west corner, where the narrow walk along the car park comes in | -126.35, -259.55 | 41.581996, -87.475612 |

1. Start with `record:=check.nmea` and wait until `/gps/state` says `fixed`, with corrections from the service that the cart will use.
2. Hold the antenna flat, right above the corner, on a stick that touches the ground there. Stand still for a full minute. Take a photo of the corner. Go to the next.
3. `python3 -m cart_sensors.gps_stands check.nmea` prints a line for each stand: time, seconds, east, north.
4. For each corner: map minus measured, east and north. The three answers must agree within 0.3 m. If they do not, stop: a corner was mixed up, a fix was wrong, or the
   map is stretched. Do not take the average.
5. If they agree, their average goes into `OFFSET_EAST` and `OFFSET_NORTH` in `launch/gps.launch.py`, and `DATUM_CHECKED` becomes `"true"`. Put the three lines
   into `log/LOG.md`. An offset near 0 means that all of the above is right; near (+1.0, -0.9) or (-1.0, +0.9), that one side counts the other way than we think.
6. It holds for that corrections service only. Another service: check again.

Do not commit a recording of a person's walk (rule 3 of `CLAUDE.md`); one of the cart is fine.

## The receiver

- **Speed 460800**, on Linux a `/dev/ttyACM` (USB chip CH343) with no driver to install. It starts at **10 fixes a second**, up to 20; the program passes on 5
  ([Waveshare](https://www.waveshare.com/wiki/LG290P_GNSS_RTK_Module)).
- **Sentences used:** GGA (place, quality, satellites, age of the corrections), GST and PQTMEPE (its own error; the worse one counts). The program switches
  these on and RMC, GSV, GSA, VTG and GLL off. **Settings are lost with the power** unless saved, so it sends them again whenever the estimates are missing, and saves nothing itself.
- **Quality in GGA:** 1 plain, 2 satellite-corrected, 4 fixed, 5 float. Galileo's free corrections by satellite also come as 5, with station 9002 (BeiDou's 9001): 0.2 m at best, never centimetres.
- **By hand**, with any terminal program (each line ends with Enter, CR and LF):

  | Line | Does |
  | --- | --- |
  | `$PQTMVERNO*58` | says its firmware. early ones have no GST, or write it with too few digits ([SparkFun's forum](https://community.sparkfun.com/t/lg290p-v04-beta-firmware-fixes-gst-issue/63419)); then PQTMEPE alone counts |
  | `$PQTMCFGRCVRMODE,W,1*2A` | makes it a rover (2 is a base station: then no sentences come). Needs the two lines below |
  | `$PQTMCFGFIXRATE,W,200*6A` | 5 fixes a second. Not needed; needs the two lines below |
  | `$PQTMSAVEPAR*5A` | keeps the settings without power |
  | `$PQTMSRR*4B` | restarts it |

  Source: Quectel's [protocol specification 1.1](https://docs.sparkfun.com/SparkFun_RTK_Postcard/assets/component_documentation/quectel_lg290p03lgx80p03_gnss_protocol_specification_v1-1.pdf).
  That 200 ms is allowed is a guess: it names no list.
- **Recording without ROS**, on Linux: `stty -F /dev/ttyACM0 460800 raw -echo`, then `printf '$PQTMCFGMSGRATE,W,GST,1*0B\r\n$PQTMCFGMSGRATE,W,PQTMEPE,1,2*1D\r\n' > /dev/ttyACM0`,
  then `cat /dev/ttyACM0 > walk.nmea`. Without the middle step the file has no error estimates and nothing in it will claim centimetres.

**Why not a ready-made driver?** `nmea_navsat_driver` (BSD, 2.0.1 of August 2023, on Jazzy) reads GGA and GST, but stamps with the time of arrival and passes on repeated, late and jumping fixes.
It only reads, so no corrections can reach the receiver while it holds the port, and it ends when the cable is pulled.
Campus metres, the two ways to count and the honest variance would still be ours. We found no ROS driver made for the LG290P.

## Corrections: what is missing

Without them the receiver is good to about 0.7 m (maker, open sky), and `cart_position` does not use that. Needed:

1. **An account.** InCORS is free, but somebody has to [sign its user agreement](https://incors.in.gov/rtk.aspx); INDOT then sends the address and password. The nearest station is in Gary, 19 km away.
   The password never goes into this repo.
2. **Internet on the cart**: a phone's hotspot.
3. **A program that fetches them.** `ntrip_client` (MicroStrain, MIT, 1.4.1 of April 2025, on Jazzy) with `rtcm_msgs` (BSD, 1.1.6). It sends `/rtcm`, which `gps` listens to. A network service wants to know where
   the cart is: remap its `fix` to `/gps/fix`. Set its parameter `rtcm_message_package` to `rtcm_msgs`. Not installed and not tried here.

## The first hour with the real board

1. Antenna on, outdoors, open sky. Plug it into the Pi. `ls -l /dev/serial/by-id` shows it: write the name down.
2. Any terminal program at 460800: text that begins with `$GN...` comes. Send `$PQTMVERNO*58` and write down the firmware.
3. Start `gps`. `/gps/state` leaves `silent` within a minute (cold start: 28 s, maker).
4. It must show an error in metres, not `error unknown`. If not, the receiver did not take the settings: look at what it answers with `record:=`.
5. Compare `/gps/fix` with a phone's map: within some metres.
6. `ros2 topic hz /gps`: 5. `ros2 topic delay /gps` with the Pi's clock set from the internet: that is the real delay. Put it in place of the guess `DELAY` in `gps_fix.py`.
7. Hold a hand over the antenna, then a metal pan: does the estimate grow, does it go silent? Note how long until it is back.
8. Pull the USB cable and plug it in again. It must come back by itself.
9. Walk 50 m and back with `record:=`, and play the file back.
10. With corrections: how long until `fixed`? Then do the check on campus. In `fixed`, does the state show the corrections' age? If it doesn't, nothing will ever claim centimetres: tell whoever keeps this program.

## Guesses in it

The 20 s for old corrections, the 0.1 s delay, the 0.9 m of doubt (the size of the trap), 0.12 m after the check (three corners at 0.2 m), and the least errors 0.5, 1.0 and 1.5 m for fixed but doubted or float,
satellite-corrected and plain. That a real receiver never gives the same last digits twice is how such receivers behave, not something we saw on this one.

**What it cannot see.** A receiver that is sure and wrong: fixed on the wrong count of waves beside a tall wall (some decimetres, steady), or a place that creeps away slower than 2 m/s. `cart_position`
compares with wheels and lidar for that. And corrections from a service that counts the other way than the one of the check: 1.33 m off, and it claims centimetres. The state doesn't name the station.
