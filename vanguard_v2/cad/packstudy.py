"""
CAN THE ROBOT PACK INTO THE TRUCK?  A volume budget, 2 mm voxels, print scale.

Truck space  = the "visual hull" of truckform without its wheels: every point that lies inside the side outline AND
               the front outline AND the top outline.  That is MORE room than the truck really has (it ignores the
               gaps under the chassis), so it favours packing.
Robot        = all robot bodies except its six wheels (the truck's wheels are the robot's wheels), as modelled
               (solid), and again as a 2 mm skin, which is roughly what hollow printed parts would occupy.
usage: python packstudy.py
"""
import contextlib
import io
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model  # noqa: E402
import truckform  # noqa: E402
import voxel  # noqa: E402

RES = 2.0
WHEELS = ("wheel_front", "wheel_rear", "shoulder_wheel")


def grid(keys):
    idx = np.floor((voxel.centres_of(keys, RES) - voxel.ORIGIN) / RES).astype(int)
    lo, hi = idx.min(0), idx.max(0)
    g = np.zeros(hi - lo + 1, bool)
    g[tuple((idx - lo).T)] = True
    return g


def fill_spans(mask):
    """Fill each outline between its first and last cell, along both directions."""
    a = np.maximum.accumulate(mask, 0) & np.maximum.accumulate(mask[::-1], 0)[::-1]
    b = np.maximum.accumulate(mask, 1) & np.maximum.accumulate(mask[:, ::-1], 1)[:, ::-1]
    return a & b


with contextlib.redirect_stdout(io.StringIO()):
    truck = truckform.build()
    robot = model.export_scale(model.build())
BODY = dict(model.BODY)

shell = voxel.union([voxel.fill(p, RES) for n, c, p, g in truck if g != "whl"])
g = grid(shell)
side, front, top = fill_spans(g.any(0)), fill_spans(g.any(1)), fill_spans(g.any(2))
hull = side[None, :, :] & front[:, None, :] & top[:, :, None]
cell = RES ** 3 / 1000.0
truck_space = hull.sum() * cell

bodies = {}
for n, c, p in robot:
    if BODY[n] not in WHEELS:
        bodies.setdefault(BODY[n], []).append(voxel.fill(p, RES))
union = voxel.union([voxel.union(v) for v in bodies.values()])
r = np.pad(grid(union), 1)
core = r.copy()
for axis in range(3):
    core &= np.roll(r, 1, axis) & np.roll(r, -1, axis)
solid, skin = r.sum() * cell, (r & ~core).sum() * cell

print(f"truck space (generous upper bound)          {truck_space:7.0f} cm^3")
print(f"robot without wheels, as modelled (solid)   {solid:7.0f} cm^3   = {100 * solid / truck_space:4.0f} % of the truck space")
print(f"robot without wheels, as a 2 mm hollow skin {skin:7.0f} cm^3   = {100 * skin / truck_space:4.0f} % of the truck space")
print("largest bodies (both sides), solid cm^3:")
for name, v in sorted(bodies.items(), key=lambda kv: -len(voxel.union(kv[1])))[:7]:
    print(f"   {name:12s} {len(voxel.union(v)) * cell:6.0f}")

# the legs have to become the truck's rear (behind the cab); compare just those two
idx_lo = np.floor((voxel.centres_of(shell, RES) - voxel.ORIGIN) / RES).astype(int).min(0)
ys = voxel.ORIGIN[1] + (idx_lo[1] + np.arange(hull.shape[1]) + 0.5) * RES
rear_space = hull[:, ys >= 160.0, :].sum() * cell
legs = sum(len(voxel.union(bodies[b])) for b in ("thigh", "shin", "foot")) * cell
print(f"truck space behind the cab (y >= 160 mm)    {rear_space:7.0f} cm^3")
print(f"legs and feet, solid, without wheels        {legs:7.0f} cm^3   = {100 * legs / rear_space:4.0f} % of that rear space")
