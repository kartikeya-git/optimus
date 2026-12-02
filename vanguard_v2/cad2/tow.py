"""
Trailer and winged mode.  The trailer is the clean, unpocketed body of cad/trailer2.py with
  - its upper body lowered so it sits in proportion to the cab, as in the drawing
  - a new coupling pipe that clicks a ball into a socket on the cab, and a kingpin in the fifth wheel
Winged: each side's front wall rides behind its wing and the rear wall folds flat behind the front one, so nothing
extra stands beside the legs.
"""
import contextlib
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
from build123d import Location, Sphere, scale  # noqa: E402

import body  # noqa: E402
import rig  # noqa: E402
import trailer2 as old  # noqa: E402
from truckform import box, cyl  # noqa: E402

Z0, KZ = 104.0, 0.60                       # everything above Z0 is lowered by this factor
CANNON_DROP = (249.0 - Z0) * (1 - KZ)
PIPE_Z, CUP_Y = 128.0, 215.0               # coupling height, and the ball centre behind the cab
FIFTH_Y, FIFTH_TOP = 321.5, 120.0


def lower(part):
    """Squash the part of a piece above Z0; anything wholly below stays as it is."""
    bb = part.bounding_box()
    if bb.max.Z <= Z0 + 0.5:
        return part
    return scale(part, by=(1.0, 1.0, KZ), about=(0, 0, Z0))


def cab_socket():
    """The socket that goes on the cab's back wall (added to the cab piece)."""
    cup = cyl((0.0, CUP_Y - 1.0, PIPE_Z), (0, 1, 0), 9.0, 12.0, 1.2) - Sphere(6.2).moved(Location((0, CUP_Y, PIPE_Z))) \
        - cyl((0.0, CUP_Y + 5.0, PIPE_Z), (0, 1, 0), 5.3, 8.0, 0)
    for k in range(3):                                    # three slits so the lips spring over the ball
        slit = box(-0.6, 0.6, CUP_Y - 3.0, CUP_Y + 8.0, PIPE_Z, PIPE_Z + 12.0, 0)
        cup = cup - slit.moved(rig.location(rig.R((0, 1, 0), 120.0 * k, (0, CUP_Y, PIPE_Z))))
    out = [("drawbar_socket", "G", cup),
           ("drawbar_neck", "K", cyl((0.0, (196.0 + CUP_Y - 6.0) / 2, PIPE_Z), (0, 1, 0), 7.5, CUP_Y - 6.0 - 196.0, 0.6)),
           ("drawbar_plate", "K", box(-15.0, 15.0, 196.0, 203.0, PIPE_Z - 11.0, PIPE_Z + 11.0, 1.6))]
    for k, (x, z) in enumerate(((-11.0, -7.0), (11.0, -7.0), (-11.0, 7.0), (11.0, 7.0))):
        out.append((f"drawbar_bolt{k}", "G", cyl((x, 203.6, PIPE_Z + z), (0, 1, 0), 1.7, 2.0, 0.4)))
    return out


def coupling(front_y):
    """Ball, pipe and kingpin on the trailer.  front_y = the trailer face the pipe runs into."""
    out = [("tr_pipe_ball", "G", Sphere(6.0).moved(Location((0, CUP_Y, PIPE_Z)))),
           ("tr_pipe_neck", "K", cyl((0.0, CUP_Y + 7.5, PIPE_Z), (0, 1, 0), 4.2, 9.0, 0.0))]
    y0, y1 = CUP_Y + 11.0, front_y + 8.0
    out.append(("tr_pipe", "G", cyl((0.0, (y0 + y1) / 2, PIPE_Z), (0, 1, 0), 10.5, y1 - y0, 1.6)))
    for i, (f, r, w) in enumerate(((0.06, 13.0, 5.0), (0.24, 12.0, 3.0), (0.72, 13.6, 7.0))):
        y = y0 + (y1 - y0) * f
        out.append((f"tr_pipe_collar{i}", "G" if i < 2 else "A", cyl((0.0, y, PIPE_Z), (0, 1, 0), r, w, 1.2)))
    for s, tag in ((1, "R"), (-1, "L")):
        out.append((f"tr_pipe_line_{tag}", "K", cyl((s * 8.6, (y0 + y1) / 2, PIPE_Z - 8.6), (0, 1, 0), 1.9, y1 - y0, 0.3)))
    out.append(("tr_pipe_root", "K", box(-14.0, 14.0, front_y - 2.0, front_y + 16.0, PIPE_Z - 13.0, PIPE_Z + 13.0, 3.0)))
    out.append(("tr_kingpin", "G", cyl((0.0, FIFTH_Y, FIFTH_TOP - 1.0), (0, 0, 1), 3.9, 14.0, 0.0)))
    out.append(("tr_kingflange", "G", cyl((0.0, FIFTH_Y, FIFTH_TOP + 3.4), (0, 0, 1), 6.4, 3.2, 0.6)))
    return out


def modules():
    """[(name, colour, part in trailer = truck coordinates, module)] - the driving trailer."""
    out = []
    for name, colour, part, module in old.modules():
        if name.startswith(("tr_pipe", "tr_king")) or name == "tframe_cross":
            continue                                           # (tframe_cross's front half touched nothing)
        if name in ("tframe_rear_lampL", "tframe_rear_lampredL"):
            module = "pod_L"                                   # the old code filed the left tail lamps on the right
        if module.startswith("cannon"):
            part = part.moved(Location((0, 0, -CANNON_DROP)))
        elif not module.startswith("bogie") and not name.startswith(("tr_leg", "tr_axle", "tr_tyre", "tr_rim", "tr_cap")):
            part = lower(part)
        out.append((name, colour, part, module))
    # where the front of the body is, at pipe height, near the centre line
    faces = []
    for name, colour, part, module in out:
        b = part.bounding_box()
        if b.min.X < 12 and b.max.X > -12 and b.min.Z < PIPE_Z < b.max.Z and b.min.Y > CUP_Y + 20:
            faces.append(b.min.Y)
    front = min(faces) if faces else 300.0
    out += [(n, c, p, "tail" if n.startswith("tr_king") else "pipe") for n, c, p in coupling(front)]
    return out


# ------------------------------------------------------------------------------------------------ winged
SPLIT_Y = old.SPLIT_Y
FOLD_X, STACK = 84.0, 44.0                  # rear wall folds about a hinge here, then sits this far behind the front wall
ROOF_LAYER, GEAR_LAYER = 36.0, 70.0
PIPE_AT = np.array((0.0, 176.0, 196.0))
WALL_SHIFT = 4.0


def winged_matrices(mods):
    pod = old.pod_motion()
    flip = np.diag((-1.0, 1.0, 1.0, 1.0))
    mirrored = lambda m: flip @ m @ flip                                                    # noqa: E731
    wall = pod @ rig.T(-old.wing_back_x(mods), WALL_SHIFT, 0.0)
    fold = rig.T(-STACK, 0.0, 0.0) @ rig.R((0, 0, 1), 180.0, (FOLD_X, SPLIT_Y, 0.0))
    roof_axis, roof_at = old.ROOF_HINGE[0], (old.ROOF_HINGE[1][0], 0.0, Z0 + (old.ROOF_HINGE[1][2] - Z0) * KZ)
    roof = rig.T(-ROOF_LAYER, 0.0, 0.0) @ rig.R(roof_axis, -90.0, roof_at)
    gear = rig.T(-GEAR_LAYER, 0.0, 0.0) @ rig.R(old.BOGIE_HINGE[0], -180.0, old.BOGIE_HINGE[1])
    spine = old.spine_motion()
    out = {"core": old.core_motion(), "spine": spine, "hatch": old.hatch_motion(mods)}
    # the coupling pipe stands upright as a spine strut on the back of the hatch
    mid = np.array((0.0, 255.0, PIPE_Z))
    out["pipe"] = rig.T(*(PIPE_AT - mid)) @ rig.R((1, 0, 0), -90.0, mid)
    for side in "RL":
        put = (lambda m: m) if side == "R" else mirrored
        out[f"shellF_{side}"] = put(wall)
        out[f"roofF_{side}"] = put(wall @ roof)
        out[f"shellR_{side}"] = put(wall @ fold)
        turned = rig.R((0, 0, 1), 180.0, (FOLD_X, SPLIT_Y, 0.0))
        out[f"roofR_{side}"] = put(wall @ rig.T(-STACK - ROOF_LAYER, 0.0, 0.0) @ turned @ rig.R(roof_axis, -90.0, roof_at))
        out[f"bogie_{side}"] = put(wall @ rig.T(-GEAR_LAYER, 0.0, 0.0) @ turned @ rig.R(old.BOGIE_HINGE[0], -180.0, old.BOGIE_HINGE[1]))
    return out


def winged_items(mods):
    """Every trailer part moved to the standing robot -> [(name, colour, part, module)]."""
    halves = old.halves(mods)
    mats = winged_matrices(halves)
    return flat_feet(dock_loose(old.winged_items(mods, mats)))


def flat_feet(items):
    """Anything reaching below the floor is cut flat there, so the wing tips rest on the table."""
    out, cut = [], 0
    below = box(-900.0, 900.0, -300.0, 900.0, -200.0, 0.0, 0)
    for n, c, p, m in items:
        if p.bounding_box().min.Z < -0.05:
            left = p - below
            sols = [q for q in left.solids() if q.volume > 3.0] if left is not None else []
            cut += 1
            if not sols:
                continue
            p = sols[0] if len(sols) == 1 else __import__("build123d").Compound(children=sols)
        out.append((n, c, p, m))
    print(f"  {cut} winged parts trimmed flat at the floor")
    return out


# the old floor coupler would hang in mid air behind the legs: it clips under the hatch instead
STOWED = ("tframe_beam__F", "tframe_coupler", "tr_kingpin", "tr_kingflange")


def dock_loose(items):
    """Slide the hatch box, and then the old floor coupler, along the shortest line until each one is seated."""
    from build123d import Compound, Vector

    def seat(items, pick, hosts, into=0.6):
        movers = [i for i, it in enumerate(items) if pick(it)]
        if not movers:
            return items
        a = Compound(children=[items[i][2].moved(Location()) for i in movers])
        b = Compound(children=[it[2].moved(Location()) for it in items if hosts(it)])
        dist, pa, pb = a.distance_to_with_closest_points(b)
        if dist < 0.1:
            return items
        step = (pb - pa).normalized() * (dist + into)
        for i in movers:
            n, c, p, m = items[i]
            items[i] = (n, c, p.moved(Location((step.X, step.Y, step.Z))), m)
        print(f"  seated {len(movers)} parts: moved {dist + into:.1f} mm")
        return items

    items = list(items)
    items = seat(items, lambda it: it[3] == "hatch", lambda it: it[3] in ("core", "cannon_R", "cannon_L"))
    items = seat(items, lambda it: it[0].startswith(STOWED), lambda it: it[3] == "hatch")
    return items


def save(items, dst, tag):
    import json
    from build123d import export_brep
    d = Path(dst) / tag
    d.mkdir(parents=True, exist_ok=True)
    meta = []
    for i, (name, colour, part, module) in enumerate(items):
        export_brep(part, str(d / f"{i}.brep"))
        meta.append((name, colour, module))
    (d / "items.json").write_text(json.dumps(meta), encoding="utf-8")


def load(src, tag):
    import json
    from build123d import import_brep
    d = Path(src) / tag
    return [(n, c, import_brep(str(d / f"{i}.brep")), m)
            for i, (n, c, m) in enumerate(json.loads((d / "items.json").read_text(encoding="utf-8")))]
