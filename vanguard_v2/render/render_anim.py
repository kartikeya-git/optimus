"""Render the frames of cad/animate.py.  blender -b --factory-startup -P render_anim.py -- <anim_dir> [first last]"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
mine = sys.argv[sys.argv.index("--") + 1:]
D = Path(mine[0])
anim = json.loads((D / "anim.json").read_text(encoding="utf-8"))
# reuse the shared scene setup (materials, floor, lights, camera) with an empty part list
(D / "scene.json").write_text(json.dumps({"ref_colours": anim["colours"], "user_colours": anim["colours"], "parts": []}),
                              encoding="utf-8")
sys.argv = ["blender", "--", str(D), "ref"]
src = (HERE / "render.py").read_text(encoding="utf-8")
exec(compile(src[:src.index('shot("match"')], "render_setup", "exec"))

empties = {}
for g in anim["groups"]:
    e = bpy.data.objects.new(g["name"], None)
    scene.collection.objects.link(e)
    empties[g["name"]] = e
    for part in g["parts"]:
        before = set(bpy.data.objects)
        bpy.ops.wm.stl_import(filepath=part["stl"])
        ob = (set(bpy.data.objects) - before).pop()
        ob.data.transform(Matrix.Scale(MM, 4))
        ob.data.materials.append(mats[part["color"]])
        ob.parent = e

floor.location.z = -0.0006
lo, hi = Vector([v * MM for v in anim["lo"]]), Vector([v * MM for v in anim["hi"]])
mid, radius = (lo + hi) / 2, (hi - lo).length / 2
for o in [o for o in scene.collection.objects if o.type == "LIGHT"]:
    grow = max(radius / 0.19, 1.0)
    o.location = mid + (o.location - Vector((0, 0, 0.15))) * grow
    o.rotation_euler = (mid - o.location).to_track_quat("-Z", "Y").to_euler()
    o.data.energy *= grow * grow
    o.data.size *= grow
scene.render.resolution_x, scene.render.resolution_y = 880, 660
scene.cycles.samples = 24
az, el = math.radians(-46), math.radians(16)
direction = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
cam.data.type, cam.data.lens = "PERSP", 70
cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
distance = anim["span"] * MM / 2 / math.tan(math.atan(18.0 / 70)) * 1.62

first = int(mine[1]) if len(mine) > 1 else 0
last = int(mine[2]) if len(mine) > 2 else len(anim["frames"]) - 1
for i in range(first, last + 1):
    for name, values in anim["frames"][i]["mats"].items():
        m = Matrix([values[0:4], values[4:8], values[8:12], values[12:16]])
        m.translation = m.translation * MM
        empties[name].matrix_world = m
    centre = Vector([v * MM for v in anim["frames"][i]["centre"]])
    cam.location = centre + direction * distance
    scene.render.filepath = str(D / f"f{i:03d}.png")
    bpy.ops.render.render(write_still=True)
print("ANIM DONE", first, last)
