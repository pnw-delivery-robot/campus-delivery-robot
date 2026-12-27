"""Plane geometry that more than one tool needs. A ring is a list of corners (x, y, ...); closing it is optional."""
from __future__ import annotations


def point_in_ring(x: float, y: float, ring: list) -> bool:
    """Is (x, y) inside the ring? Counts the edges a ray to the east crosses. On the edge itself, either answer."""
    inside = False
    for (x0, y0, *_), (x1, y1, *_) in zip(ring, [*ring[1:], *ring[:1]], strict=True):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            inside = not inside
    return inside
