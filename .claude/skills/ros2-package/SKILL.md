---
name: ros2-package
description: Scaffold a new ROS 2 Jazzy package in the campus delivery robot repo following its conventions (naming, license, layout, launch, tests, log entry). Use when adding perception, evaluation, routing or bringup packages.
---

# New ROS 2 package

Conventions:

- Name: `cart_<area>` (`cart_perception`, `cart_eval`, `cart_interfaces`). Top level of the repo.
- License `Apache-2.0`; maintainer `campus-delivery-robot team` (no personal emails: repo rule).
- Python nodes: `ament_python`. C++ or generated files: `ament_cmake`. Messages: a separate
  `cart_interfaces` package (`ament_cmake` + `rosidl_default_generators`).
- `use_sim_time: true` for everything launched with the sim.
- QoS: sensor subscriptions use `qos_profile_sensor_data`; commands and state use reliable depth 10.
- Every package ships a test (`pytest` for Python, `launch_testing` for nodes) that runs headless.

Scaffold (from the vendored ros2-engineering-skills):

```bash
python .claude/skills/ros2-engineering-skills/scripts/create_package.py --help   # read options first
```

or `ros2 pkg create --build-type ament_python --license Apache-2.0 cart_<area>`, then fix the
maintainer line.

After creating:

1. Add it to `README.md`'s layout list.
2. `colcon build --packages-select cart_<area>` and `colcon test --packages-select cart_<area>`.
3. Log entry and STATUS.md line (project-log skill).

## How to verify

`colcon build` and `colcon test` pass for the package, and `ros2 pkg list | grep cart_` lists it.
