"""The ray caster must agree with slow, obvious arithmetic, and must never let a ray through closed ground."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pytest

EXAM = Path(__file__).resolve().parents[1]
from rays import Mesh


def soup(rng, count, spread, size, centre=(0.0, 0.0, 0.0)):
    """Loose random triangles: they cross and hide each other in every way."""
    corners = rng.uniform(-spread, spread, (count, 1, 3)) + rng.uniform(-size, size, (count, 3, 3)) + np.asarray(centre)
    return corners.reshape(-1, 3), np.arange(3 * count).reshape(-1, 3)


def unit(vectors):
    """The same directions with length 1."""
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def grid(cells, size, height):
    """A closed square sheet of triangles, with height(x, y) metres at each corner."""
    line = np.linspace(-size / 2, size / 2, cells + 1)
    x, y = np.meshgrid(line, line)
    number = np.arange((cells + 1) ** 2).reshape(cells + 1, cells + 1)
    a, b, c, d = number[:-1, :-1].ravel(), number[:-1, 1:].ravel(), number[1:, :-1].ravel(), number[1:, 1:].ravel()
    return np.stack([x, y, height(x, y)], -1).reshape(-1, 3), np.concatenate([np.stack([a, b, d], 1), np.stack([a, d, c], 1)])


def slow_cast(vertices, triangles, origins, directions):
    """Moller-Trumbore, every ray against every triangle."""
    a, b, c = (vertices[triangles[:, k]] for k in range(3))
    ab, ac, normal = b - a, c - a, np.cross(b - a, c - a)
    across = np.cross(directions[:, None], ac[None])
    det = np.einsum("tk,rtk->rt", ab, across)
    offset = origins[:, None] - a[None]
    u = np.einsum("rtk,rtk->rt", offset, across) / det
    turned = np.cross(offset, ab[None])
    v = np.einsum("rk,rtk->rt", directions, turned) / det
    t = np.einsum("tk,rtk->rt", ac, turned) / det
    t = np.where((u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 1e-4), t, np.inf)
    index = t.argmin(1)
    best = t.min(1)
    cosine = np.abs(np.einsum("rk,rk->r", directions, normal[index])) / np.linalg.norm(normal[index], axis=1)
    missed = np.isinf(best)
    return best, np.where(missed, -1, index), np.where(missed, 1.0, cosine)


def slow_distance(vertices, triangles, points):
    """Closest point on every triangle, by solving for it on the face and clamping on each edge."""
    corners = vertices[triangles]
    a, ab, ac = corners[:, 0], corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    offset = points[:, None] - a[None]
    aa, bb, mixed = (ab * ab).sum(-1), (ac * ac).sum(-1), (ab * ac).sum(-1)
    p, q = (offset * ab).sum(-1), (offset * ac).sum(-1)
    det = aa * bb - mixed**2
    s, t = (bb * p - mixed * q) / det, (aa * q - mixed * p) / det
    foot = s[..., None] * ab + t[..., None] * ac
    best = np.where((s >= 0) & (t >= 0) & (s + t <= 1), np.linalg.norm(offset - foot, axis=-1), np.inf)
    for k in range(3):
        start, edge = corners[:, k], corners[:, (k + 1) % 3] - corners[:, k]
        along = np.clip(((points[:, None] - start) * edge).sum(-1) / (edge * edge).sum(-1), 0, 1)
        best = np.minimum(best, np.linalg.norm(points[:, None] - start - along[..., None] * edge, axis=-1))
    return best.min(1)


@pytest.mark.parametrize(("count", "spread", "size", "centre"), [
    (1, 1, 2, (0, 0, 0)),
    (5, 1, 2, (0, 0, 0)),
    (600, 5, 1, (0, 0, 0)),
    (600, 5, 0.3, (350, -420, 12)),   # campus-sized coordinates
    (600, 300, 60, (0, 0, 0)),
])
def test_cast_matches_brute_force(count, spread, size, centre):
    """Distance, triangle and angle, from inside and outside the mesh."""
    rng = np.random.default_rng(count + spread)
    vertices, triangles = soup(rng, count, spread, size, centre)
    origins = rng.uniform(-2 * spread, 2 * spread, (1500, 3)) + centre
    directions = unit(rng.uniform(-spread, spread, (1500, 3)) + centre - origins)
    expected = slow_cast(vertices, triangles, origins, directions)
    found = Mesh(vertices, triangles).cast(origins, directions)
    assert np.isfinite(expected[0]).sum() > 50
    np.testing.assert_allclose(found[0], expected[0], rtol=1e-9)
    np.testing.assert_array_equal(found[1], expected[1])
    np.testing.assert_allclose(found[2], expected[2], atol=1e-9)


@pytest.mark.parametrize("centre", [(0, 0, 0), (350, -420, 12)])
def test_distance_matches_brute_force(centre):
    """Close to the mesh, inside it and far from it."""
    rng = np.random.default_rng(3)
    vertices, triangles = soup(rng, 600, 5, 1, centre)
    points = rng.uniform(-1, 1, (900, 3)) * rng.choice([1, 6, 60], (900, 1)) + centre
    np.testing.assert_allclose(Mesh(vertices, triangles).distance(points), slow_distance(vertices, triangles, points), atol=1e-9)


@pytest.mark.parametrize("height", [lambda x, _: 0 * x, lambda x, y: 0.4 * np.sin(7 * x) * np.cos(9 * y)])
def test_no_leak_through_closed_ground(height):
    """Random rays, and rays aimed exactly at corners and at points on edges, all land on a fine sheet 300 m out."""
    rng = np.random.default_rng(4)
    vertices, triangles = grid(200, 20, height)
    vertices += [300.1, -200.7, 3.3]
    mesh = Mesh(vertices, triangles)
    middle = [300.1, -200.7]
    straight = np.column_stack([rng.uniform(-9.9, 9.9, (100_000, 2)) + middle, np.full(100_000, 9.0)])
    assert np.isfinite(mesh.cast(straight, np.tile([0.0, 0.0, -1.0], (100_000, 1)))[0]).all()

    # Aim within 7 m of the middle: a ray that only skims a crest there must still come down before the sheet ends at 10 m.
    inner = triangles[(np.abs(vertices[triangles][..., :2] - middle) < 7).all((1, 2))]
    share = rng.choice([0.0, 0.25, 0.5, rng.random()], (len(inner), 1))
    targets = (1 - share) * vertices[inner[:, 0]] + share * vertices[inner[:, 2]]
    above = np.column_stack([targets[:, :2], np.full(len(targets), 9.0)])
    assert np.isfinite(mesh.cast(above, np.tile([0.0, 0.0, -1.0], (len(above), 1)))[0]).all()
    slanted = np.tile([*middle, 9.0], (len(targets), 1))
    assert np.isfinite(mesh.cast(slanted, unit(targets - slanted))[0]).all()


def test_ray_in_a_box_wall_plane():
    """A ray along an axis, starting level with a flat floor, still meets the wall ahead. Its zero components must not become NaN."""
    vertices = np.array([[-5, -5, 0], [5, -5, 0], [5, 5, 0], [-5, 5, 0], [5, -5, 3], [5, 5, 3]], float)
    triangles = np.array([[0, 1, 2], [0, 2, 3], [1, 2, 5], [1, 5, 4]])
    distances, indices, cosines = Mesh(vertices, triangles).cast([[0, 0, 0], [0, 0, 1]], [[1, 0, -0.0], [1, 0, 0]])
    np.testing.assert_allclose(distances, 5)
    assert set(indices) <= {2, 3}
    np.testing.assert_allclose(cosines, 1)


def test_ray_beside_an_edge_on_triangle():
    """A ray in a triangle's plane but metres beside it is a miss. Rounding noise once made this one a hit.

    The large triangle shares the leaf, so that the tree's box does not hide the mistake.
    """
    vertices = np.array([[-2, -2, -2], [0, 0, -1], [4, 2, -3], [-9, -9, 9], [9, 9, 9], [-9, 9, 9]], float)
    direction = np.array([[-0.5547001962252291, 0.0, 0.8320502943378437]])
    assert Mesh(vertices, [[0, 1, 2], [3, 4, 5]]).cast([[-2, -3, -4]], direction)[1][0] == -1


def test_nan_and_nonsense_input():
    """One bad ray or point finds nothing and leaves its neighbours alone."""
    mesh = Mesh(*grid(10, 10, lambda x, _: 0 * x))
    nan, inf = np.nan, np.inf
    origins = [[0.1, 0.2, 1], [nan, 0, 1], [0, 0, 1], [0, 0, 1], [0, 0, inf], [0, 0, 1e300], [0.1, 0.2, 1]]
    directions = [[0, 0, -1], [0, 0, -1], [0, nan, -1], [0, 0, 0], [0, 0, -1], [0, 0, -1], [0, 0, -1]]
    distances, indices, cosines = mesh.cast(origins, directions)
    np.testing.assert_array_equal(distances, [1, inf, inf, inf, inf, inf, 1])
    assert (indices[1:6] == -1).all()
    assert (cosines == 1).all()
    np.testing.assert_array_equal(mesh.distance([[0, 0, 2], [0, nan, 0], [inf, 0, 0]]), [2, inf, inf])


def test_empty_batch_and_empty_mesh():
    """No rays gives no answers; no triangles gives no hits."""
    none = np.empty((0, 3))
    mesh = Mesh(*grid(2, 1, lambda x, _: 0 * x))
    assert [len(part) for part in mesh.cast(none, none)] == [0, 0, 0]
    assert len(mesh.distance(none)) == 0
    bare = Mesh(none, np.empty((0, 3), int))
    assert bare.cast([[0, 0, 1]], [[0, 0, -1]])[0][0] == np.inf
    assert bare.distance([[0, 0, 1]])[0] == np.inf


def test_degenerate_triangles_and_own_surface_are_skipped():
    """A point, a line and the surface that the ray starts on are not hits. Copies of one triangle give the lowest number."""
    vertices = np.array([[-1, -1, 0], [1, -1, 0], [0, 1, 0], [0, 0, 0.5], [-1, 0, 0.5], [1, 0, 0.5]], float)
    triangles = np.array([[3, 3, 3], [4, 3, 5]] + [[0, 1, 2]] * 100)
    distances, indices, _ = Mesh(vertices, triangles).cast([[0, 0, 1], [0, 0, 5e-5]], [[0, 0, -1], [0, 0, -1]])
    np.testing.assert_array_equal(distances, [1, np.inf])
    np.testing.assert_array_equal(indices, [2, -1])


def test_bad_mesh_is_refused():
    """The C code trusts these, so Python has to check them."""
    corners = np.eye(3)
    for vertices, triangles in [(corners, [[0, 1, 3]]), (corners, [[0, 1, -1]]), (corners * np.nan, [[0, 1, 2]]), (corners[:, :2], [[0, 1, 2]])]:
        with pytest.raises(ValueError):
            Mesh(vertices, triangles)


def test_threads_share_one_mesh():
    """Four threads at once get the same answers as one."""
    rng = np.random.default_rng(5)
    mesh = Mesh(*soup(rng, 5000, 5, 0.5))
    origins, directions = rng.uniform(-5, 5, (50_000, 3)), unit(rng.normal(size=(50_000, 3)))
    alone = mesh.cast(origins, directions)
    with ThreadPoolExecutor(4) as pool:
        for together in pool.map(lambda _: mesh.cast(origins, directions), range(8)):
            for one, other in zip(alone, together, strict=True):
                np.testing.assert_array_equal(one, other)


def test_two_processes_compile_at_once(tmp_path):
    """Both start with an empty cache; both work, and one finished library is all that stays behind."""
    code = "import rays; print(rays.Mesh([[0,0,0],[1,0,0],[0,1,0]], [[0,1,2]]).distance([[0.2,0.2,2]])[0])"
    environment = {**os.environ, "HOME": str(tmp_path), "PYTHONPATH": str(EXAM)}
    both = [subprocess.Popen([sys.executable, "-c", code], env=environment, stdout=subprocess.PIPE, text=True) for _ in range(2)]
    assert [process.communicate(timeout=60)[0].strip() for process in both] == ["2.0", "2.0"]
    assert [path.suffix for path in (tmp_path / ".cache" / "cart-exam").iterdir()] == [".so"]
