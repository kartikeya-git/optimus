"""
Fit check for truck mode:
  1. every piece must be connected to the rest of the truck (nothing floating)
  2. overlap between the packed robot bodies, and between robot bodies and the new vehicle parts - each one is space
     the transforming design still has to solve (hollowing, re-layout or a different fold)
  3. ground clearance
Usage: python fit_vehicle.py
"""
import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import truck  # noqa: E402

TOL = 0.5
with contextlib.redirect_stdout(io.StringIO()):
    items = truck.build()
boxes = [p.bounding_box() for _, _, p, _ in items]


def near(a, b, t=TOL):
    return (a.min.X - t <= b.max.X and b.min.X - t <= a.max.X and a.min.Y - t <= b.max.Y and b.min.Y - t <= a.max.Y and
            a.min.Z - t <= b.max.Z and b.min.Z - t <= a.max.Z)


start = next(i for i, it in enumerate(items) if it[0] == "torso_core")
seen, queue = {start}, [start]
while queue:
    i = queue.pop()
    for j in range(len(items)):
        if j not in seen and near(boxes[i], boxes[j]) and items[i][2].distance_to(items[j][2]) <= TOL:
            seen.add(j)
            queue.append(j)
loose = [items[j] for j in range(len(items)) if j not in seen]
groups = {}
for n, _, _, g in loose:
    groups.setdefault(g, []).append(n)
print(f"pieces {len(items)}, connected {len(seen)}, not touching the main assembly: {len(loose)}")
for g, names in sorted(groups.items()):
    print(f"   {g:14s} {len(names):4d}  e.g. {', '.join(sorted(names)[:4])}")

low = sorted((b.min.Z, it[0], it[3]) for it, b in zip(items, boxes) if "tyre" not in it[0])[:3]
print("lowest non-tyre pieces (mm above the road):", ", ".join(f"{n} {z:.1f}" for z, n, _ in low))

pairs = {}
use = [(i, it) for i, it in enumerate(items) if not it[0].endswith("_L")]
for k, (i, a) in enumerate(use):
    for j, b in use[k + 1:]:
        if a[3] == b[3] or not near(boxes[i], boxes[j], -0.3):
            continue
        common = a[2] & b[2]
        vol = 0.0 if common is None else sum(s.volume for s in common.solids())
        if vol > 2.0:
            key = tuple(sorted((a[3], b[3])))
            pairs[key] = pairs.get(key, 0.0) + vol
print("overlap between groups, right half, cm^3 (needs redesign unless it is a joint or a mount):")
for key, vol in sorted(pairs.items(), key=lambda kv: -kv[1]):
    if vol / 1000 >= 0.2:
        print(f"   {key[0]:12s} / {key[1]:12s} {vol / 1000:6.1f}")
