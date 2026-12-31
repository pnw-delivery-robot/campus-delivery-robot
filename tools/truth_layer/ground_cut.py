"""Cut the ground's collision meshes along the building outlines."""
from __future__ import annotations

import numpy as np
from truth_layer.soup import Soup


def enclosed_regions(buildings: list) -> dict:
    """{building id: shapely geometry} of the ground each building encloses: its footprint less its courtyards and its
    open ground floor (outdoors, under the building), with its low parts outside the outline (`low_parts`, which the
    landmark layer draws), where two outlines overlap the first building keeping it. The
    same rule as the ground layer's slab-on-grade under a building (tools/unity_look/ground.py, `SLABS`)."""
    import shapely
    from shapely.geometry import Polygon

    def poly(points):
        return shapely.make_valid(Polygon([(p["e"], p["n"]) for p in points]))
    out, taken = {}, Polygon()
    for b in buildings:
        g = poly(b["footprint"])
        for o in (b.get("courtyards") or []) + (b.get("open_ground_floor") or []):
            g = shapely.difference(g, poly(o["outline"]))
        g = shapely.union_all([g] + [poly(o["outline"]) for o in b.get("low_parts") or []])
        g = shapely.difference(g, taken)
        taken = shapely.union(taken, g)
        if g.area > 1e-6:
            out[b["id"]] = g
    return out


def sunken_areas(buildings: list):
    """The openings in the ground against the buildings (`sunken` of the truth manifest), one geometry."""
    import shapely
    return shapely.union_all([shapely.Polygon([(p["e"], p["n"]) for p in o["outline"]]) for b in buildings for o in b.get("sunken") or []])


def _tris_of(geom):
    """Triangles (k, 3, 2) of a polygonal geometry, counter-clockwise."""
    import shapely
    if geom.is_empty:
        return np.zeros((0, 3, 2))
    T = [np.asarray(t.exterior.coords)[:3] for t in shapely.get_parts(shapely.constrained_delaunay_triangles(geom))
         if t.area > 1e-7]
    if not T:
        return np.zeros((0, 3, 2))
    T = np.array(T)
    cw = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 1, 1] - T[:, 0, 1]) * (T[:, 2, 0] - T[:, 0, 0]) < 0
    T[cw] = T[cw][:, ::-1]
    return T


def _lift(T2, P3):
    """2 D triangles T2 onto the plane of the 3 D triangle P3."""
    a, b, c = P3
    n = np.cross(b - a, c - a)
    z = a[2] - (n[0] * (T2[..., 0] - a[0]) + n[1] * (T2[..., 1] - a[1])) / n[2]
    return np.concatenate([T2, z[..., None]], axis=-1)


def _fill_bare(inside: dict, cover: dict, regions: dict, road: Soup) -> float:
    """What the kept meshes leave bare inside a region gets the lowest mesh there (road level), as it was. Returns the m2."""
    import shapely
    z0, total = float(np.median(road.P[:, :, 2])), 0.0
    for i, region in regions.items():
        bare = shapely.difference(region, shapely.union_all(cover[i])) if cover[i] else region
        if bare.area > 1e-4:
            T2 = _tris_of(bare)
            inside.setdefault(i, []).append(np.concatenate([T2, np.full((*T2.shape[:2], 1), z0)], axis=-1))
            total += bare.area
    return total


def cut_ground_under_buildings(soups: dict, regions: dict, keep_inside=("collision_raised_ground",),
                               bare_from="collision_road_plane") -> tuple:
    """Cut the ground's collision meshes along the building outlines. soups: {node name: Soup} of flat or sloping
    ground (no upright faces); regions: enclosed_regions(). Returns ({name: the Soup outside every region}, {building
    id: Soup inside its region}, stats). Inside a region the parts of the meshes in keep_inside are kept, one Soup a
    building (its own node, which the interiors layer of a furnished building hides); where they leave some of the
    region bare, the part of bare_from there (the road plane, u 0) is kept with them, so the ground under a building is
    exactly what it was. Every other part inside is dropped. Heights are interpolated on each triangle's own plane."""
    import shapely
    if not regions:
        return dict(soups), {}, {}
    allr = shapely.union_all(list(regions.values()))
    shapely.prepare(allr)
    ids = list(regions)
    tree = shapely.STRtree([regions[i] for i in ids])
    outside, inside, stats = {}, {}, {}
    inside_cover = {i: [] for i in ids}
    order = list(keep_inside) + [k for k in soups if k not in keep_inside]
    for name in order:
        s = soups[name]
        P = s.P
        g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        if np.any(np.abs(g[:, 2]) < 1e-9 * np.maximum(np.linalg.norm(g, axis=1), 1e-12)):
            raise ValueError(f"{name}: an upright triangle; only ground surfaces are cut along the building outlines")
        polys = np.asarray(shapely.polygons(P[:, :, :2]))
        hit = shapely.intersects(allr, polys) & ~shapely.touches(allr, polys)
        keep_out, add_out = [P[~hit]], []
        removed = 0.0
        for k in np.flatnonzero(hit):
            tri = polys[k]
            add_out.append(_lift(_tris_of(shapely.difference(tri, allr)), P[k]))
            for j in tree.query(tri, predicate="intersects"):
                piece = shapely.intersection(tri, regions[ids[j]])
                if piece.area < 1e-7:
                    continue
                removed += piece.area
                if name in keep_inside:
                    inside.setdefault(ids[j], []).append(_lift(_tris_of(piece), P[k]))
                    inside_cover[ids[j]].append(piece)
        out = np.concatenate(keep_out + [a for a in add_out if len(a)])
        outside[name] = Soup(out)
        stats[name] = {"triangles_cut": int(hit.sum()), "area_inside_m2": round(removed, 1)}
    bare_total = _fill_bare(inside, inside_cover, regions, soups[bare_from]) if bare_from in soups else 0.0
    stats["bare_inside_filled_at_road_level_m2"] = round(bare_total, 2)
    return outside, {i: Soup(np.concatenate(v)) for i, v in inside.items() if v}, stats
