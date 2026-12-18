# Campus one to one (16 Dec 2026, in progress)

Simulation only. Jih asked for a campus that someone who walks it daily cannot tell from the real one: every
building, walk, landmark and moving thing in its place, stylised rather than photoreal.

## What the request means, in the trade's words

| Jih's words | Term | What we hold the model to |
|---|---|---|
| "one to one", "we can't tell the difference" | as-built digital twin, exterior LOD3 (CityGML levels of detail) | massing, rooflines, openings and entrances where they are; colour families right; no invented detail |
| "make the buildings accurate" | facade articulation, fenestration (window rhythm, sizes, sills, frames), parapets, penthouses, canopies | per side, from photos and the outer walls of the floor plans |
| "fix the paths" | hardscape, path network, kerbs, curb ramps, fillets at junctions, paving material | on the 15 cm 2023 aerial within 0.3 m, clean vector edges |
| "signs, lamps, everything" | wayfinding and site furniture (pylons, building signs, emergency call posts, lighting, banners, bollards) | where the photo shows them, not evenly spread |
| "animations" | ambient life: traffic, pedestrians, flags, the bell | deterministic and off in training (docs/unity/life.md) |
| "gauntlet loop" | adversarial reference-versus-render review with acceptance criteria | render the same view as a photo, list every difference a regular would notice, fix, repeat |
| "schematics, fire exit plans" | as-built floor plans, life-safety plans | outlines and exterior openings only (see below) |
| "design studio" | PNW Design Studio, the School of Engineering's workshop inside University Services, opened Feb 2021 | not a separate building; the David Roberts Center on Indianapolis Blvd is another place |

## Sources new this round

- **2018 lidar, the rest of it** (USGS 3DEP `IN_Statewide_Opt2_B1_2017`, public domain): the tiles south and north
  of those the repo holds measure Fitness (main hall 11.76 m, parts 8.39, 4.1, 5.74), Peregrine (eaves 12.4, ridges
  14.5 to 14.8, tower 16.3), Griffin (eaves 12.9, ridges 15.0 to 15.3, tower 16.8), Anderson (12.26 and 8.21) and
  University Services (7.13). Until now these were guesses of 12 m.
- **USDA NAIP, flown 1 Aug 2025** (public domain, 0.6 m): Calumet Hall's foundation slab. The old outline, traced from
  the illustrated campus map, was 5.0 m too far west and 8.7 m too far north; the slab is now the outline.
- **Bell tower**: [bell-tower.md](bell-tower.md).
- **Purdue's floor plans** of all 38 PNW buildings (the user's own access, 83 floors; 7 sheets have no drawing on the
  portal). Only line work was read, never names. They were used to check outlines (Anderson, the garage, Lawshe,
  the Student Union, Nelson and Fitness agree with the model's outlines to 0.95 to 0.985 intersection over union;
  Calumet Hall's plan fits the NAIP slab at 0.97) and to place exterior windows and doors. The plans themselves stay
  out of the repo; whether facts derived from them may be published is in log/BLOCKERS.md.
- **Building inventory**: the model has 16 of PNW's 38 buildings. All 16 that stand inside the modelled area are
  there except two small sheds by University Services (PNW's warehouse is not one of them: it seems to stand north of this site). The others are off this site: Riley Center and the 173rd St wings
  (just south), Schneider Avenue Building (just east), four on Indianapolis Blvd (600 m west), the Impact Lab
  downtown, the observatory at Lowell, Westville (48 km) and Gabis Arboretum (31 km).
- Corrections: OpenStreetMap's "Purdue University Police" is the Central Heating and Cooling plant (PNW's map; three
  flues and a cooling-tower yard on the aerial; the police are in the Schneider Avenue Building). The model's
  "Gyte Annex" is a wing that still stood in 2023, not the demolished Gyte Annex.

## How it is built

A fourth Unity layer, **landmarks** (`tools/unity_look/landmarks.py`, `landmark_kit.py`, one file per landmark in
`landmark_parts/`), models what the rule-driven buildings layer cannot: real rooflines, penthouses, canopies,
the bell tower, signs. A part names what it stands in for; Unity hides that and drops its colliders.
`tests/unity_look_landmarks_check.py` holds each replaced building's collision to the truth outline and height and
keeps the delivery route's corridor clear. `tools/blender/look.py` renders any view for the compare loop.
