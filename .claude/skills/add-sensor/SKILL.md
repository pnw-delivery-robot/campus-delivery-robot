---
name: add-sensor
description: Add or correct a sensor on the cart (LiDAR, camera, depth, ToF, ultrasonic, IMU, GPS) across params, CAD mount, the Unity cart (cart.json and its sensors; the simulator since D-022) and the real cart's ROS 2 side, with every spec cited from a datasheet. The Gazebo sensor model is finalized at the tag gazebo-final and is history only. Use for the sensor datasheet pass or any new sensor.
---

# Adding a sensor

A sensor touches five places. Do them in this order.

1. **Datasheet first.** Find the manufacturer datasheet (not a reseller summary). Record range,
   field of view, rate, resolution, noise/accuracy, size and mass in `docs/sensors.md` with the
   source link and the page or table. No number goes into params without a source.
2. **params/cart.yaml → `sensors.<name>`**: pose `[x, y, z, roll, pitch, yaw]` in base_link
   (metres, radians, X forward, Z up), rate, range, noise, size. This is the one source: Unity, the CAD and
   the real cart's nodes all read it.
3. **CAD mount**: add the sensor body and its port/window in `cad/src/` (read the pose and size from params),
   then `cad run cad/src/checks.py` and `cad run cad/src/exports.py`. Check in the renders that the field of
   view is not blocked by the frame.
4. **Unity**: `tools/unity_export.py` copies the params into `cart.json` (`python tools/unity_look/build_all.py`
   checks that it repeats `params/cart.yaml`), and the C# reads it through `CartConfig`. Today only the colour
   camera reaches Python (`Runtime/Bridge/CartCameraRig.cs`, sensor `ego`, pose, size and field of view from
   `cart.json`). The 2D and 3D LiDARs are planned on `RaycastCommand` against the colliders (D-019 (5),
   `docs/unity/research/lidar-and-reconstruction.md` Part 1); ToF, IMU and GPS have no Unity sensor yet. A new
   one is C# in `unity/com.pnw.campus-sim/Runtime/Bridge/` with its numbers from `cart.json`, its name in
   `unity_bridge/contract.py`, and tests on both sides (`docs/unity/python-bridge.md`).
5. **The real cart (ROS 2)**: the driver and topic the nodes in `cart_perception/` expect, and their logic tests
   (`cd cart_perception && python -m pytest -q test`).

## Sensor list (status)

| Sensor | params | CAD | Unity | Gazebo (history, `gazebo-final`) | datasheet cited |
| --- | --- | --- | --- | --- | --- |
| RPLIDAR C1 | yes | yes | no (planned) | yes | partly (range, size) |
| OAK-D Lite (not in the first build) | colour only | yes | colour camera `ego` | colour only | no: needs stereo baseline, depth FOV, depth noise |
| Unitree L2 (3D LiDAR, D-017) | yes | yes | no (planned) | yes (ideal model) | partly (`log/BLOCKERS.md`: the scan pattern disagrees with the SDK) |
| VL53L1X ×2 (curb, two zones) | yes | yes | no | yes | partly |
| BNO085 | yes | yes | no | yes | no: needs noise density |
| LG290P GPS | yes | yes | no | ideal fix (of the ZED-F9P) | no |

## Pitfalls

- The proposal's rule: simulation is for development, never for performance claims.
- In Unity the LiDARs are to see colliders, not visual meshes (Gazebo's saw visual meshes): a prop the LiDAR
  must see needs a collider.
- Pitch is positive nose-down in params and ROS; a downward-looking ToF has positive pitch. Unity's frame is
  X east, Y up, Z north: convert in one place (`CartFrame.cs`), never by hand in the scene.

## How to verify

`docs/sensors.md` cites the datasheet, `cad/checks.json` passes, `build_all.py` and the `unity_bridge` tests pass,
and in Unity `CampusBatch.Report` is clean and the EditMode tests pass. A sensor that is not built in Unity yet
has no simulation evidence: say so.

## Gazebo (finalized, history)

At the tag `gazebo-final` a sensor was a `<sensor>` in `tools/gen_model.py` (ultrasonic and single-point ToF as
`gpu_lidar` with few samples), a topic in `cart_gazebo/config/bridge.yaml` and in `EXPECT` in
`tests/ros_drive_check.py`, checked with `bash tests/ros_smoke.sh`. Nobody extends it.
