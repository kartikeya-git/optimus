"""How much of the folded robot sticks out of the clean truck body?  Usage: python fitstudy.py <robot_cache> <out>"""
import sys, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
import numpy as np
from build123d import scale
import cache, rig, scene, spec, truckform

meta = cache.load(sys.argv[1])
w = rig.world(rig.TRUCK)
core = [(m["name"], m["color"], rig.place(m["part"], rig.matrix_of(w, m)), m["body"] + ("_R" if m["side"] > 0 else "_L" if m["side"] < 0 else "")) for m in meta]
for b, l in sorted(collections.defaultdict(list, {}).items()):
    pass
g = collections.defaultdict(list)
for n, c, p, body in core:
    g[body].append(p.bounding_box())
for body, bbs in sorted(g.items()):
    lo = [min(getattr(b.min, a) for b in bbs) for a in "XYZ"]; hi = [max(getattr(b.max, a) for b in bbs) for a in "XYZ"]
    print(f"  {body:18s} x {lo[0]:7.1f}..{hi[0]:6.1f}  y {lo[1]:7.1f}..{hi[1]:6.1f}  z {lo[2]:7.1f}..{hi[2]:6.1f}")
shell = [(n, c, scale(p, by=spec.TRUCK_SCALE, about=(0, 0, 0)), gr) for n, c, p, gr in truckform.build() if gr not in ("whl", "frame")]
scene.write(sys.argv[2] + "_core", core)
scene.write(sys.argv[2] + "_both", core + shell)
