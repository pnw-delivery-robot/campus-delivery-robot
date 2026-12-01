---
name: add-sensor
description: Add or correct a sensor on the cart (LiDAR, camera, depth, ToF, ultrasonic, IMU, GPS) across params, CAD mount, Gazebo model, ROS bridge and tests, with every spec cited from a datasheet. Use for the sensor datasheet pass or any new sensor.
---

# Adding a sensor

A sensor touches five places. Do them in this order.

1. **Datasheet first.** Find the manufacturer datasheet (not a reseller summary). Record range,
   field of view, rate, resolution, noise/accuracy, size and mass in `docs/sensors.md` with the
   source link and the page or table. No number goes into params without a source.
2. **params/cart.yaml → `sensors.<name>`**: pose `[x, y, z, roll, pitch, yaw]` in base_link
   (metres, radians, X forward, Z up), rate, range, noise, size.
3. **CAD mount**: add the sensor body and its port/window in `cad/src/body.py` (read the pose and
   size from params), then `cad run cad/src/checks.py` and `cad run cad/src/exports.py`.
   Check the field of view is not blocked by the shell in the renders.
4. **Gazebo**: add the `<sensor>` in `tools/gen_model.py`, reading params. Gazebo has no native
   ultrasonic or single-point ToF: model them as `gpu_lidar` with few samples and the datasheet
   cone (TF-Luna is done this way; copy it). Set `<topic>` and `<gz_frame_id>`.
5. **ROS bridge + tests**: add the topic to `cart_gazebo/config/bridge.yaml` and to `EXPECT` in
   `tests/ros_drive_check.py`, then `colcon build` and `bash tests/ros_smoke.sh`.

## Sensor list (status)

| Sensor | params | CAD | sim | datasheet cited |
| --- | --- | --- | --- | --- |
| RPLIDAR C1 | yes | yes | yes | partly (range, size) |
| OAK-D Lite | colour only | yes | colour only | no: needs stereo baseline, depth FOV, depth noise |
| TF-Luna ×2 | yes | yes | yes | yes (A05 datasheet) |
| JSN-SR04T ×6 | poses | yes | no | no |
| BNO085 | yes | no | yes | no: needs noise density |
| ZED-F9P GPS | no | no | no | no (modelled later, not used in v1) |

## Pitfalls

- The proposal's rule: simulation is for development, never for performance claims.
- Sensors that render (cameras, gpu_lidar) slow software-rendered sims; check the smoke test rates.
- Pitch is positive nose-down in SDF/ROS; a downward-looking ToF has positive pitch.

## How to verify

`docs/sensors.md` cites the datasheet, `cad/checks.json` passes, the smoke test shows the new
topic at ≥60 % of its rate, and the onboard/viewer snapshots show the mount.
