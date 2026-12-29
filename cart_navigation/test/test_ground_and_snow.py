"""What the lidar layer must and must not call a thing. SIMULATION ONLY, no ROS."""
import numpy as np
import pytest
from cart_perception.sweep3d import to_base
from fake_l2 import BODY, MOUNT, Scene

from cart_navigation.local_ground import LocalGround
from cart_navigation.snow import SnowFilter

LANE = BODY[2] + 0.15
LEGS = [(1.3, y, .06, 0, .8) for y in (-.1, .1)]
CHAIR = {"posts": [(x, y, .015, 0, .45) for x in (1.3, 1.7) for y in (-.2, .2)], "boxes": [(1.28, 1.72, -.22, .22, .42, .46)]}


def seen(scene, turns=12, snow_filter=False):
    """in each turn after the first three: how near is the first thing in the cart's lane? inf: nothing"""
    ground, flakes, out = LocalGround(BODY, MOUNT[:3]), SnowFilter(MOUNT, BODY), []
    for _ in range(turns):
        p = scene.cloud()
        q = ground.run(to_base(flakes.run(p) if snow_filter else p, MOUNT))
        ahead = q[(q[:, 2] > .08) & (q[:, 0] > BODY[1]) & (q[:, 0] < 4.0) & (np.abs(q[:, 1]) < LANE), 0]
        out.append(ahead.min() - BODY[1] if len(ahead) else np.inf)
    return np.array(out[3:])


@pytest.mark.parametrize("scene", [{}, {"ramp": (1.5, 4.0, 1 / 12)}, {"ramp": (1.5, 4.0, -1 / 12)}, {"tilt": 1.0}, {"tilt": -1.0}],
                         ids=["flat", "ramp up", "ramp down", "lidar 1 degree low", "lidar 1 degree high"])
def test_ground_is_not_a_thing(scene):
    assert np.isinf(seen(Scene(**scene))).all()


@pytest.mark.parametrize("scene", [{"posts": LEGS}, CHAIR, {"boxes": [(1.2, 1.35, -.5, .5, 0, .12)]}, {"boxes": [(1.2, 3, -2, 2, 0, .07)]},
                                   {"hole": (1.2, 1.9, -.6, .6, .15)}, {"hole": (1.2, 3.5, -2, 2, .07)}],
                         ids=["legs", "chair", "wheel stop", "7 cm step up", "hole", "7 cm step down"])
@pytest.mark.parametrize("snow", [0.0, .008])
def test_things_steps_and_holes_are_seen(scene, snow):
    assert (seen(Scene(**scene, snow=snow), snow_filter=True) < 1.6).all()


@pytest.mark.parametrize("snow", [.008, .025])
def test_falling_snow_is_not_a_thing(snow):
    assert np.isinf(seen(Scene(snow=snow, seed=1), 25, snow_filter=True)).mean() > .95


@pytest.mark.parametrize("scene", [{"posts": LEGS}, {"posts": [(1.3, .2, .015, 0, 1.2)]}, {"boxes": [(1.2, 1.3, -.05, .05, 0, .12)]}],
                         ids=["legs", "3 cm pole", "10 cm box"])
def test_the_snow_filter_leaves_a_thing_in_every_cloud_after_the_first(scene):
    s, flakes = Scene(**scene, seed=2), SnowFilter(MOUNT, BODY)
    for turn in range(10):
        q = to_base(flakes.run(s.cloud()), MOUNT)
        left = ((q[:, 2] > .08) & (np.abs(q[:, 0] - 1.27) < .2) & (np.abs(q[:, 1]) < LANE)).sum()
        assert left >= 3 or turn == 0


def test_an_empty_cloud_is_no_error():
    assert len(SnowFilter(MOUNT, BODY).run(np.zeros((0, 3)))) == 0
    assert len(LocalGround(BODY, MOUNT[:3]).run(np.zeros((0, 3)))) == 0
