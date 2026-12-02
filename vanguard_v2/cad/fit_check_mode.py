"""
Connectivity + overlap check for any vehicle / armoured scene.  Usage: python fit_check_mode.py <trailer|convoy|armored>
"""
import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vehicle  # noqa: E402

mode = sys.argv[1]
TOL = 0.5
with contextlib.redirect_stdout(io.StringIO()):
    items = vehicle.items_for(mode)
boxes = [p.bounding_box() for _, _, p, _ in items]


def near(a, b, t=TOL):
    return (a.min.X - t <= b.max.X and b.min.X - t <= a.max.X and a.min.Y - t <= b.max.Y and b.min.Y - t <= a.max.Y and
            a.min.Z - t <= b.max.Z and b.min.Z - t <= a.max.Z)


start = next(i for i, it in enumerate(items) if it[0] in ("torso_core", "floor_cross_front"))
seen, queue = {start}, [start]
while queue:
    i = queue.pop()
    for j in range(len(items)):
        if j not in seen and near(boxes[i], boxes[j]) and items[i][2].distance_to(items[j][2]) <= TOL:
            seen.add(j)
            queue.append(j)
loose = sorted(items[j][0] for j in range(len(items)) if j not in seen)
print(f"{mode}: pieces {len(items)}, connected {len(seen)}, loose {len(loose)}" + (f": {', '.join(loose[:16])}" if loose else ""))

# overlap between the parts that move apart: tractor vs trailer, or armour vs robot
if mode in ("convoy", "armored") and "--connect-only" not in sys.argv:
    trailer_groups = {"wing", "blade", "core", "cannon", "bogie"}
    a_set = [(i, it) for i, it in enumerate(items) if it[3] in trailer_groups and not it[0].endswith("_L")]
    b_set = [(i, it) for i, it in enumerate(items) if it[3] not in trailer_groups]
    hits = {}
    for i, a in a_set:
        for j, b in b_set:
            if not near(boxes[i], boxes[j], -0.3):
                continue
            common = a[2] & b[2]
            vol = 0.0 if common is None else sum(s.volume for s in common.solids())
            if vol > 2.0:
                hits[(a[0], b[0])] = vol
    other = "tractor" if mode == "convoy" else "robot"
    print(f"trailer parts overlapping the {other} (right half): {sum(hits.values()) / 1000:.1f} cm^3 in {len(hits)} piece pairs")
    for (a, b), v in sorted(hits.items(), key=lambda kv: -kv[1])[:6]:
        print(f"   {a:24s} x {b:28s} {v / 1000:5.2f}")
