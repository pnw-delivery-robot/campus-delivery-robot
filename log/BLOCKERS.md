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
| 31 of the 43 lines of the order list have no product chosen ($1,236 of $3,570.05): mounts and hubs, wheels, casters, bearings, converters, fuse block, E-stop and contactor, relay, extrusion, plate, antenna and the small parts (`docs/order-plan-v4.csv`) | Ian, Hunter; Samudra, JacJac; Adrian; Andre; Jih for the Perception and Comms lines | Ordering those lines; the frame and the power chain cannot be built without them |
| D-013 to D-015 owners' confirmation: kinematics and mass in `params/cart.yaml` (Adrian), motor, wheel and caster (Ian, Hunter), the 12 V 20 Ah battery with a 30 A BMS and the 30 / 25 / 10 A fuses (Samudra, JacJac), GPS first (Andre) | Jih with each team | Ordering parts |
| RTK corrections need internet on the cart: a hotspot or a spare phone with the data SIM of plan v3; INDOT InCORS account not requested | Andre, Comms | Centimetre-level position outdoors |
| Real lips on the route are unmeasured. In simulation one caster meeting a lip alone stops the cart (not the driven wheels): 13 mm passes at any speed, 20 mm needs 0.5 m/s, 25 mm needs 0.6, 30 mm needs 0.85, and no wheel, torque or gearing change helps. Decided (D-017): keep two casters, measure the lips first; if any is over 13 mm, simulate a pivoting caster beam next (issue #25 stays open) | Jih, Justin, Andre for the survey (RG-R1, issue #14); Jih, Adrian for the casters | Trusting the base on the real walkway |
| The SULB end of the route may start under a covered walkway (Jih's videos, 2 Dec): there is no GPS fix under a roof, and the walkway is furnished with slab benches and round tables whose seats are at bucket height. The campus model has neither the roofs nor the furniture; the simulated GPS works everywhere. Needs the survey rows for stops A and V (`docs/survey/`) | Jih for the survey (issue #14); Andre for what the cart does without a fix | Where a delivery starts; any GPS-based start of the route |
| Nothing looks behind the cart (230 deg LiDAR arc, no rear camera) | Jih, Justin | Turning on the spot near people |
| Manual driving is checked with a faked gamepad only; button numbers of a real pad unverified | whoever brings the pad | Driving the real cart by hand |
| VL53L1X two-zone read and the BNO085 on the Raspberry Pi's I2C pins: untested | Jih, Justin | Curb sensing on the real cart |
| The forward 3D LiDAR (Unitree L2) is approved (D-017) but not ordered and not bench-checked: its driver is unverified on Jazzy and on a Raspberry Pi 5, and the simulated sensor is an ideal one. Until the checks listed in D-017 pass, the real cart has the gap the simulator showed without it: it drives under a bench seat | Jih to order; Jih, Justin for the bench checks | Any drive among people or street furniture |
| Whether a Raspberry Pi 5 (4 GB) carries Nav2 with a GPS-based position at 0.85 m/s is not measured | Jih, Justin, Andre | Committing the navigation stack to the Pi (fallback: the planner on the Jetson) |
| Nothing localises the cart: `/gps/fix`, `/imu` and `/odom` exist in the simulator, `robot_localization` and Nav2 are not set up; every drive still uses Gazebo's true position | Jih, Justin, Andre | Any claim about navigation; the route drive on the real cart |
| Perception position error on the new cart: median 0.15 m against the proposal's 0.10 m (simulation); cause not established. The false tracks are explained: the tilted scan plane meets the ground on curb ramps (`docs/reports/2026-12-03-iteration/`) | Jih, Justin | The proposal's 10 cm position target |
