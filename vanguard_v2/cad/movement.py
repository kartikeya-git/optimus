"""
MOVEMENT CHECK: swing every planned joint in 5 degree steps and find where armour starts to collide.

No joints are modelled yet, so parts that meet AT a joint overlap by design.  Anything within `clear` mm of the joint
centre is therefore ignored (that is the space the real joint and its clearance will be cut into).  A collision is
reported when more than LIMIT mm^3 of the moving side newly enters the fixed side, beyond what already overlaps in the
standing pose.  Print scale, 1 mm voxels.  Usage: python movement.py [out.json]
"""
import contextlib
import io
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model  # noqa: E402
import skeleton as sk  # noqa: E402
import voxel  # noqa: E402

RES, LIMIT, STEP = 1.0, 150.0, 5
K = model.kit.K

with contextlib.redirect_stdout(io.StringIO()):
    display = model.build()
items = model.export_scale(display)
BODY = dict(model.BODY)
VOX = {n: voxel.fill(p, RES) for n, _, p in items}


def at(p):
    return np.array(p, float) * K


ARMS = ("upper_arm", "forearm", "hand")
UPPER = ("chest", "head", "stack", "shoulder", "shoulder_wheel") + ARMS
LEG = ("thigh", "shin", "wheel_front", "wheel_rear", "foot", "ankle_flap")
SOCKET = (sk.SHOULDER[0], 0.0, 199.5)
arm_axis, leg_hinge, arm_hinge = np.array(sk.limb_axis(sk.ARM_LEAN)), np.array(sk.LEG_HINGE), np.array(sk.ARM_HINGE)
X, Y, Z = np.array((1.0, 0, 0)), np.array((0, 1.0, 0)), np.array((0, 0, 1.0))

# joint: (label, moving bodies, side or None, pivot, axis, clear radius mm, [(direction name, sign, target degrees)])
JOINTS = [
    ("Neck turn", ("head",), None, at((0, -1.0, 214.0)), Z, 10, [("left", 1, 90), ("right", -1, 90)]),
    ("Waist turn", UPPER, None, at((0, 0.6, 172.0)), Z, 28, [("one way", 1, 180), ("other way", -1, 180)]),
    ("Waist bend (ab crunch)", UPPER, None, at((0, 1.0, 176.0)), X, 28, [("forward", 1, 45), ("back", -1, 30)]),
    ("Waist side tilt", UPPER, None, at((0, 1.0, 176.0)), Y, 28, [("one side", 1, 30), ("other side", -1, 30)]),
    ("Shoulder swing", ("shoulder", "shoulder_wheel") + ARMS, "R", at(SOCKET), X, 24, [("forward", -1, 120), ("back", 1, 60)]),
    ("Shoulder outward", ("shoulder", "shoulder_wheel") + ARMS, "R", at(sk.SHOULDER_SPREAD), Y, 24, [("out", -1, 90), ("in", 1, 14)]),
    ("Upper-arm twist", ("forearm", "hand"), "R", at(sk.ELBOW), arm_axis, 16, [("one way", 1, 90), ("other way", -1, 90)]),
    ("Elbow bend", ("forearm", "hand"), "R", at(sk.ELBOW), arm_hinge, 22, [("forward", -1, 110)]),
    ("Hip spread", LEG, "R", at(sk.HIP), Y, 26, [("out", -1, 75), ("in", 1, 15)]),
    ("Hip swing", LEG, "R", at(sk.HIP), leg_hinge, 26, [("forward", -1, 90), ("back", 1, 45)]),
    ("Knee bend", ("shin", "wheel_front", "wheel_rear", "foot", "ankle_flap"), "R", at(sk.KNEE), leg_hinge, 28, [("back", 1, 110)]),
    ("Ankle pitch", ("foot",), "R", at(sk.ANKLE), leg_hinge, 24, [("toe up", -1, 30), ("toe down", 1, 30)]),
    ("Ankle roll", ("foot",), "R", at(sk.ANKLE), Y, 24, [("one side", 1, 20), ("other side", -1, 20)]),
]


def rotate(points, pivot, axis, degrees):
    a = math.radians(degrees)
    k = axis / np.linalg.norm(axis)
    v = points - pivot
    return pivot + v * math.cos(a) + np.cross(k, v) * math.sin(a) + np.outer(v @ k, k) * (1 - math.cos(a))


def sweep(moving_names, fixed_names, pivot, axis, clear, sign, target):
    fixed_by_body = {}
    for n in fixed_names:
        fixed_by_body.setdefault(BODY[n], []).append(VOX[n])
    fixed_by_body = {b: voxel.union(v) for b, v in fixed_by_body.items()}
    fixed = voxel.union(list(fixed_by_body.values()))
    pts = voxel.centres_of(voxel.union([VOX[n] for n in moving_names]), RES)

    def hits(angle):
        p = rotate(pts, pivot, axis, sign * angle)
        keep = np.linalg.norm(p - pivot, axis=1) > clear
        keys = voxel.keys_of(p[keep], RES)
        return keys[voxel.member(keys, fixed)]

    base = len(hits(0))
    worst_clear = 0
    for angle in range(STEP, target + 1, STEP):
        h = hits(angle)
        if (len(h) - base) * RES ** 3 > LIMIT:
            who = sorted(((int(voxel.member(h, v).sum()), b) for b, v in fixed_by_body.items()), reverse=True)
            return worst_clear, angle, [b for c, b in who if c > 0.2 * len(h)] or [who[0][1]]
        worst_clear = angle
    return target, None, []


results = []
names = [n for n, _, _ in items]
# what is left out of the "walls" for a joint, because it is expected to move out of the way
ASIDE = {"Hip spread": ("skirt",) + ARMS, "Hip swing": ("skirt",) + ARMS, "Knee bend": ARMS,
         "Ankle pitch": ("ankle_flap",), "Ankle roll": ("ankle_flap",),
         "Waist bend (ab crunch)": ("skirt",), "Waist side tilt": ("skirt",), "Waist turn": ()}
WITHOUT_ARMS = ("Waist bend (ab crunch)", "Waist side tilt")        # tested with the arms held out of the way
for label, bodies, side, pivot, axis, clear, directions in JOINTS:
    if label in WITHOUT_ARMS:
        bodies = tuple(b for b in bodies if b not in ARMS)
    moving = [n for n in names if BODY[n] in bodies and (side is None or n.endswith("_" + side))]
    if label in ("Ankle pitch", "Ankle roll"):
        moving = [n for n in moving if BODY[n] != "ankle_flap"]
    aside = ASIDE.get(label, ()) + (ARMS if label in WITHOUT_ARMS else ())
    fixed = [n for n in names if n not in set(moving) and BODY[n] not in aside]
    for direction, sign, target in directions:
        free, blocked_at, who = sweep(moving, fixed, pivot, axis, clear, sign, target)
        results.append({"joint": label, "direction": direction, "target": target, "free": free, "hits": who,
                        "clear_radius": clear})
        state = "reaches target" if blocked_at is None else f"collides after {free} deg with {', '.join(who)}"
        print(f"{label:24s} {direction:10s} target {target:4d}  {state}", flush=True)

# ---------------------------------------------------------------- the truck fold: waist turned 180, then hips under chest
pivot = at((0, 1.0, 176.0))
lower = [n for n in names if BODY[n] in ("pelvis", "skirt", "waist_rotor") + LEG]
top = [n for n in names if BODY[n] in ("chest", "head")]
turned = rotate(voxel.centres_of(voxel.union([VOX[n] for n in lower]), RES), pivot, Z, 180)
wall = voxel.union([VOX[n] for n in top])


def fold_overlap(angle):
    p = rotate(turned, pivot, X, angle)
    keys = voxel.keys_of(p[np.linalg.norm(p - pivot, axis=1) > 28], RES)
    return float(voxel.member(keys, wall).sum()) * RES ** 3


for sign in (1, -1):
    start = fold_overlap(0)
    curve = [(a, fold_overlap(sign * a) - start) for a in range(0, 91, 10)]
    clear_to = 0
    for a, extra in curve[1:]:
        if extra > LIMIT:
            break
        clear_to = a
    print(f"Truck fold at the waist, {'+' if sign > 0 else '-'} direction: clear to {clear_to} of 90 deg; "
          f"extra overlap at 90 deg = {curve[-1][1] / 1000:.1f} cm3")
    results.append({"joint": "Truck fold at waist", "direction": "+" if sign > 0 else "-", "target": 90, "free": clear_to,
                    "hits": ["chest / hips"], "clear_radius": 28, "overlap_at_target_cm3": round(curve[-1][1] / 1000, 1)})

if len(sys.argv) > 1:
    Path(sys.argv[1]).write_text(json.dumps(results, indent=1), encoding="utf-8")
