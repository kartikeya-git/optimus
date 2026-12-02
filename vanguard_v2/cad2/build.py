"""Build the truck body pieces, hollow them around the jointed folded robot and save them.
Usage: python build.py <jointed_cache> <body_dir> [--no-cut]"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import body  # noqa: E402
import cache  # noqa: E402

meta = cache.load(sys.argv[1])
pieces = body.build(verbose=True)
if "--no-cut" not in sys.argv:
    body.static_cut(pieces, meta, verbose=True)
body.save(pieces, sys.argv[2])
print("saved", sum(len(p.items) for p in pieces.values()), "parts")
