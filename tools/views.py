# blender: render scene dir from arbitrary (az,el) list:  -- <scene_dir> <spec> ... ref truck
import math, sys
from pathlib import Path
import bpy
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
SCENE, SPECS = argv[0], argv[1]
sys.argv = ["x", "--", SCENE, "ref"]
HERE = Path(r"A:/AI-3D/transformers/vanguard_v2/render")
src = (HERE / "render.py").read_text(encoding="utf-8")
__file__ = str(HERE / "render.py")
exec(compile(src[:src.index('shot("match"')], "render_setup", "exec"))
src2 = (HERE / "render_vehicle.py").read_text(encoding="utf-8")
body = src2[src2.index("floor.location.z"):src2.index('if KIND == "truck"')]
exec(body)
floor.hide_render = True
for spec in SPECS.split(","):
    n, az, el = spec.split(":")
    view(n, float(az), float(el), (1000, 800), ortho=True)
print("RENDER DONE")
