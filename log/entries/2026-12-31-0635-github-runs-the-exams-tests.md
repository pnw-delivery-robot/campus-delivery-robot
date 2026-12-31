## 2026-12-31 (GitHub runs the trip exam's tests) · Claude, for Jih · test/exam-on-github
Goal: 109 tests check the exam's world, referee and count, and GitHub ran none of them. A change could have broken the exam and still shown green.
Did: a step in the `ros` job: `exam/freeze.py`, then `exam/tests`, on every change to `exam/`, `params/` or the cart's packages. Side by side they take about 1 minute here, 3.5 one after the other.
Not changed: the exam and any program of the cart. No trip is driven on GitHub.
