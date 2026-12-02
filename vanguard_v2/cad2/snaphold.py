"""
What actually touches what?  An overlap test cannot see a part that floats.  This walks outwards from the main body
(the robot, or the trailer's spine) always taking the nearest remaining piece, and records the gap to it.  A gap over
TOUCH mm is a place where a mount, peg or strut still has to be designed.
python snaphold.py <jointed_robot_cache> <truck_panel_dir>
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import body  # noqa: E402
import cache  # noqa: E402
import rig  # noqa: E402
import snapkit  # noqa: E402
import wear  # noqa: E402
import wingsim  # noqa: E402

TOUCH = 0.6


def gap(a, b, stop):
    """Smallest distance between two clouds, only looking at solid pairs whose boxes are closer than the best so far."""
    if not a.items or not b.items:
        return stop
    blo = np.array([i[2] for i in b.items]); bhi = np.array([i[3] for i in b.items])
    best = stop
    pairs = []
    for _, sa, lo, hi in a.items:
        d = np.linalg.norm(np.maximum(np.maximum(blo - hi, lo - bhi), 0.0), axis=1)
        pairs += [(d[k], sa, b.items[k][1]) for k in np.nonzero(d < best)[0]]
    for d, sa, sb in sorted(pairs, key=lambda t: t[0]):
        if d >= best:
            break
        v = sa.distance_to(sb)
        if v < best:
            best = v
        if best <= TOUCH:
            break
    return best


def walk(title, pieces, seeds):
    """Prim's walk from the seed clouds -> [(gap, piece, onto)]"""
    reach = {}
    for k, c in pieces.items():
        d, onto = 60.0, None
        for name, s in seeds.items():
            g = gap(c, s, d)
            if g < d:
                d, onto = g, name
        reach[k] = (d, onto)
    links, left = [], dict(pieces)
    while left:
        k = min(left, key=lambda n: reach[n][0])
        d, onto = reach[k]
        links.append((d, k, onto))
        done = left.pop(k)
        for n, c in left.items():
            if reach[n][0] > TOUCH:
                g = gap(c, done, reach[n][0])
                if g < reach[n][0]:
                    reach[n] = (g, k)
    need = [l for l in links if l[0] > TOUCH]
    print(f"{title}: {len(links)} pieces, {len(links) - len(need)} touch the assembly, {len(need)} gaps still need a mount")
    for d, k, onto in sorted(need, reverse=True):
        print(f"    {k:14s} -> {str(onto):14s} gap {d:5.1f} mm")
    return need


def main(jc, bd):
    meta, panels = cache.load(jc), body.load(bd)
    w = rig.world(rig.ROBOT)
    P, M = snapkit.kit_pieces()
    robot = wingsim.Cloud([(m["name"], rig.place(m["part"], rig.matrix_of(w, m))) for m in meta])
    worn = []
    for k, (items, m) in wear.plates(panels, wear.CFG).items():
        worn += [(n, rig.place(p, m)) for n, c, p in items]
    wg = {k: wingsim.Cloud([(n, p.moved(rig.location(M[k]))) for n, c, p in v]) for k, v in P.items()}
    walk("winged", wg, {"robot": robot, "worn": wingsim.Cloud(worn)})
    tr = {k: wingsim.Cloud([(n, p) for n, c, p in v]) for k, v in P.items()}
    seed = {k: tr.pop(k) for k in ("spine",)}
    walk("trailer", tr, seed)


if __name__ == "__main__":
    main(*sys.argv[1:3])
