# Parts and cost

Desk check, 24 Dec 2026. **Nothing ordered; buying needs the team's approval.** Pages were read through a summariser, some as stored copies: open each page again before ordering. The parts list with links: [`make/README.md`](../../2026-12-24-cad-sensor-mounts/make/README.md).

| Without shipping, tax, tools, bench supply, scale | USD |
| --- | --- |
| Lines with a price read | about 2,880 |
| Lines **guessed** | about 1,130 |
| **The cart as drawn** | **about 4,010** |
| **One drive side, for tests 0a and 0 first** | **about 296** (220 read, 76 guessed) |

The fourth round's parts are in it: two coil sensors $19.90, the 3D LiDAR's converter $29.95 (it was guessed at $30), relay K8 with socket, small parts and a lamp about $25 (guessed), K1's right version about $6 more. Some prices were converted from other currencies.

**The biggest lines**

| Part | USD | |
| --- | --- | --- |
| 3D LiDAR, Unitree L2 | 478 | [read](https://www.robotshop.com/products/unitree-4d-lidar-l2) |
| Jetson kit | 399 | [read](https://www.sparkfun.com/nvidia-jetson-orin-nano-developer-kit.html) |
| Camera, OAK-D Lite | 269 | [read](https://shop.luxonis.com/pages/pricing-change-oak-lite-oak-1): was 169 until July |
| GPS board | 260 | order plan of 2 Dec |
| Battery | 193 | [read](https://www.bioennopower.com/products/12v-20ah-lfp-battery-pvc-blf-1220a) |
| Motor controller | 135 | [read](https://www.pololu.com/product/3684) |
| Two motors | 114 | [read](https://www.gobilda.com/5204-series-yellow-jacket-planetary-gear-motor-71-2-1-ratio-80mm-length-8mm-rex-shaft-84-rpm-3-3-5v-encoder) |
| Raspberry Pi 5 | 110 | [read](https://www.canakit.com/raspberry-pi-5-4gb.html) |
| Low-battery relay K6 | 83 | [read](https://uk.rs-online.com/web/p/monitoring-relays/8505411), GBP 63.79 |
| Two brakes | 65 | [read](https://www.omc-stepperonline.com/dc-electromagnetic-brake-24v-2-0nm-283oz-in-for-nema-23-24-stepper-motor-swb-03) |

**Watch out**

- K4 and K8 are **V23074-H1005-A502**. The old number, V23074-A1001-A502, is not in the maker's list as read. 20 weeks from the factory, so buy from a reseller with stock.
- K1 must be **ALEV50-BN**. The common ALEV50-B has contacts with a plus and a minus side, and braking current flows backwards through ours. Only 3 in stock at the one shop seen; the factory takes about 14 weeks for the -B.
- Only 4 brakes were in the US stock. Buy **one**, do test 0a, then the second.
- The printing plastic (ASA) was out of stock at the shop named.
- Not read: MISUMI rail prices and delivery time, the E-stop box, the 1/4 in sheet, HDPE, goBILDA's stock.

**The old order plan** ([`order-plan-v4.csv`](../../../order-plan-v4.csv), $3,576) no longer fits the drawing. It was not changed here.

| In the plan | In the drawing |
| --- | --- |
| 3 pneumatic 200 mm wheels, $45 | 192 mm goBILDA wheels, $120 for 3 |
| Mounts $54, bearings $50 | water-jet plates; hubs $26, bearing blocks $32, collars about $37, spacers |
| Base plate $60, extrusion pack $120 | plastic floor, aluminium sheets, tube, angle; rail cut to length |
| 2 converters, $70 | 4: Jetson, Pi, 3D LiDAR, brakes |
| E-stop and contactor $45, fuses $40 | E-stop box, K1, K6 ($83), seven more relays, fuse block, breaker |
| nothing | 2 brakes, wedge washers ($104), resistors, coil sensors, rear light, lid, fan |
| Remote stop, router, SIM card | not in the drawing's list: keep or drop them? The wiring has a radio stop |
