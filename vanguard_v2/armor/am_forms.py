"""
Both forms: fit checks on exact solids, and render scenes.
python am_forms.py <jointed_robot_cache> <truck_panel_dir> <out_dir>
"""
import sys
from pathlib import Path

import numpy as np

import am_base as ab
import am_model as M
from am_base import LIFT, rig

import body  # noqa: E402
import modes  # noqa: E402
import scene  # noqa: E402
import tow  # noqa: E402
import wingsim  # noqa: E402


def cloud(items):
    return wingsim.Cloud([(n, p) for n, c, p in items])


def loose_in_group(items, reach=0.35):
    """Names of pieces of a group that do not touch the rest of it."""
    solids = [(n, s, s.bounding_box()) for n, c, p in items for s in p.solids()]
    parent = list(range(len(solids)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, (_, a, ba) in enumerate(solids):
        for j in range(i + 1, len(solids)):
            _, b, bb = solids[j]
            if find(i) == find(j):
                continue
            if (ba.min.X - bb.max.X > reach or bb.min.X - ba.max.X > reach or ba.min.Y - bb.max.Y > reach
                    or bb.min.Y - ba.max.Y > reach or ba.min.Z - bb.max.Z > reach or bb.min.Z - ba.max.Z > reach):
                continue
            if a.distance_to(b) <= reach:
                parent[find(i)] = find(j)
    sets = {}
    for i, (n, s, _) in enumerate(solids):
        sets.setdefault(find(i), []).append((n, s.volume))
    ordered = sorted(sets.values(), key=lambda v: -sum(x[1] for x in v))
    return [f"{v[0][0]} ({sum(x[1] for x in v):.0f} mm3)" for v in ordered[1:]]


def pairs(title, clouds, other=None, limit=0.5, skip=None):
    hits = []
    keys = sorted(clouds)
    if other is None:
        todo = [(a, b) for i, a in enumerate(keys) for b in keys[i + 1:]]
        table = clouds
    else:
        todo = [(a, b) for a in keys for b in sorted(other)]
        table = None
    for a, b in todo:
        if skip and skip(a, b):
            continue
        v, w = wingsim.overlap(clouds[a], table[b] if table is not None else other[b])
        if v > limit:
            hits.append((v, a, b, w))
    hits.sort(key=lambda h: -h[0])
    print(f"{title}: {len(hits)} overlapping pairs, {sum(h[0] for h in hits) / 1000:.2f} cm3")
    for v, a, b, w in hits[:24]:
        print(f"    {a:20s} x {b:20s} {v:8.1f} mm3   {w}")
    sys.stdout.flush()
    return hits


def bounds(items):
    a = np.array([(b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z) for b in (p.bounding_box() for _, _, p in items)])
    return a[:, :3].min(0), a[:, 3:].max(0)


def robot_clouds(robot):
    by = {}
    for n, b, s, p in robot:
        by.setdefault(f"robot:{b}{s:+d}", []).append((n, "G", p))
    return {k: cloud(v) for k, v in by.items()}


def truck_items(jc, bd):
    meta, panels = ab.cache.load(jc), body.load(bd)
    tow.PIPE_Z = 131.0
    panels["cab"].items = [i for i in panels["cab"].items if not i[0].startswith("drawbar_")] + tow.cab_socket()
    return modes.truck_items(meta, panels), meta


def main(jc, bd, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    mods, robot, holed = M.build(jc)
    groups = M.groups_of(mods)
    print("robot pieces that get a peg hole:", ", ".join(holed) or "none")

    print("pieces not attached to the rest of their group")
    n = 0
    for k, v in groups.items():
        if "_L" in k or v.get("only_trailer"):
            continue
        for s in loose_in_group(v["items"]):
            print(f"    {k}: {s}")
            n += 1
    for label in ("coupler",):
        for s in loose_in_group(groups[label]["items"]):
            print(f"    {label}: {s}")
            n += 1
    print(f"    total {n}")

    armoured = M.armoured_items(groups)
    trailer = M.trailer_items(groups)
    ca = {k: cloud(v) for k, v in armoured.items()}
    rc = robot_clouds(robot)
    grips = lambda a, b: a.startswith("arm_") and b.startswith("robot:forearm")  # noqa: E731
    pairs("armoured: modules against the robot (arm grips listed apart)", ca, rc, skip=grips)
    print("arm snap ribs biting the forearm (meant to, 0.3 mm each):")
    for s, sd in (("R", 1), ("L", -1)):
        v, w = wingsim.overlap(ca[f"arm_{s}.main"], rc[f"robot:forearm{sd:+d}"])
        print(f"    arm_{s}: {v:.1f} mm3  worst {w}")
    pairs("armoured: group against group", ca)
    ct = {k: cloud(v) for k, v in trailer.items()}
    pairs("trailer: group against group", ct)
    truck, meta = truck_items(jc, bd)
    pairs("convoy: trailer against truck", ct, {"truck": cloud([i[:3] for i in truck])})

    flat = lambda d: [i for v in d.values() for i in v]  # noqa: E731
    lo, hi = bounds(flat(trailer))
    print(f"trailer  W {hi[0] - lo[0]:.0f}  L {hi[1] - lo[1]:.0f}  H {hi[2] - lo[2]:.0f}   y {lo[1]:.0f}..{hi[1]:.0f}  lowest z {lo[2]:.1f}")
    rob = [(nm, "G", p) for nm, b, s, p in robot]
    lo, hi = bounds(flat(armoured) + rob)
    rlo, rhi = bounds(rob)
    head = max(p.bounding_box().max.Z for nm, b, s, p in robot if b == "head")
    print(f"armoured W {hi[0] - lo[0]:.0f}  D {hi[1] - lo[1]:.0f}  H {hi[2] - lo[2]:.0f}, lowest z {lo[2]:.1f}; "
          f"head top {head:.0f} = {head / (rhi[2] - rlo[2]):.2f} x the robot's {rhi[2] - rlo[2]:.0f}; "
          f"width / head height {(hi[0] - lo[0]) / head:.2f}")

    code = {"leg": "B", "wing": "A", "arm": "L", "torso": "W", "pack": "G", "dowel": "K", "coupler": "K", "strap": "K",
            "panel": "W"}
    meta_colour = {m_["name"]: m_["color"] for m_ in meta}
    rob_col = [(nm, meta_colour[nm], p, "robot") for nm, b, s, p in robot]
    rob_dark = [(nm, "K", p, "robot") for nm, b, s, p in robot]

    def items(d, by_module=False):
        return [(n, code[groups[k]["mod"]] if by_module else c, p, k.replace(".", "-")) for k, v in d.items() for n, c, p in v]

    scene.write(out / "trailer", items(trailer))
    scene.write(out / "trailer_map", items(trailer, True))
    scene.write(out / "convoy", [i[:4] for i in truck] + items(trailer))
    scene.write(out / "armoured", items(armoured) + rob_col)
    scene.write(out / "armoured_map", items(armoured, True) + rob_dark)
    for key in ("leg_R", "wing_R", "arm_R", "torso", "pack"):
        mine = {k: v for k, v in armoured.items() if k.split(".")[0] == key}
        scene.write(out / f"mod_{key}", items(mine))
    # exploded: each module backed off along the direction it is fitted from
    away = {"torso": (0, -90, 20), "pack": (0, 110, 25), "wing_R": (95, 0, 35), "wing_L": (-95, 0, 35),
            "arm_R": (130, 0, -15), "arm_L": (-130, 0, -15), "strap_R": (40, 150, 40), "strap_L": (-40, 150, 40),
            "strapscrews_R": (45, 195, 40), "strapscrews_L": (-45, 195, 40), "panel": (0, 215, -20), "backpins": (0, 260, -20)}
    ex = []
    for k, v in armoured.items():
        key = k.split(".")[0]
        g = k.split(".")[-1]
        move = np.array(away.get(key, (0, 0, 0)), float)
        if key.startswith("leg"):
            side = 1.0 if key.endswith("R") else -1.0
            move = np.array({"front": (side * 25, -120, 0), "rear": (side * 25, 120, 0), "wheels": (side * 25, 150, 0),
                             "strut": (side * 25, 120, 0), "foot": (side * 40, 0, 0), "anklescrew": (side * 40, -60, 0)}[g], float)
        ex += [(n, c, p, k.replace(".", "-")) for n, c, p in M.placed(v, rig.T(*move))]
    scene.write(out / "exploded", ex + rob_col)
    # cutaway: the front halves and the chest armour taken away, the robot standing inside
    keep = lambda k: k.endswith((".rear", ".wheels", ".strut", ".foot", ".anklescrew")) or k.startswith(("pack.", "panel.", "backpins"))  # noqa: E731
    scene.write(out / "cutaway", items({k: v for k, v in armoured.items() if keep(k)}) + rob_col)


if __name__ == "__main__":
    main(*sys.argv[1:4])
