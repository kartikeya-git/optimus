"""Chest / waist renders from the angles of reference_v16/08_torso_shoulder_waist_mechanical.webp.
Usage: blender -b --factory-startup -P render/render_torso.py -- <scene_dir> <user|ref>"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
src = (HERE / "render.py").read_text(encoding="utf-8")
setup = src[:src.index('shot("match"')]
setup = setup.replace('for p in desc["parts"]:', 'for p in [q for q in desc["parts"] if q["region"] in ("torso", "waist")]:')
setup = setup.replace('    ob.name = p["name"]\n', '    ob.name = p["name"]\n    ob["region"] = p["region"]\n')
exec(compile(setup, "render_setup", "exec"))

bpy.data.objects.remove(floor)
bg.inputs["Color"].default_value = (0.045, 0.05, 0.065, 1)
meshes = [o for o in scene.collection.objects if o.type == "MESH"]
lights = [o for o in scene.collection.objects if o.type == "LIGHT"]
home = [(o, o.location.copy(), o.data.energy, o.data.size) for o in lights]
scene.render.resolution_x = scene.render.resolution_y = 900


def view(name, az, el, regions, persp=False, margin=1.12):
    shown = [o for o in meshes if o["region"] in regions]
    for o in meshes:
        o.hide_render = o not in shown
    pts = [o.matrix_world @ Vector(c) for o in shown for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    mid = (lo + hi) / 2
    size = max(hi.x - lo.x, hi.z - lo.z, hi.y - lo.y) * margin
    for o, loc, energy, area_size in home:
        o.location = mid + (loc - Vector((0, 0, 0.15))) * 0.75
        o.rotation_euler = (mid - o.location).to_track_quat("-Z", "Y").to_euler()
        o.data.energy, o.data.size = energy * 0.58, area_size * 0.75
    a, e = math.radians(az), math.radians(el)
    direction = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    if persp:
        cam.data.type, cam.data.lens = "PERSP", 150
        eye = mid + direction * (size * 4.4)
    else:
        cam.data.type, cam.data.ortho_scale = "ORTHO", size
        eye = mid + direction * 1.0
    cam.location = eye
    cam.rotation_euler = (mid - eye).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(D / f"to_{PAL}_{name}.png")
    bpy.ops.render.render(write_still=True)


view("hero", 18, 6, ("torso", "waist"), persp=True)
view("front", 0, 0, ("torso",))
view("side", 90, 0, ("torso",))
view("back", 180, 0, ("torso",))
view("top", 0, 89.9, ("torso",))
view("bottom", 0, -89.9, ("torso",))
view("waist", 16, -4, ("waist",), persp=True)
print("RENDER DONE")
