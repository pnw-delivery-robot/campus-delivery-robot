# What each team has to find out so the CAD can be real

Written 2026-12-02. The cart in `cad/` is a concept: the parts inside it are boxes, and many of their sizes
are stand-ins. `params/components.yaml` marks them `size_source: typical` or "not re-read". This list is what
turns those into real numbers.

**Done, for every item, means:** the exact product (link), its datasheet or drawing, outer size, mass, mounting
holes, where its cables leave, and what it needs around it (air, a window, a clear view). Put the numbers in
`params/components.yaml` with `size_source: datasheet` and the link, then run `python tools/placement_eval.py`.
Existing research goals are named in brackets; the rest are new.

## Mechanical (Adrian)

1. **Frame**: which members are 2020 and which 2040, where they run, and how the base plate (material,
   thickness) fixes to them. The tray is drawn 600 × 360 × 120 mm with no frame in it. [RG-A1]
2. **Tray height**: the 20 Ah battery stand-in is 110 mm in a 111 mm space. Decide the real tray height once
   Electrical names the battery; every millimetre comes out of the cargo tub or the ground clearance. [RG-A2]
3. **Suspension stops**: the inboard motors hit the tray at ±10° / ±15°. Raise or notch the tray, or move the
   motors. [D-005]
4. **Pivots and differential**: bearing sizes, shaft diameters, and the real differential (bar or gears) with
   the space it takes above the tray.
5. **Wheel axle support**, so the gearmotor shaft carries no load. [RG-A3]
6. **Sensor mounts and windows**: LiDAR notch (what must stay clear around it), camera window (material,
   thickness, how close the lens sits), ToF brackets at 0.25 m and 28° down with a window, ultrasonic holes
   higher up and tilted about 20° up.
7. **Shell**: wall thickness, how it splits into printable panels, how panels fix to the frame. [RG-A4]
8. **Lid**: hinge part, gasket, opening angle, and what the open lid sweeps (antennas must clear it).
9. **Openings**: E-stop button, main switch, charge port, cable glands, air inlet and outlet for the Jetson.
10. **Cargo tub**: a real tub or bag product and its outside size.
11. **Mass by part**, once the above exist: the sim uses one lumped 22.8 kg body.

## Mechatronics (Ian, Hunter)

1. **Wheel and hub**: the exact product, diameter, width, bore, mass. The budget says 6–8 in pneumatic, the
   CAD and sim use 150 mm solid. A bigger wheel changes ground clearance, the envelope and the gear ratio. [RG-D1, RG-D3]
2. **Motor**: confirm the Pololu item number, its length with the encoder, shaft size and flat, mounting face,
   and the bracket and hub products with their hole patterns.
3. **Six motors on one RoboClaw 2x30A**: three per channel, wire gauge, where the controller sits and how it
   sheds heat, which encoders are read and by what. [RG-D2]
4. **Braking**: can the motors and the RoboClaw stop the cart at 2.5 m/s², and where does the energy go? The
   curb stop in the sim depends on it. [RG-D4]
5. **Turning**: the sim cannot skid-steer at rated torque. Steering, stronger motors or geometry. [RG-D7]
6. **IMU**: where on the rigid frame, which way round, how far from motor leads.
7. **Motor leads**: the route from each wheel through the rocker and bogie pivots into the tray, with slack
   for full suspension travel.

## Electrical (Samudra, JacJac)

1. **Battery**: the exact 24 V 20 Ah LiFePO4 product, its length, width, height, mass, where the terminals
   and the charge lead are, and its BMS limits. It is the biggest box in the tray and the biggest unknown. [RG-E1]
2. **Charger and charge port**: connector, and where the port goes on the shell (agree with Adrian).
3. **Converters**: products and sizes. The Jetson needs 9–19 V at up to 25 W, not the 24 V bus; 5 V and 12 V
   loads listed with their currents.
4. **Fuse block, main disconnect, contactor, E-stop button**: products, sizes, panel cut-out, and a wiring
   diagram showing that the E-stop cuts motor power physically.
5. **Wiring diagram with wire gauges and connector types** for every run in the cable table of
   `docs/reports/2026-12-02-placement/`, so harness paths and glands can be drawn.
6. **Teensy**: the carrier or PCB it sits on, its size and mounting; which pins go where.
7. **ToF wiring**: two VL53L1X on one I2C bus over about 0.46 m each: pull-ups, an XSHUT line per sensor,
   or an I2C extender.
8. **Power budget**: average and peak watts, so the 20 Ah choice is checked against real run time.

## Perception (Jih, Justin)

1. **Jetson Orin Nano Super kit**: real outer size with fan and SSD fitted, mounting holes, where air must
   come in and go out, connector sides (which wall it faces).
2. **OAK-D Lite**: mounting holes, the real fields of view (`docs/sensors.md` still says "not yet"), minimum
   depth, and how a polycarbonate window in front of it affects stereo and IR.
3. **RPLIDAR C1**: the height band its laser uses, what may sit beside it, mounting holes, cable exit, and how
   much tilt it tolerates.
4. **VL53L1X**: cover-window rules (gap, material, crosstalk), range in sunlight in short-distance mode,
   timing for two zones, and a bench test of the two-zone slope idea on asphalt, concrete and wet ground.
5. **JSN-SR04T**: measure the real beam width and blind zone; hole diameter; whether six are needed once the
   rear camera exists.
6. **Cables**: exact USB lengths and connector shapes (right-angle or straight) for the camera and LiDAR runs.
7. **Rear camera**: product, size, field of view, mount.

## Routing (Andre)

1. **GNSS antenna**: the exact antenna, the ground plane it needs, and a mounting spot with open sky that the
   lid does not hit when it opens. Cable length to the ZED-F9P board.
2. **ZED-F9P board and ESP32 bridge**: sizes, mounting, where they sit relative to the Jetson's USB 3.
3. **Corrections**: whether InCORS is free for us and how the cart receives it (LTE).

## Cybersecurity and comms (Justin, Jih)

1. **LTE router**: product, size, supply voltage, antenna connectors.
2. **LTE antennas**: type, and a mount outside the metal frame, away from the GNSS antenna.
3. **Lid lock**, if it stays in scope: solenoid size, where it latches, what holds the lid when power is off.
4. **Travel router**: stays in the lab or rides on the cart?

## Route survey (Jih, Justin, Andre)

Curb heights, real ramp positions and slopes, lips and door thresholds on the SULB → Calumet Hall route.
The CAD's ground clearance, wheel size and ToF pose are all sized against these. [RG-R1]
