"""Inching by hand through a door and up to things (safety_monitor.py), on the made-up cart of hand_rig.py. SIMULATION ONLY."""
import math

import numpy as np
import pytest

from cart_perception import sweep3d
from hand_rig import hold, let_go
from test_silence import EDGE, FLAT, GROUND, PARAMS, Msg


# ================================================================ inching through a door
LIDAR_X, FRONT_X = PARAMS["safety_monitor"]["lidar_x"], PARAMS["safety_monitor"]["front_x"]


def doorway(width, ahead, off=0.0, person=None):
    """What the 2D LiDAR sees: a wall `ahead` metres in front of the cart's nose with an opening `width` wide, whose
    middle lies `off` metres to the left; `person` = (x ahead of the nose, y, radius) stands somewhere."""
    out = []
    for i in range(319):
        a = -math.radians(115) + i * math.radians(230) / 318
        r = 9.0
        if math.cos(a) > 1e-3:
            hit = (FRONT_X + ahead - LIDAR_X) / math.cos(a)
            if abs(hit * math.sin(a) - off) >= width / 2:
                r = hit
        if person:
            px, py, pr = FRONT_X + person[0] - LIDAR_X, person[1], person[2]
            along = px * math.cos(a) + py * math.sin(a)
            across = abs(-px * math.sin(a) + py * math.cos(a))
            if along > 0 and across <= pr:
                r = min(r, along - math.sqrt(pr * pr - across * across))
        out.append(r)
    return out


@pytest.mark.parametrize("width,off,through", [(0.80, 0.0, True), (0.80, 0.07, True), (0.80, 0.10, False),
                                               (0.90, 0.12, True), (0.90, 0.15, False), (0.60, 0.0, False)])
def test_inching_goes_through_a_door_the_outdoor_distances_stop_at(rig, width, off, through):
    let_go(rig)
    rig.cart.sensors["scan"] = doorway(width, 0.5, off)
    assert hold(rig, 3, enable=1, y=0.9) == (0.0, 0.0)          # walking pace, outdoor distances: stopped
    assert rig.sent["/perception/safety"][-1].data.split()[0] == "obstacle"
    let_go(rig)
    v = hold(rig, 3, inch=1, y=0.9)[0]
    assert v == pytest.approx(0.267, abs=0.01) if through else 0.0 < v < 0.06    # creeps up to a frame in its way
    rig.cart.sensors["scan"] = doorway(width, 0.2, off)
    rig.cart.run(2)
    assert rig.cart.told()[0] == (pytest.approx(0.267, abs=0.01) if through else 0.0)   # and stops 0.25 m before it


def test_inching_still_stops_for_a_person_a_drop_and_a_silent_sensor(rig):
    let_go(rig)
    assert hold(rig, 3, inch=1, y=0.9)[0] == pytest.approx(0.267, abs=0.01)
    rig.cart.sensors["scan"] = doorway(9.0, 8.0, person=(0.6, 0.0, 0.15))
    rig.cart.run(1)
    assert 0.0 < rig.cart.told()[0] < 0.1                       # creeping: someone 0.45 m ahead
    rig.cart.sensors["scan"] = doorway(9.0, 8.0, person=(0.38, 0.0, 0.15))
    rig.cart.run(1)
    assert rig.cart.told() == (0.0, 0.0)                        # stopped with 0.23 m left
    rig.cart.sensors["scan"] = doorway(9.0, 8.0, person=(0.6, 0.45, 0.15))
    rig.cart.run(2)
    assert 0.0 < rig.cart.told()[0] < 0.1                       # someone 3 cm beside the cart's side: still in its way
    rig.cart.sensors["scan"] = doorway(9.0, 8.0, person=(0.6, 0.50, 0.15))
    rig.cart.run(2)
    assert rig.cart.told()[0] > 0.2                             # 8 cm beside it: passed at 0.27 m/s. Outdoors: 15 cm
    rig.cart.run(1, left=EDGE)
    assert rig.cart.told() == (0.0, 0.0)                        # a stair or a dock edge
    rig.cart.run(3, left=FLAT)
    assert rig.cart.told()[0] > 0.2
    rig.cart.run(1, scan=None)
    assert rig.cart.told() == (0.0, 0.0)


def test_the_short_distances_end_with_the_inch_button_and_autonomy_never_has_them(rig):
    rig.auto = 0.3
    rig.cart.sensors["scan"] = doorway(0.80, 0.5)
    rig.publish("/drive/resume", Msg())
    rig.cart.run(3)
    assert rig.cart.told() == (0.0, 0.0) and rig.source == "autonomy"
    let_go(rig)
    assert hold(rig, 3, inch=1, y=0.9)[0] > 0.02
    hold(rig, 0.2, inch=0, enable=1)                            # the thumb slips from inch to the walking dead-man
    rig.cart.run(1)
    assert rig.cart.told() == (0.0, 0.0)


def test_the_3d_lidar_also_has_a_narrow_corridor(rig):
    posts = [[0.13 + 0.5, s * 0.40, z] for s in (-1, 1) for z in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6)]
    cloud = np.vstack([GROUND, np.array(posts)])
    wide = sweep3d.sweep_clearance(cloud, 0.13, 0.27, 0.15, body=(-0.505, 0.13, 0.27))
    near = sweep3d.sweep_clearance(cloud, 0.13, 0.27, 0.05, body=(-0.505, 0.13, 0.27))
    assert wide["clear_m"] == pytest.approx(0.5) and near["clear_m"] == math.inf
    let_go(rig)
    rig.cart.sensors["cloud"] = cloud
    assert hold(rig, 3, enable=1, y=0.9) == (0.0, 0.0)
    let_go(rig)
    assert hold(rig, 3, inch=1, y=0.9)[0] > 0.2


def test_a_command_between_the_two_3d_readings_does_not_stop_the_inching_cart(rig):
    """They are two topics: a command can arrive after one and before the other. A stop would last a second."""
    posts = [[0.13 + 0.2, s * 0.40, z] for s in (-1, 1) for z in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6)]
    let_go(rig)
    rig.cart.sensors["cloud"] = np.vstack([GROUND, np.array(posts)])
    for topic in ("/perception/clear_3d", "/perception/clear_3d_near"):
        rig.subs[topic].append(lambda m: rig.publish("/cmd_vel_in", rig.sent["/cmd_vel_in"][-1]))
    assert hold(rig, 3, inch=1, y=0.9)[0] > 0.2
    rig.subs["/perception/clear_3d_near"].clear()               # the narrow reading stops coming: the wide one counts
    rig.cart.run(1)
    assert rig.cart.told() == (0.0, 0.0)


def test_inching_keeps_the_turn_check_with_its_full_margin(rig):
    """Half through an 0.85 m door: straight on goes, the turn that swings the tail into the frame does not, straight on goes again."""
    frame = [(x, s * 0.425) for x in (-0.25, -0.2, -0.15, -0.1) for s in (-1, 1)]     # beside the cart, behind its axle

    def scan(points):
        out = [9.0] * 319
        for x, y in points:
            a = math.atan2(y, x - LIDAR_X)
            i = round((a + math.radians(115)) / math.radians(230) * 318)
            if 0 <= i < 319:
                out[i] = math.hypot(x - LIDAR_X, y)
        return out
    frame += [(x, s * 0.425) for x in (0.0, 0.05, 0.1, 0.15) for s in (-1, 1)]
    let_go(rig)
    rig.cart.sensors["scan"] = scan(frame)
    assert hold(rig, 2, inch=1, y=0.9)[0] > 0.2
    assert hold(rig, 0.5, y=0.0, x=0.9) == (0.0, 0.0)
    assert rig.sent["/perception/safety"][-1].data.split()[0] == "too-close-to-turn"
    assert hold(rig, 0.5, y=0.9, x=0.9) == (0.0, 0.0)           # a curve becomes a stop, not a straight line
    assert hold(rig, 0.5, y=0.9, x=0.0)[0] > 0.2


def test_the_status_names_the_distance_that_counts_while_inching(rig):
    """The log says "about X m ahead": beside a door frame that must not be the frame's distance."""
    let_go(rig)
    rig.cart.sensors["scan"] = doorway(0.80, 0.2, person=(0.38, 0.0, 0.15))
    assert hold(rig, 2, inch=1, y=0.9) == (0.0, 0.0)
    said = rig.sent["/perception/safety"][-1].data
    assert said.startswith("obstacle") and "clear_m=0.23" in said and "inch=on" in said
