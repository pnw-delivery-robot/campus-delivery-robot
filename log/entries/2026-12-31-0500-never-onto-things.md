## 2026-12-31 (nobody drives it onto what it has seen) · Claude, for Jih · feat/never-onto-things
Goal: Jih, 30 Dec: "do what DJI drones do where we cant drive the cart directly onto things", "and also the self driving too". Head-on it stopped already. Backing into what it had just passed it hit in 94 of 96 simulated drives,
turning on the spot in 14 of 192.
Did: `cart_perception/around.py` inside the safety monitor, for every driver: what the 3D lidar sees counts in curves and turns, edges beside the cart count, and it remembers what stood still for 12 m. It slows down in steps and shuts
only the refused way. `cart_sensors` has `near`, the program for the two ultrasonic sensors behind; switched off in `params/cart.yaml` until they are bought and pass a coat test.
Evidence, simulation only: 0 hits in 1,056 drives onto things a lidar had in view, 477 with the programs of 30 Dec. False stops and missed stops as before. Two agents who had not built it attacked it: never weaker than before, fifteen ways
to back into something it had seen, each a test now. Pass line on GitHub: `tests/drive_onto/drive_onto.py --check`, 104 drives. [Report](../../docs/reports/2026-12-31-never-onto-things/README.md).
Still hits: whatever no lidar saw, straight behind above all (96 of 96; 8 of 96 with the ultrasonic sensors), glass, things under 8 cm.
A wrong memory: let go, press the inch button and hold it 3 s without the stick. The keyboard has no such button.
Next: Jih reads and merges, since it changes when the cart stops. Then the exam's 40 trips with and without it.
