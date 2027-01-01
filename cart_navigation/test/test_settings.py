"""Nav2's settings get the cart's own numbers, and allow neither reverse nor turning on the spot."""
import math
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import yaml

from cart_navigation.settings import POSITION_SWITCHES, UNSURE_FOR, for_the_cart

PACKAGE = Path(__file__).resolve().parents[1]
PARAMS = yaml.safe_load((PACKAGE.parent / "params/cart.yaml").read_text(encoding="utf-8"))
TREE = ElementTree.parse(PACKAGE / "config/nav2_cart_bt.xml").getroot()


def settings():
    return for_the_cart(yaml.safe_load((PACKAGE / "config/nav2_cart.yaml").read_text(encoding="utf-8")), PARAMS, "/somewhere/nav2_cart_bt.xml")


def test_speed_and_outline_come_from_the_params():
    s, foot = settings(), PARAMS["footprint"]
    assert s["controller_server"]["ros__parameters"]["FollowPath"]["vx_max"] == PARAMS["drivetrain"]["service_speed"]
    corners = yaml.safe_load(s["local_costmap"]["local_costmap"]["ros__parameters"]["footprint"])
    assert corners[0] == [foot["x_max"], foot["half_width"]] and corners[2] == [foot["x_min"], -foot["half_width"]]
    wide = yaml.safe_load(s["global_costmap"]["global_costmap"]["ros__parameters"]["footprint"])
    assert wide[0][1] > foot["half_width"] + .14


def test_nothing_looks_behind_the_cart_so_it_never_reverses_or_turns_on_the_spot():
    s = settings()
    follow = s["controller_server"]["ros__parameters"]["FollowPath"]
    assert follow["vx_min"] == 0.0 and follow["motion_model"] == "Ackermann" and follow["AckermannConstraints"]["min_turning_r"] >= .6
    assert s["behavior_server"]["ros__parameters"]["behavior_plugins"] == ["wait"]
    assert s["planner_server"]["ros__parameters"]["GridBased"]["motion_model_for_search"] == "DUBIN"
    assert not {"BackUp", "Spin", "DriveOnHeading"} & {node.tag for node in TREE.iter()}


def test_one_failed_look_for_a_way_does_not_stop_the_cart_but_the_last_way_must_be_fresh_free_and_end_at_the_goal():
    """Until 1 January one failed look dropped the way and the cart stood 4 s, 6 times a trip"""
    new, last = TREE.find(".//PipelineSequence/RateController/Fallback")
    assert [n.tag for n in new] == ["ComputePathToPose", "Script"] and new[1].get("code") == "path := new_path"
    assert new[0].get("path") == "{new_path}"                                                           # a failed look empties its own path, not the last one
    assert [n.tag for n in last] == ["Inverter", "GetPoseFromPath", "ArePosesNear", "TruncatePathLocal", "IsPathValid"]
    timer, end, near, cut, free = last[0][0], *last[1:]
    assert timer.tag == "PathExpiringTimer" and float(timer.get("seconds")) <= 2.0 and timer.get("path") == end.get("path") == cut.get("input_path") == "{path}"
    assert end.get("index") == "-1" and end.get("pose") == near.get("ref_pose") and near.get("target_pose") == "{goal}"            # else "arrived" at an old goal
    assert float(near.get("tolerance")) <= .1
    assert free.get("path") == cut.get("output_path") and float(cut.get("distance_forward")) >= 4.0
    first = TREE.find(".//RecoveryNode/Sequence")[0]
    assert first.tag == "ComputePathToPose" and first.get("path") == "{path}"                           # after a wait a new way has to be found before the cart drives


def test_what_nav2_asks_for_goes_through_the_mux():
    assert settings()["collision_monitor"]["ros__parameters"]["cmd_vel_out_topic"] == "cmd_vel_auto"


def test_faults_found_in_long_drives_stay_fixed():
    s = settings()
    assert s["global_costmap"]["global_costmap"]["ros__parameters"]["always_send_full_costmap"]        # else 1 start in 5 waited for a map sent once
    planned = s["planner_server"]["ros__parameters"]["GridBased"]["minimum_turning_radius"]
    assert planned > s["controller_server"]["ros__parameters"]["FollowPath"]["AckermannConstraints"]["min_turning_r"]        # room to steer in a U-turn


def test_the_controller_keeps_away_from_things_but_less_than_the_planner():
    s = settings()
    local, wide = (s[name][name]["ros__parameters"] for name in ("local_costmap", "global_costmap"))
    pad, half = local["footprint_padding"], PARAMS["footprint"]["half_width"]
    assert half + .08 < half + pad < yaml.safe_load(wide["footprint"])[0][1]                       # more would close gaps that the planner takes
    farthest = max(math.hypot(abs(x) + pad, abs(y) + pad) for x, y in yaml.safe_load(local["footprint"]))
    assert local["inflation_layer"]["inflation_radius"] > farthest                                  # else Nav2 misses contacts of a corner


def test_the_cart_keeps_its_place_as_jih_switched_it_on():
    """31 Dec 2026, "Switch 128 on". Off again is a decision about driving: docs/ideas/2026-12-30-position-parked-cars.md"""
    assert POSITION_SWITCHES == {"cars_out": True, "witnesses": True} and UNSURE_FOR == 90
