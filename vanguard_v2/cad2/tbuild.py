"""Build the driving trailer and its winged arrangement.  Usage: python tbuild.py <dir>"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tow  # noqa: E402

mods = tow.modules()
halves = tow.old.halves(mods)
tow.save(halves, sys.argv[1], "driving")
print("driving trailer parts", len(halves), flush=True)
wing = tow.winged_items(mods)
tow.save(wing, sys.argv[1], "winged")
print("winged parts", len(wing))
