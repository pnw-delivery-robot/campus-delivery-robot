## 2026-12-30 (the four pages fit the redrawn cart) · Claude, for Jih · docs/four-pages
Goal: Jih, 30 Dec: "update everything, ci/cd". Pull request 98 brought up to date with `main`, the redrawn cart (pull request 101) in it. It stays a draft: Jih reads it first.
Did: `docs/architecture.md` and `docs/current-design.md` stay deleted; what 101 had written there (price, weight, 1.8 hours, no camera, the Jetson over USB, the 3D LiDAR in the Pi's own socket, the
remote stop that is a drawing) is in the four pages now. Where both had changed a line, the facts are 101's and who decides is Jih's. The note "being redesigned" is gone.
Also corrected: a gamepad lost while the cart drives itself does not stop it yet; what tips the cart and which edges it gets over; brakes 2.0 times, one alone does not hold.
Evidence: the checks on links, route numbers, size and speed. Words only: in `params/cart.yaml` only comments differ from `main`.
The failure rate is the trip exam's of 30 Dec now (68 of 100 trips lost), and stops for nothing are 21 to 58 per 100 m. `tests/docs_links_check.py` leaves out one page, the frozen pass line of the
false stops test: it names `docs/current-design.md`, which this pull request removes, and its checksum must not change.
