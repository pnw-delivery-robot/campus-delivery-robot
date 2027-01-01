"""What the lidar layer must and must not call a thing. SIMULATION ONLY, no ROS."""
import numpy as np
import pytest
from cart_perception.sweep3d import to_base
from fake_l2 import BODY, MOUNT, Scene

from cart_navigation.local_ground import LocalGround
from cart_navigation.snow import SnowFilter

CART = (-0.5035, 0.2565, 0.277)                        # the drawn cart's outline
LANE = BODY[2] + 0.15
LEGS = [(1.3, y, .06, 0, .8) for y in (-.1, .1)]
CHAIR = {"posts": [(x, y, .015, 0, .45) for x in (1.3, 1.7) for y in (-.2, .2)], "boxes": [(1.28, 1.72, -.22, .22, .42, .46)]}


def seen(scene, turns=12, snow_filter=False, body=BODY):
    """in each turn after the first three: how near is the first thing in the cart's lane? inf: nothing"""
    ground, flakes, out = LocalGround(body, MOUNT[:3]), SnowFilter(MOUNT, BODY), []
    for _ in range(turns):
        p = scene.cloud()
        q = ground.run(to_base(flakes.run(p) if snow_filter else p, MOUNT))
        ahead = q[(q[:, 2] > .08) & (q[:, 0] > body[1]) & (q[:, 0] < 4.0) & (np.abs(q[:, 1]) < LANE), 0]
        out.append(ahead.min() - body[1] if len(ahead) else np.inf)
    return np.array(out[3:])


@pytest.mark.parametrize("scene", [{}, {"ramp": (1.5, 4.0, 1 / 12)}, {"ramp": (1.5, 4.0, -1 / 12)}, {"tilt": 1.0}, {"tilt": -1.0}],
                         ids=["flat", "ramp up", "ramp down", "lidar 1 degree low", "lidar 1 degree high"])
def test_ground_is_not_a_thing(scene):
    assert np.isinf(seen(Scene(**scene))).all()


@pytest.mark.parametrize("slope", [-.119, -.10, .10, .119])
def test_a_slope_that_begins_under_the_wheels_is_not_a_step(slope):
    """The exam's trip 8532 of 31 December: the drive wheels at the foot of a ramp, the casters still on it, the lidar 1.2 degrees low. Level ground 0.5 m ahead was a
    step of 5 cm, Nav2 found no way 39 times in a row and the cart stood for good, with nothing there"""
    assert np.isinf(seen(Scene(ramp=(0.0, 8.0, slope)), body=CART)).all()


@pytest.mark.parametrize("top", [0.0, .35], ids=["under the wheels", "under the nose"])
@pytest.mark.parametrize("things", [[], [(1., 1.25, .6, 1.1, -1, .9), (1., 1.25, -1.1, -.6, -1, .9)]], ids=["nothing else there", "behind two boxes"])
def test_level_ground_past_the_top_of_a_ramp_is_not_a_drop_beside_the_lane_either(things, top):
    """The exam's trip 8507 of 31 December: the casters still on the ramp, so level ground falls away from the plane of the wheels. 1 to 2 m beside the lane, where the
    walk bends, it was a drop: 2 to 17 marks in each turn until 1 January. With the ramp's end under the nose no straight slope begins under the wheels"""
    scene, ground = Scene(ramp=(top, 8.0, -1 / 12), boxes=things), LocalGround(CART, MOUNT[:3])
    for turn in range(12):
        q = ground.run(to_base(scene.cloud(), MOUNT))
        x, y = q[q[:, 2] > .08, :2].T
        box = (np.abs(x - 1.125) < .425) & (np.abs(np.abs(y) - .85) < .55)
        assert turn < 3 or not ((x > 1.0) & (x < 5.6) & (np.abs(y) < 2.0) & ~box).any()


def test_a_drop_of_4_cm_on_a_slope_and_what_lies_behind_a_low_box_keep_their_marks():
    """earlier versions of that repair took them for the slope: 2 cm over its plane before the drop and 2 cm under it after, and the drop behind a box of 4 cm"""
    random, ground, drop = np.random.default_rng(0), LocalGround(CART, MOUNT[:3]), []
    for _ in range(8):
        x, y = random.uniform(.3, 6, 9000), random.uniform(-3, 3, 9000)
        z = -.1 * x + np.where(x < 2.2, .02 * np.clip((x - .9) / .5, 0, 1), -.02) + random.normal(0, .004, 9000)
        q = ground.run(np.stack([x, y, z], 1))
        drop.append(((q[:, 2] > .08) & (np.abs(q[:, 0] - 2.2) < .35) & (np.abs(q[:, 1]) < .43)).sum())
    scene, ground, box = Scene(tilt=-5.5, boxes=[(2.9, 3.7, -.46, .7, 0, .038)]), LocalGround(CART, MOUNT[:3]), []
    for _ in range(12):
        q = ground.run(to_base(scene.cloud(), MOUNT))
        box.append(((q[:, 2] > .08) & (np.abs(q[:, 0] - 3.9) < .3) & (np.abs(q[:, 1]) < .43)).sum())
    assert min(drop[3:]) >= 6 and min(box[3:]) >= 6


def test_a_step_up_on_one_side_and_a_step_down_on_the_other_do_not_pass_for_a_plane_that_leans():
    random, ground, turns = np.random.default_rng(0), LocalGround(CART, MOUNT[:3]), 0
    for turn in range(12):
        x, y = random.uniform(.3, 6, 9000), random.uniform(-3, 3, 9000)
        side = np.clip((np.abs(y) - .3) / .417, 0, 1) * .01 - .043 * (np.abs(y) > .717)
        q = ground.run(np.stack([x, y, .117 * x - .02 * y + np.sign(y) * side + random.normal(0, .004, 9000)], 1))
        turns += turn >= 3 and ((q[:, 2] > .08) & (q[:, 0] < 3) & (np.abs(q[:, 1] + .72) < .25)).any()
    assert turns >= 7                                  # as many as before the plane was told beside the lane too; without the look sideways 4


@pytest.mark.parametrize("scene", [{"boxes": [(x, 4, -2, 2, 0, .07)]} for x in (.32, .40, .50)] + [{"hole": (x, 4, -2, 2, .07)} for x in (.32, .40, .50)] +
                         [{"ramp": (0.0, 8.0, .10), "boxes": [(.6, .75, -.2, .2, 0, .20)]}, {"ramp": (0.0, 8.0, .10), "hole": (.4, 4, 0, 2, .08)}] +
                         [{"boxes": [(x, x + .025, -2, 2, 0, .12 * np.sin(np.pi * (x - .107) / 2)) for x in np.arange(.257, 2.1, .025)]}],
                         ids=["step up at 32 cm", "at 40 cm", "at 50 cm", "step down at 32 cm", "at 40 cm", "at 50 cm", "box on a slope", "a slope with its left half missing", "a rounded hump"])
def test_a_real_step_right_before_the_bumper_is_still_seen(scene):
    """the last three are what earlier versions of that repair lost"""
    assert (seen(Scene(**scene), body=CART) < .6).all()


def test_a_box_of_4_cm_on_such_a_slope_keeps_its_points():
    """lost two thirds of them in an earlier version, which measured the box from its own cell"""
    scene, ground, n = Scene(ramp=(0.0, 8.0, .119), boxes=[(.5, .62, -.2, 0, 0, .107)]), LocalGround(CART, MOUNT[:3]), []
    for _ in range(12):
        q = ground.run(to_base(scene.cloud(), MOUNT))
        n.append(((q[:, 2] > .08) & (np.abs(q[:, 0] - .575) < .125) & (np.abs(q[:, 1] + .1) < .15)).sum())
    assert min(n[3:]) >= 25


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
