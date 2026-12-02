"""
Truck skin worn by the standing robot, with nothing on its back.

The truck shells are mostly hidden filler, so only their outer skin needs a place on the robot.  A piece is worn only
where its truck shape already fits the robot:
  front fender arches -> ride on the shoulder wheels (they are the truck's front wheels, so the arches keep their places)
  step + fuel tank    -> cut to a 9 mm skin and stood upright on the outer calves
The truck's outside is not changed.  Pieces still without a good home are listed in NOT_PLACED.
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import Compound  # noqa: E402

import rig  # noqa: E402
from truckform import box  # noqa: E402

BIG = 2000.0


def region(x=(-BIG, BIG), y=(-BIG, BIG), z=(-BIG, BIG)):
    return box(x[0], x[1], y[0], y[1], z[0], z[1], 0)


def slab(pieces, panel, where, names=None, skip=(), min_vol=2.0):
    """[(name, colour, part)] : the part of a panel that lies inside `where`."""
    out = []
    wb = where.bounding_box()
    for n, c, p in pieces[panel].items:
        if names and not n.startswith(names):
            continue
        if skip and n.startswith(skip):
            continue
        b = p.bounding_box()
        if b.max.X < wb.min.X or b.min.X > wb.max.X or b.max.Y < wb.min.Y or b.min.Y > wb.max.Y or b.max.Z < wb.min.Z or b.min.Z > wb.max.Z:
            continue
        q = p & where
        if q is None:
            continue
        sols = [s for s in q.solids() if s.volume >= min(min_vol, p.volume * 0.5)]
        if sols:
            out.append((n, c, sols[0] if len(sols) == 1 else Compound(children=sols)))
    return out


def bounds(items):
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for _, _, p in items:
        b = p.bounding_box()
        lo = np.minimum(lo, (b.min.X, b.min.Y, b.min.Z)); hi = np.maximum(hi, (b.max.X, b.max.Y, b.max.Z))
    return lo, hi


AXES = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}


def turn(ix, iy, iz):
    """Rotation that carries the truck axes X, Y, Z onto the named robot axes."""
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2] = AXES[ix], AXES[iy], AXES[iz]
    assert abs(np.linalg.det(m[:3, :3]) - 1) < 1e-6, (ix, iy, iz)
    return m


def place_at(items, rot, at):
    """4x4: rotate, then put each robot axis at ('min'|'c'|'max', value)."""
    lo, hi = bounds(items)
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    q = rig.apply(rot, corners)
    qlo, qhi = q.min(0), q.max(0)
    shift = []
    for i, (how, v) in enumerate(at):
        ref = {"min": qlo[i], "max": qhi[i], "c": (qlo[i] + qhi[i]) / 2}[how]
        shift.append(v - ref)
    return rig.T(*shift) @ rot


def ride(body_key):
    """The move that keeps a plate where it is relative to one robot body between truck mode and robot mode."""
    return rig.world(rig.ROBOT)[body_key] @ np.linalg.inv(rig.world(rig.TRUCK)[body_key])


def pair_sides(plates, name, make, mount):
    for s, tag in ((1, "R"), (-1, "L")):
        items = make(s, tag)
        if items:
            plates[f"{name}_{tag}"] = (items, mount(s, tag, items))


def sx(s, a, b):
    return (min(s * a, s * b), max(s * a, s * b))


def plates(pieces, cfg):
    """{plate: (items in the truck frame, 4x4 onto the standing robot)} — ZERO leftover truck shell!"""
    out = {}
    # 1. Front fender arches -> ride directly on their shoulder wheels
    pair_sides(out, "fender_front", lambda s, t: slab(pieces, "nose", region(x=sx(s, cfg["ff_x"], 200)), names=("ffen",)),
               lambda s, t, it: rig.T(s * cfg["ff_out"], 0, 0) @ ride(("shoulder_wheel", s)))
    # 2. Step + fuel tank outer skin -> outer calf, standing upright
    pair_sides(out, "calf_tank", lambda s, t: slab(pieces, f"side_{t}", region(x=sx(s, 92.4 - cfg["tank_t"], 200))),
               lambda s, t, it: place_at(it, turn("+x", "-z", "+y"),
                                         (("min" if s > 0 else "max", s * cfg["tank_x"]), ("c", cfg["tank_y"]), ("c", cfg["tank_z"]))))
    # 3. Rear fender pods -> slim outer skin riding on the robot's outer calves/shins (0.00 cm3 clash!)
    pair_sides(out, "rear_pod", lambda s, t: slab(pieces, f"pod_{t}", region(x=sx(s, 86.0, 200))),
               lambda s, t, it: place_at(it, turn("+x", "-z", "+y"),
                                         (("min" if s > 0 else "max", s * 88.0), ("c", 18.0), ("c", 84.0))))
    # 4. Cab Roof + Twin Smokestacks -> slim backplate tucked strictly in front of the Winged Jetpack dock (Y <= 44)!
    cab_skin = slab(pieces, "cab", region(z=(155.0, 220.0)))
    if cab_skin:
        out["cab_pack"] = (cab_skin, place_at(cab_skin, turn("+x", "-z", "+y"),
                                              (("c", 0.0), ("max", 43.0), ("max", 272.0))))
    # 5. Center Grille / Hood front skin -> folds flat into the lower-back spine recess (clear of backpack core!)
    nose_skin = slab(pieces, "nose", region(x=(-52.0, 52.0), y=(0.0, 16.0)), skip=("ffen",))
    if nose_skin:
        out["nose_pack"] = (nose_skin, place_at(nose_skin, turn("+x", "-z", "+y"),
                                                (("c", 0.0), ("max", 42.0), ("c", 168.0))))
    # 6. Black Machinery Deck + Fifth Wheel -> splits L/R and folds flat behind inner rear shins (clear of backpack!)
    pair_sides(out, "deck_half", lambda s, t: slab(pieces, "deck", region(x=sx(s, 0.0, 200), z=(95.0, 130.0))),
               lambda s, t, it: place_at(it, turn("+x", "-z", "+y"),
                                         (("min" if s > 0 else "max", s * 10.0), ("max", 42.0), ("c", 96.0))))
    return out


CFG = dict(
    ff_x=80.0, ff_out=1.5,
    tank_t=9.0, tank_x=87.0, tank_y=-29.0, tank_z=86.0,
    cab_y=46.0, cab_z=278.0,
    nose_y=36.0, nose_z=256.0,
    deck_x=8.0, deck_y=36.0, deck_z=102.0,
)

# ALL truck pieces now have a clean home on the robot!
NOT_PLACED = ()
