# /// script
# dependencies = ["pyyaml"]
# ///
"""The whole cart, assembled from params: body + rockers + bogies + six wheels.

cart_at() poses the suspension (rocker and bogie angles in degrees, positive = nose-down
rotation about +Y, the SDF joint convention) and the lid. The models below are the poses
reviewed in renders; checks.py sweeps the full range.
"""
import build123d as bd
from cad import model

from arms import bogie_left, bogie_right, rocker_left, rocker_right
from body import build_body
from lib import params
from wheel import wheel_left, wheel_right


def place_links(rocker_deg=(0.0, 0.0), bogie_deg=(0.0, 0.0)):
    """Every moving link, placed, as (label, shape) pairs. Angles are (left, right)."""
    p = params.load()
    s, d = p["suspension"], p["drivetrain"]
    r = params.mm(p["wheel"]["radius"])
    rp = (params.mm(s["rocker_pivot"]["x"]), params.mm(s["rocker_pivot"]["z"]))
    bp = (params.mm(s["bogie_pivot"]["x"]), params.mm(s["bogie_pivot"]["z"]))
    ay, wy = params.mm(s["arm_y"]), params.mm(d["track_width"] / 2)
    wx = {k: params.mm(v) for k, v in d["wheel_x"].items()}
    links = []
    for side, name, rocker, bogie, wheel, ra, ba in (
            (+1, "left", rocker_left, bogie_left, wheel_left, rocker_deg[0], bogie_deg[0]),
            (-1, "right", rocker_right, bogie_right, wheel_right, rocker_deg[1], bogie_deg[1])):
        to_rocker = bd.Pos(rp[0], side * ay, rp[1]) * bd.Rot(0, ra, 0)
        to_bogie = to_rocker * bd.Pos(bp[0] - rp[0], 0, bp[1] - rp[1]) * bd.Rot(0, ba, 0)
        links.append((f"rocker_{name}", to_rocker * rocker().shape))
        links.append((f"bogie_{name}", to_bogie * bogie().shape))
        dy = side * (wy - ay)
        links.append((f"wheel_front_{name}", to_rocker * bd.Pos(wx["front"] - rp[0], dy, r - rp[1]) * wheel().shape))
        for pos in ("middle", "rear"):
            links.append((f"wheel_{pos}_{name}",
                          to_bogie * bd.Pos(wx[pos] - bp[0], dy, r - bp[1]) * wheel().shape))
    return links


def cart_at(rocker_deg=(0.0, 0.0), bogie_deg=(0.0, 0.0), lid_open_deg=0.0):
    children = [build_body(lid_open_deg)]
    for label, shape in place_links(rocker_deg, bogie_deg):
        shape.label = label
        children.append(shape)
    return bd.Compound(children=children, label="cart")


@model
def cart():
    return cart_at()


@model
def cart_lid_open():
    return cart_at(lid_open_deg=68.0)


@model
def cart_on_a_bump():
    """Left front wheel lifted: the left rocker turns nose-up, the differential turns the right
    one the other way, and the left bogie stays level."""
    return cart_at(rocker_deg=(-8.0, 8.0))


if __name__ == "__main__":
    cart()
    cart_lid_open()
    cart_on_a_bump()
