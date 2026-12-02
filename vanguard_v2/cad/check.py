"""
Sanity checks on the V2 appearance model:
  1. floating pieces - every piece must be connected (within TOL mm) to the torso through touching pieces
  2. rough filament estimate per colour (fused volume per colour x PLA density x effective-infill factor)
This is NOT a joint, printability or collision check - there are no joints yet.
"""
import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model  # noqa: E402

TOL = 0.35
DENSITY, FILL = 1.24, 0.42
NAMES = {"A": "orange", "B": "green", "W": "white", "G": "grey", "K": "black", "L": "white (light panels)"}

with contextlib.redirect_stdout(io.StringIO()):
    items = model.export_scale(model.build())
boxes = [p.bounding_box() for _, _, p in items]


def near(a, b):
    return (a.min.X - TOL <= b.max.X and b.min.X - TOL <= a.max.X and a.min.Y - TOL <= b.max.Y and
            b.min.Y - TOL <= a.max.Y and a.min.Z - TOL <= b.max.Z and b.min.Z - TOL <= a.max.Z)


start = next(i for i, (n, _, _) in enumerate(items) if n == "torso_core")
seen, queue = {start}, [start]
while queue:
    i = queue.pop()
    for j in range(len(items)):
        if j not in seen and near(boxes[i], boxes[j]) and items[i][2].distance_to(items[j][2]) <= TOL:
            seen.add(j)
            queue.append(j)
floating = sorted(items[j][0] for j in range(len(items)) if j not in seen)
print(f"pieces: {len(items)}  connected to torso: {len(seen)}  floating: {len(floating)}")
for name in floating:
    print("   floating:", name)

total = 0.0
for key in NAMES:
    group = [p for _, c, p in items if c == key]
    if not group:
        continue
    solids = [s for p in group for s in p.solids()]
    try:
        vol = solids[0].fuse(*solids[1:]).volume if len(solids) > 1 else solids[0].volume
        note = ""
    except Exception:  # noqa: BLE001
        vol, note = sum(s.volume for s in solids), " (unfused)"
    grams = vol / 1000 * DENSITY * FILL
    total += grams
    print(f"  {NAMES[key]:22s} ~{grams:5.0f} g{note}")
print(f"  robot total            ~{total:5.0f} g  (rough: overlaps between colours are counted twice; "
      f"joints and hollowing not designed yet)")
