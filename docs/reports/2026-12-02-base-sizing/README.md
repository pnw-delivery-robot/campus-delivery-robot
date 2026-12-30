# Which base and which motors? (2026-12-02)

**Simulation only** for everything measured in Gazebo. The hand numbers are estimates from maker data.
Nothing here has been tried on a real motor. Decision record: D-013. Design: `docs/design-v2.md`.

Reproduce: `python docs/reports/2026-12-02-base-sizing/base_sizing.py` (hand numbers; `--markdown` prints the two tables
below). The 128 Gazebo runs were `python tools/base_sizing.py --sim` at the tag `gazebo-final`.
Data: `sizing.json`, `sim_results.json`.

## What was asked

Jih, 2026-12-02: show proof before dropping the six-wheel rocker-bogie and before choosing motors.

## What came out

1. **Skid steering is what the small motors cannot do.** Four driven wheels with the Pololu 37D 24 V 50:1 do
   not turn at all in the simulator, even at 90 % of stall torque. A shorter four-wheel base with motors three
   to four times stronger turns properly only at 90 % of stall (0 to 40 % of the commanded rate at half).
2. **Two driven wheels and two casters turn with any of the motors**, at the commanded rate, because nothing
   has to be dragged sideways.
3. **Two Pololu 37D motors are too small for a 25 kg cart.** With the 50:1 the 1:12 ramp needs 58 % of stall
   torque (Pololu's guidance for continuous load is 25 %); with the 100:1 the cart stops on the ramp and cannot
   pull away again at 25 %. Six of them were enough as a set; two are not.
4. **The goBILDA 5203 (12 V) carries the ramp at 14-20 % of stall.** The 71.2:1 version also gets over 13 mm
   and 20 mm lips from a standstill at half of stall; the 50.9:1 version needs near-stall torque for 20 mm.
5. **Lips are the real cost of the simple base.** No two-wheel candidate climbs a 30 mm lip from a standstill
   at half of stall; they need a run-up or near-stall torque. The legal limit on a walkway is 13 mm
   (ADA 303, `worlds_src/pnw_hammond_extra.yaml`), but the real lips on the route are not measured yet
   (issue #14).
6. **Driven wheels in front, casters behind.** With the casters in front the 30 mm lip is not crossed at a
   crawl even at 90 % of stall, and the cart is thrown sideways.

## Mass used

Bare-bones estimate: 18.9 kg empty, 23.9 kg with the 5 kg payload; the numbers use 25 kg. The list is in
`sizing.json` (`mass_estimate_kg`); most lines are typical weights, not weighed parts.

## Hand numbers at 25 kg

Wheel torque needed per motor in N·m, the share of that motor's stall torque in brackets, and a verdict:
`ok` = at or under 25 % of stall; `short bursts only` = up to 50 %; for lips, `ok` up to 50 % and
`near stall` up to 90 %. The lip columns are the worst case: one driven wheel standing against the lip,
no run-up, no help from the other wheels.

| Base | Motor | 25 % of stall | Top speed, no load | Long 3 % slope | 1:12 ramp | Restart on the ramp | Turn in place | 13 mm lip from rest | 30 mm lip from rest |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| skid4 | pololu_37d_24v_50 | 0.56 N·m | 1.57 m/s | 0.25 (11 %) ok | 0.50 (22 %) ok | 0.64 (28 %) short bursts only | 3.35 (148 %) no | 2.59 (115 %) no | 3.68 (163 %) no |
| skid4_short | gobilda_5203_51 | 1.68 N·m | 1.23 m/s | 0.34 (5 %) ok | 0.66 (10 %) ok | 0.85 (13 %) ok | 2.68 (40 %) short bursts only | 3.02 (45 %) ok | 4.38 (65 %) near stall |
| skid4_short | gobilda_5203_71 | 2.29 N·m | 0.88 m/s | 0.34 (4 %) ok | 0.66 (7 %) ok | 0.85 (9 %) ok | 2.68 (29 %) short bursts only | 3.02 (33 %) ok | 4.38 (48 %) ok |
| diff_front | pololu_37d_24v_50 | 0.56 N·m | 2.09 m/s | 0.67 (30 %) short bursts only | 1.32 (58 %) no | 1.70 (75 %) no | 0.63 (28 %) short bursts only | 3.88 (172 %) no | 5.61 (248 %) no |
| diff_front | pololu_37d_24v_100 | 0.96 N·m | 1.05 m/s | 0.67 (18 %) ok | 1.32 (35 %) short bursts only | 1.70 (44 %) short bursts only | 0.63 (16 %) ok | 3.88 (101 %) no | 5.61 (147 %) no |
| diff_front | gobilda_5203_51 | 1.68 N·m | 1.23 m/s | 0.67 (10 %) ok | 1.32 (20 %) ok | 1.70 (25 %) short bursts only | 0.63 (9 %) ok | 3.88 (58 %) near stall | 5.61 (84 %) near stall |
| diff_front | gobilda_5203_71 | 2.29 N·m | 0.88 m/s | 0.67 (7 %) ok | 1.32 (14 %) ok | 1.70 (19 %) ok | 0.63 (7 %) ok | 3.88 (42 %) ok | 5.61 (61 %) near stall |
| diff_rear | gobilda_5203_71 | 2.29 N·m | 0.88 m/s | 0.67 (7 %) ok | 1.32 (14 %) ok | 1.70 (19 %) ok | 0.63 (7 %) ok | 3.88 (42 %) ok | 5.61 (61 %) near stall |

Assumptions: rolling resistance 0.025 (0.04 for casters), tyre grip 0.7 for turning, a contact patch that
twists on a 15 mm radius, a straight-line motor curve from no-load speed to stall torque. The same table at
30 kg is in `sizing.json`.

## Simulator runs at 25 kg (simulation only)

Plain rigid carts in Gazebo Harmonic (DART, 1 ms step, grip 0.9). The torque limit is flat at 25 %, 50 % or
90 % of the motor's stall torque. Turn in place commands 0.8 rad/s; the arc commands 0.6 m/s and 0.4 rad/s;
percentages are the yaw rate reached. The track is a 13 mm lip, then a 1:12 ramp with a 3 s stop half way
up and a restart, at 0.5 m/s. A crawl is 0.1 m/s.

| Base | Motor | Turn in place at 25 / 50 / 90 % of stall | Arc at 25 / 50 / 90 % | Track at 25 % (13 mm lip, ramp, restart) | Lips crossed from a crawl at 50 % | at 90 % | 30 mm lip at 0.5 m/s, 50 % / 90 % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| skid4 | pololu_37d_24v_50 | 0 % / 0 % / 0 % | 0 % / 0 % / 0 % | finished, back to speed in 1.32 s | none | 13, 20 mm | no / yes |
| skid4_short | gobilda_5203_51 | 0 % / 0 % / 80 % | 0 % / 2 % / 74 % | finished, back to speed in 0.46 s | 13, 20 mm | 13, 20, 30 mm | yes / yes |
| skid4_short | gobilda_5203_71 | 0 % / 40 % / 80 % | 0 % / 3 % / 76 % | finished, back to speed in 0.48 s | 13, 20, 30 mm | 13, 20, 30 mm | yes / yes |
| diff_front | pololu_37d_24v_50 | 100 % / 100 % / 100 % | 101 % / 100 % / 100 % | finished, back to speed in 1.06 s, drifted 4.76 m sideways | none | none | no / no |
| diff_front | pololu_37d_24v_100 | 100 % / 100 % / 100 % | 100 % / 100 % / 100 % | stuck at x = 6.44 m, did not restart | none | 13 mm | no / yes |
| diff_front | gobilda_5203_51 | 100 % / 100 % / 100 % | 100 % / 100 % / 101 % | finished, back to speed in 0.86 s, drifted 0.4 m sideways | 13 mm | 13, 20, 30 mm | yes / yes |
| diff_front | gobilda_5203_71 | 100 % / 100 % / 100 % | 100 % / 100 % / 100 % | finished, back to speed in 0.52 s | 13, 20 mm | 13, 20, 30 mm | yes / yes |
| diff_rear | gobilda_5203_71 | 100 % / 100 % / 100 % | 100 % / 100 % / 100 % | finished, back to speed in 0.54 s | 13, 20 mm | 13, 20 mm | no / yes |

Notes on reading it:
- The skid-steer percentages are low partly because of slip, not only torque: the drive plugin assumes the
  wheels do not slip. 0 % is still 0 %.
- The simulator is harsher on skid steering than the hand number (rigid tyres, grip 0.9 against 0.7).
- "Drifted sideways" on the track: the command is a plain forward speed with no heading correction, so a lip
  met at the torque limit turns the cart and nothing turns it back. A path follower would. It still shows
  which motors are at their limit.
- The first row is the six-wheel cart's geometry with the middle wheels removed. The six-wheel cart itself:
  `docs/spikes/2026-12-01-domain-randomization/` (0 rad/s at 0.56 and 1.13 N·m per wheel).

## What this cannot tell

- Real pneumatic tyres scrub and climb differently from rigid cylinders.
- Motor heating, gearbox limits and battery sag are not modelled. Stall torque is the makers' extrapolation.
- The goBILDA motor has no published continuous rating; the 25 % rule is Pololu's, applied by analogy.
- Braking: with the driven wheels in front and nothing ahead of them, hard braking downhill can tip the
  cart forward. By hand: on the flat it tips above about 5.5 m/s² with the centre of mass 0.25 m high and
  0.14 m behind the axle, 3.9 m/s² at 0.35 m high; on a 1:12 down-ramp 4.7 and 3.1 m/s². Safety stops are
  2.5 m/s². Not simulated yet: it is the first test of the new model.

## Sources

- Pololu 24 V 37D gearmotors: https://www.pololu.com/category/272/24v-37d-metal-gearmotors ;
  100:1 specs https://www.pololu.com/product/4695/specs ; the 25 % guidance and the 1-1.5 kgf shaft load
  https://www.pololu.com/product/4695/faqs
- goBILDA Yellow Jacket motors: https://www.gobilda.com/yellow-jacket-planetary-gear-motors/
- A bought base for comparison, AgileX Scout Mini, $4,500 to $5,000:
  https://store.trossenrobotics.com/products/scout-mini , https://www.robotlab.com/store/agilex-scout-mini/
