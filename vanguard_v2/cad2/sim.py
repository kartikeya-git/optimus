"""
Robot -> truck movement test of the jointed robot (the body pieces are off while it moves).
Usage: python sim.py <jointed_cache> <report.json> [steps_per_stage]
Every rigid body is filled with 2 mm voxels; at each step each pair is tested for shared space.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import cache  # noqa: E402
import rig  # noqa: E402
import voxel  # noqa: E402

RES = 2.0
CM3 = RES ** 3 / 1000.0
STAGES = [
    ("Hips slide out and the legs straighten", dict(hip_slide=15, hip_splay=0)),
    ("Shoulders swing up and over on their links", dict(clav=-126, sh_pitch=36, arm_pitch=152, arm_spread=0)),
    ("Waist turns half a turn", dict(waist=180)),
    ("Axles widen and the rear wheels spread", dict(wheel_r_d=-10, leg_axle=18)),
    ("Toes point back", dict(foot=90)),
    ("Front wheels draw in", dict(sh_axle=8)),
]
# bodies that share a joint: contact at the pivot is the joint itself
JOINTED = {("chest", "waist_rotor"), ("chest", "pelvis"), ("pelvis", "waist_rotor"), ("pelvis", "hip_carriage"),
           ("hip_carriage", "thigh"), ("hip_carriage", "shin"), ("pelvis", "thigh"), ("pelvis", "skirt"), ("skirt", "thigh"),
           ("thigh", "shin"), ("shin", "ankle_block"), ("ankle_block", "foot"), ("shin", "foot"), ("shin", "ankle_flap"),
           ("foot", "ankle_flap"), ("shin", "wheel_front"), ("shin", "axle_carrier"), ("axle_carrier", "wheel_rear"),
           ("shin", "wheel_rear"), ("chest", "clavicle"), ("clavicle", "shoulder"), ("clavicle", "arm_block"),
           ("arm_block", "upper_arm"), ("shoulder", "arm_block"), ("shoulder", "upper_arm"), ("shoulder", "shoulder_wheel"),
           ("chest", "shoulder"), ("upper_arm", "forearm"), ("forearm", "hand"), ("chest", "head")}


def frames(steps):
    pose = rig.pose()
    yield 0, "Standing robot", dict(pose)
    for i, (title, change) in enumerate(STAGES):
        start = {k: pose[k] for k in change}
        for n in range(1, steps + 1):
            now = dict(pose)
            now.update({k: start[k] + (v - start[k]) * n / steps for k, v in change.items()})
            yield i + 1, title, now
        pose.update(change)


def groups_of(meta):
    by = {}
    for m in meta:
        if m["body"] == "rifle":
            continue                       # the rifle is unclipped from the hand before transforming
        by.setdefault(rig.key_of(m), []).append(m["part"])
    out = {}
    for k, parts in by.items():
        keys = voxel.union([voxel.fill(p, RES) for p in parts])
        out[k] = (voxel.centres_of(keys, RES), keys)
    return out


def related(a, b):
    same = a[1] == b[1] or 0 in (a[1], b[1])
    if a[0] == b[0] and 0 in (a[1], b[1]):
        return True
    return same and ((a[0], b[0]) in JOINTED or (b[0], a[0]) in JOINTED)


def overlaps(groups, pose):
    w = rig.world({**pose, "lie": 0})
    mats = {k: w[k] if k in w else w[(k[0], 0)] for k in groups}
    moved = {k: rig.apply(mats[k], groups[k][0]) for k in groups}
    box = {k: (p.min(0), p.max(0)) for k, p in moved.items()}
    names, out = list(groups), {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            lo, hi = np.maximum(box[a][0], box[b][0]), np.minimum(box[a][1], box[b][1])
            if np.any(hi <= lo):
                continue
            s, big_ = (a, b) if len(groups[a][0]) < len(groups[b][0]) else (b, a)
            pts = moved[s]
            sel = np.all((pts >= lo - RES) & (pts <= hi + RES), axis=1)
            if not sel.any():
                continue
            local = rig.apply(np.linalg.inv(mats[big_]), pts[sel])
            v = voxel.member(voxel.keys_of(local, RES), groups[big_][1]).sum() * CM3
            if v > 0.05:
                out[(a, b)] = v
    return out


def label(k):
    return k[0] + {1: " (+X)", -1: " (-X)", 0: ""}[k[1]]


if __name__ == "__main__":
    meta = cache.load(sys.argv[1])
    steps = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    groups = groups_of(meta)
    rows, first, last, n = {}, None, None, 0
    for stage, title, pose in frames(steps):
        ov = overlaps(groups, pose)
        first = ov if first is None else first
        last = ov
        n += 1
        for pair, v in ov.items():
            r = rows.setdefault(pair, {"max": 0.0, "stage": 0, "title": ""})
            if v > r["max"]:
                r.update(max=v, stage=stage, title=title)
    report = [{"a": label(a), "b": label(b), "peak": r["max"], "start": first.get((a, b), 0.0), "end": last.get((a, b), 0.0),
               "excess": r["max"] - max(first.get((a, b), 0.0), last.get((a, b), 0.0)), "stage": r["stage"],
               "title": r["title"], "jointed": related(a, b)} for (a, b), r in rows.items()]
    report.sort(key=lambda r: -r["excess"])
    print(f"{len(groups)} bodies, {n} positions tested")
    print("\nDURING THE MOVE - overlap beyond what either end pose already has, over 0.3 cm3")
    for r in report:
        if r["excess"] > 0.3:
            print(f"  {'joint ' if r['jointed'] else 'FREE  '}{r['a']:22s} x {r['b']:22s} +{r['excess']:5.1f}  {r['title']}")
    for label_, key in (("ROBOT pose", "start"), ("TRUCK pose", "end")):
        print(f"\n{label_}: bodies with no shared joint overlapping by more than 0.5 cm3")
        bad = sorted((r for r in report if not r["jointed"] and r[key] > 0.5), key=lambda r: -r[key])
        for r in bad:
            print(f"  {r['a']:22s} x {r['b']:22s} {r[key]:5.1f}")
        if not bad:
            print("  none")
    Path(sys.argv[2]).write_text(json.dumps({"positions": n, "bodies": len(groups), "pairs": report}), encoding="utf-8")
