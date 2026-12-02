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
| D-013 and D-014 owners' confirmation: kinematics and mass in `params/cart.yaml` (Adrian), motor, wheel and caster (Ian, Hunter), 12 V battery and fuses (Samudra, JacJac), GPS first (Andre) | Jih with each team | Ordering parts |
| RTK corrections need internet on the cart and the LTE router is removed; INDOT InCORS account not requested | Andre, Comms | Centimetre-level position outdoors |
| Real lips on the route are unmeasured; in simulation a 30 mm lip met at 0.3 m/s or from a standstill stops the cart | Jih, Justin, Andre (RG-R1, issue #14) | Trusting the base on the real walkway |
| Nothing looks behind the cart (230 deg LiDAR arc, no rear camera) | Jih, Justin | Turning on the spot near people |
| Manual driving is checked with a faked gamepad only; button numbers of a real pad unverified | whoever brings the pad | Driving the real cart by hand |
| VL53L1X two-zone read and the BNO085 through a USB-to-I2C bridge: untested | Jih, Justin | Curb sensing on the real cart |
| Perception on the new cart: 134 false-track samples and 0.16 m median position error in the first 240 s of the route (simulation); cause not established | Jih, Justin | The proposal's 10 cm position target; trusting obstacle tracks on ramps |
