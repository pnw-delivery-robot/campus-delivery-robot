# What each team has to find out so the CAD can be real

Rewritten 26 December 2026 for the [current design](current-design.md): two driven wheels, two casters, an open frame. That design is
not ready to build, and this list is what stands in the way. The first version (2 December) was for an earlier cart and is in git history.

**Done, for every item, means:** the exact product (link), its datasheet or drawing, outer size, mass, mounting holes, where its cables
leave, and what it needs around it. Put the numbers in `params/components.yaml` with `size_source: datasheet` and the link, then run
`python tools/placement_eval.py`. A number we measured ourselves beats a datasheet. Research goals are named in brackets.

"First pick drawn" means the part is in [the drawing](cart-explained.md)
and still needs a yes from its team.

## Mechanical (Adrian)

1. **Frame and mounts**: first pick drawn. Work in the CAD file and change what is wrong (D-031).
2. **Wheel axle support**: first pick drawn, two bearing blocks per wheel. The open question is whether the motor's shaft can be the axle: bench test. [RG-A3]
3. **Size and weight**: is 760 x 560 mm right for the doors and walks on the route? The empty cart is 20.5 kg on paper, and its limit is 23 kg (D-032). [RG-A2]
4. **Casters**: first pick drawn, Blickle with a 150 mm rubber wheel (D-032). Confirm it, and weigh one.
5. **Small front wheels against tipping**: first pick drawn, stronger since 25 December. Only a real push test shows whether they catch the cart.
6. **Rain**: a real cover for the electronics. There is no shell.
7. **Cargo box**: drawn as the SSI Schaefer ELB4220 (29 USD). How strong its rim is, is not published: do not lift the cart by it.
8. **Mass by part**: weigh every part as it arrives and write it into the params.

## Mechatronics (Ian, Hunter)

1. **Wheel and hub**: first pick drawn, goBILDA Wasteland 192 mm. [RG-D1]
2. **Motor**: goBILDA 5204, chosen (D-030). Its shaft's steel and its continuous torque are not published: bench test.
3. **Spring brake**: first pick drawn. Its length, its grip on the shaft and its heat are not published: bench test.
4. **Motor controller**: one RoboClaw 2x15A, one motor per channel. Where are its mounting holes, and does it stop the motors by itself when the USB cable is pulled?
5. **Braking**: can the motors and the RoboClaw stop the cart as fast as the params say, and where does the energy go? [RG-D4]
6. **IMU**: which way round it sits, and how far from the motor leads.

## Electrical (Samudra, JacJac)

1. **Battery**: 12 V 15 Ah, Bioenno BLF-1215A (picked 29 Dec, D-034). Confirm the product, its terminals and its limits. [RG-E1]
2. **Charger and charge port**: connector, and where the port goes on the frame.
3. **Converters**: products and sizes for the Jetson, the Raspberry Pi, the 3D LiDAR and the brakes (24 V).
4. **Fuses, main switch, contactor, stop button**: products, sizes, cut-outs, and a wiring diagram that shows the button cutting motor power without software.
5. **Wire gauges and connectors** for every run.
6. **Curb sensors on the Raspberry Pi's I2C pins**: pull-ups, and one shutdown line per sensor.
7. **Power budget** with the brakes included: about 1.8 hours on paper.

## Perception (Jih, Justin)

1. **Jetson Orin Nano Super**: real outer size with fan and SSD, mounting holes, where air goes in and out.
2. **Camera, not in the first build** (OAK-D Lite was drawn): mounting holes, the real fields of view (`docs/sensors.md` still says "not yet"), minimum depth.
3. **RPLIDAR C1**: the height band of its laser, cable exit, how much tilt it takes, and how many returns the cart's own frame gives.
4. **Unitree L2** (approved, not bought): how noisy it is. Most stops for nothing in simulation come from that.
5. **VL53L1X**: range in sunlight, timing for two zones, and a bench test on asphalt, concrete and wet ground.
6. **Cables**: exact USB lengths and connector shapes.

## Routing (Andre)

1. **GPS antenna**: the exact antenna, the metal plate it needs, and its cable to the LG290P board (it comes in the kit).
2. **LG290P board**: size, mounting, where it sits near the Raspberry Pi.
3. **Corrections**: the InCORS account, and how the cart receives them.
4. **How long GPS drops out along the route.** In simulation this decides more than anything else but the lips.

## Cybersecurity and comms (Justin, Jih)

1. **Remote stop**: product, range, and how it opens the motor power.
2. **Travel router**: stays in the lab or rides on the cart?

## Route survey (Jih, Justin, Andre)

Every lip over 10 mm, curb heights, ramp positions and slopes, door thresholds between the Student Union and Calumet Hall.
Ground clearance, wheel size and the curb sensors' pose are all sized against these. [RG-R1]
