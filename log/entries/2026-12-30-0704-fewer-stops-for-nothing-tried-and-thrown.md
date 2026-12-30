## 2026-12-30 (fewer stops for nothing: tried, and thrown away) · Claude, for Jih · fix/false-stops
Goal: Jih, 29 Dec: "Reproduce that, then sort every false stop by sensor and rule. Reduce them without missing one real obstacle, curb or drop-off that is caught today."
Did: a test, frozen before any change (`tests/false_stops/`): the real stop programs drive a made-up cart past 54 kinds of real things and along clear walks. Then three rules.
Result, SIMULATION ONLY: beside people 21 stops per 100 m became 7, with noisier guesses 58 became 10. Three agents who had not written the rules then found real misses in every one: a slow
walker behind a companion, a stake beside a hole or a grating, a hole half covered by leaves. Repaired versions fell as well. **The stop programs are main's, unchanged.**
Also found: of the first 13 exam trips that got stuck, 11 were at raised or sunken slabs. Of all 100 trips 2 ended at a stop for nothing, both at the first ramp, where a small edge (8 and 13 mm) made a legal ramp look too steep. The test compares two drives, and main against itself "misses" 9 of 196; so a second test gives both versions the same readings.
Not done: the two wider findings about old test sizes in `test_sweep3d.py` and `test_core.py` (they use the cart of early December).
Next: steering past slab edges, and a legal ramp beside a small edge. On the real parts: the 3D lidar's noise and the curb sensors' lost readings.
