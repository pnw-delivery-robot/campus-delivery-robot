# Spending plan under a $3,000–4,000 ceiling (2026-12-01)

> **Plan v4 is the approved one** (D-017, 2026-12-02): plan v3 plus a forward 3D LiDAR and one corrected price. The six-wheel plan is kept at the bottom because D-011 points at it.

## Plan v4 (D-016, approved by D-017): one order, $3,650.05

Approved by Jih (co-lead) on 2026-12-02, drafted by Claude. Nothing is ordered yet. It is plan v3 plus three lines:

| Change against plan v3 | Cost | Why |
| --- | --- | --- |
| OAK-D Lite at today's price | +$100.00 | Luxonis raised it from $169 to $269 on 9 July 2026 (limited supply of its chip); the team sheet still says $169. Not a choice: plan v3 was $100 short |
| + Unitree 4D LiDAR L2 | +$477.80 (RobotShop, in stock, tariffs included; $419 at unitree.com, stock unclear) | the forward 3D LiDAR that lets the cart see a bench seat, a scooter deck and a wheel stop (`docs/reports/2026-12-04-front-3d-lidar/`, simulation only). Risk: the maker's driver is verified only on ROS 2 Foxy |
| + USB-Ethernet adapter for the Pi | +$15.00, estimate | the Pi's one Ethernet port is the link to the Jetson |

| | Plan v3 | Plan v4 |
| --- | --- | --- |
| Perception line | $728.00 | $1,320.80 |
| **Total** | **$3,057.25** | **$3,650.05** |

About $350 would stay under the $4,000 ceiling. Fallback if the L2 fails its bench checks: an Orbbec Gemini
336L depth camera, $379. Not in the plan: anything for the casters (issue #25); one caster fewer would save
about $20, a pivoting caster beam is not priced.

### The order list for plan v4: $3,576.05

`docs/order-plan-v4.csv`, one row per thing to buy, with seller, part number and link where there is one.
The same list is the first tab ("Order plan v4") of the team's budget workbook, where it adds itself up.
The team's own tabs in that workbook are unchanged except the OAK-D Lite price, corrected to $269 on
2026-12-02.

| | Lines | Amount |
| --- | --- | --- |
| Ready to order: seller named, price read on the seller's page on 2026-12-02 (the motor on 2026-12-24) | 11 | $2,190.05 |
| Waiting: a budget number, no product chosen. The owning team has to name one | 31 | $1,236.00 |
| Reserve (replacement parts fund), nothing to order | 1 | $150.00 |
| **Total** | 43 | **$3,576.05** |

It is $74 under plan v4: Bioenno sells the battery with its charger for $212.99 where the plan had $192.99 plus
$100 for a charger ($80 less), and since D-030 the three motors are goBILDA 5204 (5204-8002-0071) at $56.99
instead of the 5203 at $54.99 ($6 more). About $424 stays under the $4,000 ceiling. The tab in the team's
workbook was not changed with this file: it still has to get the 5204 line.

Checked on 2026-12-02 (read on the page, not through to checkout; the goBILDA motor, $56.99, on 2026-12-24): RoboClaw 2x30A
$134.95 (Pololu, backorders allowed), BNO085 $29.50, Raspberry Pi 5 4 GB $110 (CanaKit; Adafruit $130),
Jetson Orin Nano Super kit $399, OAK-D Lite $269, Unitree L2 $477.80 (RobotShop, 11 in stock), Bioenno
BLF-1220A with charger $212.99, RPLIDAR C1 $79.99, VL53L1X $22.95 (Pololu, backorders allowed), SparkFun
ZED-F9P $259.95.

Which grant pays, as a proposal in the workbook: each team line on its own grant, except the 3D LiDAR and
its adapter ($492.80) on the Cybersecurity / Comms grant, because the Perception grant ($1,000) cannot carry
them. With the OAK-D Lite at $269 the team's own Perception tab is already $94 over its grant once its 8 %
shipping line is counted.

## Plan v3 (D-015): one order, $3,057.25

Decided by Jih (co-lead) on 2026-12-02, drafted by Claude. It is plan v2 below plus the second computer, a named
battery, two lights and a data SIM. Prices are the team sheet's unless marked; "estimate" means no product is
chosen. No shipping or tax (bought through the school). **The team sheet itself is unchanged.**

| Change against plan v2 | Cost | Why |
| --- | --- | --- |
| + Raspberry Pi 5 (4 GB), case with fan, 64 GB card, Ethernet cable | +$142.00, estimate | the robot computer (D-015). The board's list price moved four times in 2026 and sources give $85 to $110 for 4 GB; $110 is used. The 8 GB board is $130 to $175 and the TurtleBot 4 does the same job on 4 GB |
| − USB-to-I2C bridge | −$7.00 | the curb sensors and the IMU go on the Pi's own I2C pins |
| Battery: Bioenno BLF-1220A, 12 V 20 Ah LiFePO4, 30 A continuous | $192.99 instead of the $200 estimate | the reference product of the power budget (`docs/reports/2026-12-03-iteration/`). Samudra and JacJac may pick another with a BMS of 30 A or more; a 20 A one is too small |
| + 2 LED lights, 12 V, about 3 W each | +$20.00, estimate | night driving; a simulator comparison is in the same report |
| + data SIM, 3 months | +$60.00, the sheet's price | GPS corrections over a phone hotspot or a spare phone in the bucket; no LTE router |

| Team line | Plan v2 | Plan v3 |
| --- | --- | --- |
| Mechatronics | $548.42 | $690.42 |
| Perception | $735.00 | $728.00 |
| Electrical | $610.00 | $622.99 |
| Mechanical | $425.89 | $425.89 |
| Routing | $344.95 | $344.95 |
| Comms | $35.00 | $95.00 |
| Shared | $150.00 | $150.00 |
| **Total** | **$2,849.26** | **$3,057.25** |

About $943 stays under the $4,000 ceiling. The candidates listed under plan v2 still stand; one is new:
**something that sees a bench seat** (the 2D LiDAR does not, see the iteration report). Not priced, not decided.

## Plan v2 (D-013): $2,849.26 (the base of plan v3)

Decided by Jih (co-lead) on 2026-12-02, drafted by Claude. Prices are the team sheet's unless marked;
"estimate" means no product is chosen. No shipping or tax (bought through the school). **The team sheet itself
is unchanged.** Design: `docs/design-v2.md`. Proof for the base and motors: `docs/reports/2026-12-02-base-sizing/`.

| Team line | Items | Cost |
| --- | --- | --- |
| Mechatronics | 3 goBILDA 5203 71.2:1 motors (2 + 1 spare) $164.97, gobilda.com price · RoboClaw 2x30A $134.95 · BNO085 $29.50 · motor mounts, hubs $54 · 3 pneumatic 200 mm wheels (2 + 1 spare) $45 · 2 swivel casters 150 mm $40, estimate · bearings, shafts $50 · wiring $30 | $548.42 |
| Perception | Jetson Orin Nano Super $399 · OAK-D Lite $169 · NVMe 500 GB $70 · fan $15 · USB cables $20 · 1 kg ASA for brackets $30 · consumables $25 · USB-to-I2C bridge $7, estimate | $735.00 |
| Electrical | battery $200, now 12 V, product not chosen · charger $100 · 2 converters $70 · fuse block + disconnect $40 · E-stop + contactor $45 · remote kill relay $25 · wiring $60 · WAGO $40 · passives $30 | $610.00 |
| Mechanical | extrusion $120 · brackets, T-nuts $50 · base plate $60 · bucket $15, estimate · electronics box + cable glands $25 · fasteners $30 · RPLIDAR C1 $79.99 · 2 VL53L1X $45.90 | $425.89 |
| Routing | SparkFun ZED-F9P RTK GPS $259.95 · L1/L2 antenna $85 | $344.95 |
| Comms | travel router for the lab ROS network | $35.00 |
| Shared | one replacement fund for all teams | $150.00 |
| **Total** | | **$2,849.26** |

About $1,151 stays under the $4,000 ceiling. It is not allocated. Candidates, none decided:

| Option | Cost | Why |
| --- | --- | --- |
| A pair of goBILDA 5203 50.9:1 motors | $109.98 | same mounting; about 1.2 m/s instead of 0.85 once the lip survey and first drives are in (Claude's recommendation) |
| Our own GPS base station: second ZED-F9P + antenna, plus a 915 MHz serial radio pair | $344.95 + radios (price not checked) | corrections with no internet (`docs/design-v2.md`) |
| A gamepad | about $30, estimate | manual driving; any Xbox or PlayStation pad the team already owns works |
| Rear camera | $30 | nothing looks behind the cart now |
| A 3D LiDAR | not priced | later research |

Against the older plan: out go 7 Pololu motors ($392.49), 4 wheels, 2 Teensy boards ($80), INA226 ($10), the
PCB ($30), 6 ultrasonics ($45), 2 kg of shell filament ($60), camera windows ($15), liner, hinges and gasket
($55), the LTE router, antennas and SIM ($210), the rear camera ($30) and the ESP32 GPS bridge ($24). In come
3 goBILDA motors, 2 casters, a bucket and the RTK GPS in the first order.

Open: the 12 V battery and charger are budget numbers, not products (Samudra, JacJac); the motor and wheel
choice needs Ian and Hunter's check; which grant pays for which line is still not settled.

---

## Superseded by plan v2: the six-wheel plan (D-011)

Decided by Jih (co-lead) on 2026-12-01, drafted by Claude from the team budget sheet
(`Delivery_Robot_Budget_by_Team.xlsx`, team drive, not in this repo). Decision record: D-011.
Prices are the sheet's: "verified" there means the price was checked, not that the part was bought.
**The team sheet itself is unchanged**: this is the order to buy in, not a new sheet.

No shipping or tax is added anywhere below: parts are bought through the school (Jih, 2026-12-02). The sheet's
own 8 % shipping lines are left out. The sheet adds up to **$5,122.51** of parts. With the two extra motors, brackets and wheels below it would be $5,282.65. That is above the
ceiling, so the plan is in three steps. Step 1 is the cart that can drive the route; nothing in steps 2 or 3 is needed for that.

## The two calls

| Question | Call | Why |
| --- | --- | --- |
| Motors | **7** Pololu 37D 24 V 50:1 (6 driven wheels + 1 spare), +$112.14 over the sheet's 5 | the design drives six wheels (Dec 2026 decision); the sim cannot turn even with six at rated torque (RG-D7), so four driven wheels is not an option; one spare because a stalled gearmotor is the likeliest thing to break |
| Battery | **24 V 20 Ah LiFePO4** (Electrical's line, $200). The 50 Ah ($350) is not bought | the 50 Ah case is about 10 cm taller than the tray and 6 kg heavier, which cuts the ramp thrust margin from 34 % to 11 % (RG-E1); 20 Ah at roughly 60–100 W average is 5–8 hours, far more than a campus route needs |
| Also dropped | suspension springs / shocks ($80) | a rocker-bogie has none |

## Step 1: the cart drives the route — $3,024.83

| Team line | Items | Cost |
| --- | --- | --- |
| Mechatronics | 7 motors $392.49 · RoboClaw 2x30A $134.95 · BNO085 $29.50 · 6 brackets + hubs $54 · 7 wheels $105 · bearings, shafts $50 · wiring $30 | $795.94 |
| Perception | Jetson Orin Nano Super $399 · OAK-D Lite $169 · NVMe 500 GB $70 · fan $15 · USB cables $20 · camera windows $15 · 1 kg ASA $30 · consumables $25 | $743.00 |
| Electrical | 20 Ah battery $200 · charger $100 · 2 converters $70 · fuse block + disconnect $40 · E-stop + contactor $45 · remote kill relay $25 · 2 Teensy 4.1 $80 · INA226 $10 · wiring $60 · 1 PCB $30 · WAGO $40 · passives $30 | $730.00 |
| Mechanical | extrusion $120 · brackets, T-nuts $50 · base plate $60 · liner $30 · hinges, gasket $25 · cable glands $25 · fasteners $30 · RPLIDAR C1 $79.99 · 2 VL53L1X $45.90 · 6 ultrasonics $45 · 2 kg ASA $60 | $570.89 |
| Comms | travel router for the lab ROS network | $35.00 |
| Shared | one replacement fund for all teams (was five funds, $405) | $150.00 |

## Step 2: next — +$608.95, running total $3,633.78

| Item | Cost | Why second |
| --- | --- | --- |
| LTE router $125, antennas $25, SIM for 3 months $60 | $210.00 | needed once the cart leaves lab Wi-Fi; three months covers spring testing |
| Rear wide-angle USB camera | $30.00 | covers the 120° behind the cart that the LiDAR cannot see |
| SparkFun ZED-F9P RTK GPS $259.95 + L1/L2 antenna $85 + 2 ESP32 boards $24 (its bridge) | $368.95 | Andre's rerouting does not use it in v1; buy when outdoor localisation needs it |

## Step 2b: with what is left under $4,000 ($366), in this order — $320

SIM for months 4–8 $100 · 3 more PCBs $90 · charging-station contacts $70 · 2 kg more ASA filament $60.
That leaves about $46 under $4,000. Spare money beyond that goes down the step 3 list.

## Step 3: later, or from other funds — $1,328.87

50 Ah battery $350 (decided against, D-011) · LED screen $20 · springs $80 ·
6 kg of ASA filament $179.92 (11 kg budgeted, 5 kept) · the per-team replacement funds beyond the shared
one $255 · cybersecurity items: backup GPS tracker and its subscription $136, solenoid locks $30, NFC reader $23, tamper switch $15, ATECC608A $12, Raspberry Pi 5 and its supply
$75, TPMs $48, RTL-SDR $84.95, vibration dampers $20.

## What this does not settle

- Which grant pays for which line: each grant has its own rules. The sixth and seventh motor sit in
  Mechatronics here; the team had agreed to spread that cost.
- The wheels (6–8 in pneumatic at $15 is an estimate; the sim uses 150 mm solid): RG-D1.
- Whether the real motors and the RoboClaw can brake at 2.5 m/s² (the sim now assumes they can).
