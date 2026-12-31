# Sensor mounts: the facts (step 3)

Read 2026-12-24 from the makers' own drawings unless a line says otherwise. Millimetres.

## The sensors

| | RPLIDAR C1 | OAK-D Lite | Pololu VL53L1X (3415) | Unitree L2 |
| --- | --- | --- | --- | --- |
| Outer size | 55.6 x 55.6 x 41.3 | 91 wide, 28 high, 17.5 deep | 12.7 x 17.8 board, 1.02 thick, 2.2 with parts | 75 dia. at the base x 65 high |
| Mass | 110 g | 61 g | 0.5 g without pins | 230 g |
| Screw holes | 4 x M2.5, **at most 4 deep**, 43 x 43 square | 2 x M4, 6.5 deep, 75 apart, 18.5 above its bottom, on the back; one 1/4"-20, 6 deep, on the bottom, off centre | 2 holes 2.2 dia. (M2 or #2), 12.8 apart by the edge distances (Pololu's page says 0.5 in, 12.7), 2.5 from the edges, both along the long side without pins | 4 x M3, 6 deep, on a 51 circle, 90 deg apart; seen from below, the nearest is 22.5 deg counterclockwise of the cable outlet (page 8). The unit's +X points away from the outlet (page 10) |
| Where it "sees" from | laser 29.8 above its base | lenses 19 above its bottom (not 14, the middle) | chip centre 8.9 from the short edges, 6.9 from the pin edge | 44.5 above its base |
| Cable | from one side near the base, XH2.54-5P plug; the UART-to-USB board is separate | USB-C on the **bottom** face | 7 pins at 2.54 along one long side | from the rim at the base: power, RJ45 and a 4-pin plug |
| Air temperature | -10 to 40 C | about 40 C at most at full load | not read | -10 to 50 C, base at most 85 C |
| Water | IP54 (maker) | none given | bare board | IP54, depends on the mounting angle |
| Leave free | the round optical part, 18.2 high | cooling fins over the whole back | the cone in front | everything above its base plane; air on all four sides; it carries no other load |

Sources: [C1 datasheet v1.0, fig. 4-1](https://files.waveshare.com/wiki/RPLIDAR-C1/SLAMTEC_rplidar_datasheet_C1_v1.0_en.pdf),
[OAK-D Lite datasheet, fig. 2](https://github.com/luxonis/depthai-hardware/tree/master/DM9095_OAK-D-LITE_DepthAI_USB3C/Datasheet),
[Pololu dimension drawing](https://www.pololu.com/file/0J1194/vl53l0x-vl53l1x-vl53l3cx-carrier-dimension-diagram.pdf),
Unitree 4D LiDAR L2 User Manual, pages 4 to 10 and 15 (`oss-global-cdn.unitree.com`).

## Where that puts them

Working assumption until gate 3: a position in the params means **the point the sensor sees from**. Frame: `base_link`.

| Sensor | In the params | So its mounting face is at |
| --- | --- | --- |
| C1 | laser at x 90, z 300 | base at z 270.2, 62.2 above the deck (208). `frame.py` has 71.4, which would put the laser at 309 |
| OAK-D Lite | lenses at x 0, z 445, looking forward | bottom at z 426, back at x -17.5. The post's front face is at x -20: **2.5 behind the fins** |
| VL53L1X, left and right | chip at x 122, y +/-150, z 250, 28 deg down | board tilted 28 deg, just behind the frame's front edge (x 130) |
| L2 | eye at x 0, z 800, axis 15 deg below level | base centre at x -43.0, z 811.5; base plane leans from (-52.7, 775.3) up to (-33.3, 847.7) |

**The L2 hangs over the post.** The post stands at x -40 to -20. The L2's lowest edge above it is at about z 767 to 772, so the post must end
near z 760, and the bracket must come up behind the post to reach a base that faces back. Today's flat plate in `frame.py` cannot hold it.

## The rail (assumption, Jih to confirm)

[MISUMI HFS5-2020](https://us.misumi-ec.com/vona2/detail/110302683830/): 20 x 20, 6 mm slot, 0.50 kg/m, 183 mm2, 7,420 mm4 both ways
([catalogue page](https://us.misumi-ec.com/pdf/fa/2019/2019_US_2686.pdf)). M5 nut that goes in after assembly: HNTA5-5, 6.8 N.m
reference torque ([catalogue](https://uk.misumi-ec.com/pdf/fa/2014/P2_0561-0562_F40_EN.pdf), text extracted from a garbled table: check on the order page). MISUMI says its
[HNTF5](https://my.misumi-ec.com/vona2/detail/110300461850/) nut is not suitable in M5. Price today: not read.
With this rail the bare post is about 45 Hz by hand, foot taken as rigid.

## Not found

Deck plate product and thickness (3 mm assumed in the CAD); which way the C1's zero direction points relative to its cable; L2 cable length; VL53L1X behind a window.
