"""Arm and rifle renders. The reference only shows them from the front, so "front" and "rifle" are compared with it
and the other views are there to judge the shape.
Usage: blender -b --factory-startup -P render/render_arm.py -- <scene_dir> <user|ref>"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
src = (HERE / "render.py").read_text(encoding="utf-8")
setup = src[:src.index('shot("match"')]
setup = setup.replace('for p in desc["parts"]:',
                      'for p in [q for q in desc["parts"] if q["region"] == "arms" and not q["name"].startswith("stack")]:')
exec(compile(setup, "render_setup", "exec"))

bpy.data.objects.remove(floor)
bg.inputs["Color"].default_value = (0.17, 0.17, 0.21, 1)
meshes = [o for o in scene.collection.objects if o.type == "MESH"]
lights = [o for o in scene.collection.objects if o.type == "LIGHT"]
home = [(o, o.location.copy(), o.data.energy, o.data.size) for o in lights]
right = [o for o in meshes if o.name.endswith("_R")]
holding = [o for o in meshes if o.name.endswith("_L") or o.name.startswith("rifle")]
rifle_only = [o for o in meshes if o.name.startswith("rifle")]
scene.render.resolution_x, scene.render.resolution_y = 700, 1000


def view(name, shown, az, el, margin=1.08):
    for o in meshes:
        o.hide_render = o not in shown
    pts = [o.matrix_world @ Vector(c) for o in shown for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    mid = (lo + hi) / 2
    size = max((hi.z - lo.z), max(hi.x - lo.x, hi.y - lo.y) * 1.43) * margin
    for o, loc, energy, area_size in home:
        o.location = mid + (loc - Vector((0, 0, 0.15))) * 0.75
        o.rotation_euler = (mid - o.location).to_track_quat("-Z", "Y").to_euler()
        o.data.energy, o.data.size = energy * 0.55, area_size * 0.75
    a, e = math.radians(az), math.radians(el)
    direction = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.data.type, cam.data.ortho_scale = "ORTHO", size
    cam.location = mid + direction * 1.0
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(D / f"arm_{PAL}_{name}.png")
    bpy.ops.render.render(write_still=True)


view("front", right, 0, 3)
view("rifle", holding, 0, 3)
view("three_quarter", right, 40, 10)
view("outer", right, 90, 5)
view("back", right, 180, 5)
view("rifle_side", rifle_only, -62, 8)
print("RENDER DONE")
