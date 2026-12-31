"""The three circuit boards of the cart, drawn from params/components.yaml: a sheet of 1.6 mm with its holes, four stand-offs and the tall parts as plain blocks.

Sizes, holes and the places of the parts are read off Electrical's board files of 30 Dec 2026; the heights are typical ones. The boards are not reviewed, not
ordered and not built. In the cart a board's top edge (y = 0 in the board file) points left and its left edge to the rear.
"""
import build123d as bd

BOARDS = ("board_control", "board_brake", "radio_stop")
THICK = 1.6
SCREW_ROOM = 3.4         # hole for M3 in the board, and in the sheet under it


def hole_places(spec, at):
    """x, y in the cart of the board's holes. `spec` is the board's entry in params/components.yaml, `at` the middle of the board."""
    w, d, _ = spec["size"]
    return [(at[0] - w / 2 + u, at[1] + d / 2 - v) for u, v in spec["holes"]]


def shape(spec, at):
    """The board as one solid, standing on its stand-offs: its lowest point is `size` z / 2 under `at`."""
    (w, d, h), foot, low = spec["size"], spec["standoff"], bd.Align.MIN
    z = at[2] - h / 2
    s = bd.Pos(at[0], at[1], z + foot) * bd.Box(w, d, THICK, align=(bd.Align.CENTER, bd.Align.CENTER, low))
    for u0, v0, u1, v1, tall in spec["tall"].values():
        s += bd.Pos(at[0] - w / 2 + (u0 + u1) / 2, at[1] + d / 2 - (v0 + v1) / 2, z + foot + THICK) * bd.Box(u1 - u0, v1 - v0, tall, align=(bd.Align.CENTER, bd.Align.CENTER, low))
    for x, y in hole_places(spec, at):
        s += bd.Pos(x, y, z) * bd.Cylinder(3.0, foot, align=(bd.Align.CENTER, bd.Align.CENTER, low))
        s -= bd.Pos(x, y, z - 1) * bd.Cylinder(SCREW_ROOM / 2, foot + THICK + 2, align=(bd.Align.CENTER, bd.Align.CENTER, low))
    return s


def antenna_room(spec, at):
    """x0, x1, y0, y1, z0 of the room the radio board's antenna needs: over the antenna and `antenna_clear` round and in front of it."""
    (w, d, h), (u0, _, u1, v1, _), clear = spec["size"], spec["tall"]["antenna"], spec["antenna_clear"]
    x, y = at[0] - w / 2, at[1] + d / 2
    return x + u0 - clear, x + u1 + clear, y - v1, y + clear, at[2] - h / 2 + spec["standoff"]
