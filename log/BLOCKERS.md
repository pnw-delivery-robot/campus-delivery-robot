# Blockers (remove when resolved)

| Blocker | Owner | Blocks |
| --- | --- | --- |
| CAD v0 is a concept; the real chassis, wall thickness, battery bay are undesigned | Adrian (RG-A1, RG-A3) | Real cart geometry, printing |
| Suspension stops ±10° / ±15° (motors hit the tray, D-005) | Adrian | Curb and ramp performance |
| Size targets (envelope, wheel, mass, cargo) not confirmed | Adrian (RG-A2) | params v1 |
| Wheel + hub part not chosen | Ian, Hunter (RG-D1) | Wheel radius, axle design |
| Route not surveyed | Jih, Justin, Andre (RG-R1) | Real walkway world, route graph |
| Cart can't skid-steer at rated torque (sim); steering decision | Ian, Hunter, Adrian (RG-D7) | Following any curved route |
| Discord `#goals` channel + GitHub webhook | Jih (webhook URL is a secret, never in git) | Team sees issue updates in Discord |
| The two-zone VL53L1X curb sensing exists only in simulation: bench test of a real sensor (sun, wet ground), and a driver that sends near and far ranges | Jih, Justin; Electrical for wiring | Trusting curb detection on the real cart |
| Safety stops assume braking at 2.5 m/s2: not tested with the real motors and RoboClaw | Ian, Hunter | Stopping before a curb at service speed |
| D-011 spending order moves lines of every team to "later": each team to confirm | Jih, Justin with each team | Ordering parts |
