"""Write one mode as a render scene.  Usage: python show.py <jointed_cache> <body_dir> <out> <robot|truck|robot_noshield>"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import body  # noqa: E402
import cache  # noqa: E402
import modes  # noqa: E402
import scene  # noqa: E402

meta, pieces = cache.load(sys.argv[1]), body.load(sys.argv[2])
mode = sys.argv[4]
if mode == "truck":
    items = modes.truck_items(meta, pieces)
elif mode in ("convoy", "trailer", "winged"):
    import tow
    tdir = sys.argv[5]
    if mode == "winged":
        # winged: the clean robot with its cab, plus every trailer part
        items = modes.robot_items(meta, {k: pieces[k] for k in pieces}, with_shield=False) if "--all" in sys.argv else \
            modes.robot_core(meta, pieces)
        items += [(n, c, p, "T" + m) for n, c, p, m in tow.load(tdir, "winged")]
    else:
        parts = tow.load(tdir, "driving")
        if mode == "trailer":
            parts = tow.old.lower_legs(parts)
        items = [(n, c, p, "T" + m) for n, c, p, m in parts]
        if mode == "convoy":
            items = modes.truck_items(meta, pieces) + items
elif mode == "robot_clean":
    items = modes.robot_core(meta, pieces)
else:
    items = modes.robot_items(meta, pieces, with_shield=mode == "robot")
scene.write(sys.argv[3], items)
