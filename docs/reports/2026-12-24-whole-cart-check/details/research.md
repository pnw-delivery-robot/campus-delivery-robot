# Research review: does the layout match real products, and what is the repo standing on?

## 1. Verdict
The layout is ordinary and sound for this speed: front-wheel-drive powered wheelchairs and at least one commercial 2WD robot base use driven wheels in front with free casters behind, and its known vice (the tail swinging round) needs more speed or much less grip than this cart will normally see. The weak spots are lips over 13 mm, a motor shaft with no published side-load limit, and sensors and electronics not rated for winter mornings, full sun or rain. The repo is honest about its limits but is a desk study: simulations and product pages, no measurement, no comparison with existing machines.

## 2. Results
| Question | Number | Pass line | Margin | Basis |
| --- | --- | --- | --- | --- |
| Tail swing when braking at 2.5 m/s², 0.77 m/s, no steering control | a small heading error grows 1.3x before the stop | under 2x (my choice) | ok | hand (`research/yaw.py`; body inertia assumed) |
| Same, grip about 0.1 (0.6 m/s²) | 2.2 to 2.4x | under 2x | slightly over | hand |
| Same, 1.5 / 2.7 m/s at 2.5 m/s² | 2.1x / 6 to 7x | under 2x | fails above about 1.4 m/s | hand |
| Grip to hold a 0.77 m/s, 0.8 rad/s turn, loaded | 0.14 | 0.30 wet leaves, 0.07 ice | ok / fails on ice | hand |
| Grip to climb 1:12 loaded | 0.21 to 0.24 | 0.60 wet concrete; 0.30 leaves; 0.15 snow | ok / thin / fails | hand |
| Torque per wheel to climb 1:12 loaded | 1.2 to 1.4 N·m | 2.29 (25 % rule, unproven) | 1.6 to 1.9x | hand + maker's stall figure |
| Battery, both motors stalled, 12 V / full 14.6 V | 24.5 / about 28.5 A | 30 A | thin | hand: stall current scaled with volts |
| 2D LiDAR light limit | 40,000 lux | direct noon sun about 111,000 | fails on paper | maker's data |
| 2D LiDAR switch-on temperature | 0 °C minimum | January average low -6 °C | fails on paper | maker's data |

## 3. Findings, worst first
1. **Lips are likely to exceed what the cart crosses slowly. (stops the cart)** The repo's own simulation stops at 20 mm below 0.5 m/s. A survey of Urbana-Champaign, Illinois found faults over 1/2 in on about half the sidewalk length [S1]. The team's route survey has 0 of its rows filled in. *Fix:* do the lip rows of that survey before ordering casters.
2. **Motor shaft side load is unpublished. (stops the cart / breaks later)** goBILDA gives dual ball bearings and stall torque, no radial load or steel [S2]. The repo estimates 285 MPa in a sideways skid. NASA JPL's Open Source Rover does put Wasteland wheels on hubs on the gearmotor's shaft [S3], but over six wheels. *Fix:* ask goBILDA; build one side and do the repo's test 11 first.
3. **Weather. (stops the cart / unsafe)** Both LiDARs are IP54 [S4, S5]. Luxonis' rating page omits the OAK-D Lite, so treat it as unprotected [S6]. I found no rating for the motor, and the motors hang low on an open frame. The RoboClaw is damaged by condensation [S7]. *Fix:* write limits: dry, 0 to 40 °C, no snow, ice or leaf cover; test the C1 at noon.
4. **Permission and the law. (stops the project)** Purdue's autonomous device procedure requires approval before use on any campus [S8]; the repo's blocker list knows this and says nobody has asked. Indiana's delivery-device law asks for an ID number, operator identification, a controlled stop, and front **and rear** lights at night [S9]; the design has headlights only. The bill text also asked for $100,000 liability cover [S10]; I did not read the enacted section. Whether it applies on campus walks is unknown. *Fix:* send the form now; add a rear light.
5. **E-stop on a slope. (unsafe)** Cutting power removes braking; the repo estimates the cart rolls on 1:12. *Fix:* normal stop holds by motor control; decide on a brake or a wheel chock before any ramp.
6. **Documents disagree. (nuisance, but wrong orders)** `design-v2.md` and `order-plan-v4.csv` still say 200 mm **pneumatic** wheels (about $15); the CAD uses goBILDA's 192 mm airless wheel ($39.99). The lip simulations used 200 mm wheels and 16.4 kg; the cart is now 192 mm and 19.0 kg, so they describe an older cart. *Fix:* update the order list; rerun the lip sweep.
7. **Rear swing-out and no rear sensing. (unsafe near people)** Published wheelchair guidance names rear swing as this layout's cost [S11]. Turning on the spot sweeps the tail through the blind arc. *Fix:* slow spot turns; stay in motion when turning.

## Real machines and makers' numbers
| Machine | Layout | Mass, speed |
| --- | --- | --- |
| Starship | six wheels | 35 kg, 10 kg load, 6 km/h [S12] |
| Kiwibot v4 | not stated on the pages read | 20 kg, 3 mph, 13.6 kg load [S13] |
| Coco v3 / Serve Gen3 | not stated on the pages read | 5 mph, 11 kg load / 6 km/h, 15 kg load [S13, S14] |
| Rover Robotics Rover Zero 2WD | **front drive, rear casters** | 50 to 150 lb load [S15] |
| Rover Pro 2WD | 2WD | 11 kg, 50 kg load, 2.5 m/s, IP67 [S16] |
| ROMR (open source, published) | two driven wheels, one small caster | 17.1 kg, stable to 2.5 m/s [S17] |

So similar machines exist, but the best-known sidewalk robot chose six wheels, and I did not find a commercial *sidewalk delivery* robot confirmed to use two driven wheels plus casters. At 0.77 m/s this cart runs at about a third to 60 % of their listed speeds.

**Wheelchairs.** For front drive: the driven wheel meets the obstacle first, it pulls through soft ground, climbs well [S11, S18]. Against: rear casters can flutter at high speed; rear-wheel drive tracks better at speed and one supplier calls it the best of the three outdoors [S18]. A patent explains the spin: mass behind the drive wheels, free casters, risk rising with speed squared [S19]. None of these sources gives a threshold speed. My estimate is 1.4 m/s; the 50.9:1 motors (1.2 m/s) would leave little margin. A typical powered chair climbs 50 to 75 mm [S20], far better than this cart; it is heavier with bigger motors.

**Maker's numbers.** Right: motor (9.18 N·m, 84 rpm, 9.2 A, 501 g) [S2]; wheel (788 g, plastic core, meant for "hard pavement" and trails, no load rating given) [S21]; caster (150 lb, 7-5/16 in mounting height; trail not given, so 40 mm is unconfirmed) [S22]; RoboClaw (30 A continuous, 60 A peak, 6 to 34 V) [S7]; battery (30 A, 40 A for 3 s, 2.4 kg) [S23]; L2 power (10 W, 13 W cold) [S5]. Typical guesses: continuous torque 2.29 N·m (Pololu's rule), tyre grip 0.9, rolling resistance, most masses, Jetson and Pi loads. Not published on the pages read: bearing load of the pillow blocks, battery temperature range.

**How heavily researched is it?**
| Document | Source | Simulation | Guess |
| --- | --- | --- | --- |
| base-sizing | motor pages, 13 mm rule | 128 runs, Gazebo | grip, rolling resistance, 25 % rule, mass |
| lip-margin | motor, RoboClaw, part prices | 291 runs, most cases 1 to 3 repeats, rigid tyres and frame | that rigid wheels represent real ones |
| motor-5204 | spec sheet and drawing | none; hand sums | shaft steel, 3x bump, bearing position |
| design-v2 | product pages, driver docs | Gazebo, since retired; not repeated in Unity | mass, battery hours, most "typical" sizes |

The team already named most of these gaps itself.

Answer: **well documented, moderately researched, not validated.** Parts data is mostly sourced, the layout choice rests on simulation, durability rests on hand sums. No wheelchair or product comparison appears in the three reports or `design-v2.md`. Nothing has been measured.

## 4. Only a real test can settle
Route lips; shaft after sideways skids; motor heat over 10 minutes at 1.4 N·m; whether the C1 sees legs in noon sun and starts below 0 °C; caster flutter; rolling after an E-stop; true mass.

## 5. Assumptions and sources
Assumed by me: body inertia as a 0.6 x 0.4 m box, cargo at x = -0.25 m, the 2x pass line, and everything marked ASSUMED in `ranges.yaml`. Sources were read through a page summariser, not page by page. The shared fetch limit ran out before I could read the MDA and Sunrise wheelchair pages, bearing loads, or Starship's own site. S13 and S14 are third-party listings.

- S1 https://oae.illinois.edu/wp-content/uploads/2023/04/ADA_Transition_Plan_Supplement_2018-12-12_Appendix-D.pdf
- S2 https://www.gobilda.com/content/spec_sheets/5204-8002-0071_spec_sheet.pdf
- S3 https://open-source-rover.readthedocs.io/en/latest/mechanical/wheel_assembly/
- S4 https://cdn.shopify.com/s/files/1/0058/3145/8904/files/SLAMTEC_rplidar_datasheet_C1_v1.1_en.pdf ; sunlight https://en.wikipedia.org/wiki/Daylight ; climate https://www.timeanddate.com/weather/usa/gary/climate
- S5 https://oss-global-cdn.unitree.com/static/Unitree 4D LiDAR L2 User Manual.pdf
- S6 https://docs.luxonis.com/hardware/platform/environmental-specifications/ip-rating
- S7 https://www.superdroidrobots.com/docs/roboclaw_datasheet_2x30A.pdf
- S8 https://www.purdue.edu/risk_mgmt/drone_UAS_procedure/uaspolicy.html
- S9 https://codes.findlaw.com/in/title-9-motor-vehicles/in-code-sect-9-21-11-5-5/
- S10 https://legiscan.com/IN/text/HB1072/id/2265691/Indiana-2021-HB1072-Amended.pdf
- S11 https://hub.permobil.com/blog/drive-wheel-configuration-specific-techniques-to-optimize-driving
- S12 https://wevolver.com/specs/starship-technologies-starship-robot
- S13 https://robotomated.com/compare/coco-delivery-v3-vs-kiwibot-v4
- S14 https://robotomated.com/explore/delivery/serve-gen3
- S15 https://www.robotshop.com/products/rover-robotics-2wd-rover-zero-mobile-robotics-platform
- S16 https://cdn.shopify.com/s/files/1/0055/0433/5925/files/Rover_Pro_2WD_Datasheet.pdf
- S17 https://pmc.ncbi.nlm.nih.gov/articles/PMC10197097
- S18 https://www.numotion.com/resource-center/nudigest/nu-digest-selecting-the-right-wheel-configuration
- S19 https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8892311
- S20 https://pmc.ncbi.nlm.nih.gov/articles/PMC5672886
- S21 https://www.gobilda.com/wasteland-wheel-192mm-diameter-72mm-width
- S22 https://www.zoro.com/zoro-select-plate-caster-swivel-rubber-7-516h-406p71/i/G6593890/
- S23 https://www.bioennopower.com/products/12v-20ah-lfp-battery-pvc-blf-1220a
