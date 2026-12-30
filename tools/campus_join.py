"""Walkway lines meet where they lie on each other, so that the route graph is in one piece (used by gen_campus.py).

OpenStreetMap draws some walks across one another, or up to one, with no shared node, and a graph cut there is in pieces (a
council of three found 13, 25 Dec 2026).
"""

from __future__ import annotations

import math

JOIN_END_M = 1.5             # m: a walk that stops this close to another one's line meets it (a walk is 1.5 m wide or more)


def join_lines(walk, nodes, shut):
    """`walk`: the lines (dicts with their node ids in "n", changed in place); `nodes`: [[x, y]], added to; `shut(q)`: is the
    point inside a building, where two lines may be on two floors and are left alone. Two lines that cross get a node where
    they cross; a line's loose end within JOIN_END_M of another line is moved onto it. Returns how many of each."""
    weld(walk, nodes, shut)
    crossed = sum(_cross(p, r, nodes, shut) for i, p in enumerate(walk) for r in walk[i + 1:])
    joined = _join_ends(walk, nodes, shut)
    weld(walk, nodes, shut)
    return crossed, joined


def weld(walk, nodes, shut, near=0.3):
    """Two nodes in one place are one node."""
    ids = sorted({n for p in walk for n in p["n"]})
    same = {}
    for i, n in enumerate(ids):
        if n not in same:
            r = 0.1 if shut(nodes[n]) else near
            same.update({m: n for m in ids[i + 1:] if m not in same and math.dist(nodes[n], nodes[m]) < r})
    for p in walk:
        line = [same.get(n, n) for n in p["n"]]
        if any(a != b for a, b in zip(line, p["n"])):
            line = [n for k, n in enumerate(line) if k == 0 or n != line[k - 1]]
            if len(line) > 1:
                p["n"] = line


def _meet(A, B, C, D):
    """Where the segments A-B and C-D cross, or None."""
    e, f, g = (B[0] - A[0], B[1] - A[1]), (D[0] - C[0], D[1] - C[1]), (C[0] - A[0], C[1] - A[1])
    det = e[0] * f[1] - e[1] * f[0]
    if abs(det) < 1e-9:
        return None
    s, u = (g[0] * f[1] - g[1] * f[0]) / det, (g[0] * e[1] - g[1] * e[0]) / det
    return [A[0] + s * e[0], A[1] + s * e[1]] if 0 <= s <= 1 and 0 <= u <= 1 else None


def _first_crossing(p, r, nodes, shut):
    """(segment of p, segment of r, the point) of the first crossing without a shared node, or None."""
    for k, (a, b) in enumerate(zip(p["n"][:-1], p["n"][1:])):
        for m, (c, d) in enumerate(zip(r["n"][:-1], r["n"][1:])):
            if {a, b} & {c, d}:
                continue
            q = _meet(nodes[a], nodes[b], nodes[c], nodes[d])
            if q is not None and not shut(q):
                return k, m, q
    return None


def _cross(p, r, nodes, shut):
    """A node of both lines wherever they cross. Returns how many."""
    count = 0
    while (hit := _first_crossing(p, r, nodes, shut)) is not None:
        k, m, q = hit
        n = min((*p["n"][k:k + 2], *r["n"][m:m + 2]), key=lambda n: math.dist(nodes[n], q))
        if math.dist(nodes[n], q) > 0.5:
            nodes.append(q)
            n = len(nodes) - 1
        if n not in p["n"]:
            p["n"].insert(k + 1, n)
        if n not in r["n"]:
            r["n"].insert(m + 1, n)
        count += 1
    return count


def _nearest_line(p, q, walk, nodes):
    """(distance, line, its segment, the point on it) of the other line nearest q within JOIN_END_M, or None."""
    best = None
    for r in walk:
        if r is p:
            continue
        for k, (u, v) in enumerate(zip(r["n"][:-1], r["n"][1:])):
            a, b = nodes[u], nodes[v]
            t = ((q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 or 1e-9)
            t = max(0.0, min(1.0, t))
            pr = [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])]
            if math.dist(q, pr) < JOIN_END_M and (best is None or math.dist(q, pr) < best[0]):
                best = (math.dist(q, pr), r, k, pr)
    return best


def _join_ends(walk, nodes, shut):
    """A loose end near another line is moved onto it. Returns how many."""
    joined, use = 0, {}
    for p in walk:
        for n in set(p["n"]):
            use[n] = use.get(n, 0) + 1
    for p in walk:
        for n in (p["n"][0], p["n"][-1]):
            best = None if use[n] > 1 or shut(nodes[n]) else _nearest_line(p, nodes[n], walk, nodes)
            if best is None:
                continue
            _, r, k, pr = best
            m = min(r["n"][k:k + 2], key=lambda m: math.dist(nodes[m], pr))
            if math.dist(nodes[m], pr) < 0.5:                    # at the other line's own node: that one, not a second there
                p["n"] = [m if v == n else v for v in p["n"]]
                use[m] = 2
            else:
                nodes[n] = pr
                r["n"].insert(k + 1, n)
            use[n] = 2
            joined += 1
    return joined
