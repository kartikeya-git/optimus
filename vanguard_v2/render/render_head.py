"""Head-only renders from the same angles as reference_v16/03_head_and_shoulder_final.webp.
Usage: blender -b --factory-startup -P render/render_head.py -- <scene_dir> <user|ref>
Writes <scene_dir>/head_<palette>_<view>.png (needs "region" in scene.json)."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
src = (HERE / "render.py").read_text(encoding="utf-8")
setup = src[:src.index('shot("match"')]                      # same materials, lights and camera as the full renders
setup = setup.replace('for p in desc["parts"]:', 'for p in [q for q in desc["parts"] if q["region"] == "head"]:')
exec(compile(setup, "render_setup", "exec"))

bpy.data.objects.remove(floor)
bg.inputs["Color"].default_value = (0.045, 0.05, 0.065, 1)
heads = [o for o in scene.collection.objects if o.type == "MESH"]
pts = [o.matrix_world @ Vector(c) for o in heads for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
mid = (lo + hi) / 2
size = max(hi.x - lo.x, hi.z - lo.z, hi.y - lo.y) * 1.14
for lo_ in [o for o in scene.collection.objects if o.type == "LIGHT"]:       # re-aim the lights at the head
    lo_.location = mid + (lo_.location - Vector((0, 0, 0.15))) * 0.6
    lo_.rotation_euler = (mid - lo_.location).to_track_quat("-Z", "Y").to_euler()
    lo_.data.energy *= 0.38
    lo_.data.size *= 0.6
scene.render.resolution_x = scene.render.resolution_y = 900


def view(name, az, el, ortho=True):
    a, e = math.radians(az), math.radians(el)
    direction = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    if ortho:
        shot_at = mid + direction * 1.0
        cam.data.type, cam.data.ortho_scale = "ORTHO", size
    else:
        shot_at = mid + direction * 0.205
        cam.data.type, cam.data.lens = "PERSP", 150
    cam.location = shot_at
    cam.rotation_euler = (mid - shot_at).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(D / f"head_{PAL}_{name}.png")
    bpy.ops.render.render(write_still=True)


view("hero", 14, 3, ortho=False)
view("front", 0, 0)
view("three_quarter", 36, 6)
view("side", 90, 0)
view("back", 180, 4)
view("top", 0, 89.9)
view("bottom", 0, -75)
print("RENDER DONE")
