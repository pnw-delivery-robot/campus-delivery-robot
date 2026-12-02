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
| D-013 is decided on paper only: `params/cart.yaml`, the Gazebo model, the CAD, the placement check and the tests still describe the six-wheel cart | Claude with Jih; Adrian reviews kinematics and mass | Simulating or drawing the cart that will be built |
| D-013 owners' confirmation: motor and wheel (Ian, Hunter), 12 V battery and fuses (Samudra, JacJac), GPS first (Andre), removed security hardware vs any paper or grant line (security team, Jih) | Jih with each team | Ordering parts |
| Real lips on the route are unmeasured; the two-wheel base needs near-stall torque for 30 mm from a standstill (simulation) | Jih, Justin, Andre (RG-R1, issue #14) | Trusting the base on the real walkway |
| RTK corrections need internet on the cart and the LTE router is removed; INDOT InCORS account not requested | Andre, Comms | Centimetre-level position outdoors |
| Forward tip under hard braking downhill with the driven wheels in front: hand estimate only | Claude with Adrian | Safety-stop braking limit for v2 |
