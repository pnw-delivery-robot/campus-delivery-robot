# /// script
# dependencies = ["pyyaml", "ezdxf"]
# ///
"""The folded plastic boxes laid flat: the electronics lid and the four splash covers, each as one piece of 4 mm corrugated sheet with its fold lines.

A flat piece is the box's top with its four walls folded out. It is sliced from the same solids as the drawing, so it cannot drift from it. The left and right walls go
the full length; the front and rear ones are 2 x 4 mm narrower and stand between them. Seen from outside.

    cd cad && cad run src/flats.py            # sizes
Files are written by make_files.py: flat_<name>.dxf (layers CUT and FOLD) and the printable layouts layout_plastic_1.svg and _2.svg.
"""
import build123d as bd

import frame

T = frame.COVER_T


def boxes():
    """name -> solid of every folded box."""
    return {"electronics_cover": frame.cover(), **frame.splash_covers()}


def _wall(solid, origin, x_dir, normal):
    """The faces of a slice, in the slice's own flat coordinates."""
    plane = bd.Plane(origin=origin, x_dir=x_dir, z_dir=normal)
    return [plane.location.inverse() * f for f in bd.section(solid, section_by=plane).faces()]


def flat(solid):
    """(one flat face, [((x, y), (x, y)) fold lines]). Lower left corner of the whole piece at 0, 0; the cart's front is at the right, its left side at the top."""
    b = solid.bounding_box()
    w, d, h, c = b.size.X, b.size.Y, b.size.Z, b.center()
    top = [bd.Pos(h + w / 2, h + d / 2) * f for f in _wall(solid, (c.X, c.Y, b.max.Z - T / 2), (1, 0, 0), (0, 0, 1))]
    # each wall's slice: its own x runs along the fold, its own y away from the top's edge
    walls = []
    for y, sign in ((b.max.Y - T / 2, 1), (b.min.Y + T / 2, -1)):      # left, right
        for f in _wall(solid, (c.X, y, b.max.Z), (1, 0, 0), (0, sign, 0)):
            down = f.bounding_box().center().Y < 0
            g = f if down else f.mirror(bd.Plane.XZ)               # y = 0 at the fold, down the wall is negative
            walls.append(bd.Pos(h + w / 2, h + d if sign > 0 else h) * (g.mirror(bd.Plane.XZ) if sign > 0 else g))
    for x, sign in ((b.max.X - T / 2, 1), (b.min.X + T / 2, -1)):      # front, rear
        for f in _wall(solid, (x, c.Y, b.max.Z), (0, 1, 0), (sign, 0, 0)):
            g = f if f.bounding_box().center().Y < 0 else f.mirror(bd.Plane.XZ)
            g = (g & bd.make_face(bd.Rectangle(d - 2 * T, 2 * h).edges())).faces()
            # turn: along the fold becomes +y, down the wall becomes +x (front) or -x (rear)
            walls += [bd.Pos(h + w if sign > 0 else h, h + d / 2) * (bd.Rot(0, 0, 90) * (q if sign > 0 else q.mirror(bd.Plane.XZ))) for q in g]
    whole = bd.Sketch() + [f if f.normal_at().Z > 0 else -f for f in top + walls]          # all the same way up, or they do not join
    whole = whole.clean() if hasattr(whole, "clean") else whole
    faces = whole.faces()
    if len(faces) != 1:
        raise ValueError([(round(f.area), [round(v, 2) for v in (f.bounding_box().min.X, f.bounding_box().min.Y, f.bounding_box().max.X, f.bounding_box().max.Y)]) for f in faces])
    folds = [((h, h), (h + w, h)), ((h, h + d), (h + w, h + d)), ((h, h + T), (h, h + d - T)), ((h + w, h + T), (h + w, h + d - T))]
    return faces[0], folds


def outline(face):
    """[closed lists of points] of a flat face: its outline first, then every cut-out. Straight edges by their ends, round ones by points."""
    out = []
    for wire in [face.outer_wire(), *face.inner_wires()]:
        pts = []
        for e in wire.order_edges():
            n = 1 if e.geom_type == bd.GeomType.LINE else 24
            pts += [(p.X, p.Y) for p in (e.position_at(i / n) for i in range(n))]
        out.append(pts)
    return out


def write_dxf(solid, path):
    import ezdxf
    doc = ezdxf.new("R2010", units=4)
    doc.layers.add("CUT", color=7)
    doc.layers.add("FOLD", color=1)
    face, folds = flat(solid)
    for pts in outline(face):
        doc.modelspace().add_lwpolyline(pts, close=True, dxfattribs={"layer": "CUT"})
    for a, b in folds:
        doc.modelspace().add_line(a, b, dxfattribs={"layer": "FOLD"})
    doc.saveas(path)


if __name__ == "__main__":
    for name, solid in boxes().items():
        face, folds = flat(solid)
        s = face.bounding_box().size
        print(name, f"{s.X:.0f} x {s.Y:.0f} mm, {len(face.inner_wires())} holes, {face.area / 1e6:.4f} m2, {face.area * 0.75e-6 * 1000:.0f} g")
