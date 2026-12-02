"""Size of every robot body in the straight (neutral) pose, print mm: the volume budget the truck has to hold.
Also saves 1 mm voxels per body to <out>.npz for packing studies. usage: python partsizes.py <out.npz>"""
import contextlib, io, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model, voxel  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    items = model.export_scale(model.neutral(model.build()))
groups = {}
for name, colour, part in items:
    if name.endswith("_L"):
        continue
    groups.setdefault(model.BODY[name], []).append((name, part))
store = {}
print(f"{'body':14s} {'x0':>6s} {'x1':>6s} {'y0':>6s} {'y1':>6s} {'z0':>6s} {'z1':>6s}   W x D x H        filled cm3  (right side + centre)")
for body, pieces in sorted(groups.items()):
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for _, p in pieces:
        bb = p.bounding_box()
        lo = np.minimum(lo, (bb.min.X, bb.min.Y, bb.min.Z)); hi = np.maximum(hi, (bb.max.X, bb.max.Y, bb.max.Z))
    keys = voxel.union([voxel.fill(p) for _, p in pieces])
    store[body] = keys
    d = hi - lo
    print(f"{body:14s} " + " ".join(f"{v:6.1f}" for pair in zip(lo, hi) for v in pair) + f"   {d[0]:5.1f} x {d[1]:5.1f} x {d[2]:5.1f}  {len(keys)/1000:7.1f}")
np.savez_compressed(sys.argv[1], **store)
