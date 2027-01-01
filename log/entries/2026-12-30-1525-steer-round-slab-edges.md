## 2026-12-30 (steering round the edges between slabs, switched off) · Claude, for Jih · feat/slab-edges
Goal: Jih, 30 Dec: "i dont want the robot getting stuck or tipped". Slab edges ended 23 of the trip exam's 100 trips.
Did: `cart_navigation/slab_edges.py` finds steps from about 1.5 cm in the 3D lidar's last 5 s, `edge_marks.py` decides which are walls for the planner, `edge_guide.py` is the ROS 2 program. Off unless
`slab_edges:=true`. Nothing that stops the cart was touched, and with the switch off Nav2's settings are the same to the byte.
Result, SIMULATION ONLY, pieces of the exam's own trips: past the edge in 24 of 24 drives at 6 places with level walk beside it, today's code 1 of 18. At 12 places where the edge covers the whole walk
it stopped 1 to 4 m short and called a person; with today's code 11 ended at the edge and 1 arrived. Of 32 places that went well before, 24 arrive and 26 with today's code; one of the two is a real loss.
Thrown away: meeting an edge squarely through a gate in the planner's map. Two agents attacked it; what they broke is repaired, what is left is in the report.
Also found: 3 of the exam's 68 lost trips come from how it draws lifted slabs (7131, 7137, 7192). The frozen exam is unchanged.
Evidence: `docs/reports/2026-12-30-slab-edges/`; `cd cart_navigation && python -m pytest -q test`.
Not done: fresh seeds (from 7200 on, somebody else's), whole trips, a Raspberry Pi's speed, the redrawn cart (the program now starts with its 20 mm, the drives were made with the exam's older cart and 28 mm), a real L2 before a real 2 cm step.
Next: the same with the redrawn cart.
