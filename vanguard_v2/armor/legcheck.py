"""
SUPERSEDED: am_leg2 is now part of am_model, so its "last round -> now" comparison no longer means anything.  Use
am_forms.py and am_motion.py.  Kept for the record of the leg-only stage (renders/104).

Checks for the second leg design (am_leg2) with the robot and the upper armour of round 2.
python legcheck.py <jointed_robot_cache> <out_dir>
"""
import sys
from pathlib import Path

import numpy as np

import am_base as ab
import am_leg
import am_leg2
import am_model as M
from am_base import LIFT, rig, ybox
from am_forms import bounds, cloud, loose_in_group, pairs, robot_clouds
from am_motion import worst_overlap
from am_strength import mass_com

import scene  # noqa: E402
import snapcheck as sc  # noqa: E402


def slab_size(items, z, half=2.0):
    """Width (x) and depth (y) of what lies in a horizontal slice."""
    knife = ybox(-300, 300, -300, 300, z - half, z + half)
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for _, _, p in items:
        b = p.bounding_box()
        if b.max.Z < z - half or b.min.Z > z + half:
            continue
        q = p & knife
        if q is None:
            continue
        for s in q.solids():
            bb = s.bounding_box()
            lo = np.minimum(lo, (bb.min.X, bb.min.Y, bb.min.Z))
            hi = np.maximum(hi, (bb.max.X, bb.max.Y, bb.max.Z))
    return (hi[0] - lo[0], hi[1] - lo[1]) if hi[0] > -1e8 else (0.0, 0.0)


def main(jc, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    mods, robot, _ = M.build(jc)
    old_groups = M.groups_of(mods)
    old_arm = M.armoured_items(old_groups)
    new = am_leg2.build(robot)
    legs = {}
    for g, items in new.groups.items():
        legs[f"leg_R.{g}"] = items
        legs[f"leg_L.{g}"] = M.mirror_items(items)
    upper = {k: v for k, v in old_arm.items() if not k.startswith("leg_")}

    print("pieces not attached to the rest of their group (right leg)")
    n = 0
    for g, items in new.groups.items():
        for s in loose_in_group(items):
            print(f"    {g}: {s}")
            n += 1
    print(f"    total {n}")
    cl = {k: cloud(v) for k, v in legs.items()}
    rc = robot_clouds(robot)
    cu = {k: cloud(v) for k, v in upper.items()}
    pairs("new legs against the robot", cl, rc)
    pairs("new legs against each other (all groups)", cl)
    pairs("new legs against the upper armour", cl, cu)

    print("joint sweeps, new leg (25 positions; over 3 mm3 counts as blocked)")
    blocked = 0
    for name, joint in am_leg2.JOINTS.items():
        worst = 0.0, None
        for t in np.linspace(0.0, 1.0, 25):
            mov = {f"leg_R.{name}": cloud(M.placed(legs[f"leg_R.{name}"], joint.mat(float(t))))}
            fixed = {k: c for k, c in cl.items() if k.startswith("leg_R.") and k != f"leg_R.{name}"}
            if name == "strut":
                fixed = {**fixed, **rc, **{k: c for k, c in cu.items() if not k.startswith("strapscrews")}}
            v, w = worst_overlap(mov, fixed, 0.5)
            if v > worst[0]:
                worst = v, w
        blocked += worst[0] > 3.0
        print(f"  {name:7s} {worst[0]:8.1f} mm3" + (f"  {worst[1][:2]} {worst[1][2]}" if worst[0] > 3.0 else ""), flush=True)

    print("fitting on, straight lines (12 positions)")
    pick = lambda *keys: {k: legs[k] for k in keys}  # noqa: E731
    fwd, aft = am_leg.comb_dir((0, -1, 0)), am_leg.comb_dir((0, 1, 0))
    mirror = lambda d: np.array((-d[0], d[1], d[2]))  # noqa: E731
    installed = {**rc, **{k: cl[k] for k in ("leg_R.foot", "leg_L.foot")}}
    for s, flip in (("R", False), ("L", True)):
        down = am_leg2.JOINTS["strut"].mat(1.0)
        if flip:
            down = M.MX @ down @ M.MX
        rear = dict(pick(f"leg_{s}.rear", f"leg_{s}.wheels"))
        rear[f"leg_{s}.strut"] = M.placed(legs[f"leg_{s}.strut"], down)
        for title, parts, d in ((f"front half {s}", pick(f"leg_{s}.front"), mirror(fwd) if flip else fwd),
                                (f"rear half {s} (strut folded)", rear, mirror(aft) if flip else aft)):
            worst = 0.0, None, 0.0
            for back in (60.0, 44.0, 32.0, 22.0, 15.0, 10.0, 7.0, 5.0, 3.5, 2.0, 1.0, 0.0):
                mov = {k: cloud(M.placed(v, rig.T(*(np.array(d) * back)))) for k, v in parts.items()}
                v, w = worst_overlap(mov, installed, 0.5)
                if v > worst[0]:
                    worst = v, w, back
            ok = worst[0] <= 8.0
            blocked += not ok
            print(f"  {title:30s} {worst[0]:8.1f} mm3 -> {'goes on' if ok else 'DOES NOT GO ON'}"
                  + (f"   at {worst[2]:.0f}: {worst[1][:2]} {worst[1][2]}" if worst[0] > 0.5 else ""), flush=True)
            installed.update({k: cloud(v_) for k, v_ in parts.items()})
    print(f"blocked: {blocked}")

    flat = lambda d: [i for v in d.values() for i in v]  # noqa: E731
    rob = [(nm, "G", p) for nm, _, _, p in robot]
    print("BULK, one leg's armour: width x depth of a slice at each height (mm), last round -> now")
    old_leg = flat({k: v for k, v in old_arm.items() if k.startswith("leg_R.")})
    new_leg = flat({k: v for k, v in legs.items() if k.startswith("leg_R.") and not k.endswith("anklescrew")})
    for z in (6, 30, 60, 80, 110, 140, 170, 200):
        a, b = slab_size(old_leg, z), slab_size(new_leg, z)
        print(f"    height {z:3d}:  {a[0]:4.0f} x {a[1]:4.0f}  ->  {b[0]:4.0f} x {b[1]:4.0f}")
    om, _ = mass_com([p for _, _, p in old_leg])
    nm_, _ = mass_com([p for _, _, p in new_leg])
    print(f"    weight, one leg: {om:.0f} g -> {nm_:.0f} g")
    every = [p for _, _, p in rob] + [p for v in {**upper, **legs}.values() for _, _, p in v]
    m_all, com = mass_com(every)
    pts = np.array([(v.X, v.Y) for k, items in legs.items() if k.endswith(".foot") for _, _, p in items
                    for v in p.vertices() if v.Z < 0.7])
    for title, v in (("front", com[1] - pts[:, 1].min()), ("back", pts[:, 1].max() - com[1]),
                     ("sideways", np.abs(pts[:, 0]).max() - abs(com[0]))):
        print(f"BALANCE {title:9s} margin {v:4.0f} mm -> tips at {np.degrees(np.arctan2(v, com[2])):.0f} deg")
    print(f"combined form {m_all:.0f} g")
    sizes = {g: sc.bed_size(items) for g, items in new.groups.items()}
    print("printer: " + ", ".join(f"{g} {v[0]:.0f}" for g, v in sizes.items()) + (" - all fit 250" if max(v[0] for v in sizes.values()) <= 250 else " - TOO BIG"))
    lo, hi = bounds(new_leg)
    print(f"one leg envelope: {hi[0] - lo[0]:.0f} x {hi[1] - lo[1]:.0f} x {hi[2] - lo[2]:.0f}")

    meta = ab.cache.load(jc)
    colour = {m_["name"]: m_["color"] for m_ in meta}
    rob_col = [(nm, colour[nm], p, "robot") for nm, _, _, p in robot]
    items = lambda d: [(n_, c, p, k.replace(".", "-")) for k, v in d.items() for n_, c, p in v]  # noqa: E731
    scene.write(out / "new_armoured", items({**upper, **legs}) + rob_col)
    scene.write(out / "new_legs", items(legs) + rob_col)
    scene.write(out / "old_legs", items({k: v for k, v in old_arm.items() if k.startswith("leg_")}) + rob_col)
    code = {"front": "W", "rear": "A", "foot": "B", "wheels": "K", "strut": "L", "anklescrew": "K"}
    scene.write(out / "new_leg_alone", [(n_, c, p, k.replace(".", "-")) for k, v in legs.items() if k.startswith("leg_R.") for n_, c, p in v])


if __name__ == "__main__":
    main(*sys.argv[1:3])
