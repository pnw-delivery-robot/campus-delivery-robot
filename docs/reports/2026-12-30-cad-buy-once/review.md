# Attacks on this drawing, and what came of them (30 Dec 2026)

Two agents that had not drawn it, one on the drawing and the sums, one on the code, the lists and the text. Paper and computer only.

## The drawing

| # | Found | Done |
| --- | --- | --- |
| 1 | Rectifier D1 was held by an M5 screw; its hole is for a No. 8 one (4.9 mm, a copy of its sheet) | a cable tie through two slots in the tray; the screw is gone |
| 2 | Six plates are sawn 2 mm too large and drilled as a stack, but lay 3 mm apart on the sheet: the saw would have cut into the next one | 7 mm between them, dashed saw lines on the layout, the order written down |
| 3 | The front post's two low screws: a normal 3 mm key hits the rail below in most of its swing. The check had started the key outside the screw's socket | one key's long arm sawn to 48 mm; the check now turns it over 120 degrees; 4 N.m felt with the luggage scale |
| 4 | 5 kg **on top of** the foam block tips at 1.26 times the hardest stop, under the 1.5 aim | not solved by the drawing: "nothing on top" on the block; the 1.58 is for food behind it |
| 5 | Two push buttons drawn 34 mm high, their data says 42: they would have overlapped | 50 mm apart; do not drill before both real ones lie on the print |
| 6 | The brake board is drawn 112 mm long, the list priced it under 100; neither board is laid out | solved later on 30 Dec: 100 x 94 mm, laid out and drawn. The tray is still cut last |
| 7 | The stop button's mast: 1.3 times to yield holds only for a slap to the right, onto the short rail. To the other sides 1.1 | written down; test 12's limit is now 7 mm, not 5 (5.1 on paper) |
| 8 | Relays and push buttons are drawn as Schneider's and bought as AutomationDirect's | the names are right now, the sizes still Schneider's: measure one of each before the lid and the panel are cut |
| 9 | Two wide washers and four steel ones short on the list | more on the list, inside its price |

Tried and not broken: hole patterns between stacked plates, inside corners, thin webs in metal (2.1 mm least), ten bars, slot nuts, screw counts, the shaft's stack, the casters' holes, the box's inside, weight, the anti-tip wheels at 800 N, the front post at 50 N.

## Code, lists, text

| Found | Done |
| --- | --- |
| The budget check let six bought parts vanish, and 26 lines had no count | one line per part, a count on every line; each line of a drawn part was taken out once: the check fails every time |
| The wiring text was the old cart's | a note at its top says what changed |
| **Relay K12 and the second brake resistor on each side have a place and are bought, but no wire in any list** | in the wire list since later on 30 Dec, from Electrical's newer drawing |
| About 40 old numbers and part names in ten files | corrected |
| "All screws reached" left out eight without a drawn head | the number says so |

## The same 1,500 trips, old cart and new

The simulation of 24 Dec (`docs/reports/2026-12-24-whole-cart-check/sims/final/`), cart "final", draws 0 to 1,499, 24 kinds of imperfection in each trip, with each cart's weight, balance and size. It knows the resistors' braking and not the spring brakes, so its stops on ramps are worse than the drawn cart's should be. Only the weights of the new plastic sheets, the foam and the battery were added to its table. **It is not the frozen exam.**

| | Before (27 Dec) | This cart |
| --- | --- | --- |
| Trips failed | 12.1 % (181 of 1,500) | 12.2 % (183 of 1,500) |
| of these tipped or rolled away | 16 | 17 |
| Failed only with this cart | 18 | 20 |
| E-stop on a slope, distance: middle, worst tenth | 0.14 m, 0.44 m | 0.12 m, 0.41 m |

No difference that 1,500 trips can show. Most failures are leaving the path, which weight does not cure.

## Grilled, round 1 (30 Dec, evening): three new reviewers, relentless questions

They saw the drawing, lists and texts, not our answers. An answer without proof counted as a hole. Forty questions; the ones that changed something or stay open:

| Question | Answer | Proof | Changed |
| --- | --- | --- | --- |
| Can a hand and a wire get at the terminals in the electronics box? | No: 3 to 9 mm in places | drawing | yes: everything moved, 15 mm or more everywhere, 20 at the RoboClaw; `checks.py` wire_room fails under that |
| What holds the lid, and who cuts it? | Nothing did, and it had no cut file | drawing | yes: three straps; lid and covers unfolded in `flat_*.dxf` |
| Where does the fan blow, and is it in the way? | Inside, against the brake board | drawing | yes: outside on the left wall, with a guard |
| The foam block is hollow: what if a 5 kg bag lands on it? | Its top breaks, 1.3 times its strength | [sums](stool_and_block.py) | yes: a rib and a sheet, 0.65 now |
| The 2D LiDAR's stool on two screws: where does it crack? | At the neck | finite elements, then [sums](stool_and_block.py) | yes: walls 6 mm there, 65 % of its strength at 50 N; added to test 3 |
| Do the step pictures show today's drawing? | No, some were of an older one | comparing files | yes: made again, and a check compares them with the drawing |
| Which of two mirrored plates is left? | Not said; two plastic prints were mirror images themselves | layouts | yes: LEFT and RIGHT on every pair, prints turned |
| Can the three plates of a bearing stack be drilled in line? | Only with a guide | build text | yes: the thick plate is drilled first and guides the drill |
| How is the 2D LiDAR levelled on two screws? | The old text spoke of a third foot | tests.md | yes: foil under one edge of the strip |
| "Tray out": how long? | Not a quick job, about 45 wires end on it | wire list | yes: text honest, wires numbered |
| Can one squeeze of the mast's cable join both halves of the stop loop? | Yes, they shared one cable | wire list | yes: two separate cables |
| What if the RoboClaw's minus comes loose while the Pi hangs on its USB? | Motor current could return through the Pi | RoboClaw maker's advice | yes: serial link with an isolator; USB on the bench only |
| Does the list buy lugs and splices for 12 AWG? | No | parts list | yes: 113 USD of small parts added |
| Is the Jetson's plug a plug? | The one listed was a socket | shop's page | yes |
| Will relay K1 be there when needed? | 3 in stock, then 14 weeks | shop's page, 30 Dec | written: order first |
| How hard a push tips it? | 65 to 85 N at the rim | [study](tipping_and_edges.md) | button lower, "do not lean"; **not cured** |
| Brakes: is 2.0 N.m a sure value? | No, the seller calls it a maximum | maker's page | run-in added to test 0a, with what 1.9, 1.8 and 1.5 still allow; **open until measured** |
| Capacitor C1 dead: does the soft stop still work? | No: 3.8 m/s2, badly placed food tips from 3.6 | sums | test 13 with C1 out, the Pi times every stop; **open until measured** |
| Bumper bar against a post? | May dent: 114 of 110 MPa | sum | no: it is the part meant to give |
| What does the list come to if every guess is wrong? | about 3,800, with other brakes 4,170 | parts list | written in the page of guesses |

Tried and held: the sum of the weights, tipping under braking, 8 kg thrown into the box, the anti-tip arms (1.35 at the web's screws at 1,000 N), wet tyres, the front post, one brake alone (1.00, known).

## Grilled, round 2 (30 Dec, night): three other reviewers, who had not seen the answers above

| Question | Answer | Proof | Changed |
| --- | --- | --- | --- |
| What does a hard slap on the stop button do to the empty cart? | Tips it: 200 N sideways for 0.10 s | [`pushes.py`](sims/pushes.py) | yes: the button faces up, on a 60 mm rail offcut beside the mast; the 235 mm brace is not needed any more |
| What keeps the frame square when pushed from the side? | Only clamped rail ends: every bracket of the uprights lay along the cart | drawing, frame sum | yes: the rear uprights' lower brackets lie across it now; test 12 looks at them |
| Can one rubbed pair of wires start the cart by itself? | Yes, 66 on 84, in one bundle in our layout | Electrical's own simulation | yes: every wire of the list says which cable or sleeve it may share |
| Does the amber lamp's black minus belong on the 0 V bar? | No: that would bypass relay K11 | Electrical's drawing | yes: grey, with a warning |
| Does the RoboClaw's 3.3 V answer count as high for an isolator on 5 V? | No, it wants 3.5 V | [isolator's sheet](https://www.pololu.com/product/5748) | yes: two diodes in its supply |
| Where does the Pi's third 3.3 V come from? | It has two pins, both used | pin list | yes: five-port splitter |
| Does a warm cart start again? | Not below about 12.9 V at the battery | sum with warm coils | yes: three better diodes, about 12.4 V now; **still a limit**, it fails on the safe side |
| How does water stay out of the stop button's box? | No cable entry was on the list | maker's sheet | yes: two glands |
| Where do the lid's straps go under the floor? | Into a caster's plate; two other straps into brackets | drawing | yes: moved, and `checks.py` strap_room looks under every slot |
| Do shimmed casters still hold? | Their screws would sit 1 to 3 mm in the nut | drawing | yes: longer spare screws, text |
| Can a drill press place the threads for a bought bearing block? | Not to 0.1 mm | hole sizes | yes: the real part is the drill guide |
| Are the build text's screw lengths the list's? | Not for the boards and the 2D LiDAR's foot | list | yes |
| Brakes standing askew on the ramp? | About 1.7 by the brakes alone, tyres' scrub brings about 2 | sum | test 13 has it now; **open until measured** |
| Is everything in the weight? | Glue, blade fuses and edge trim were not | weight list | yes: 45 g added, 55 g to spare after the brace went |
| Is the brakes' price right? | 6.55 too low: the surcharge is per brake | shop's page | yes: total 3,262 |

Tried and held: every DXF (closed outlines, true sizes, no text, fit for a saw or a waterjet), bars, sheets, nut counts, key access, the order of building, taking apart, the prints; fuses against wires, fuse ratings, battery, K1, single wires off, each half of the stop loop; the weight sum, food at rim height over edges (0 of 220 tipped), the caster hit on a 20 mm edge, the box's angles, anti-tip arms at 800 N (1.69).

## Grilled, round 3 (30 Dec, late night): three more, who had seen neither set of answers

| Question | Answer | Proof | Changed |
| --- | --- | --- | --- |
| Can the turning tyre pull a finger in? | Yes: 5 mm to the rail, 12 mm to the front arm and to the switch panel, and our own rule forbids 4 to 25 | [spec R19](../2026-12-24-cad-sensor-mounts/spec.md), the drawing | yes: a soft strip on the rail leaves 3 mm, arm and panel cut back to 25; `checks.py` finger_gaps |
| Can a hand come straight down on the stop button? | No, the GPS plate was over half of it | drawing | yes: that plate stands 30 mm to the right; `checks.py` stop_button_room |
| What if it drives off a kerb? | Straight: it stays up. At an angle: with food it tips from 12 cm, empty from 20 | [`drops.py`](sims/drops.py) | **not cured**; the study said "only a hard push tips it", which was wrong. Rule: half a metre from any drop, kerbs only at ramps |
| What if somebody sits on it on a ramp? | Over about 51 kg in all it rolls away | sum | the label says "do not lean, sit or climb"; never left alone on a ramp |
| Does the daily look find one dead brake? | No: a gentle push passes with one | sums: 4.2 kg both, 2.1 kg one | yes: pull with the scale to 3.5 kg |
| How does one person move a dead cart? | The text said two people | sum | yes: lift the front by the bar, 9 to 10 kg, roll on the casters; now a test |
| Where is it lifted? | Two places in the text, one with no room for a hand | drawing | yes: the top side rails, only those |
| Does a 9 in meal box lie flat? | No: 226 mm for 229 | drawing | yes: the foam block is 125 mm deep, tipping 1.61 to 1.60 |
| How does a student print one plate? | Not with our files | make/README.md | yes: `make/plates.html`, one page for each plate |
| Does the stop button's post hold a push along the cart? | It would slip at 118 N | sum | yes: offcut of 80 mm, screws 49 mm apart, about 200 N |
| Will two brakes be there? | Two left in US stock | [shop](https://www.omc-stepperonline.com/dc-electromagnetic-brake-24v-2-0nm-283oz-in-for-nema-23-24-stepper-motor-swb-03), 30 Dec | written: order both first |
| Is there enough sleeve for the wires that may never touch? | 2 m for 12.5 | wire list | yes: two rolls, 22 USD |
| Do the encoder leads reach? | 0.6 m for 0.8 | wire list | yes: one more extension on each side, 6 USD |
| How is the RoboClaw told to listen on its serial pins? | Nowhere written | maker's manual | yes: settings in `wiring.md` |
| Which shop sells the 16 lines without one? | Named by the parts group | their list | yes: names in the parts list |

Smaller: push from the front and from behind had changed places in the study; relays over 13.2 V just after charging; spare brackets counted (14); the GPS plate's edge gets foam tape; no driving in rain now stands in the build guide.
Tried and held: stops on a 1:12 and a 1:8 ramp with one brake or the resistors dead, casters jammed at any angle, the turned rear brackets, the weight sum, the stop button's box, the unfolded lid and covers, all straps, lid, tray and battery coming out, the isolator, the mast's cables, part counts.
**Not looked at again by the reviewers:** a few prices they could only read as stored copies.

## Grilled, round 4, the last (30 Dec, night): three more, who had seen none of the answers

| Question | Answer | Proof | Changed |
| --- | --- | --- | --- |
| Does a finger fit through the turning wheel? | Yes: eight 24 mm openings, and screw heads that stand still 26 mm behind | drawing; the openings are by eye | yes: a ring of corrugated sheet inside each wheel, 9 g; `wheel.py` checks that it covers them |
| And backwards off a kerb? | Tips from 10 cm with badly placed food, one wheel first | [`drops.py`](sims/drops.py), now both ways | rule and texts: 8 cm, never backwards near a drop. **Not cured** |
| Can one person roll a dead cart by a rope on the bar? | The weight, yes; but lifted at one point it goes over sideways from 20 to 30 N | sum | yes: rope at both ends, a second person at the rim, food out |
| What if a 3 to 9 cm step hits the small front wheels? | Their screws may bend: 1,560 to 3,100 N against 1,580 | sum, stiffness guessed | daily look, two spare screws; **open** |
| How firm must the bumper's foam be? | Nobody had said. About 150 to 200 kPa at half height | sum, limit from memory | yes: on the list, and pressed in test 14 |
| Can the stop button's shelf be made from the papers? | No: its countersink and its direction stood nowhere | make/README.md | yes: both, and FRONT and TOP on every printed page |
| Does relay K1 come with its screws? | No | [DigiKey's forum](https://forum.digikey.com/t/contact-screws-for-altran-magnetics-asev30-alev50-alev100-contactors/25837) | yes: bought |
| Do our relay contact numbers stand on the bought relay? | No: 21, 22, 24 are 41, 42, 44 there | [maker's sheet](https://cdn.automationdirect.com/static/specs/78relays.pdf), read by a text program | yes: table in `wiring.md`; Electrical's list has the same numbers |
| How many ready-crimped leads are in a pack? | Five, not ten | shop's page | yes: seven packs (+29); the 24 AWG colour kit goes, nothing used it (-24) |
| Do the I2C leads have the right ends? | No, pins for sockets, too short, and out of stock | shop's pages | yes: the right ones named; ask for stock |

Smaller: the daily pull goes to the lower frame, the bore's edge gets broken for the flat heads, drill sizes, four counts and a price.
Tried and held: all 30 printed pages against the model, the cut-back arm (1.69), the 80 mm post (about 180 N at the button's top), the plate on the mast against wind, forward off 10 cm in 72 runs, 50 trips of fatigue on the shaft, being pinned against a wall (122 N), every wire of the stop loop, the motors and the brakes from end to end, and the prices of the mechanical parts.

**Why we stopped here:** four rounds were agreed. Each still found something, the last one mostly missing words, screws and pack sizes; nothing in it changed the frame, the drive or the stop circuit. What is left needs real parts.

**After the rounds:** every price was looked up at a shop on 30 Dec. The total went from 3,287 to 3,357 USD, the spare on the brakes from 25 g to 10.

## The attack rounds of 31 December

Each round: new agents who had built nothing of it, told to break it, with every finding ranked: A hurts someone, B the cart is unusable or a stop does not work, C the wrong part gets bought. Fixed ones became checks where a program can check them.

| Rank | Found | Changed |
| --- | --- | --- |
| A | A kerb met at 10 degrees or less goes under the tyre before a curb sensor sees it | **not fixed.** Both were turned 18 degrees outward and turned back the same day: the simulated cart then missed 32 of 180 holes in the casters' track (1 straight ahead). It needs a third sensor in the middle. `checks.py` curb_sensors_look lets nobody turn two alone; the test page tries it on purpose |
| A | Test 11 pushes the cart over: sliding sideways takes 90 N, at the box's rim it tips at 72 | push at the lower side rail, a second person holds |
| A | The page for the driver has no rule on kerbs, ramps, rain or where to stand; the button that opens the brakes has no name on it | a box "Before you drive" on [that page](../../drive-by-hand.md); names on the panel |
| A | Nothing said when hands may go into the box | red button in, amber lamp off, main switch off |
| B | Metal sleeves stood on two slivers beside a rail's slot | a thin washer under each; `checks.py` sleeves_seated |
| B | The rear battery stops could slide 23 mm: their screws clamped no sheet | round holes; `checks.py` battery_held measures the play |
| B | Test 0a held the brake but not the motor; test 8 rolled a cart with locked brakes 500 m by hand; tests 4 and 5 stood the frame on rubber | the three tests rewritten |
| B | After the red button the driver's page did not say how to start again | four lines: red out, white lamp, green, wait |
| B | The Pi's cover had no air: over 80 °C on a warm day by a sum | windows below and above |
| A | Tests 7, 12, 13 and 14 let a cart roll at a kerb without a rope, put the puller where the cart falls, or people below the ramp | rope, a long cord, everyone to the side |
| B | The brake tests counted the motors' own drag as brake: one at 1.65 of 2.0 N.m would have passed. No test opened a hot brake | drag measured first and taken off; five openings hot |
| B | The two visits to the waterjet shared no zero | three small holes as marks in both files; `waterjet.py` looks for them |
| C | Board screws too short for a lock nut; edge trim and rings for thinner sheet; the brakes' US stock is gone; the 2D LiDAR as listed has no USB; the tube for the sleeves is sold out; fuses without a maker; solder that has to be washed | all changed on [the list](../../parts-list.csv) |

| B | The four holes of the 3D LiDAR's plate turned the unit 22.5 degrees from what the programs assume: the ground would have looked like a wall and the cart had stood still. Found by the group that attacked the decisions, after seven of our rounds had missed it | holes moved, by the maker's drawing; the step says "cable straight up" |
| C | The GPS board's cable window opened onto the right curb sensor's block, 0.5 mm away | one window at the rear for all its wires |
| B | The right brake cover, printed from the left one's file, would have kept the hex key from the collar | the slot is as wide on both sides |
| A | Parts that also fit the wrong way round, with no word about it: the switch panel (its corner 11 mm from the turning tyre), the bucket with its foam block, the tilt sensor | a direction in each step, two lines in test 6 |
| B | The program reset the right curb sensor on another pin than the wire list has: neither sensor would have read | `tof_node.py` follows the wire list |

**Eleven rounds.** Rounds 3 to 7 found nothing in A to C in the drawing, but they asked the same questions again. Rounds 8 and 9 asked whether the drawing agrees with things outside it (the programs, the cables, the printed files) and found the three drawing faults above. Rounds 10 and 11 found nothing more in the drawing, only a pin in a program and missing words. So another new question may still find something. In the test pages each of rounds 4 to 7 still found something (10, 4, 3 and 4; the last ones were sums about brake forces), so read a test aloud with the team before doing it, and stop when a reading does not fit.

**Tried and held:** ten bars with one wrong cut; brackets at 3 g; the drive plates' screws; the mast; the motors on 1:12; both brakes at speed; wheel screws (22 N.m by friction against 9 at most); water from the wheels; every tool to every screw in the new order; both waterjet visits; taking a motor, a brake, the battery, the tray or a curb sensor out again.

**Not worth it, so nobody tries it again:** one tie rail instead of two; one battery stop; three box screws at the front; two screws on the 3D LiDAR's plate; no wedge washers; one washer size for all; no strip under the 2D LiDAR; any other place for any part.
