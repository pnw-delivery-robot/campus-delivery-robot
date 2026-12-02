# Blockers (remove when resolved)

| Blocker | Owner | Blocks |
| --- | --- | --- |
| CAD v0 is a concept; the real chassis, wall thickness, battery bay are undesigned | Adrian (RG-A1, RG-A3) | Real cart geometry, printing |
| Size targets (envelope, wheel, mass, cargo) not confirmed | Adrian (RG-A2) | params v1 |
| Wheel + hub part not chosen | Ian, Hunter (RG-D1) | Wheel radius, axle design |
| Route not surveyed | Jih, Justin, Andre (RG-R1) | Real walkway world, route graph |
| Discord `#goals` channel + GitHub webhook | Jih (webhook URL is a secret, never in git) | Team sees issue updates in Discord |
| The two-zone VL53L1X curb sensing exists only in simulation: bench test of a real sensor (sun, wet ground), and a driver that sends near and far ranges | Jih, Justin; Electrical for wiring | Trusting curb detection on the real cart |
| Safety stops assume braking at 2.5 m/s2: not tested with the real motors and RoboClaw | Ian, Hunter | Stopping before a curb at service speed |
| D-011 spending order moves lines of every team to "later": each team to confirm | Jih, Justin with each team | Ordering parts |
| D-013 to D-015 owners' confirmation: kinematics and mass in `params/cart.yaml` (Adrian), motor, wheel and caster (Ian, Hunter), the 12 V 20 Ah battery with a 30 A BMS and the 30 / 25 / 10 A fuses (Samudra, JacJac), GPS first (Andre) | Jih with each team | Ordering parts |
| RTK corrections need internet on the cart: a hotspot or a spare phone with the data SIM of plan v3; INDOT InCORS account not requested | Andre, Comms | Centimetre-level position outdoors |
| Real lips on the route are unmeasured. In simulation one caster meeting a lip alone stops the cart (not the driven wheels): 13 mm passes at any speed, 20 mm needs 0.5 m/s, 25 mm needs 0.6, 30 mm needs 0.85, and no wheel, torque or gearing change helps. Caster arrangement to decide: issue #25 (`needs-human`) | Jih, Justin, Andre for the survey (RG-R1, issue #14); Jih, Adrian for the casters | Trusting the base on the real walkway |
| Nothing looks behind the cart (230 deg LiDAR arc, no rear camera) | Jih, Justin | Turning on the spot near people |
| Manual driving is checked with a faked gamepad only; button numbers of a real pad unverified | whoever brings the pad | Driving the real cart by hand |
| VL53L1X two-zone read and the BNO085 on the Raspberry Pi's I2C pins: untested | Jih, Justin | Curb sensing on the real cart |
| **Buy decision for the forward 3D LiDAR (Unitree L2, $419 to $478, proposal D-016).** In simulation it closes the gap below: all 14 furniture kinds stopped for. Until it is bought and bench-checked (driver on Jazzy on a Pi 5, a plank at seat height in sun and at night), the real cart has the gap. Background: the 2D LiDAR sees one slice 0.30 m up, and without the 3D sensor the cart drove under a bench seat and a picnic-table seat until the bucket hit, with the safety monitor reporting "clear". Low things (a scooter's deck, a car-park wheel stop) are caught only by the curb sensors, a few centimetres before the tyres. A second sensor for what is in front of the bucket has to be chosen (camera depth on the Jetson, or a small range sensor at seat height on the Pi): issue #23 (`needs-human`) | Jih, Justin | Any drive among people or street furniture |
| Whether a Raspberry Pi 5 (4 GB) carries Nav2 with a GPS-based position at 0.85 m/s is not measured | Jih, Justin, Andre | Committing the navigation stack to the Pi (fallback: the planner on the Jetson) |
| Nothing localises the cart: `/gps/fix`, `/imu` and `/odom` exist in the simulator, `robot_localization` and Nav2 are not set up; every drive still uses Gazebo's true position | Jih, Justin, Andre | Any claim about navigation; the route drive on the real cart |
| Perception position error on the new cart: median 0.15 m against the proposal's 0.10 m (simulation); cause not established. The false tracks are explained: the tilted scan plane meets the ground on curb ramps (`docs/reports/2026-12-03-iteration/`) | Jih, Justin | The proposal's 10 cm position target |
