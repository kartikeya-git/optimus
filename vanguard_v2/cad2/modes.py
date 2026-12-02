"""
Where every truck piece sits in each mode.  Truck frame for the truck; the standing robot frame for robot mode.
Every placement is one rigid move of the whole piece (it is unclipped by hand and clipped back on).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import rig  # noqa: E402


def truck_to_chest():
    """The move that carries something sitting on the lying robot's chest back to the standing robot."""
    return rig.world(rig.ROBOT)[("chest", 0)] @ np.linalg.inv(rig.world(rig.TRUCK)[("chest", 0)])


def bounds(items):
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for _, _, p in items:
        b = p.bounding_box()
        lo = np.minimum(lo, (b.min.X, b.min.Y, b.min.Z)); hi = np.maximum(hi, (b.max.X, b.max.Y, b.max.Z))
    return lo, hi


def moved_bounds(items, m):
    lo, hi = bounds(items)
    c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    q = rig.apply(m, c)
    return q.min(0), q.max(0)


# adjustable robot-mode placements (print mm)
REAR_DY, SIDE_DY, SIDE_DX, STACK_AT = 104.0, 80.0, 0.0, (60.0, 74.0, 192.0)
SHIELD_AT, SHIELD_TURN = (140.0, -12.0, 56.0), -90.0


def robot_mats(pieces):
    """{piece: 4x4 from the truck frame to the standing robot}."""
    base = truck_to_chest()
    out = {"cab": base}
    # rear unit (both fender pods and the deck, clipped together as on the truck): stands on its tail behind the legs
    rear = [it for k in ("pod_R", "pod_L", "deck") for it in pieces[k].items]
    lo, _ = moved_bounds(rear, base)
    for k in ("pod_R", "pod_L", "deck"):
        out[k] = rig.T(0.0, REAR_DY, -lo[2]) @ base
    # side boxes: boosters flanking the cab on the back
    for k, s in (("side_R", 1), ("side_L", -1)):
        lo, hi = moved_bounds(pieces[k].items, base)
        out[k] = rig.T(s * SIDE_DX, SIDE_DY, 0.0) @ base
    # smoke stacks stand upright behind the shoulders
    for k, s in (("stack_R", 1), ("stack_L", -1)):
        lo, hi = bounds(pieces[k].items)
        c = (lo + hi) / 2
        out[k] = rig.T(s * STACK_AT[0] - c[0], STACK_AT[1] - c[1], STACK_AT[2] - lo[2])
    # the whole nose is a tall shield beside the left leg, grille facing forward, turned on its side
    lo, hi = bounds(pieces["nose"].items)
    c = (lo + hi) / 2
    turn = rig.R((0, 1, 0), SHIELD_TURN, c)
    lo2, hi2 = moved_bounds(pieces["nose"].items, turn)
    out["nose"] = rig.T(SHIELD_AT[0] - c[0], SHIELD_AT[1] - c[1], SHIELD_AT[2] - lo2[2]) @ turn
    return out


def robot_items(meta, pieces, with_shield=True):
    w = rig.world(rig.ROBOT)
    items = [(m["name"], m["color"], rig.place(m["part"], rig.matrix_of(w, m)), "core_" + m["body"]) for m in meta]
    mats = robot_mats(pieces)
    for k, pc in pieces.items():
        if k == "nose" and not with_shield:
            continue
        items += [(n, c, rig.place(p, mats[k]), k) for n, c, p in pc.items]
    return items


def truck_items(meta, pieces):
    w = rig.world(rig.TRUCK)
    items = [(m["name"], m["color"], rig.place(m["part"], rig.matrix_of(w, m)), "core_" + m["body"]) for m in meta]
    items += [(n, c, p, k) for k, pc in pieces.items() for n, c, p in pc.items]
    return items


def robot_core(meta, pieces):
    """The standing robot wearing only what stays on it: the cab on its back and the two stacks."""
    keep = {k: pieces[k] for k in ("cab", "stack_R", "stack_L")}
    w = rig.world(rig.ROBOT)
    items = [(m["name"], m["color"], rig.place(m["part"], rig.matrix_of(w, m)), "core_" + m["body"]) for m in meta]
    mats = robot_mats(pieces)
    for k, pc in keep.items():
        items += [(n, c, rig.place(p, mats[k]), k) for n, c, p in pc.items]
    return items
