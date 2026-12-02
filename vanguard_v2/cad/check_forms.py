"""
Checks for the rebuilt vehicle forms.
  attach   exact: every piece touches the main assembly (within 0.5 mm)
  clash    1 mm voxels: space shared between things that move relative to each other
             trailer: wing / blade / core / cannon (stowed) against the trailer frame and against each other
             convoy:  the whole trailer against the tractor
usage: python check_forms.py attach <truckform|trailerform|convoyform|armored> | clash
"""
import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vehicle  # noqa: E402
import voxel  # noqa: E402

TOL = 0.5
EQUIP = ("wing", "blade", "core", "cannon")


def load(mode):
    with contextlib.redirect_stdout(io.StringIO()):
        return vehicle.items_for(mode)


def attach(mode):
    items = load(mode)
    boxes = [p.bounding_box() for _, _, p, _ in items]

    def near(a, b):
        return (a.min.X - TOL <= b.max.X and b.min.X - TOL <= a.max.X and a.min.Y - TOL <= b.max.Y and
                b.min.Y - TOL <= a.max.Y and a.min.Z - TOL <= b.max.Z and b.min.Z - TOL <= a.max.Z)

    wanted = ("frame_rail_R", "tframe_floor", "torso_core")
    start = next(i for name in wanted for i, it in enumerate(items) if it[0] == name)
    seen, queue = {start}, [start]
    while queue:
        i = queue.pop()
        for j in range(len(items)):
            if j not in seen and near(boxes[i], boxes[j]) and items[i][2].distance_to(items[j][2]) <= TOL:
                seen.add(j)
                queue.append(j)
    loose = sorted(items[j][0] for j in range(len(items)) if j not in seen)
    print(f"{mode}: pieces {len(items)}, attached {len(seen)}, loose {len(loose)}" + (f": {', '.join(loose)}" if loose else ""), flush=True)


def clash():
    items = load("convoyform")
    parts = {}
    for name, colour, part, group in items:
        if name.endswith("_L"):
            continue
        key = group if group in EQUIP else ("trailer frame" if group == "tframe" else "tractor")
        parts.setdefault(key, []).append((name, voxel.fill(part)))
    union = {k: voxel.union([v for _, v in rows]) for k, rows in parts.items()}

    def report(title, pairs):
        print(title)
        for a, b in pairs:
            shared = union[a][voxel.member(union[a], union[b])]
            if len(shared) < 50:
                print(f"    {a:14s} / {b:14s} {len(shared) / 1000:6.2f} cm^3")
                continue
            worst = {}
            for side in (a, b):
                rows = [(int(voxel.member(shared, v).sum()) if len(v) else 0, n) for n, v in parts[side]]
                worst[side] = ", ".join(f"{n} {c / 1000:.1f}" for c, n in sorted(rows, reverse=True)[:3] if c > 50)
            print(f"    {a:14s} / {b:14s} {len(shared) / 1000:6.2f} cm^3   [{worst[a]}]  x  [{worst[b]}]")

    report("STOWED EQUIPMENT against the trailer frame (right half + centre)",
           [(e, "trailer frame") for e in EQUIP])
    report("STOWED EQUIPMENT against each other", [(a, b) for i, a in enumerate(EQUIP) for b in EQUIP[i + 1:]])
    union["whole trailer"] = voxel.union([union[k] for k in (*EQUIP, "trailer frame")])
    parts["whole trailer"] = [row for k in (*EQUIP, "trailer frame") for row in parts[k]]
    report("COUPLED: whole trailer against the tractor", [("whole trailer", "tractor")])


if __name__ == "__main__":
    if sys.argv[1] == "clash":
        clash()
    else:
        for mode in sys.argv[2:]:
            attach(mode)
