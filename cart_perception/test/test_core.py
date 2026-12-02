import math

from cart_perception import core


def test_two_legs_are_one_cluster_and_a_wall_is_structure():
    # a person (two legs 0.2 m apart) 2 m ahead, a 5 m wall 6 m ahead on the left
    pts = []
    for i, y in enumerate([0.12, 0.08, -0.08, -0.12]):
        pts.append((2.0, y, i))
    for k in range(40):
        pts.append((6.0, 1.0 + k * 0.12, 10 + k))
    clusters = core.segment(pts, gap=0.35)
    obs, structure = core.split_obstacles(clusters)
    assert len(obs) == 1 and abs(obs[0].x - 2.0) < 1e-6
    assert len(structure) == 1


def test_tracker_follows_a_walker_and_estimates_speed():
    tr = core.Tracker()
    out = []
    for k in range(20):
        t = k * 0.1
        out = tr.update([(1.0 + 1.2 * t, 0.5, 0.3)], t)
    assert len(out) == 1
    assert abs(out[0].vx - 1.2) < 0.15 and out[0].id == 1


def test_tof_geometry_and_classification():
    r0 = core.tof_expected_range(0.2, math.radians(30))
    assert abs(r0 - 0.4) < 1e-9
    assert core.classify_tof(0.40, r0) == "ok"
    assert core.classify_tof(0.40 + 2 * 0.03, r0) == "drop"     # 30 mm drop
    assert core.classify_tof(0.40 - 2 * 0.03, r0) == "rise"     # 30 mm step up
    assert core.classify_tof(math.inf, r0) == "drop"
    assert abs(core.tof_lookahead(0.2, math.radians(30), 0.292) - 0.638) < 0.01


def test_corridor_and_speed_scale():
    pts = [(3.0, 0.1), (1.5, 2.0)]                  # one ahead in the lane, one off to the side
    d = core.corridor_min_distance(pts, front_x=0.325, half_width=0.42)
    assert abs(d - 2.675) < 1e-9
    s = core.stopping_distance(1.0)
    assert 1.4 < s < 1.7
    assert core.speed_scale(0.5, s, 2 * s) == 0.0 and core.speed_scale(10, s, 2 * s) == 1.0


def test_projection_centres_an_object_straight_ahead():
    K = core.intrinsics(640, 360, math.radians(69))
    u0, v0, u1, v1 = core.project_box(5.0, 0.0, 0.5, (0.312, 0.0, 0.44), K)
    assert abs((u0 + u1) / 2 - 320) < 1e-6 and v0 < 180 < v1
