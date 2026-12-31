## 2026-12-31 (both fixes for lost trips on 60 fresh trips; exam version 3) · Claude, for Jih · fix/exam-boards
Goal: Jih, 29 Dec: "A separate agent that did not write the fix reruns the exam on fresh seeds." The position fix (pull request 128) and the slab edge fix (127) were to be driven together.
Did: checked a fault that the slab edge work had found in the exam: it drew lifted slabs otherwise than the wheels felt them. `exam/version3/` mends that beside the frozen version 2, which stays byte for byte. `pairs.py` there drives the
same trips with two checkouts and compares them. The plan with its pass line was committed before the first drive.
Result, SIMULATION ONLY, the cart before the redraw, seeds 8300 to 8359, main at `6a46978`: 20 of 60 trips arrive with main, 34 with both fixes, none dangerous on either side; 18 cured, 4 newly lost, all three lines hold.
Lost over the position 26 before, 0 after. The slab edge fix ended 15 trips short of an edge; at 5 of them main had driven over that very step, all steps down of 25 to 32 mm. **By the logs the position fix does the work; the slab edge fix is not ready.**
The fault of the drawing: of the three trips said to be lost by it (7131, 7137, 7192) one is lost at the same real edge with it mended, one gets past and jams 10 m further on, one can't be told. The 68 of 100 stay.
Old cart against redrawn, single tests: 626 and 590 of 1,500 steps up hold it, 92 and 86 of 1,500 steps down. 38 and 44 of the same 736 shoves tip it, six only the redrawn one, none only the old one; the lower weight does it.
Mistakes and trouble: 18 drives were spoiled because the cloud computer became slow or because I ran checks beside them; thrown out and driven again. A second reader found twelve faults in the new files; they are corrected. So are twelve more that a third reader found in the record and the plan, among them a wrong comparison for steps down and seven recordings in the project files that were not the ones that count.
Evidence: `docs/ideas/2026-12-30-both-fixes-together.md`; `python -m pytest exam/tests`; recordings in the project files.
Not done: neither fix was driven alone. Nothing about real edges, cars or GPS is measured.
Next: the position fix alone on the redrawn cart, 80 drives (`docs/ideas/2026-12-31-position-fix-on-the-redrawn-cart.md`).
