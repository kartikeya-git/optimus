"""
Transformation collision simulation.  Every motion group (robot body or armour unit) is filled with 2 mm voxels in
its own frame; at each step of the sequence each pair of groups is tested for shared space.

  python sim.py <cache> [steps_per_stage]
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assembly  # noqa: E402
import rig  # noqa: E402
import sequence  # noqa: E402
import units  # noqa: E402
import voxel  # noqa: E402

RES = 2.0
CM3 = RES ** 3 / 1000.0
# pairs that share a joint: their pivots interpenetrate by design in this shape model (clearance is cut later)
JOINTED = {("chest", "waist_rotor"), ("chest", "pelvis"), ("pelvis", "waist_rotor"), ("pelvis", "thigh"), ("pelvis", "skirt"),
           ("skirt", "thigh"), ("thigh", "shin"), ("shin", "foot"), ("shin", "ankle_flap"), ("foot", "ankle_flap"),
           ("shin", "wheel_front"), ("shin", "wheel_rear"), ("chest", "shoulder"), ("shoulder", "upper_arm"),
           ("shoulder", "shoulder_wheel"), ("upper_arm", "forearm"), ("forearm", "hand"), ("chest", "head")}


def groups_of(core, armour, cache_dir):
    """{group name: (kind, key, voxel centres in home frame, sorted keys)}."""
    store = Path(cache_dir) / "vox.npz"
    out = {}
    byk = {}
    for m in core:
        k = rig.key_of(m)
        byk.setdefault(k, []).append(m["part"])
    for k, parts in byk.items():
        keys = voxel.union([voxel.fill(p, RES) for p in parts])
        out[f"{k[0]}{'' if k[1] == 0 else ('_R' if k[1] > 0 else '_L')}"] = ("core", k, voxel.centres_of(keys, RES), keys)
    for u in armour:
        keys = voxel.union([voxel.fill(p, RES) for _, _, p in u.pieces])
        out["+" + u.name] = ("unit", u, voxel.centres_of(keys, RES), keys)
    return out


def matrices(groups, pose):
    w = rig.world({**pose, "lie": 0})
    out = {}
    for name, (kind, ref, *_) in groups.items():
        if kind == "core":
            out[name] = w[ref] if ref in w else w[(ref[0], 0)]
        else:
            out[name] = units.matrix(ref, rig.world({**pose, "lie": 0}), pose)
    return out


def related(a, b, groups):
    """True when the two groups are joined by a joint or a mounting (their contact is intended)."""
    ka, kb = groups[a], groups[b]

    def body(g):
        return g[1][0] if g[0] == "core" else g[1].carrier[0]

    def side(g):
        return g[1][1] if g[0] == "core" else g[1].carrier[1]

    ba, bb = body(ka), body(kb)
    if ka[0] == "core" and kb[0] == "core" and ba == bb and (0 in (side(ka), side(kb))):
        return True                                   # the centre and side halves of one rigid body
    same_side = side(ka) == side(kb) or 0 in (side(ka), side(kb))
    def linked(unit_body, core_body):
        return ((unit_body == "clavicle" and core_body in ("chest", "shoulder", "upper_arm"))
                or (unit_body.startswith("wheel_") and core_body == "shin"))

    if ka[0] == "unit" and kb[0] == "core" and linked(ba, bb) and same_side:
        return True
    if kb[0] == "unit" and ka[0] == "core" and linked(bb, ba) and same_side:
        return True
    if ka[0] == "unit" and kb[0] == "unit":
        names = {ka[1].name[:-1], kb[1].name[:-1]}            # unit name without its side letter
        # the only armour-to-armour joint: a swing link on its chest post
        if names == {"clav", "clavpost"} and ka[1].name[-1] == kb[1].name[-1]:
            return True
    if ka[0] == "unit" and kb[0] == "core":
        return (ba == bb and same_side)
    if kb[0] == "unit" and ka[0] == "core":
        return (ba == bb and same_side)
    if ka[0] == "core" and kb[0] == "core":
        return same_side and ((ba, bb) in JOINTED or (bb, ba) in JOINTED)
    return False


def overlaps(groups, mats):
    names = list(groups)
    boxes, moved = {}, {}
    for n in names:
        pts = rig.apply(mats[n], groups[n][2])
        moved[n] = pts
        boxes[n] = (pts.min(0), pts.max(0))
    out = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            lo = np.maximum(boxes[a][0], boxes[b][0])
            hi = np.minimum(boxes[a][1], boxes[b][1])
            if np.any(hi <= lo):
                continue
            s, l = (a, b) if len(groups[a][2]) < len(groups[b][2]) else (b, a)
            pts = moved[s]
            sel = np.all((pts >= lo - RES) & (pts <= hi + RES), axis=1)
            if not sel.any():
                continue
            local = rig.apply(np.linalg.inv(mats[l]), pts[sel])
            vol = voxel.member(voxel.keys_of(local, RES), groups[l][3]).sum() * CM3
            if vol > 0.05:
                out[(a, b)] = vol
    return out


def run(cache_dir, per_stage=12, verbose=True):
    t0 = time.time()
    core, armour = assembly.load(cache_dir)
    groups = groups_of(core, armour, cache_dir)
    if verbose:
        print(f"{len(groups)} motion groups voxelised in {time.time() - t0:.0f} s", flush=True)
    rows, first, last = {}, None, None
    for stage, title, t, pose in sequence.frames(armour, per_stage):
        ov = overlaps(groups, matrices(groups, pose))
        if first is None:
            first = ov
        last = ov
        for pair, vol in ov.items():
            rec = rows.setdefault(pair, {"max": 0.0, "stage": 0, "title": "", "t": 0.0})
            if vol > rec["max"]:
                rec.update(max=vol, stage=stage, title=title, t=t)
    report = []
    for pair, rec in rows.items():
        ends = max(first.get(pair, 0.0), last.get(pair, 0.0))
        report.append({"a": pair[0], "b": pair[1], "path_max": rec["max"], "start": first.get(pair, 0.0),
                       "end": last.get(pair, 0.0), "excess": rec["max"] - ends, "stage": rec["stage"], "title": rec["title"],
                       "t": rec["t"], "jointed": related(pair[0], pair[1], groups)})
    report.sort(key=lambda r: -r["excess"])
    return report, first, last


def show(report, first, last, groups_limit=40):
    print("\nPATH collisions between parts that do not share a joint or mounting (more than at either end, cm3):")
    n = 0
    for r in report:
        if not r["jointed"] and r["excess"] > 0.3:
            print(f"  {r['a']:15s} x {r['b']:15s} peak {r['path_max']:6.1f}  at stage {r['stage']:2d} t={r['t']:.2f} {r['title']}")
            n += 1
            if n >= groups_limit:
                break
    print(f"  ({n} shown)")
    for label, end in (("ROBOT end pose", first), ("TRUCK end pose", last)):
        print(f"\n{label}: overlaps between unjointed parts over 0.5 cm3")
        jt = {(r['a'], r['b']): r['jointed'] for r in report}
        rows = sorted(((v, k) for k, v in end.items() if v > 0.5 and not jt.get(k, False)), reverse=True)
        for v, k in rows[:25]:
            print(f"  {k[0]:15s} x {k[1]:15s} {v:6.1f}")
        if not rows:
            print("  none")


if __name__ == "__main__":
    rep, first, last = run(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 12)
    show(rep, first, last)
    (Path(sys.argv[1]) / "sim_report.json").write_text(json.dumps(rep), encoding="utf-8")
