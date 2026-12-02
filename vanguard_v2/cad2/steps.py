"""Scenes for the pictures of the movement and of the joints.  Usage: python steps.py <jointed_cache> <out_prefix>"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tow  # noqa: E402,F401

import cache  # noqa: E402
import rig  # noqa: E402
import scene  # noqa: E402
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("movetest", Path(__file__).resolve().parent / "sim.py")
sim = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(sim)

meta = cache.load(sys.argv[1])


def posed(pose, recolour=None):
    w = rig.world(pose)
    return [(m["name"], recolour(m) if recolour else m["color"], rig.place(m["part"], rig.matrix_of(w, m)), m["body"])
            for m in meta if m["body"] != "rifle"]


pose = rig.pose()
scene.write(sys.argv[2] + "0", posed(pose))
for i, (title, change) in enumerate(sim.STAGES):
    pose.update(change)
    scene.write(sys.argv[2] + str(i + 1), posed(pose))
scene.write(sys.argv[2] + "7", posed({**pose, "lie": 1}))
# the joint map: every piece of joint hardware in amber on a pale robot
scene.write(sys.argv[2] + "j", posed(rig.pose(), lambda m: "A" if m["region"] == "joint" else "W"))
