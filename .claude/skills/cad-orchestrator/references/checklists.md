# Checklists

Each line is answered **yes**, **no** or **not checked**, with the number or command that shows it. Where the lines
come from: [sources.md](sources.md).

## Part

- [ ] What it does, its material, how it is made and what it touches were written before the shape.
- [ ] Every size comes from `params/` or is worked out from it; no unexplained number in the code.
- [ ] One helper function returns the shape; the `@model` function takes no arguments; the part has a label.
- [ ] Its position comes from the skeleton, not from another part's face.
- [ ] No face or edge is picked by its place in a list (`faces()[3]`). It is picked by what it is (highest, this
      radius), and the code asserts how many it found.
- [ ] Each cut really removed material (volume before and after).
- [ ] Fillets and chamfers come last.
- [ ] The result is valid and is one solid.
- [ ] Outer size, hole positions, hole sizes and thinnest wall are asserted on the built shape.
- [ ] It is not mirrored: one off-centre feature is asserted on the correct side.
- [ ] It still builds and passes with each of its parameters at the smallest and largest allowed value.
- [ ] `cad model dfm` says OK for the named process.
- [ ] It has a material, so it has a mass.
- [ ] The load has one clear path to the frame. Each part is located once, not twice. Nothing is there without a job.
- [ ] If it breaks or comes loose, what happens is written down, and the cart is still safe.
- [ ] Bolts fit: length, washer, room for the tool, and thread in the hole: 1x the bolt's diameter in steel, 2x in
      aluminium, 2x in plastic.
- [ ] No fully tightened bolt presses on bare plastic: a metal sleeve or plate takes the load. (M5 at 5 N.m is about
      5 kN, more than ASA under a washer can take.)
- [ ] Screws into a bought part stay within its limit. **RPLIDAR C1: M2.5, at most 4 mm deep.**
- [ ] Printed holes use the coarse size, M3 3.6, M4 4.8, M5 5.8 mm, with a slot where the position matters, and a test
      piece was printed on that printer in that material.
- [ ] Someone looked at front, side, top and angled pictures.

## Assembly

- [ ] Every part has its own label; the part count is the expected one.
- [ ] Holes that meet share an axis and a count.
- [ ] `cad model interference` lists no pair that is not meant to overlap (a shaft in its wheel).
- [ ] Every moving part goes through its whole range without touching. `checks.py` tries the casters every 30 degrees;
      add poses where a gap is small.
- [ ] Gaps that matter are measured: cables, hot parts, and between a moving and a fixed part either 25 mm or more, so a
      finger is not crushed, or 4 mm or less, so it does not get in. Children's hands are smaller. A wheel that can pull a
      finger in needs a guard, whatever the gap.
- [ ] Mass and balance point match `params/cart.yaml`; if not, change the params, mark it provisional (D-031).
- [ ] Where several sizes add up at one fit, the worst case is worked out.
- [ ] STEP comes back in with the same parts, size and volume.
- [ ] The parts list is written from the model: part, count, material, make or buy, link.

## The cart

- [ ] **Tipping forward when braking.** Flat: it lifts at `a = g*d/h`; down a slope `t`: `a = g*(d*cos t/h - sin t)`.
      `d` is how far the balance point lies behind the drive axle, `h` its height above the ground. Both stay above the hardest
      stop (`drivetrain.max_decel`) with margin, empty and with 5 kg at the bucket rim. (Own statics; compare
      `docs/reports/2026-12-02-bare-bones-design/README.md`, which gives about 5 m/s2 by hand.)
- [ ] **Tipping sideways and backwards**, with the casters turned to the worst side.
- [ ] **Casters:** no wobble at and above top speed, empty and loaded. This needs a real test.
- [ ] **Lips:** one caster alone meets the lip. Do not try to fix this with wheels, torque or gearing (CLAUDE.md).
- [ ] **Clearance** at least 40 mm (`checks.py`), also at the top and bottom of a ramp.
- [ ] **Fixing it:** each board, fuse and the battery comes out without taking another assembly apart.
- [ ] **Cables:** a clamp near every connector, slack where something moves, no weight on a seal.
- [ ] **Water:** a bought box quotes its maker's IP code; ours says "splash-tested by us" or nothing. An IP code does not
      cover sun, condensation, rust or knocks. The open frame keeps out nothing.
- [ ] **Sun:** light-coloured plastic, moving air round the sensors, no sealed pocket. The RPLIDAR C1 and the OAK-D Lite
      are both rated to about 40 C.
- [ ] **Bolts in the 2020 rails cannot shake loose:** wedge-lock washers on metal, or thread locker between metal parts
      only. **Never thread locker near ASA or other printed plastic:** it can crack it. Torque is the rail maker's; until the
      rail is known, assume M5 5 N.m and M4 2.5 N.m.
- [ ] **Sensors:** the pose is still the one in `params/cart.yaml`; the LiDAR does not see its own mount; the mount
      sags at most 0.10 mm under the sensor's own weight (0.28 mm at worst). That is about 50 Hz (30 Hz), well above the
      LiDAR's 10 turns a second: our estimate, no standard found. Run the checks of the `component-placement` skill.
- [ ] **E-stop:** a red button on yellow that latches, reachable without passing a moving part. Letting it out does not
      start the cart. **The cart stops and stays stopped on the steepest ramp.** Cutting motor power also removes braking,
      so today this is a **fail** (`log/BLOCKERS.md`): a person decides how it holds (a holding brake, or brake first and
      then cut).
- [ ] **The law and permission:** Indiana's delivery-device rules (IC 9-21-11.5: speed, controlled stop, ID number, lights
      at night) and Purdue's permission are open in `log/BLOCKERS.md`. Never write that the cart meets ISO 13482 or UL 3300.
- [ ] **Edges** a person can touch are rounded.
