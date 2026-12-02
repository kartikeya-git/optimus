"""Fine surface detail added to flat armour faces: an inset panel line that follows the face outline, plus rivets."""
from build123d import Cylinder, GeomType, Location, Plane, Vector, extrude


def detail(part, min_area=220.0, inset=2.0, width=0.55, depth=0.5, rivet_r=0.8, max_faces=14):
    """Returns (engraved part, [rivet solids]).  Faces that OCC cannot offset are left plain."""
    faces = sorted((f for f in part.faces() if f.geom_type == GeomType.PLANE and f.area >= min_area), key=lambda f: -f.area)
    out, rivets = part, []
    for face in faces[:max_faces]:
        try:
            normal = face.normal_at(face.center())
            outer = face.outer_wire()
            a = outer.offset_2d(-inset)
            b = outer.offset_2d(-inset - width)
            from build123d import make_face
            ring = make_face(a) - make_face(b)
            cut = extrude(ring, amount=depth, dir=-normal) + extrude(ring, amount=0.2, dir=normal)
            new = out - cut
            if not new.is_valid or not new.solids() or new.volume < out.volume * 0.9:
                continue
            out = new
            verts = make_face(outer.offset_2d(-inset - width - 2.2)).vertices()
            pts = sorted((Vector(v.X, v.Y, v.Z) for v in verts), key=lambda p: -(p - face.center()).length)
            chosen = []
            for p in pts:
                if all((p - q).length > 9.0 for q in chosen):
                    chosen.append(p)
                if len(chosen) == 4:
                    break
            for p in chosen:
                plane = Plane(origin=p - normal * 0.15, z_dir=normal)
                rivets.append(Cylinder(rivet_r, 0.9).moved(plane.location))
        except Exception:                                    # noqa: BLE001 - OCC offset failures are expected
            continue
    return out, rivets
