# Sensor specs and where each number came from

Every number in `params/cart.yaml` → `sensors` must trace to a row here. Read on 2026-12-01.
"Not yet" means `params/cart.yaml` holds a placeholder (the finalized Gazebo model used it; the Unity cart reads
the same params through `cart.json`); the add-sensor skill fixes these.

| Sensor | Spec | Value | Source |
| --- | --- | --- | --- |
| Slamtec RPLIDAR C1 | range | 0.05–12 m radius | [Slamtec C1 datasheet v1.1](https://cdn.shopify.com/s/files/1/0058/3145/8904/files/SLAMTEC_rplidar_datasheet_C1_v1.1_en.pdf) |
| | scan rate, angular resolution | 10 Hz typical, 0.72° at 5 kHz | same |
| | accuracy, resolution | ±30 mm, 15 mm | [Slamtec C1 spec page](https://www.slamtec.com/en/C1/Spec) |
| | ambient light limit | 40,000 lux (direct sun is far brighter: outdoor test needed) | same |
| | size, mass | 55.6 × 55.6 × 41.3 mm, 110 g | [Slamtec C1 dimensions](https://www.slamtec.com/en/c1/spec) |
| Unitree L2 (approved, not bought) | range | 0.05–30 m, 15 m on dark things (`params/cart.yaml` uses 15 m) | [Unitree's L2 page](https://www.unitree.com/L2) and [user manual](https://oss-global-cdn.unitree.com/static/Unitree%204D%20LiDAR%20L2%20User%20Manual.pdf) |
| | field of view | 360° × 96°, only in its wide mode; 360° × 90° as it comes, by the maker's software (`log/BLOCKERS.md`) | same, and [our notes](unity/research/lidar-and-reconstruction.md) |
| | points | 64,000 a second | same |
| | size, mass, scan | 75 × 75 × 65 mm, 230 g; 216 sweeps/s, 5.55 turns/s | same |
| Luxonis OAK-D Lite (not in the first build) | size, mass | 91 × 28 × 17.5 mm, 61 g | [Luxonis DM9095 hardware page](https://docs.luxonis.com/projects/hardware/en/latest/pages/DM9095) |
| | stereo baseline | 75 mm | same |
| | depth range and error | ideal 40 cm–8 m; < 2 % error 0.4–3 m, < 4 % 3–6 m | same |
| | FOVs, frame rates, colour resolution in sim | not yet (sim uses 69° HFOV, 640×360 at 15 Hz placeholders) | — |
| Benewake TF-Luna (modelled until 2026-12-01; not being bought, rows kept for the record) | range | 0.2–8 m (90 % reflectivity), 0.2–2.5 m (10 %), indoor and outdoor 90 klux | [TF-Luna datasheet A05](https://files.waveshare.com/upload/c/c3/SJ-GU-TF-Luna_A05_Datasheet.pdf) |
| | accuracy | ±6 cm at 0.2–3 m, ±2 % at 3–8 m (sim: 3 cm std noise) | same |
| | rate, FOV, ambient | 1–250 Hz (100 Hz default), 2°, 70 klux | same |
| | operating temperature | −10 to 60 °C (Hammond winters go below this) | same |
| | size | 35 × 21.25 × 12.5 mm | same |
| ST VL53L1X on the Pololu carrier (the curb sensor, in the Gazebo sim from 2026-12-01 as two zones per sensor; not in Unity yet) | field of view, range, rate | 27° typical full FoV, up to 4 m, up to 50 Hz; region of interest size and position programmable | [st.com VL53L1X](https://www.st.com/en/imaging-and-photonics-solutions/vl53l1x.html) |
| | range in sunlight, carrier size, I2C details | not yet (datasheet DS12385 not re-read; see `params/components.yaml`) | — |
| Adafruit BNO085 | noise density, rates | not yet (Gazebo used 100 Hz with its default noise; no IMU in Unity yet) | — |
| Waveshare LG290P (the GPS since 29 Dec 2026, not bought) | all | no numbers here yet; what our program reads from it, and what it guesses, is on [its own page](../cart_sensors/docs/gps.md) | — |

Motor numbers used by the sim (`drivetrain.motor`):

| goBILDA 5204-8002-0071, 71.2:1, 12 V (D-030) | Value | Source |
| --- | --- | --- |
| no-load speed, stall torque, stall current | 84 rpm, 93.6 kg·cm (9.18 N·m), 9.2 A | goBILDA's product page, read 2026-12-24: `docs/reports/2026-12-24-motor-5204/` |
| mass | 501 g | same |
| continuous load | not published; `params/cart.yaml` uses 25 % of stall, Pololu's rule of thumb | — |
| sideways load on the shaft | not published; whether it survives a hard skid is open (`log/BLOCKERS.md`) | — |
