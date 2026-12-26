"""campus_manifest.json: what every node is, the buildings, their doors, the route."""
from __future__ import annotations

import math

from truth_layer.buildings import Built
from truth_layer.scene import ANCHORS, Levels


def attribution(osm_base: str) -> list[str]:
    return [
        f"© OpenStreetMap contributors, ODbL 1.0 (snapshot {osm_base}): building outlines and walkway lines",
        "Indiana GIO orthophoto 2023 (IndianaMap, Lake County, 6-inch), CC0: the ground pictures, repainted by tools/campus_paint.py",
        "USGS 3DEP lidar 2018 (IN_Statewide_Opt2_B1_2017), public domain: ground levels, trees, roof heights, some outlines",
        "Building fronts and tree crowns: our own generated pictures and shapes (tools/blender, worlds_src/assets)",
        "Google Street View was looked at for counts and kinds only (worlds_src/street_view); no Google imagery or geometry is in these files",
        "Calumet Hall: outline measured from PNW's illustrated campus map, about +/- 5 m; nothing copied",
        "Simulation only: nothing here is measured on site",
    ]


def campus_manifest(stamp: dict, facts: dict, nodes: list, built: Built, door_sources: dict, entrances: dict, panels: dict,
                    route: dict, levels: Levels) -> dict:
    curb_h = levels.curb_h
    wps = [(float(x), float(y)) for x, y in route["waypoints"]]
    return {
        "schema": 1, "units": "metres", "generated": stamp["now"], "generator": "tools/unity_export.py", "source_commit": stamp["sha"],
        "simulation_only": True,
        "frame": {"campus": "e east, n north, u up, metres", "gltf": "X = -e, Y = u, Z = n (right-handed)",
                  "unity_after_gltf_import": "X = e, Y = u, Z = n (left-handed: the importer negates X)"},
        "origin": {"lat": facts["lat"], "lon": facts["lon"],
                   "note": ("campus frame origin: the centroid of the Student Union and Library outline in OpenStreetMap "
                            "(worlds_src/pnw_hammond_osm.json origin_latlon, read from the SDF's spherical_coordinates). "
                            "The generator's flat-earth scale: e = (lon - lon0) * cos(lat0) * 111320, n = (lat - lat0) * 110574. "
                            "Not surveyed; this is not yet the SLAM map frame.")},
        "anchors": [{"name": nm, "e": e, "n": n, "u": u} for nm, e, n, u in ANCHORS],
        "nodes": nodes,
        "buildings": built.entries,
        "doors_not_cut": [{"building": r["building"], "name": r["name"], "e": r["e"], "n": r["n"], "reason": r["reason"],
                           "source": r["source"]} for r in built.doors_refused],
        "doors_policy": ("A door is cut only where worlds_src/pnw_hammond_building_details.yaml (doors with `at`) or "
                         "worlds_src/pnw_hammond_extra.yaml (endpoints.*.door) gives its position. Street View notes "
                         "(worlds_src/street_view/*.yaml) give no positions: their doors are listed per building under "
                         "entrances_noted, without coordinates, and are not cut."),
        "doors_without_position": [{"building": r["building"], "file": "worlds_src/" + r["file"], "where": r["where"]}
                                   for r in door_sources["without_position"]],
        "entrances_noted_total": sum(len(v) for v in entrances["by_building"].values()),
        "entrances_noted_coordinates_left_out": entrances["coordinates_left_out"],
        "front_panels": dict(panels, note="building-front panels clipped to open air: the parts inside any building's storey "
                                          "outline (buried in an abutting wall, or above an open floor's ceiling) are left out"),
        "floor_pads_cut": built.pads_cut,
        "ground": {"curb_height_m": curb_h, "road_u": 0.0, "raised_u": curb_h,
                   "note": "two flat levels (tools/campus_ground.py): car surfaces at u = 0, lawns and walkways one curb higher, 1:12 ramps between"},
        "route": {"name": "SULB to Calumet Hall", "length_m": route["length_m"],
                  "length_from_waypoints_m": round(sum(math.dist(a, b) for a, b in zip(wps[:-1], wps[1:])), 3),
                  "waypoints": [{"e": x, "n": y, "u": round(levels.height(x, y), 3)} for x, y in wps]},
        "attribution": stamp["attribution"],
    }
