# Twelve screws fewer, a slow backwards test, and plates for the waterjet

31 December 2026. Asked for by Jih after the team's feedback on the cart. All on paper: nothing bought, cut or tested.

- **Screws:** 177 drawn, 189 before. Eight at the brake resistors (the bought part has two ears, not four, so half the holes could never have fitted), two on the floor, two on the 3D LiDAR's side plates. None on brakes, wheels, motors, casters, catch wheels or the stop circuit.
- **Cart:** 20.53 kg, tipping 1.62, brakes 2.00 with 44 g to spare, 3,407 USD of 3,500.
- **Test 16:** slowly backwards by hand, 0.3 m/s at most, to compare drive wheels at the rear for a second version. A good result there does not show that they stop well at 0.55 m/s.
- **Waterjet:** `cad/src/waterjet.py` lays both aluminium sheets out, one DXF each; `check_all.py` checks them. Two days on the machine: a test piece and one drive side first, the rest after the shaft test. Threads, countersinks and ten holes that meet the real brake and bearing blocks are finished by hand. The band saw stays as the fallback.
- **A second reader attacked both changes.** Fixed from it: a test ramp with open sides, a rope holder behind the cart, drills that would have reamed out the bearing block, weight holes cut before the antenna and the button's box are in hand, both drive sides cut before the shaft test.
- **The team runs the waterjet itself.** One page for whoever does it: `make/WATERJET.md`. Its model and its clamps' room are assumptions.
- **LiDAR side plates on two screws each,** strength simulation, 50 N in three directions, plates touching the rail only under the screw heads: 8.5 times under the limit, 0.39 mm of movement against 0.38 with three. With one of the two screws gone on one side: 3.5 times, 0.84 mm.
