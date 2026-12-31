## 2026-12-31 (GitHub runs the trip exam's tests) · Claude, for Jih · test/exam-on-github
Goal: 111 tests check the exam's world, referee and count, and GitHub ran none of the 109 there were. A change could have broken the exam and still shown green.
Did: a step in the `ros` job: `exam/tests`, on every change to `exam/`, `params/` or the cart's packages. Side by side they take about 1 minute here, 3.5 one after the other.
One of them holds every frozen file of the exam to its checksum, so any change to one shows red (`exam/freeze.py` alone prints it and still ends with 0).
New: two tests of limits that only the checksum held: 1.5 m at the end, and 60 mm for a kerb.
Not changed: the exam and any program of the cart. No trip is driven on GitHub.
