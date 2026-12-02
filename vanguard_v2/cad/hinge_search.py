"""Find workable hinge placements with the voxel model: (1) shoulder-outward hinge height and inset,
(2) how far the spine has to slide apart before the chest-to-hips truck fold clears."""
import contextlib
import io
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    import movement as mv  # noqa: E402  (runs the joint table once; its voxel data is reused)
import voxel  # noqa: E402

names = mv.names
moving = [n for n in names if mv.BODY[n] in ("shoulder", "shoulder_wheel") + mv.ARMS and n.endswith("_R")]
fixed = [n for n in names if n not in set(moving) and mv.BODY[n] != "skirt"]
print("shoulder outward: furthest clear angle for each hinge position (design mm)")
best = []
for x in (32.0, 36.0, 40.0):
    for z in (206.0, 214.0, 220.0, 226.0):
        free, _, who = mv.sweep(moving, fixed, mv.at((x, 0.0, z)), mv.Y, 24, -1, 90)
        best.append((free, -z, x, z, who))
        print(f"   hinge x={x:4.0f} z={z:4.0f}: {free:3d} deg  {', '.join(who)}")
free, _, x, z, who = max(best)
print(f"   best: x={x:.0f} z={z:.0f} -> {free} deg")

lower = [n for n in names if mv.BODY[n] in ("pelvis", "skirt", "waist_rotor") + mv.LEG]
wall = voxel.union([mv.VOX[n] for n in names if mv.BODY[n] in ("chest", "head")])
pts = voxel.centres_of(voxel.union([mv.VOX[n] for n in lower]), mv.RES)
pivot0 = mv.at((0, 1.0, 176.0))
turned = mv.rotate(pts, pivot0, mv.Z, 180)
print("truck fold: spine extension needed before the chest-to-hips hinge clears all 90 degrees (print mm)")
for slide in (0, 10, 20, 30, 40, 50, 60):
    shift = np.array((0.0, 0.0, -float(slide)))
    for sign in (1, -1):
        def overlap(a, shift=shift, sign=sign):
            p = mv.rotate(turned + shift, pivot0 + shift * 0.5, mv.X, sign * a)
            keys = voxel.keys_of(p, mv.RES)
            return float(voxel.member(keys, wall).sum())
        worst = max(overlap(a) for a in range(0, 91, 10))
        print(f"   slide {slide:2d} mm, direction {sign:+d}: worst overlap along the path {worst / 1000:6.1f} cm3")
