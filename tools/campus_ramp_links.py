"""The route graph's links go up the curb ramps, not over the kerb beside them (used by gen_campus.py).

The walkway lines are the walks' middles; where two walks and two crossings meet at a corner, the real ramp stands on the corner,
a metre or two beside those middles. The first Unity run of round 6 (27 Dec 2026) had the cart stop at such a ledge, and the check
written after it found 42 more. The ground and its lines stay as they are; only the graph is led up the ramps.
"""

from __future__ import annotations

import collections
import math

import shapely
import shapely.ops

NEAR_M = 1.2                 # m: a node this close to a ramp means that ramp
KERB_M = 2.0                 # m: a kerb crossing this close to a ramp goes up it instead
CLEAR_M = 1.6                # m from the ramp where a bent link is back on its own line
WHEELS_M = 0.4               # m from the middle of the cart to a driven wheel (0.241, params/cart.yaml), going up askew and a little air
APRON_M, LANDING_M = 0.6, 0.4    # m before the ramp's foot and past its top where a link turns
SAMPLE_M = 0.1


def lead(edges, nodes, ramps, low):
    """`edges`: build_graph()'s (a, b, line, meta); `nodes`: their points; `low(x, y)`: is the ground nearer road level than the
    walks'? Returns (edges, nodes) with the nodes beside a ramp on its landing, as one, and every link that met the kerb beside
    a ramp led up it. `edges` and `nodes` themselves are not changed."""
    ramps = [r for r in ramps if not r.get("cut")]               # one askew to its walk is the walk's own already
    nodes, same, of = list(nodes), {}, {}
    for r in ramps:
        _gather(edges, nodes, r, same, of, low)
    out = []
    for a, b, line, meta in edges:
        line = _from(_from(line, of.get(a))[::-1], of.get(b))[::-1]
        loop, a, b = a == b, same.get(a, a), same.get(b, b)
        line = _bend([nodes[a], *line[1:-1], nodes[b]], ramps, low)
        length = sum(math.dist(p, q) for p, q in zip(line[:-1], line[1:]))
        if (loop or a != b) and length > 0.3:
            out.append((a, b, line, {**meta, "length_m": round(length, 2)}))
    best = {}
    for e in out:                                                # two links between the same two nodes, side by side: the shorter
        k = (min(e[:2]), max(e[:2]))
        if k not in best or e[3]["length_m"] < best[k][3]["length_m"] and e[3]["length_m"] > 0.5 * best[k][3]["length_m"]:
            best[k] = e
    return [e for e in out if best[min(e[:2]), max(e[:2])] is e], nodes


def _gather(edges, nodes, r, same, of, low):
    """The nodes beside ramp r become one, on its landing, if a link leaves them for the road or one of them stands on the slope."""
    links = _leaving(edges, same)
    here = [n for n in links if beside(r, nodes[n]) <= NEAR_M and place(r, nodes[n])[0] > -APRON_M]
    ends = [q for n in here for q in links[n] if beside(r, q) > NEAR_M]
    walks = [q for q in ends if not low(*q)]
    if not walks or len(walks) == len(ends) and min(beside(r, nodes[n]) for n in here) > WHEELS_M:
        return
    to = min(here)
    nodes[to] = min((up(r, c)[1] for c in lanes(r)), key=lambda t: sum(math.dist(t, q) for q in walks))
    for n in [*here, *(n for n, m in same.items() if m in here)]:
        same[n], of[n] = to, r
    for n, m in list(same.items()):
        same[n] = same.get(m, m)


def _leaving(edges, same):
    """{node: [where each of its links is 3 m on]}, with the nodes already made one counted as one."""
    links = collections.defaultdict(list)
    for a, b, line, _ in edges:
        for n, way in ((a, line), (b, line[::-1])):
            links[same.get(n, n)].append(_ahead(way, 3.0))
    return links


def _from(line, r):
    """The line whose first node was moved onto ramp r's landing: straight on to where it is clear of the ramp, then as it was."""
    if r is None:
        return line
    P, whole = _samples(line), shapely.LineString(line)
    k = _clear(r, P, 1, 1)
    if k == len(P) - 1:
        return [line[0], line[-1]]
    return [line[0], *map(list, shapely.ops.substring(whole, shapely.LineString(P[:k + 1]).length, whole.length).coords)]


def _ahead(line, metres):
    """The point `metres` along a line, or its end."""
    for a, b in zip(line[:-1], line[1:]):
        d = math.dist(a, b)
        if d >= metres:
            return [p + metres / d * (q - p) for p, q in zip(a, b)]
        metres -= d
    return line[-1]


def _bend(line, ramps, low):
    """The line with every stretch that meets the kerb beside a ramp led up that ramp."""
    P = _samples(line)
    side = [low(*q) for q in P]
    keep, ways = [True] * len(P), {}
    kerbs = [k for k in range(len(P) - 1) if side[k] != side[k + 1]]
    for k, back in zip(kerbs, [*kerbs[1:], None]):
        r = min(ramps, key=lambda r: beside(r, P[k]), default=None)
        if r is None or not keep[k] or beside(r, P[k]) > KERB_M or _rolls(P[max(0, k - 25):k + 26], r):
            continue
        if back and not side[k] and all(beside(r, q) <= CLEAR_M for q in P[k:back + 1]):      # over the slope and up again:
            a, b = _clear(r, P, k, -1), _clear(r, P, back + 1, 1)                             # round it, on its landing
            ways[a] = [min((up(r, c)[1] for c in lanes(r)), key=lambda t: math.dist(t, q)) for q in (P[a], P[b])]
        else:
            a, b = _clear(r, P, k, -1), _clear(r, P, k + 1, 1)
            ways[a] = [q for q in _lane(r, P[a], P[b], side[k]) if min(math.dist(q, line[0]), math.dist(q, line[-1])) > 0.3]
        keep[a + 1:b] = [False] * (b - a - 1)
    if not ways:
        return line
    out = []
    for i, q in enumerate(P):
        out += [q] * keep[i] + ways.get(i, [])
    return _plain(out)


def _lane(r, start, end, uphill):
    """Ramp r's lane that suits a link from `start` to `end` best, in the link's own direction."""
    foot, top = (start, end) if uphill else (end, start)
    way = min((up(r, c) for c in lanes(r)), key=lambda w: math.dist(w[0], foot) + 3 * math.dist(w[1], top))
    return way[::1 if uphill else -1]


def _samples(line):
    """Points every SAMPLE_M along a line, its own points among them."""
    out = []
    for a, b in zip(line[:-1], line[1:]):
        n = max(1, round(math.dist(a, b) / SAMPLE_M))
        out += [[p + i / n * (q - p) for p, q in zip(a, b)] for i in range(n)]
    return [*out, list(line[-1])]


def _plain(P):
    """The line without the points that lie on the straight way between their neighbours."""
    return [list(q) for q in shapely.LineString(P).simplify(0.02).coords]


def place(r, q):
    """(metres uphill from the ramp's foot, metres to the left of its middle)."""
    (bx, by), (ux, uy) = r["bottom"], r["uphill"]
    return (q[0] - bx) * ux + (q[1] - by) * uy, (q[1] - by) * ux - (q[0] - bx) * uy


def beside(r, q):
    """Metres from the point to the ramp, 0 on it."""
    along, across = place(r, q)
    return math.hypot(max(0.0, -along, along - r["length_m"]), max(0.0, abs(across) - r["width_m"] / 2))


def lanes(r):
    """How far left of the ramp's middle the cart may go up it, from side to side."""
    room = max(0.0, r["width_m"] / 2 - 0.5)
    return [room * i / 4 for i in range(-4, 5)]


def up(r, c):
    """[a point on the road before the ramp's foot, one on its landing], c metres left of its middle."""
    (bx, by), (ux, uy) = r["bottom"], r["uphill"]
    return [[bx + ux * a - uy * c, by + uy * a + ux * c] for a in (-APRON_M, r["length_m"] + LANDING_M)]


def _rolls(P, r):
    """Do both of the cart's wheels keep to the ramp from its foot to its top along these points?"""
    on = [c for a, c in (place(r, q) for q in P) if 0.0 <= a <= r["length_m"]]
    return bool(on) and max(map(abs, on)) <= r["width_m"] / 2 - WHEELS_M


def _clear(r, P, k, step):
    """The first point from k on that is clear of the ramp, at most 4 m away, or the line's end."""
    for _ in range(int(4.0 / SAMPLE_M)):
        if not 0 < k < len(P) - 1 or beside(r, P[k]) > CLEAR_M:
            break
        k += step
    return k
