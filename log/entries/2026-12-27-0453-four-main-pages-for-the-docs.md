## 2026-12-27 (four main pages for the docs) · Claude, for Jih · docs/four-pages
Goal: Jih, 27 Dec (UTC): "make the documents human readable, easy to find and well documented for anyone to reference", and "these rigurous
testings for sim will be converted to irl?". Jih chose four main pages and sees them before they merge.
Did: new `docs/how-we-test.md`: which simulation tests become real tests, with pass lines, and which do not. `docs/how-it-works.md`,
`docs/cart-explained.md` and `docs/roadmap.md` took in `docs/architecture.md`, `docs/current-design.md` and what still holds in
`docs/design-v2.md`. The first two are gone; the third is now `docs/reports/2026-12-02-bare-bones-design/`, with its sources.
Also: the wiki said `main` is protected (it is not) and left out the drivetrain repo.
Evidence: `tests/docs_links_check.py`, the route, speed and size checks. Words only: no code, number or test changed.
Left: no pass line exists for unplugging a sensor or for the distance to a bench; new tests wait for Jih.
`log/STATUS.md` opened with one paragraph of old updates about 1,500 words long; it now points here, where those entries are.
Older entries and dated reports still name the three old pages; they are not edited.
