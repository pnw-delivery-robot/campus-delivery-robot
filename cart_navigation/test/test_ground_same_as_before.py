"""LocalGround was made quicker on 30 Dec. It must give what it gave before, to the last bit, over whole drives: what stops or turns the cart hangs on it.

`before` is the old way of following the ground (that one function; the rest of LocalGround did not change), kept as the yardstick: leave it as it is. What was added since is taken out for the comparison (`Flat`). If a rule in _follow_ground changes on purpose, this file goes.
Run it on the Raspberry Pi too before it drives: another processor may round differently. SIMULATION ONLY."""
import numpy as np
import pytest
from cart_perception.sweep3d import to_base
from fake_l2 import BODY, MOUNT, Scene

from cart_navigation import local_ground as lg
from cart_navigation.local_ground import CELL, MARK, NEAR, NX, NY, STEP, LocalGround

CART = (-0.5035, 0.2565, 0.277)                        # another outline, as params/cart.yaml had it on 30 Dec


def before(self, low, high, top, count):
    size = NX + 2 * NEAR, NY + 2 * NEAR
    g, sure, edge = np.zeros(size), np.zeros(size), np.zeros((NX, NY), bool)
    a, b = self.rings[0]
    sure[a + NEAR, b + NEAR] = 1.0
    around = [(da, db) for da in range(-NEAR, NEAR + 1) for db in range(-NEAR, NEAR + 1)]
    for a, b in self.rings[1:]:
        i, j = a + NEAR, b + NEAR
        weight, height, far = np.zeros(len(a)), np.zeros(len(a)), np.full(len(a), 9.0)
        for da, db in around:
            w = sure[i + da, j + db] / (da * da + db * db + .25)
            weight, height = weight + w, height + w * g[i + da, j + db]
            far = np.where(sure[i + da, j + db] > 0, np.minimum(far, np.hypot(da, db)), far)
        expected = height / np.maximum(weight, 1e-9)
        reach = self.slope * CELL * 1.6 * far + self.tolerance
        lo, hi, n = low[a, b], high[a, b], count[a, b]
        with np.errstate(invalid="ignore"):
            ground = (n >= 1) & (np.abs(lo - expected) <= reach)
            drop = (n >= 2) & (hi < expected - np.maximum(reach, STEP)) & (top[a, b] < expected - reach) & (hi - lo < .06)
            step = (n >= 3) & (lo > expected + np.maximum(reach, STEP)) & (lo < expected + .25) & (hi - lo < .04)
        edge[a, b] = drop | step
        g[i, j] = np.where(ground, lo, expected)
        sure[i, j] = np.where(ground, np.minimum(n, 4) / 4, np.where(weight > 0, np.minimum(.05, weight), 0.0))
    return g[NEAR:-NEAR, NEAR:-NEAR], edge


class Flat(LocalGround):
    """Without the rule of 31 December for a slope from under the wheels, which is there to give something else"""
    def _slopes(self, _):
        return None


class Before(Flat):
    _follow_ground = before


class SameTable(LocalGround):
    """The easy mistake: one table for the edges, used again every turn. The last three turns are then one and the same."""
    def _follow_ground(self, *cells):
        ground, edge = super()._follow_ground(*cells)
        self.table = getattr(self, "table", np.zeros_like(edge))
        self.table[:] = edge
        return ground, self.table


def turns(n, **scene):
    s = Scene(**scene)
    return [to_base(s.cloud(), MOUNT) for _ in range(n)]


def rough(seed):
    """Points everywhere, on the grid's border and past it, on ground that is nowhere quite a ramp; some are no numbers."""
    r = np.random.default_rng(seed)
    p = np.stack([r.uniform(-1.2, 6.3, 20000), r.uniform(-3.3, 3.3, 20000), np.zeros(20000)], 1)
    p[:, 2] = .03 * np.sin(3 * p[:, 0]) + .04 * np.cos(2 * p[:, 1]) + r.normal(0, .02, len(p))
    p[:6] = [[-.9, 0, 0], [6., 0, 0], [3, -3., 0], [3, 3., 0], [.15, .15, 0], [5.9999999, 2.9999999, 0]]
    p[r.random(len(p)) < .01] = np.nan
    return p


THINGS = {"boxes": [(2, 2.4, -.3, .3, 0, .5), (4, 4.5, 1, 2, 0, 1.2), (1.5, 1.56, -.9, -.84, 0, .05)], "posts": [(3, 1.2, .1, 0, 2), (1.2, -1, .03, 0, 1.1)]}
HOLE, FLAT, NOTHING = {"hole": (1.5, 2.5, -1, 1, .12)}, turns(5, seed=4), np.zeros((0, 3))
DRIVES = {
    "things": turns(6, **THINGS), "ramp": turns(6, ramp=(1.5, 3.5, .08)), "tilted lidar": turns(6, tilt=1.0, **THINGS), "snow": turns(6, snow=.025, seed=5, **THINGS),
    "a hole that comes and goes": [*FLAT, *turns(5, **HOLE), *FLAT, *turns(1, **HOLE), *FLAT],
    "empty clouds between": [q for p in turns(6, **HOLE) for q in (p, NOTHING)], "rough ground": [rough(k) for k in range(6)],
    "float32": [p.astype(np.float32) for p in turns(5, **THINGS)],
}


def differ(new, old, clouds):
    """In how many turns do the two not give the same bytes?"""
    return sum(new.run(p.copy()).tobytes() != old.run(p.copy()).tobytes() for p in clouds)


@pytest.mark.parametrize("body", [BODY, CART], ids=["the tests' cart", "the drawn cart"])
@pytest.mark.parametrize("drive", DRIVES)
def test_the_same_to_the_last_bit(drive, body):
    assert differ(Flat(body, MOUNT[:3]), Before(body, MOUNT[:3]), DRIVES[drive]) == 0


@pytest.mark.parametrize("drive", set(DRIVES) - {"rough ground"})
def test_the_rule_for_a_slope_under_the_wheels_changes_nothing_elsewhere(drive):
    assert differ(LocalGround(CART, MOUNT[:3]), Before(CART, MOUNT[:3]), DRIVES[drive]) == 0


def test_two_at_a_time_do_not_disturb_each_other():
    a, b, old_a, old_b = LocalGround(BODY, MOUNT[:3]), LocalGround(CART, MOUNT[:3]), Before(BODY, MOUNT[:3]), Before(CART, MOUNT[:3])
    for p, q in zip(DRIVES["a hole that comes and goes"], DRIVES["things"] * 4, strict=False):
        assert differ(a, old_a, [p]) == 0 and differ(b, old_b, [q]) == 0


def test_this_file_would_notice_a_table_used_again():
    drive = DRIVES["a hole that comes and goes"]
    assert differ(SameTable(BODY, MOUNT[:3]), Before(BODY, MOUNT[:3]), drive) > 0
    marked = [(LocalGround(BODY, MOUNT[:3]).run(p)[:, 2] == MARK).any() for p in drive]
    assert not any(marked)                             # one turn alone never makes a hole: it needs two of the three before


@pytest.mark.parametrize("body", [BODY, CART])
def test_no_ring_is_a_single_cell(body):
    """numpy adds one lonely column in another order than rows."""
    assert min(len(a) for a, _ in LocalGround(body, MOUNT[:3]).rings) > 1 and lg.WIDE == NY + 2 * NEAR
