# Campus replica: sources and what each one gives

The Gazebo campus (`tools/gen_campus.py`) is built only from sources we are allowed to use in a public
Apache-2.0 repo. Every number in `worlds_src/` names its source. Updated 2026-12-02.

## Used

| Source | What it gives the world | Licence | Where |
| --- | --- | --- | --- |
| OpenStreetMap (Overpass API, snapshot 2026-12-01) | building outlines, walkways, crossings, roads, parking | ODbL 1.0, attribution | `worlds_src/pnw_hammond_osm.json` |
| Indiana GIO orthophoto, Lake County 2023, 6-inch (`Indiana_Current_Imagery`) | the ground texture: real paths, lawns, lots, shadows; 0.5 m over the whole campus, 0.15 m along the route | CC0 | `worlds_src/indiana/campus_ortho_2023.jpg`, `route_ortho_2023_15cm.jpg` |
| Indiana GIO 2016–2020 bare-earth DEM (QL2 lidar, Lake County flown 2018) | ground elevation, 1 m grid: the route drops ~1 m from SULB to Calumet Hall, max slope ~3 % | CC0 | `worlds_src/indiana/campus_dem_2018.npz` (not used in physics yet, see below) |
| PNW illustrated campus map (maps.pnw.edu, Concept3D) | Calumet Hall's position and U-shape (not in OSM or the 2023 photo) | © PNW; used to measure, not copied | footprint in `pnw_hammond_extra.yaml` |
| PNW news and facilities pages, Purdue capital projects page | Calumet Hall: 3 floors, 42,000 sq ft, NE corner of 173rd and Woodmar | facts | `pnw_hammond_extra.yaml` |
| Wikipedia, Purdue News (1988, 1998), Structurepoint, Design & Build with Metal | floors and floor areas of SULB, CLO, Anderson, Powers, Lawshe, Potter, Nelson | facts | `building_info` in `pnw_hammond_extra.yaml` |
| Our own tracing of the 2023 photo | Gyte Science Building and Gyte Annex (missing from OSM) | ours | `pnw_hammond_extra.yaml` |

## Checked, not used (and why)

| Source | Why not |
| --- | --- |
| OSM trees, street lamps, benches, bins, bike racks, entrances, kerbs, barriers | None are mapped for the campus (Overpass query, 2026-12-02): these have to come from the survey or from tracing |
| Mapillary street-level photos | The API needs an account token; no PNW coverage checked yet |
| Concept3D map API (`api.concept3d.com`) | The page's key is PNW's; we only read the map like a visitor does |
| PNW photos, virtual tour (pnw.edu/visit) | Copyrighted: fine to look at for floors, colours and entrances; never committed or used as textures |
| Google Maps / Earth 3D | Terms forbid extracting geometry or imagery |
| Indiana 2026 orthophoto | Does not cover Lake County |
| DEM as a Gazebo heightmap | DART's heightmap contacts were wrong in tests (boxes slid tens of metres, heights off by up to 6 m). The world stays flat; the DEM is kept for ramp and slope checks |

## Still estimated (replace with the route survey, RG-R1)

- Calumet Hall footprint (±5 m), its door, and the courtyard walk.
- Floors of Lawshe, Potter, SULB (from floor area), Gyte and the annex (default 2), all unlisted buildings (default 3).
- Facades: plain colours with generic window bands (not the real window layout). No entrances, ramps, railings, curb cuts or real trees yet; the trees
  in the aerial photo are painted on the ground.
- The 2023 photo shows a parking lot where Calumet Hall now stands.

## Ideas for the next passes

- Openly licensed street-level photos (Mapillary CC-BY-SA, Wikimedia Commons) to check facades and entrances.
- Tree positions from the lidar first returns (point cloud on the USGS/NOAA servers) or the photo.
- Our own photos and measurements from the survey: these can be committed (blur faces and plates first).
