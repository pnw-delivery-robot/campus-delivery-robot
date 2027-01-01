## 2026-12-30 (the cart no longer turns back in too early behind a parked object) · Claude, for Jih · fix/room-beside-things
Goal: Jih, 30 Dec: "i dont want the robot getting stuck or tipped". 5 of the trip exam's 100 trips ended with "no way through" though there was room.
Found: the controller kept 0.03 m from things, the safety monitor wants 0.15. Behind the object the cart cut the corner, was stopped, and it never reverses.
Did: `footprint_padding` 0.03 to 0.10 in `nav2_cart.yaml`, with the inflation radius to match, and a test that holds both. Nothing that stops the cart was touched.
Result, SIMULATION ONLY, pieces of trips: past the sign and the bin in 12 of 12 drives, before 4 of 12. 12 narrow gaps: 11, before 9. 32 places that went well before: 26 arrive, before 26.
Not solved: a bicycle right behind a bend. Of the other two trips one was a 58 mm step, where calling a person is right, and one the exam's own drawing fault.
Thrown away: preferring the wide side; goals that keep clear of things behind them.
Evidence: `docs/reports/2026-12-30-parked-objects/`.
Next: fresh exam seeds, by somebody else.
