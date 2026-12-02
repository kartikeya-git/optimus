"""One shoulder (viewer's right, +X) alone, from the angles of the SHOULDER DESIGN sheet.
Usage: blender -b --factory-startup -P render/render_shoulder.py -- <scene_dir> <user|ref>"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
src = (HERE / "render.py").read_text(encoding="utf-8")
setup = src[:src.index('shot("match"')]
setup = setup.replace('for p in desc["parts"]:',
                      'for p in [q for q in desc["parts"] if q["region"] == "shoulder" and q["name"].startswith("sh_") and q["name"].endswith("_R")]:')
exec(compile(setup, "render_setup", "exec"))

bpy.data.objects.remove(floor)
bg.inputs["Color"].default_value = (0.045, 0.05, 0.065, 1)
objs = [o for o in scene.collection.objects if o.type == "MESH"]
pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
mid = (lo + hi) / 2
size = max(hi.x - lo.x, hi.z - lo.z, hi.y - lo.y) * 1.34
for light in [o for o in scene.collection.objects if o.type == "LIGHT"]:
    light.location = mid + (light.location - Vector((0, 0, 0.15))) * 0.7
    light.rotation_euler = (mid - light.location).to_track_quat("-Z", "Y").to_euler()
    light.data.energy *= 0.5
    light.data.size *= 0.7
scene.render.resolution_x = scene.render.resolution_y = 900


def view(name, az, el, persp=False):
    a, e = math.radians(az), math.radians(el)
    direction = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    if persp:
        eye = mid + direction * 0.30
        cam.data.type, cam.data.lens = "PERSP", 150
    else:
        eye = mid + direction * 1.0
        cam.data.type, cam.data.ortho_scale = "ORTHO", size
    cam.location = eye
    cam.rotation_euler = (mid - eye).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(D / f"sh_{PAL}_{name}.png")
    bpy.ops.render.render(write_still=True)


view("hero", 28, 16, persp=True)
view("front", 0, 6)
view("outer", 62, 12)
view("inner", -118, 14)
view("top", 0, 89.9)
view("bottom", 0, -89.9)
view("back", 150, 12)
print("RENDER DONE")
