# Reports, by subject

Each report says what was tried on one day, how, and what came out. They are evidence, so they are not updated: a report may
describe a cart, a route or a simulator that has changed since. For today, read [how it works](../how-it-works.md),
[the cart, explained](../cart-explained.md) and [the status](../../log/STATUS.md). Reports up to 9 December about driving and
seeing were measured in Gazebo, which Unity replaced on 10 December (D-022). Everything is simulation or sums; nothing is from
a real cart.

A new report gets a row here; `tests/docs_links_check.py` fails without it.

## The cart

| Date | Report |
| --- | --- |
| 2 Dec | [Which base and which motors?](2026-12-02-base-sizing/) |
| 2 Dec | [The bare-bones design: what was chosen, risks, software, sources](2026-12-02-bare-bones-design/) |
| 2 Dec | [Cart v2 rebuilt in simulation and CAD](2026-12-02-cart-v2/) |
| 2 Dec | [Where the bought parts go, and whether that makes sense](2026-12-02-placement/) |
| 3 Dec | [Iteration after cart v2: two computers, battery, placement, furniture, night, GPS](2026-12-03-iteration/) |
| 4 Dec | [Lips: what lets the cart cross 20 to 30 mm slowly?](2026-12-04-lip-margin/) |
| 24 Dec | [The 5204 motor and its pillow blocks: numbers, fit, load](2026-12-24-motor-5204/) |
| 24 Dec | [Real parts, mounts and build steps for the whole cart](2026-12-24-cad-sensor-mounts/) |
| 24 Dec | [Will the cart really move, and stop? The whole-cart check](2026-12-24-whole-cart-check/) |
| 25 Dec | [Anti-tip wheels and the frame 30 mm forward](2026-12-25-anti-tip-s30/) |
| 25 Dec | [Ninth CAD round: front wheels that hold a hard shove, a weight budget with sources](2026-12-25-cad-round-9/) |
| 25 Dec | [How often does the simulated cart fail, and what would fix it?](2026-12-25-failure-rate/) |
| 30 Dec | [The trip exam: 100 whole trips from the Student Union to Calumet Hall](2026-12-30-trip-exam/) |
| 30 Dec | [The loop that learns from every drive, proven on the exam's own drives](2026-12-30-drive-loop/) |
| 26 Dec | [Tenth CAD round: rubber casters, 23 kg, one command that checks everything](2026-12-26-cad-round-10/) |
| 30 Dec | [The cart for 3,500 USD, drawn to be bought and built once](2026-12-30-cad-buy-once/) |

## What the cart sees

| Date | Report |
| --- | --- |
| 2 Dec | [Perception MVP on the PNW campus world](2026-12-02-perception-mvp/) |
| 2 Dec | [Two shapes from Jih's campus videos: does the cart stop for them?](2026-12-02-campus-video-furniture/) |
| 4 Dec | [A forward 3D LiDAR to see what the 2D LiDAR misses (issue #23)](2026-12-04-front-3d-lidar/) |
| 30 Dec | [Can the cart stop less often for nothing? Three rules tried, all three thrown away](2026-12-30-false-stops/) |
| 30 Dec | [Why does the cart give up beside a parked object that leaves enough room?](2026-12-30-parked-objects/) |
| 31 Dec | [Can the cart be driven onto something? Not any more, if it has seen it](2026-12-31-never-onto-things/) |
| 1 Jan | [Why does the cart stand still with nothing near?](2027-01-01-stands-with-nothing-near/) |

## Where the cart may drive: walks, doors, routes

| Date | Report |
| --- | --- |
| 8 Dec | [Path or grass: the simulator now knows which, and where its paths are not paths](2026-12-08-path-and-grass/) |
| 8 Dec | [Walkway lines put on their walkways](2026-12-08-walk-lines/) |
| 8 Dec | [Lawshe Hall's west front: the covered walk opened](2026-12-08-lawshe-west-walk/) |
| 9 Dec | [Two walk lines east of Gene Stratton Porter Hall moved onto their concrete](2026-12-09-east-walk-lines/) |
| 9 Dec | [Grass holds the cart back](2026-12-09-grass/) |
| 9 Dec | [Indoor links are out of the planner](2026-12-09-indoor-links/) |
| 10 Dec | [Walk lines across the rest of the campus moved onto their concrete](2026-12-10-campus-walk-lines/) |
| 10 Dec | [No route through building doors](2026-12-10-door-links/) |
| 10 Dec | [Walk lines the 9-10 Dec rounds left out, moved onto their concrete](2026-12-10-walk-lines-round-3/) |
| 10 Dec | [Walks by the moved walls](2026-12-10-walks-by-walls/) |
| 25 Dec | [Can the cart roll on pavement from door to door?](2026-12-25-paths/) |

## Streets, kerbs and ground

| Date | Report |
| --- | --- |
| 2 Dec | [Campus ground: roads low, walkways and lawns one curb higher, real trees](2026-12-02-campus-levels/) |
| 4 Dec | [A ground you can read: grass green, walkways light, car surfaces dark](2026-12-04-clear-ground/) |
| 4 Dec | [Roads where the asphalt is, with straight edges](2026-12-04-straight-roads/) |
| 8 Dec | [The car park beside the main walk: its edge, its pads, its aisles](2026-12-08-car-park-edge/) |
| 10 Dec | [The gap in 170th Street at the lidar's east edge](2026-12-10-170th-street-gap/) |
| 10 Dec | [The rest of the unsure ground: street sidewalks, a trench under spruces, houses past Wicker](2026-12-10-campus-surfaces/) |
| 10 Dec | [Unsure ground checked in Street View and fixed at its source](2026-12-10-ground-survey/) |
| 10 Dec | [Streets, kerbs and curb ramps the known issues still flagged](2026-12-10-kerbs/) |
| 10 Dec | [Ontario Avenue at the width it has](2026-12-10-ontario-width/) |
| 10 Dec | [Ragged ground, round 2](2026-12-10-ragged-ground/) |
| 10 Dec | [The concrete streets at the widths they have](2026-12-10-street-widths/) |
| 25 Dec | [Streets, car parks and drives on the kerbs the photo shows, and Indiana's rules](2026-12-25-streets-and-rules/) |

## Buildings and looks

| Date | Report |
| --- | --- |
| 3 Dec | [Campus buildings that are not solid blocks: the Student Union's covered walkway, Gyte's open floor and courtyard](2026-12-03-campus-buildings/) |
| 8 Dec | [A bench and its pad beside the walk to Lawshe Hall](2026-12-08-bench-pad/) |
| 8 Dec | [Campus looks: building fronts, tree crowns, a sky](2026-12-08-campus-looks/) |
| 10 Dec | [Roof heights inside the moved outlines, and the fronts of twelve buildings](2026-12-10-building-heights-fronts/) |
| 10 Dec | [Do the building outlines share the walk lines' shift?](2026-12-10-building-offsets/) |

## The campus in Unity

| Date | Report |
| --- | --- |
| 9 Dec | [The campus exported for Unity at 1:1, hollow buildings](2026-12-09-unity-export/) |
| 10 Dec | [The campus in Unity, first run](2026-12-10-unity-first-run/) |
| 10 Dec | [Buildings layer: hollow buildings with facades, windows, roof edges and opening doors](2026-12-10-unity-look/buildings.md) |
| 10 Dec | [Grass tufts along the lawn edges read as grass in Unity](2026-12-10-unity-tufts/) |
| 16 Dec | [Campus one to one](2026-12-16-campus-one-to-one/) |
| 25 Dec | [Kerbs in the shade: round 6, a council's faults, the route map, and the Unity run of 27 Dec](2026-12-25-kerbs-in-the-shade/) |
| 27 Dec | [Streets, marks and ramps as what they are for: round 7](2026-12-27-what-marks-are-for/) |

## Other dated notes

- Experiments: [a rocker with a differential](../spikes/2026-12-01-rocker-differential.md), [200 randomized runs](../spikes/2026-12-01-domain-randomization/)
- Research for the move to Unity: [campus data sources](../unity/research/campus-data-sources.md),
  [lidar and reconstruction](../unity/research/lidar-and-reconstruction.md), [Unity skill packs](../unity/research/unity-skill-packs.md),
  [game techniques for the campus](../campus-game-techniques.md)
- The route as walked: [survey](../survey/README.md)
