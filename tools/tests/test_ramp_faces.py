"""A ramp's free edge is closed down to the street (30 Dec 2026: one looked in under the flared sides)."""
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, box

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "unity_look")]
import ground  # noqa: E402 - the path is set above


def test_free_side_is_closed_and_faces_the_street():
    ramp = {"quad": box(0, 0, 2, 1.8), "landing": box(0, 1.8, 2, 2.6), "b": (1.0, 0.0), "u": (0.0, 1.0), "L": 1.8,
            "surface": box(0, 0, 2, 1.8), "strip_v": Polygon()}
    street = shapely.difference(box(-5, -5, 2, 1.8), box(0, 0, 2, 1.8))        # in front of the ramp and on its left; raised ground elsewhere
    (P, N, _), metres = ground.ramp_faces({"ramps": [ramp], "CAR": street}, 0.15, 0.5)
    assert np.allclose(P[:, 0], 0, atol=1e-6)                                  # only the left side: the foot has no height, the rest is no street
    assert np.allclose(N[:, :2], (-1, 0), atol=1e-6)
    assert abs(metres - 1.8) < 0.1
    a, b, c = P[0::3], P[1::3], P[2::3]
    assert (np.cross(b - a, c - a)[:, 0] <= 1e-9).all()                        # wound to be seen from the street
    top = P[P[:, 2] > 0]
    assert np.allclose(top[:, 2], top[:, 1] / 1.8 * 0.15, atol=2e-3)
