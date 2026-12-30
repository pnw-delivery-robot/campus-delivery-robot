## 2026-12-30 (the kerb figure moves half as much) · Claude, for Jih · fix/kerb-figure-steadier
Goal: `tests/campus_kerb_same_test.py` failed on pull request 129, which changes no campus file: a redrawn campus gave 2.453 % guessed kerbs, the campus itself 2.422, and 0.03 apart is allowed.
Found: 40 random redrawings (every line begun at another corner, one corner doubled a millimetre off, as computers differ) move the figure by up to 0.035 points, 2 of 40 over the line. The longest kerb line is
6.4 km: one corner a millimetre off shifts all half metres after it, and a stretch at the edge of a class then changes in one reading of ten. And a seed drew another redrawing on every computer, so the test itself passed or failed by chance.
Did: every kerb is read from 20 beginnings instead of 10: up to 0.019 points in 40 redrawings. A seed means the same redrawing everywhere. The limit (2.5 %), the allowed 0.03 and all classes stay.
Evidence: 2.40 % guessed kerbs now (445 of 18,521 m), the same result file with OpenBLAS set to four kinds of processor; 11 tests pass; the check takes some 10 s longer, the tests about 15.
Not changed: the campus.
