# Blockers (remove when resolved)

| Blocker | Owner | Blocks |
| --- | --- | --- |
| CAD v0 is a concept; the real chassis, wall thickness, battery bay are undesigned | Adrian (RG-A1, RG-A3) | Real cart geometry, printing |
| Suspension stops ±10° / ±15° (motors hit the tray, D-005) | Adrian | Curb and ramp performance |
| Size targets (envelope, wheel, mass, cargo) not confirmed | Adrian (RG-A2) | params v1 |
| Wheel + hub part not chosen | Ian, Hunter (RG-D1) | Wheel radius, axle design |
| Battery 20 Ah vs 50 Ah | Electrical, Adrian (RG-E1) | Mass, CoM |
| Route not surveyed | Jih, Justin, Andre (RG-R1) | Real walkway world, route graph |
| Cart can't skid-steer at rated torque (sim); steering decision | Ian, Hunter, Adrian (RG-D7) | Following any curved route |
| Discord `#goals` channel + GitHub webhook | Jih (webhook URL is a secret, never in git) | Team sees issue updates in Discord |
| ToF curb detector reads every legal 1:12 down-ramp as a drop-off and the safety monitor then never moves again (sim, `docs/reports/2026-12-02-campus-levels/`): threshold, IMU, map or sensor mount? | Jih, Justin (perception) | Driving the campus route with perception on: stalls 47 m in |
| Sim and params model TF-Luna ToF sensors; the budget buys Pololu VL53L1X. Confirm the part, then rework sim + curb detector for two zones (`docs/reports/2026-12-02-placement/`) | Jih, Justin; Adrian for the mount | Curb detection that matches the real sensor (issue #16) |
| 50 Ah battery (typical case) is ~10 cm taller than the tray; 20 Ah fits with no room above | Electrical, Adrian (RG-E1) | Tray height, cargo tub depth |
| Budget has 5 drive motors (4 + 1 spare); the design drives 6 wheels | Ian, Hunter, Jih (budget) | Building the drivetrain |
