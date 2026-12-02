"""Robot-mode study: each truck piece stays on the robot part it covers.  Usage: python stay.py <jointed_cache> <out> [pieces]"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import body  # noqa: E402
import cache  # noqa: E402
import rig  # noqa: E402
import scene  # noqa: E402

CARRIER = {"cab": ("chest", 0), "pod_R": ("shin", -1), "pod_L": ("shin", 1), "side_R": ("forearm", -1),
           "side_L": ("forearm", 1), "deck": ("pelvis", 0)}
want = sys.argv[3].split(",") if len(sys.argv) > 3 else list(CARRIER)
meta = cache.load(sys.argv[1])
pieces = body.build()
tw, rw = rig.world(rig.TRUCK), rig.world(rig.ROBOT)
items = [(m["name"], m["color"], rig.place(m["part"], rig.matrix_of(rw, m)), "core_" + m["body"]) for m in meta]
for k in want:
    car = CARRIER[k]
    # the robot's own side -1 limb lies on the truck's +X side
    if k.startswith(("pod", "side")):
        sx = 1 if k.endswith("_R") else -1
        cx = {s: (tw[(car[0], s)] @ np.array((s * 40.0, 0, 120.0, 1)))[0] for s in (-1, 1)}
        car = (car[0], max(cx, key=lambda s: sx * cx[s]))
    m = rw[car] @ np.linalg.inv(tw[car])
    items += [(n, c, rig.place(p, m), k) for n, c, p in pieces[k].items]
    print(k, "rides on", car)
scene.write(sys.argv[2], items)
