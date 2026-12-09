# Indoor links are out of the planner (9 Dec 2026)

Jih, 9 Dec, asked whether the cart ever goes indoors: "no".

OpenStreetMap maps PNW's indoor way, Peregrine Path north of the Student Union, as a footway straight through
Gyte, Powers, Potter, the Classroom Office Building and Anderson. The simulator has those buildings as solid
blocks, so a route planned there sent the cart into a wall (found by the review of 8 Dec, PR #37).

## What changed

- `tools/gen_campus.py` marks every link with 3 m or more of its line **well inside** a solid building (more than
  1.5 m from the outline, not under an open ground floor, not in a courtyard) with `indoor: true` and `indoor_m`
  in its metadata. Its own planner leaves these links out.
- **No id changed, no line moved**: 945 features before and after, same geometry; only the metadata of 12 edges
  (6 links, both directions) gained the two keys. The SULB to Calumet Hall route file is byte for byte the same.
- `python tools/campus_surface.py indoor` prints the ids, ready for the route server's `closed_edges`.
- `tests/campus_walk_lines_check.py` now fails if a route uses an indoor link, or if more than 25 m of line lies
  inside solid buildings on links that are not marked (20.5 m today: walks that clip a wall by a metre or two,
  and the 3 m of Peregrine Path that ends in the Powers building's doorway).
- The map (`docs/img/pnw_hammond_map.png`) draws indoor links dashed purple.

## The six links (`indoor_links.json`)

| edge ids | length | well inside a building | from, to (campus frame, m) |
| --- | --- | --- | --- |
| 333, 334 | 85.41 m | 33.3 m | [-79.2, 78.1] to [-73.3, 158] |
| 337, 338 | 7.5 m | 7.5 m | [-72.8, 180.6] to [-72.8, 188.1] |
| 339, 340 | 63.6 m | 57.6 m | [-72.8, 188.1] to [-81.6, 242.7] |
| 341, 342 | 3.1 m | 3.1 m | [-81.6, 242.7] to [-84.7, 242.7] |
| 343, 344 | 112.21 m | 98.0 m | [-84.7, 242.7] to [-118.5, 322.2] |
| 345, 346 | 37.6 m | 34.6 m | [-118.5, 322.2] to [-118.8, 359.8] |

309.4 m in all. The first one starts under Gyte's open floor, enters the glass lobby at its north-west
corner (seen: Street View Jul 2011, `worlds_src/street_view/gyte.yaml`) and comes out on Gyte's north side; its
38 m outdoors between Gyte and Powers are closed with it, being one link. Only one graph node, the path's north
end inside the Anderson building, can no longer be reached from the Student Union.

## For Andre

Ids and geometry are as they were. To keep the Nav2 route server off these links, send
`closed_edges: [333, 334, 337, 338, 339, 340, 341, 342, 343, 344, 345, 346]` once to `/route_server/DynamicEdgesScorer/adjust_edges`, or filter on
`metadata.indoor`. In SUMO, drop the same ids.

## Checks

Walk-lines check passes (`walk_lines_check.json`); buildings check passes. No simulator run: no walkway line,
ground or world changed, and the route file is identical.

## Limits

Which doors the indoor way really uses, and whether any stretch is an outdoor breezeway, was not checked on
site. If the cart ever has to go indoors, this is one constant (`INDOOR_AT_LEAST_M`) and the buildings need doors.
