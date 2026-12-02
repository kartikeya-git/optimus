"""Truck preview: folded robot + body pieces.  Usage: python preview.py <robot_cache> <out> [--cut]"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import body  # noqa: E402
import cache  # noqa: E402
import rig  # noqa: E402
import scene  # noqa: E402

rig.TRUCK.update(arm_pitch=152)
meta = cache.load(sys.argv[1])
pieces = body.build(verbose=True)
if "--cut" in sys.argv:
    body.static_cut(pieces, meta, verbose=True)
w = rig.world(rig.TRUCK)
items = [(m["name"], m["color"], rig.place(m["part"], rig.matrix_of(w, m)), "core_" + m["body"]) for m in meta]
items += [(n, c, p, k) for k, pc in pieces.items() for n, c, p in pc.items]
scene.write(sys.argv[2], items)
