> Research note written by Claude agents on 9 to 10 Dec 2026 for the move to Unity (D-018). Paths under `/home/claude/` are the cloud session's working copies of the cited repositories, not files in this repo. Every claim is marked with its source in the text; nothing here was run in Unity. Simulation only.

# Public data sources for a 1:1 PNW Hammond campus replica

Researched 2026-12-09 (UTC) for the Unity 6 move. Read-only web research: page fetches, small JSON and bucket
listings. Nothing large was downloaded and nothing under `/home/claude/campus-delivery-robot` was changed.
All URLs were accessed 2026-12-09; where the fetch tool served a stored copy, the copy's date is given.
"Checked live" means the service or bucket itself answered a query about the campus today.

Reference point used for every coverage test (from `worlds_src/indiana/meta.json`): origin 41.5843428125 N,
-87.47409410625 E. Computed here from that origin (plain transverse Mercator formulas, confirm with pyproj):
EPSG:3857 x -9737571.6, y 5098917.9; UTM 16N 460482.1 E, 4603736.5 N; Indiana West state plane (US survey ft)
2,845,848.6 E, 2,308,153.6 N. The 17 buildings span about E 2,845,350 to 2,847,100 and N 2,306,520 to 2,309,510 ft.

## 1. Summary table

Verdicts: **use now**, **use later**, **look only** (notes in our own words, nothing copied), **cannot use**.

| # | Source | Answers | Resolution / accuracy | Captured | Licence; OK in the Apache-2.0 repo? | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Indiana 2018 QL2 lidar as ONE cloud-optimised tile, `in2018_28452305_12` (state bucket or USGS) | how high; where roofs and trees are | 2 points/m2 (state slides); QL2 class | 2018 | CC0 (state), public domain (USGS); yes | **use now**: covers all 17 building sites, including the 5 "outside the tiles we have" |
| 2 | Indiana 2018 height-above-ground raster (nDHM) and DSM, 5 ft grid | how high | 5 ft (1.5 m) cells, same lidar | 2018 | CC0; yes | **use now** as a quick check; adds no new measurement |
| 3 | Indiana 2025 surface model (DSM), 1 ft grid, tiles `in2025_28452305_06`, `in2025_28452307_06` | how high, as of 2025 | 1 ft (0.30 m) cells; vertical accuracy NOT found | 2025 (believed summer, leaf-on flight) | CC0; yes | **use now**, flagged unverified: only open height source newer than 2018 (Nelson building) |
| 4 | Indiana 2025 leaf-on orthophoto, 6 inch, same two tiles | what is there in 2025 | 6 in (0.15 m); "2 pixels (1 ft)" stated | summer 2025 | CC0 / public domain; yes | **use now** as the newer look; trees hide walks |
| 5 | Indiana 2023 leaf-off orthophoto, 6 inch (already used) | where edges are | 6 in | 2023 | CC0; yes | already in use; confirmed still the newest leaf-off photo |
| 6 | Indiana 2026 to 2028 program: 3 inch leaf-off photo and QL1 lidar | where, how high | 3 in (7.5 cm); QL1, 10 cm vertical, 8 or 25 points/m2 (slides disagree) | Lake County expected 2028 (inferred) | CC0 expected | **use later** (2028 to 2029) |
| 7 | NOAA / Indiana DNR Lake Michigan coastal lidar and 3 inch photos, yearly 2022 to 2026 | (nothing here) | 8.8 to 9.4 points/m2, RMSEz 3 to 5 cm | Mar/Apr each year | CC0 | **cannot use**: nearest tile is about 2.4 km north of campus |
| 8 | USGS 3DEP catalogue | whether newer federal lidar exists | n/a | n/a | public domain | checked: only the 2018 and 2013 collections exist here |
| 9 | Federal NAIP | what is there | 0.6 m (0.3 m in some states) | every 2 to 3 years | public domain | skip: coarser than rows 4 and 5 |
| 10 | Open oblique aerial imagery | facades | n/a | n/a | n/a | none found |
| 11 | Lake County Surveyor building footprints 2013, 2018, 2023; 1 ft contours; section corners | where buildings are | 2018/2023: AI-extracted, 1 m right-angle regularising | 2013, 2018, 2023 | "may not be used for commercial purposes", credit required; NO | **look only** (compare outlines) |
| 12 | FEMA / ORNL USA Structures | where buildings are, what they are | footprints over 450 sq ft; HEIGHT empty on campus | image date 2024-10-07 | terms not confirmed | **look only**: no heights |
| 13 | Overture Maps buildings (release 2026-11-18.0); Microsoft ML footprints | footprints; height, floors, roof shape where present | varies; ML or OSM derived | varies | ODbL; allowed as a separate attributed database, like the OSM file | **use later**: campus values could not be read today; expect little |
| 14 | OpenStreetMap today | entrances, levels, heights, indoor | hand-mapped | snapshot 2026-12-01 | ODbL | live check FAILED; snapshot shows no entrances, one `building:levels` |
| 15 | Mapillary | what is there at eye level | phone / dashcam photos | unknown | images CC BY-SA; not Apache; see details | coverage NOT verified (needs a free token) |
| 16 | KartaView | same | same | unknown | images CC BY-SA 4.0 (not re-read today) | coverage NOT verified |
| 17 | Panoramax | same | same | n/a | per instance, open | checked live: zero pictures on or around campus |
| 18 | Purdue FM:S floor plans (FM:Systems) | what is inside: rooms, doors, stairs | CAD-derived plans; "for reference only" | kept current | internal, Purdue login; NO | **look only** with your own login; ask Facilities for permission |
| 19 | PNW Hammond emergency guide | which door, stair, ramp, floor per building | text | current web page | (c) PNW; facts only | **use now** as notes |
| 20 | PNW library map (PDF and text) | SULB second floor layout | drawing, not to scale | Aug 2025 | (c) PNW; facts only | **look only** |
| 21 | PNW interactive map (Concept3D), printable map PDF (8.21.20), virtual tour | names, positions, interiors to look at | illustrated | 2020 to 2025 | (c) PNW | **look only** (already the team rule) |
| 22 | Purdue trustees' packet 13 Dec 2024: Calumet Hall site plan (Exhibit A); state budget letter | where Calumet Hall is, how big | small site plan; 42,000 GSF, 22,870 ASF | Dec 2024 | public record, (c) Purdue; facts only | **use now** to tighten the +/- 5 m footprint |
| 23 | ArchDaily / CannonDesign drawings of the Nelson building | storeys, entrances, plan and elevations | architect's drawings | 2020 to 2021 | (c) architect and photographers | **look only** |
| 24 | 2022 Targeted Renewal Plan (executive summary) | what is planned to change | text and a key map | 2022 | (c) Purdue; facts only | **use now** as a change warning |
| 25 | NGS survey marks | absolute position and height checks | 1st-order heights; 2nd-order position | recovered 2021 | public domain; yes | **use now** (S 233, MORTON) |
| 26 | INDOT InCORS real-time GNSS network | centimetre survey positions | cm level (INDOT) | live | free with a user agreement | **use later**, needs a GNSS rover |
| 27 | City of Hammond ADA Transition Plan (2012) | curb ramps, sidewalks | no inventory published | 2012 | public document | **cannot use**: no data in it |

## 2. Details per source

### 2.1 Elevation and lidar

**Row 1. The 2018 lidar as one tile.** The state republished its lidar as cloud-optimised point clouds (COPC).
- Bucket `s3://giselevationingov/` (us-east-2, no account), CC0 per https://registry.opendata.aws/in-elevation/.
- Campus file, checked live by bucket listing: `copc/statewide/2018/SPW/ql2/in2018_28452305_12.copc.laz`,
  54,487,272 bytes, with `.copc.metadata.json` (45,624 bytes) and `.copc_footprint.geojson` beside it. HTTPS:
  `https://giselevationingov.s3.amazonaws.com/copc/statewide/2018/SPW/ql2/in2018_28452305_12.copc.laz`.
  The name is lower case for Lake County; `IN2018_...` in upper case finds nothing.
- The name is the tile's lower-left corner: E 2,845,000 ft, N 2,305,000 ft, 5,000 ft square. Every campus
  building lies inside it (extent above). The western 24 m of the photo box falls in `in2018_28402305_12`.
- The state image service agrees: `Indiana_2016_2020_DEM` at the origin returns tile `in2018_28452305_12`,
  Image_Year 2018, County Lake, Pixel_Size "2.5 ft." (checked live).
- Same data from USGS (public domain), one LAZ of 41,448,695 bytes published 2020-10-06:
  `https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/IN_Indiana_Statewide_LiDAR_2017_B17/IN_Statewide_Opt2_B1_2017/LAZ/USGS_LPC_IN_Indiana_Statewide_LiDAR_2017_B17_in2018_28452305_12.laz`
  (USGS TNM API, checked live).
- Density 2 points/m2 (state slides); QL2 is the USGS class with 10 cm vertical RMSE. The project's own
  accuracy report was not read.
- Campus-sized piece: COPC supports range requests, so read only a box, for example PDAL `readers.copc` with
  `bounds` ([2844900, 2847200], [2306400, 2309700]) or laspy `CopcReader.query`. Read the 45 KB metadata JSON
  first to confirm units (state plane feet expected; not confirmed for this file).
- Why it matters: `docs/campus-accuracy.md` lists five buildings as "outside the lidar tiles we have"
  (Fitness Center, Peregrine, Griffin, Anderson, University Services). They are inside this one tile.
- The state keeps access code examples at https://github.com/indiana-gio/imagery-access-snippets (README read;
  snippets not reviewed).

**Row 2. 2018 nDHM and DSM.** `ndhmoptimized/statewide/2018/SPW/5ft/in2018_28452305_12_ndhm.tif`, 3,766,096 bytes
(checked live); matching DSM under `dsmoptimized/statewide/2018/SPW/5ft/` (folder seen, file not listed). CC0.
Height above ground at 5 ft cells from the same points. Good for a one-file sanity check of roof heights in
Unity; the point cloud stays the source of record.

**Row 3. 2025 DSM, 1 ft.** `dsmoptimized/statewide/2025/SPW/1ft/in2025_28452305_06.tif` and
`in2025_28452307_06.tif`, 33,610,245 bytes each, modified 2026-09-22 (checked live). 2,500 ft tiles; these two
hold every building. The westernmost 24 m of the photo box would be in the `in2025_2842...` column (not listed).
- Origin: the state's program slides list a "Digital Surface Model (DSM)" among the deliverables of the 2025
  enhanced NAIP flight (https://www.in.gov/mph/files/Indiana-Imagery-and-Elevation-2025-2028-Program.pdf). So
  this is most likely a surface built from the summer-2025 photos, not lidar. No accuracy figure was found.
- Use: roof height of the Nils K. Nelson building (opened 2020, absent from the 2018 lidar; the repo guesses
  16.0 m), a second opinion on the ten lidar heights, and a change map 2018 to 2025. Treat as unverified
  until it reproduces known lidar heights on unchanged flat roofs.
- Calumet Hall: construction began April 2025 (PNW Calumet Hall page), so a 2025 surface shows a building
  site at best. No open dataset has the finished building.
- Campus-sized piece: COG, so `gdal_translate -projwin ... /vsicurl/https://giselevationingov.s3.amazonaws.com/<key>`.

**Row 6. Next state lidar.** QL1 lidar with 3 inch photos, flown by Woolpert. Tier 1 is the central third (2025
photos only; 2026 photos and lidar), Tier 2 the eastern counties (2027), Tier 3 the western counties (2028).
Lake County was in the western group of the last cycle (its current photo is 2023), so 2028 is expected. No
fetched page lists counties by tier; treat 2028 as inferred. The bucket's `usgspreliminary/2026/` holds only
`IN_Central_03_A24` and `IN_Central_30_A24` (checked live). Density: 25 points/m2 in two decks and the Woolpert
release, 8 in one deck. Sources: PDF above; https://registry.opendata.aws/in-elevation/ ;
https://www.in.gov/indot/engineering/files/Imagery-and-Elevation-INDOT-Design-Conference.pdf ;
https://woolpert.com/news/woolpert-to-collect-orthoimagery-and-lidar-for-state-of-indiana-help-advance-statewide-imagery-and-lidar-programs/

**Row 7. Coastal lidar.** Flown every spring for the Indiana DNR coastal program.
- 2024 (NOAA ID 10356): CC0, 8.8 points/m2, NVA RMSEz 4.9 cm, 2024-04-15 and 2024-04-19.
  https://www.fisheries.noaa.gov/inport/item/76231 (stored copy 2026-09-30).
- 2023 (ID 10112): 9.4 points/m2, RMSEz 3.05 cm, 2023-03-27 to 28. https://www.fisheries.noaa.gov/inport/item/72458
- 2022 (ID 9760): RMSEz 3.35 cm, April 2022. https://www.fisheries.noaa.gov/inport/item/69323
- Coverage, checked live: 2022 and 2024 stop at 41.5925 N. In the 2023 set the tiles in the campus's column
  start at `in2023_28452317` (N 2,317,500 ft); the northernmost campus building ends near N 2,309,510 ft. The
  gap is about 7,990 ft, or 2.4 km. The state services `Lake_Michigan_Rim_Imagery` (3 inch), `Lake_Michigan_Rim_DEM`
  and `Lake_Michigan_Rim_Historical_Imagery` return NoData at the origin.

**Row 8. USGS.** The TNM Access API returns exactly two point-cloud products for a box on the campus: the 2018
tile above and `Western_Indiana_LiDAR in2013_28452305_12` (70,046,758 bytes, published 2016-06-06). Nothing
newer. https://tnmaccess.nationalmap.gov/api/v1/products (checked live).

### 2.2 Aerial photos

**Row 5. 2023 leaf-off.** `Indiana_Current_Imagery` at the origin returns tile `in2023_28452307_06`, Image_Year
2023, County Lake, Pixel_Size "06 in." (checked live). `Indiana_2025_Imagery` returns NoData there. So no
leaf-off photo newer or sharper than the one in the repo exists for the campus.
- 3 inch: the Indiana University portal lists "2023 Statewide Orthoimagery INDNR (GeoTIFF 3-inch): HIGHLAND
  Quad" (https://gis.iu.edu/s/isdp/item/106379, login needed), and the campus is in the Highland quadrangle.
  That set is the coastal strip, which ends about 2.4 km north of campus. Very unlikely to reach it; the
  2023 photo footprint itself was not seen.

**Row 4. 2025 leaf-on.** New and not in the repo's source list.
- Bucket `s3://gisimageryleafoningov/`, CC0 per https://registry.opendata.aws/in-imageryleafon/ ; the bucket's
  own metadata says public domain, "No restrictions apply to this data", contractor Woolpert.
- Statewide, 6 inch, 4 bands, summer 2025, published mid 2026. Accuracy "2 pixels (1 ft)" (state slides).
- Campus files, checked live: `imageryoptimized/2025/SPW/06in/in2025_28452305_06.tif` (105,567,637 bytes) and
  `in2025_28452307_06.tif` (107,093,994 bytes), each with a `.tfw`. COG: read a window with `/vsicurl/`.
- Use: what exists in 2025 (Calumet Hall site, rebuilt walks, lot changes since 2023) and summer tree crowns.
  Do not measure walk edges under canopy. The exact flight date over Hammond was not found; IndianaMap's
  "Indiana Imagery Photo Centers" layer should have it.

**Older state photos.** The same server holds 1970s, 1998, 2005, 2011 to 2019 and 2021 to 2024 services, CC0, for
dating a change. https://di-ingov.img.arcgis.com/arcgis/rest/services/DynamicWebMercator

**Row 9. NAIP.** Federal standard is 0.6 m with 0.3 m optional since 2018 (data.gov NAIP record); NOAA lists
Indiana NAIP for 2016, 2018, 2020. Later years not checked. Coarser than rows 4 and 5.

**Row 10. Oblique.** The state program lists oblique photography only as a paid buy-up for counties
(https://www.in.gov/gis/files/Sanborn-Ortho-Presentation-1_8_2021_.pdf , read as a search excerpt). No public
or openly licensed oblique set for Lake County, Indiana was found.

### 2.3 Building footprints and heights

**Row 11. Lake County Surveyor.** https://lakecountyhub-lakeingispro.hub.arcgis.com (stored copy 2026-10-11).
- Building Footprints 2013: from 2013 lidar and orthophotos (University of Vermont), reviewed at 1:2,500.
  `https://lcsogis.lakecountyin.org/server/rest/services/Building_Footprints_2013/FeatureServer`
- Building Footprints 2018 and 2023: AI-extracted from that spring's orthophoto, 1 m right-angle
  regularising, under 151 sq ft removed, manual review "mostly along major highways". `.../Buildings_2018/`
  and `.../Building_Footprints_2023/FeatureServer`.
- Also 2018 1 ft contours, parcels, section corners.
- Terms on every item: not a survey; credit the Surveyor's Office; "may not be used for commercial purposes".
  That conflicts with Apache-2.0. Compare by eye only. Fields not seen, so heights or storeys unknown.

**Row 12. USA Structures.** Queried live for a campus box. Buildings are present with area and occupancy class;
HEIGHT is null on all ten of the largest; SOURCE "ORNL"; IMAGE_DATE 1728259200000 (2024-10-07), so Calumet
Hall is absent. Example: 5,779 m2 "Colleges/Universities" at 41.58027, -87.47396 (the Fitness Center).
`https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/USA_Structures_View/FeatureServer/0`

**Row 13. Overture and Microsoft.** Overture buildings are ODbL; OpenStreetMap wins where it exists, ML
roofprints fill gaps; the schema carries height, floors and roof shape. Release 2026-11-18.0.
https://docs.overturemaps.org/guides/buildings . Microsoft: ODbL, height on a minority of footprints.
https://github.com/microsoft/GlobalMLBuildingFootprints . Campus values could not be read here (no reachable
query endpoint). Fetch: `overturemaps download --bbox=-87.478,41.579,-87.469,41.589 -f geojson --type=building`.
Expect little: OSM has no heights here, and an ML outline is worse than the lidar outline.

No source found carries storeys, roof shapes or floor-to-floor heights for these buildings. Storeys come
from PNW text (2.5); storey height can only be estimated as lidar roof height divided by storeys.

### 2.4 Street-level imagery with a usable licence

**Row 15. Mapillary.** Coverage on 173rd, 169th, Woodmar, Wicker and the campus walks could NOT be verified: the
API and coverage tiles need a token and the viewer is a script page.
- Check it: free token, then `GET https://graph.mapillary.com/images?bbox=-87.478,41.579,-87.469,41.589&fields=id,captured_at,is_pano,computed_geometry,creator,sequence`
  (https://www.mapillary.com/developer/api-documentation).
- Licence: "All images on Mapillary are shared under a CC-BY-SA license"
  (https://help.mapillary.com/hc/en-us/articles/115001770409-Licenses). Terms effective 2024-02-15
  (https://www.mapillary.com/terms): single images may be downloaded and served with attribution; data
  derived through the API must show the Mapillary logo and link; bulk scraping and un-blurring are barred;
  contributing derived content is expressly allowed for OpenStreetMap and Overture.
- For this repo: unlike Google, looking, counting and measuring are fine, and a measurement written in our
  own words is a fact. An image or a texture cut from one is a share-alike adaptation and cannot be
  Apache-2.0; it would need its own CC BY-SA folder with attribution. That is a team decision, not settled here.

**Row 16. KartaView.** API not reachable from here; coverage not verified. Licence from memory, re-check.

**Row 17. Panoramax.** `https://api.panoramax.xyz/api/search?bbox=-87.4790,41.5785,-87.4680,41.5895` returned zero
pictures (checked live). It is the natural home for the team's own blurred survey photos.

Wikimedia Commons geosearch could not be reached; not verified.

### 2.5 OpenStreetMap today

Could not be checked live. overpass-api.de, api.openstreetmap.org, www.openstreetmap.org and Nominatim refuse
the fetch tool (robots rules); four Overpass mirrors returned errors; the shell is blocked by the proxy.
Best evidence is the repo's own:
- `worlds_src/pnw_hammond_osm.json` (osm_base 2026-12-01T23:27:49Z): 14 buildings; only Classroom Office
  Building has `levels` (3); none has `height`.
- `docs/campus-sources.md`: Overpass query of 2026-12-02 found no entrances, kerbs or barriers.
- Campus outline way 434917571 (version 7, via a search index) carries `amenity=university`, `ele=184`.

So as of a week ago there were no `entrance` nodes, no `door` tags and no indoor mapping. Re-run the query from
a laptop before relying on this. The quickest way to get entrances into an open dataset is to map them in
OSM from the on-foot survey.

### 2.6 The university's own material

**Row 18. FM:S floor plans.** PNW Facilities: "Campus floor plans and room information can now be viewed and
printed with FM:Systems" (https://www.pnw.edu/facilities/), linking to https://www.purdue.edu/spacemanagement .
Purdue describes it as building data and navigable floor plans behind career-account login and BoilerKey, and
"Anyone with a Purdue login can use the system to find information"
(https://service.purdue.edu/TDClient/32/Purdue/KB/ArticleDet?ID=157). Its user guide says the markup tool is
"for reference only" and Purdue is not liable for measurements
(https://www.purdue.edu/operations/resa/space-administration/fms-user-guide). The login page gave a server
error today, so PNW Hammond coverage was not seen. Terms: internal. A team member may look with their own
login; nothing from it goes in the repo. For real interior geometry, ask PNW Facilities
(facilitymgmt@pnw.edu) in writing for permission or an export.

**Row 19. Emergency guide.** https://www.pnw.edu/public-safety/emergency-guides-and-procedures/emergency-guide-hammond/
Text only, building by building; facts we may note with the URL as source:
- Entrances with emergency phones: Gyte north entrance; Porter Hall north entrance; SULB south entrance;
  three on Founders Plaza; Lawshe south lot and west sidewalk; Fitness Center sidewalk to the southwest.
- Ramps and stairs: Gyte has a south wheelchair ramp and a northeast stair; SULB a northwest stair (also NW
  and SW stairwells); Lawshe a north stair; Potter southwest; Anderson northwest; CLO southeast; Powers
  southeast; Porter north.
- Floors named: second or third for Lawshe, SULB, Potter, Anderson, CLO; second only for Powers and Porter;
  ground, first and second for Gyte; up to fourth for University Village.
- Room numbers per building (for example Lawshe lecture hall O-131).

**Row 20. Library map.** https://www.pnw.edu/library/maps/ : text walk-through of SULB's second floor (front desk
left, elevator right, rooms 203 to 262) and
https://www.pnw.edu/library/wp-content/uploads/sites/81/2025/08/HammondLibraryMap_Accessible_8-25.pdf .
(c) PNW, no reuse terms. The only public interior plan found.

**Row 21. Maps and tour.**
- Interactive map, Concept3D, launched 2025-08-21: search, categories, directions, live closures
  (https://www.pnw.edu/pnw-launches-interactive-campus-map/ , https://maps.pnw.edu/?id=2237). Whether it has
  an accessible-entrance layer could not be read (script page). No Hammond accessible-route map was found;
  Purdue West Lafayette has an "Accessible Entry" layer, PNW shows nothing equivalent.
- Printable map "Last Updated: 8.21.20":
  https://www.pnw.edu/getting-to-pnw/wp-content/uploads/sites/7/2020/08/PNW_Hammond_CampusMap_8.2020.pdf
- Virtual tour with 360-degree interiors, launched 2021-05-03: https://www.pnw.edu/visit .
- Terms: the legal page shows only "(c) 2026 Purdue University Northwest" and grants no reuse. Look only.

**Row 22. Calumet Hall.**
- Trustees' item of 2024-12-13 with "Exhibit A: New Residence Hall Site Plan" (dated 12/2/24): the building
  against Lawshe Hall, the Fitness Center, the Nelson building and SULB.
  https://www.purdue.edu/bot/meetings/past-meetings/2024/09.%20dec/pfc/PNW%20Residence%20Hall.pdf
  (stored copy 2026-10-30; the drawing itself was not viewable).
- Budget letter: 42,000 GSF, 22,870 ASF, three storeys.
  https://www.purdue.edu/treasurer/finance/wp-content/uploads/2023/04/New-Residence-Hall-B-7-25-1-11.pdf
- Architect MSKTD & Associates; builder Berglund.
  https://www.purdue.edu/operations/capital-asset-management/project-delivery/featured-construction-projects/purdue-northwest-calumet-hall
- Derived check: 42,000 / 3 = 14,000 sq ft, about 1,300 m2 per floor. The traced U should enclose roughly that.

**Row 23. Nelson building.** ArchDaily gallery: site plan, Level 01 to 03 and penthouse plans, east-west and
north-south elevations; 68,000 sq ft; CannonDesign.
https://www.archdaily.com/959092/purdue-university-northwest-nils-k-nelson-bioscience-innovation-building-cannondesign
(stored copy 2026-12-03). Three storeys, brick ground floor, aluminium composite and glass above (already
cited in the repo). Drawings and photos are copyrighted: look only.

**Row 24. Renewal plan.** 2022, Ayers Saint Gross with JLL.
https://www.purdue.edu/physicalfacilities/units/cpas/campus-planning/master-plans/nw-executive-summary.pdf
Hammond total 1,471,384 GSF. Proposes demolishing Porter Hall and the west half of Gyte, new glazing on SULB's
north face, closing the loading road east of SULB, a path from the garage to the Nelson building. Trustees
endorsed it April 2023 (https://www.pnw.edu/facilities/space-management-planning-and-design/facilities-renewal-plan/).
No per-building floors or sizes. Whether any demolition has happened was not established; PNW's August 2025
map announcement still describes Porter Hall as a visible landmark. Check on foot before modelling Gyte and
Porter as they stood in 2018.

### 2.7 Other true-scale aids

**Row 25. NGS marks** within 1.5 miles (`https://geodesy.noaa.gov/api/nde/radial?lat=41.5843&lon=-87.4741&radius=1.5`,
checked live), public domain:
- ME0952 "S 233": NAVD 88 height 182.611 m, adjusted, first order, recovered 2021-02-26 in good condition.
  Position is only scaled (41.59556, -87.47167), about 1.2 km north. Best height check for the DEM.
- ME2496 "MORTON": 41.5847984306, -87.4650792083, NAD 83(1997) adjusted, second order, recovered 2021-01-14
  good; height only scaled. About 750 m east. Best position check for a GNSS survey.
- ME0953 "R 233" (187.840 m, last seen 1947) and ME0922 "C 18" (not found 1990): do not rely on them.

**Row 26. InCORS.** INDOT's real-time GNSS network: 45 stations, "cm level" corrections, free after a user
agreement (https://incors.in.gov/rtk.aspx). Only useful with a survey-grade rover.

**Row 27. Curb ramps and sidewalks.**
- Hammond's ADA Transition Plan (2012-12-17) assessed about 60 of about 260 road miles and kept findings in a
  spreadsheet and plan sheets that are not in the PDF. It names the Woodmar area near the campus as a priority
  but publishes no locations. https://www.gohammond.com/wp-content/uploads/2024/09/1259_Hammond_ADA_Plan.pdf
  A records request to the City is the only route.
- INDOT's 2024 plan covers state routes; none of the campus streets is one (not read in detail).
- No sidewalk or curb-ramp dataset from NIRPC or Lake County was found.

Parcels (IndianaMap 2025, licence not stated; Lake County, non-commercial) are not survey grade.

## 3. Could not verify

- OpenStreetMap live state (2.5).
- Mapillary, KartaView and Wikimedia Commons coverage; KartaView's licence text.
- Overture and Microsoft values for campus buildings.
- The 2025 DSM's method, flight date and vertical accuracy.
- That Lake County is flown in 2028 (inferred from the tier wording).
- Whether the 3 inch 2023 coastal photo reaches the campus (very unlikely).
- The 2023 leaf-off COG's exact key in `s3://gisimageryingov/` (the service confirms the tile name only).
- FM:S coverage of Hammond buildings; the Concept3D map's layers; USA Structures' licence; the county
  footprint fields.
- Units of the COPC file; density of the 2013 lidar.
- This workspace's shell cannot reach the S3 buckets (proxy 403), as the campus-replica skill already notes.

## 4. What to pull next for 1:1 geometry (ranked)

1. **The single 2018 COPC tile** (row 1), by box query. Measures roofs, outlines and trees for the five
   unchecked old buildings and the north and south ends: accuracy list item 2, in one file.
2. **The two 2025 DSM tiles** (row 3). First reproduce the ten known lidar heights on unchanged roofs; if they
   agree, take the Nelson building's height and a 2018-to-2025 change map from it.
3. **The two 2025 leaf-on photo tiles** (row 4), windowed. Second look at what exists now; mark every place
   where 2023 and 2025 disagree for the on-foot survey.
4. **Calumet Hall**: the trustees' site plan plus the 1,300 m2 per-floor check (row 22). Height and doors
   need the team's own measurement; no open dataset has the finished building.
5. **Benchmark S 233** against the DEM, then MORTON once a GNSS receiver is available (rows 25, 26).
6. **Watch 2028**: 3 inch leaf-off photo and QL1 lidar (row 6).

## 5. What to pull next for entrances and interiors (ranked)

1. **The team's own survey**, then map entrances in OpenStreetMap so they come back as ODbL data. Re-extracting
   OSM renumbers the route graph (campus-replica skill, rule 4).
2. **The emergency guide** (row 19): seed `seen_not_built` with each named entrance, ramp and stair corner,
   and replace default storey counts with the floors it names.
3. **FM:S floor plans** with a team member's own login (row 18): look only. In parallel, write to PNW
   Facilities for permission to use plan geometry in a public research repo.
4. **Library map and text** (row 20) for SULB level 2; **Nelson drawings** (row 23) for storeys and entrances.
5. **A Mapillary token and one bounding-box query** (row 15) to settle whether any open street-level photos
   exist here, and from which years.
6. **Storey height** has no public source: estimate it as lidar roof height divided by storeys, label it
   estimated, and replace it with a laser-distance reading per building during the survey.
