"""Leg and foot renders (one leg = the +X side).
Usage: blender -b --factory-startup -P render/render_leg.py -- <scene_dir> <user|ref>"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
src = (HERE / "render.py").read_text(encoding="utf-8")
setup = src[:src.index('shot("match"')]
setup = setup.replace('for p in desc["parts"]:',
                      'for p in [q for q in desc["parts"] if q["region"] == "legs"]:')
exec(compile(setup, "render_setup", "exec"))

bpy.data.objects.remove(floor)
bg.inputs["Color"].default_value = (0.17, 0.17, 0.21, 1)
meshes = [o for o in scene.collection.objects if o.type == "MESH"]
lights = [o for o in scene.collection.objects if o.type == "LIGHT"]
home = [(o, o.location.copy(), o.data.energy, o.data.size) for o in lights]
one = [o for o in meshes if o.name.endswith("_R")]
both = meshes
foot = [o for o in one if o.name.startswith(("foot_", "ankle", "toe_", "heel"))]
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
        o.location = mid + (loc - Vector((0, 0, 0.15))) * 0.8
        o.rotation_euler = (mid - o.location).to_track_quat("-Z", "Y").to_euler()
        o.data.energy, o.data.size = energy * 0.65, area_size * 0.8
    a, e = math.radians(az), math.radians(el)
    direction = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.data.type, cam.data.ortho_scale = "ORTHO", size
    cam.location = mid + direction * 1.0
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(D / f"leg_{PAL}_{name}.png")
    bpy.ops.render.render(write_still=True)


view("front", one, 0, 3)
view("side", one, 90, 3)
view("rear", both, 180, 5)
view("three_quarter", one, 40, 12)
view("foot", foot, 28, 20, 1.15)
view("inner", one, -90, 5)
print("RENDER DONE")
