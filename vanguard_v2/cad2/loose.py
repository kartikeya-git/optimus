"""List everything in a mode that is not connected to the main body (within about 3 mm).
Usage: python loose.py <jointed_cache> <body_dir> <trailer_dir> <robot|truck|winged|trailer|convoy>"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tow  # noqa: E402
import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402

import body  # noqa: E402
import cache  # noqa: E402
import modes  # noqa: E402
import voxel  # noqa: E402

RES = 2.0


def mode_items(meta, pieces, tdir, mode):
    """[(name, colour, part, group)]"""
    if mode == "robot":
        return modes.robot_items(meta, pieces)
    if mode == "truck":
        return modes.truck_items(meta, pieces)
    if mode == "winged":
        return modes.robot_core(meta, pieces) + [(n, c, p, "T" + m) for n, c, p, m in tow.load(tdir, "winged")]
    parts = tow.load(tdir, "driving")
    if mode == "trailer":
        parts = tow.old.lower_legs(parts)
    items = [(n, c, p, "T" + m) for n, c, p, m in parts]
    return (modes.truck_items(meta, pieces) + items) if mode == "convoy" else items


def components(items):
    keys = [voxel.fill(p, RES) for _, _, p, _ in items]
    pts = voxel.centres_of(voxel.union(keys), RES)
    o = pts.min(0)
    idx = np.floor((pts - o) / RES).astype(int) + 2
    grid = np.zeros(idx.max(0) + 3, bool)
    grid[tuple(idx.T)] = True
    lab, _ = ndimage.label(ndimage.binary_dilation(grid), structure=np.ones((3, 3, 3)))
    main = np.bincount(lab[tuple(idx.T)]).argmax()
    loose = {}
    for (name, _, part, group), k in zip(items, keys):
        if not len(k):
            continue
        p = voxel.centres_of(k, RES)
        ls = lab[tuple((np.floor((p - o) / RES).astype(int) + 2).T)]
        if not np.any(ls == main):
            loose.setdefault(int(np.bincount(ls).argmax()), []).append((name, group, part))
    return loose


if __name__ == "__main__":
    meta, pieces = cache.load(sys.argv[1]), body.load(sys.argv[2])
    loose = components(mode_items(meta, pieces, sys.argv[3], sys.argv[4]))
    print(f"{sys.argv[4]}: {len(loose)} loose clusters")
    for k, group in sorted(loose.items(), key=lambda kv: -len(kv[1])):
        names = [n for n, g, p in group]
        bb = group[0][2].bounding_box()
        print(f"  {len(group):3d} parts  [{group[0][1]}]  {', '.join(names[:6])}  near x {bb.center().X:.0f} y {bb.center().Y:.0f} z {bb.center().Z:.0f}")
