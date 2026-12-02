"""Quick look: the robot's own pieces posed by the rig.  Usage: python pose_core.py <cache> <out_dir> <ROBOT|TRUCK>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cache  # noqa: E402
import rig  # noqa: E402
import scene  # noqa: E402

meta = cache.load(sys.argv[1])
w = rig.world(getattr(rig, sys.argv[3]))
scene.write(sys.argv[2], [(m["name"], m["color"], rig.place(m["part"], rig.matrix_of(w, m)), m["body"]) for m in meta])
