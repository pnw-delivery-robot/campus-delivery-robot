## 2026-12-30 (the four pages know the new programs) · Claude, for Jih · docs/four-pages
Goal: Jih, 30 Dec: "update everything, ci/cd". Pull requests 102, 114 to 117, 119, 124, 126 and 130 are in `main`; the four pages (pull request 98, a draft for Jih to read) say what they changed.
Did: the wheels, motion sensor, GPS and curb sensor programs exist and have met pretend parts only; a broken wire closes the brakes; the cart's programs talk only inside the Pi; a Pi 5 with 4 GB is
probably enough, on a slowed cloud computer. New in the gaps: **no program sends the route to the real cart**, and a brake that holds badly is not noticed yet. A runaway motor that is noticed in time stops in 0.3 to 0.5 m, not 0.5 to 0.8; 6 of 60 were noticed late, up to 3 m.
Open, marked so on two pages: whether nothing drives, by hand either, before the radio stop works. Jih decides.
Evidence: words only. The test counts are from a run of the four packages' tests today: 263, 327, 126 and 246 pass. The checks on links, route numbers, size and speed pass.
A separate agent attacked the pages and found eleven sentences that were wrong or made the cart sound safer than it is, among them "the start test should find a brake that does not hold": that test is not connected. They are corrected.
