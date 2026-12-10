# Reference shelf

Curated reading for each part of the project. Links were opened or their repos checked on 2026-12-01.
Add to this file when you find something useful; say in one line why it matters to **this** cart.

## Rocker-bogie and suspension (Adrian, Ian, Hunter)

| Source | Why it matters here |
| --- | --- |
| [Bickler, US Patent 4,840,394, Articulated Suspension System (1989)](https://patents.google.com/patent/US4840394) · [NTRS copy](https://ntrs.nasa.gov/citations/19900007837) | The original rocker-bogie: equal wheel load without springs. Our differential, pivot layout and arm ratios start here. |
| [Lindemann & Voorhees, Mars Exploration Rover Mobility Assembly Design, Test and Performance (IEEE SMC 2005)](https://doi.org/10.1109/ICSMC.2005.1571187) | How a real rocker-bogie was sized and tested; the obstacle tests are a template for our curb tests. |
| [Harrington & Voorhees, The Challenges of Designing the Rocker-Bogie Suspension for MER (2004)](https://ntrs.nasa.gov/citations/20040084284) | Pivot, differential and latch details; why stops and link lengths matter. |
| [Cosenza et al., Theoretical study on a modified rocker-bogie suspension (Robotica 2023)](https://doi.org/10.1017/S0263574723000656) | Step-obstacle analysis and a torsion spring between rocker and bogie: an option if our cart pitches too much on curbs. |
| [NASA JPL Open Source Rover](https://github.com/nasa-jpl/open-source-rover) | A buildable hobby-scale rocker-bogie with a parts list, differential bar and wiring. Closest real build to ours. |
| Starship delivery robot factsheet (`Factsheet Lieferroboter.pdf`, team drive, Mechanical folder) | The commercial benchmark for size, mass and speed. Not committed (third-party PDF). |
| Adrian's proposal (`Structural Body Design and Suspension Analysis…docx`, team drive) | Our own requirements. Not committed. |

## CAD (code-CAD → STEP → sim)

| Source | Why |
| --- | --- |
| [build123d docs](https://build123d.readthedocs.io/en/latest/) · [repo](https://github.com/gumyr/build123d) | The CAD library used in `cad/src/`. |
| [CadQuery](https://github.com/CadQuery/cadquery) | Same OpenCascade kernel; many examples translate directly to build123d. |
| [text-to-cad](https://github.com/earthtojake/text-to-cad) | The `cad` CLI and the vendored `cad`, `render`, `engineering-drawing`, `fea`, `print3d`, `pcb`, `robot-simulation` skills. Turn telemetry off (see `.claude/skills/VENDORED.md`). |
| [SDFormat specification](http://sdformat.org/spec) | What `tools/gen_model.py` writes for the finalized Gazebo model (history). |

## Simulation: Unity 6 with ML-Agents (the simulator since D-021)

| Source | Why |
| --- | --- |
| [docs/unity/](unity/README.md) | Our own notes: versions, where each was checked, the campus import, the layers, the Python bridge; research notes in `docs/unity/research/` with their sources. |
| [ML-Agents repo](https://github.com/Unity-Technologies/ml-agents) | `com.unity.ml-agents` 4.2.0 and Python `mlagents-envs` 1.1.0, the link `unity_bridge/` uses. |
| [glTFast repo](https://github.com/Unity-Technologies/com.unity.cloud.gltfast) | Imports the campus GLBs. |
| [RaycastCommand reference](https://docs.unity.com/en-us/engine/6000.3/script-reference/unityengine/raycastcommand) | The planned way to simulate the two LiDARs (`docs/unity/research/lidar-and-reconstruction.md`). |

## ROS 2 Jazzy (the real cart), and the finalized Gazebo simulator (history, tag `gazebo-final`)

| Source | Why |
| --- | --- |
| [ROS 2 Jazzy docs](https://docs.ros.org/en/jazzy/) | Concepts, tutorials, QoS, launch. |
| [RoboStack getting started](https://robostack.github.io/GettingStarted.html) | How our conda environment installs ROS 2 on Linux, macOS and Windows. |
| [Gazebo Harmonic docs](https://gazebosim.org/docs/harmonic/) · [gz-sim repo](https://github.com/gazebosim/gz-sim) | History: sensors, systems, Python system plugins (the old differential was one). |
| [ros_gz](https://github.com/gazebosim/ros_gz) | History: the bridge in `cart_gazebo/config/bridge.yaml`. |
| [gz_ros2_control](https://github.com/ros-controls/gz_ros2_control) | History: was the path from Gazebo's diff-drive system to ros2_control. |

## Navigation and routing (Andre, Justin)

| Source | Why |
| --- | --- |
| [Nav2 Route Server configuration](https://docs.nav2.org/configuration/packages/configuring-route-server.html) · [navigation2 repo](https://github.com/ros-navigation/navigation2) | Andre's edge costs go in through `DynamicEdgesScorer` (verified, see the `routing-interface` skill). |
| [slam_toolbox](https://github.com/SteveMacenski/slam_toolbox) | 2D mapping with the RPLIDAR C1. |
| [RTAB-Map ROS](https://github.com/introlab/rtabmap_ros) | Visual + LiDAR SLAM if 2D isn't enough outdoors. |
| [SUMO](https://github.com/eclipse-sumo/sumo) · [TraCI](https://sumo.dlr.de/docs/TraCI.html) | Andre's next step: campus graph simulation with injected delays. |
| Andre's poster (`Cereno - CS Senior Design Poster v4.pdf`, team drive) | PredictTime and AdaptiveDelivery algorithms; k = 5, 15-min bins, τ = 10 s, 120 s backtrack penalty. Not committed. |

## Sensors and perception (Jih)

| Source | Why |
| --- | --- |
| [docs/sensors.md](sensors.md) | Cited datasheet numbers used in `params/cart.yaml`. |
| [depthai-ros](https://github.com/luxonis/depthai-ros) | OAK-D Lite driver: stereo depth, IMU, on-device NN. |
| [sllidar_ros2](https://github.com/Slamtec/sllidar_ros2) | RPLIDAR C1 driver for ROS 2. |
| [RF-DETR](https://github.com/roboflow/rf-detr) | Detector chosen in D-003. Nano, Small, Medium, Large detection are Apache-2.0 (`pip install rfdetr`); Atto/Femto/Pico/XL/2XL are PML 1.0 in `rfdetr[plus]`: don't install `[plus]`. |

## Tools

| Source | Why |
| --- | --- |
| [Foxglove bridge docs](https://docs.foxglove.dev/docs/visualization/ros-foxglove-bridge) · [repo](https://github.com/foxglove/ros-foxglove-bridge) | Watch ROS 2 topics from a browser on any OS (port 8765); the Gazebo sim used it. Installed in `environment.yml`. |
