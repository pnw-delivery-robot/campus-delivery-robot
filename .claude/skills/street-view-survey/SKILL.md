---
name: street-view-survey
description: Walk the PNW Hammond campus in Google Maps / Street View (or any street-level imagery) to check curbs, curb ramps, crossings, walkway surfaces and obstacles against the generated campus (the one Unity is built from since D-022), and record what was seen as the team's own notes. Use when someone says "look at campus in Google Maps", "check the curbs", "is there a ramp at X", or before changing ground levels, ramps or route edges in worlds_src/.
---

# Street-view survey of the campus

Purpose: turn "the generator guessed a ramp here" into "someone looked: there is / is not one".
Output: rows in `worlds_src/pnw_hammond_street_survey.yaml` (curbs and ramps) or a file per area in
`worlds_src/street_view/` (buildings: covered walkways, columns, courtyards, doors, fixed furniture; the brief
used on 2026-12-03 is in `docs/reports/2026-12-03-campus-buildings/survey-brief.md`). Nothing else leaves the browser.

## Start from above, then walk

Street View on the campus paths is from July 2011 and in full leaf. The 2023 aerial photo (15 cm, CC0) is
newer and gives positions; the 2018 lidar gives heights. So:

1. `python tools/campus_tiles.py --out /tmp/tiles` puts the photo beside the painted ground, tile by tile along
   the route, with the walkway graph, the route, the ramps and the model's curb line drawn on both. A walkway
   line that is not on its walkway, an edge with teeth and a ramp in a lawn show at once.
   `--at x,y --size 30,22 --px 30` is a close-up. `python tools/campus_walk_fit.py --yaml --look /tmp/fit` then
   measures it: where the photo shows concrete across every walkway line, one straight line per walk, and the
   corrections that put each corner on it. Read a width or an edge off the photo with a tool, not by eye: on
   4 Dec an eyeballed walk was written down 0.7 m too wide and 0.4 m off.
2. `python tools/campus_photo_profile.py x -67,-57 --over -192,-222` reads an edge's position off the photo as
   numbers (brightness across it, median over the stretch), to about 0.2 m.
   `python tools/campus_edge_step.py x,y x,y --raised left|right` says how high the step across a line is by
   the lidar: about 15 cm is a full curb, about 0 is flush. Nothing rebuilt after 2018 is in it (the bell tower
   walk and its drive, the Calumet Hall site).
3. `python tools/street_view_walk.py route --every 25` lists the stops of a walk with a panorama link each and
   what the generated campus has there (`model_says`); `--views views.json` gives the same stops to
   `tools/campus_snapshot.py` (Gazebo pictures, history at `gazebo-final`; in Unity use `CampusBatch.Screenshot`),
   `--rows rows.yaml` writes empty survey rows; `where "<link>"` turns the link a
   page ends up at into campus metres. The tool never contacts Google and saves no picture.
4. Street View's coverage layer (`.../maps/@<lat>,<lon>,19z/data=!5m1!1e5`: the lines that light up when the
   little person is picked up) is a checklist of walks that existed in July 2011 (Jih, 8 Dec). It is the
   camera's track: it also runs down car-park aisles and across lawn, and lies several metres off. A line the
   graph lacks is a question, not a walk: open a panorama on it, then confirm and place the walk on the 2023
   photo. Open the map with its centre about 20 m west of the place: a panel covers the left half.
5. Only then open Street View, for what the photo cannot tell: what a strip IS (a walk, a planting bed, a loading
   apron), whether an edge is a curb, where a door is.

## Rule set A: what Google imagery may be used for

1. **Look, don't take.** No screenshots, tiles, panoramas or 3D geometry are saved to disk, committed,
   put in docs, or used as textures. Screenshots taken to see the page are thrown away.
2. **Facts, not copies.** What goes in the repo is our own sentence about what is there ("vertical curb,
   no ramp, ladder crosswalk"). Never trace outlines or copy map labels in bulk.
3. **No numbers read off the picture as measurements.** Street View cannot give a curb height. Heights come
   from the lidar (`lidar_measurements.json`), the standards (`ground:` in `pnw_hammond_extra.yaml`) or the
   tape-measure survey (RG-R1). From imagery only classes are recorded: `none / flush / low (< half a
   wheel) / full curb`, judged against something of known size in the same view (a 6 in curb is about one
   brick-and-a-half, a wheel rim, a third of a car tyre).
4. **Say when the picture was taken.** Every row carries the capture month Google shows. Older than the
   2023 aerial photo = weaker evidence; note it.
5. **People.** Never describe, count or record identifiable people or number plates.

## Rule set B: driving the browser

1. Use the tab the person opened; do not sign in or out, do not change account or map settings, do not
   contribute (no reviews, edits, photo uploads, "suggest an edit").
2. Cookie or consent prompts: choose the most private option; anything else, ask the person.
3. Go to a place by URL, not by dragging: `https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=<lat>,<lon>&heading=<deg>&pitch=<deg>&fov=<deg>`.
   Campus frame to lat/lon: `lat = 41.5843428125 + y/110574`, `lon = -87.47409410624999 + x/83261.6`
   (x east, y north, metres; `worlds_src/indiana/meta.json`).
   Inside the campus the July 2011 imagery covers most walkways, also under building overhangs (a first look
   on 2026-12-02 wrongly concluded it did not). In a background tab the panorama stays blank until a
   screenshot is taken: navigate, wait 2 s, a small throwaway screenshot, wait 4 to 7 s, the real screenshot.
   `fov=30` zooms in for counting. More than two or three tabs at once made the browser on the Mac drop out.
   The same in the desktop app's built-in browser (8 Dec 2026, when Brave was not connected): open the first
   stop with `preview_start`, then `navigate` in that one tab; wait 3 s, a screenshot at scale 0.15, wait 7 s,
   the real screenshot at scale 0.6. Without the small screenshot every panorama after the first stays blurred.
   The capture month is on the page: `document.body.innerText.match(/(Jan|...|Dec)[a-z]* 20\d\d/)`; where the
   camera stood is the `@lat,lon` of `location.href` (`street_view_walk.py where`).
4. Street View only exists where a camera went. If the URL lands on the map instead of a panorama, or the
   panorama is more than ~25 m from the target, record `coverage: none` for that target and move on. Do not
   substitute a guess.
5. One target, at most three views (towards it, left, right). If three views do not settle it, record
   `unclear` with the reason.
6. Stop and ask after three failed page loads or if the page asks for anything unexpected.

## Rule set C: what to look at, in this order

1. The three places the SULB -> Calumet Hall route goes down to road level (`route_drive.json`, ramps in
   `truth.json`), then every generated ramp within 30 m of the route, then street corners.
2. For each: is there a car surface here at all; is its edge a full curb, low, or flush; is there a curb
   ramp, where exactly, which way does it face, does it have a warning strip; crosswalk markings; anything
   fixed in the walkway (poles, bollards, drains, benches).
3. Things the lidar cannot know: bollards, railings, steps, doors, signs, new construction since 2018.

## Rule set D: recording

One row per target in `worlds_src/pnw_hammond_street_survey.yaml`:

```yaml
- id: sv-003
  target: "ramp at the drive in front of Calumet Hall"   # what we wanted to know
  at: [-105.0, -262.1]            # campus frame, metres
  pano_from: [-98.2, -240.5]      # where the camera stood (from the URL), or null
  heading_deg: 205
  captured: "2024-06"             # as shown by Google; null if not shown
  coverage: good | far | none
  edge: full_curb | low | flush | none | unclear
  ramp: yes | no | unclear
  warning_strip: yes | no | unclear
  notes: "..."                    # our own words, one or two sentences
  model_says: "ramp, 1:12, facing north"     # what gen_campus.py generated here
  verdict: agrees | disagrees | cannot_tell
  action: "none" | "site_patch ..." | "move ramp ..." | "survey on foot"
```

## Rule set E: acting on it

- `agrees`: nothing to change; the row is the evidence.
- `disagrees` and the view is good: fix the input, not the output: a `site_patches` entry, a walkway
  correction in `extra_paths`, or an entry under `ground.overrides` (see `campus-replica`). Then
  `python tools/unity_look/build_all.py` (its truth and ground checks) and Unity pictures; the curb test and
  route drive were Gazebo's, at the tag `gazebo-final`.
- `cannot_tell` or `coverage: none`: add the target to the on-foot survey list (RG-R1). Do not change the world.
- A single old panorama never overrides the 2023 photo plus lidar when they agree with each other.
