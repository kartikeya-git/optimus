"""All-round audit renders of the whole robot (to find plain or unfinished surfaces).
Usage: blender -b --factory-startup -P render/render_around.py -- <scene_dir> <user|ref>"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
src = (HERE / "render.py").read_text(encoding="utf-8")
exec(compile(src[:src.index('shot("match"')], "render_setup", "exec"))

bpy.data.objects.remove(floor)
bg.inputs["Color"].default_value = (0.17, 0.17, 0.21, 1)
meshes = [o for o in scene.collection.objects if o.type == "MESH"]
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
mid = (lo + hi) / 2
lights = [(o, o.location.copy(), o.data.energy) for o in scene.collection.objects if o.type == "LIGHT"]
scene.render.resolution_x, scene.render.resolution_y = 900, 1200
size = max(hi.z - lo.z, (hi.x - lo.x) * 1.34) * 1.04


def view(name, az, el):
    a, e = math.radians(az), math.radians(el)
    direction = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    spin = a
    for light, loc, energy in lights:                      # keep the light rig facing the camera side
        rel = loc - Vector((0, 0, 0.15))
        light.location = mid + Vector((rel.x * math.cos(spin) - rel.y * math.sin(spin),
                                       rel.x * math.sin(spin) + rel.y * math.cos(spin), rel.z))
        light.rotation_euler = (mid - light.location).to_track_quat("-Z", "Y").to_euler()
        light.data.energy = energy * 1.15
    cam.data.type, cam.data.ortho_scale = "ORTHO", size
    cam.location = mid + direction * 1.2
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(D / f"around_{PAL}_{name}.png")
    bpy.ops.render.render(write_still=True)


for az in (0, 45, 90, 135, 180, 225, 270, 315):
    view(f"{az:03d}", az, 8)
view("low", 30, -18)
view("high", 150, 35)
print("RENDER DONE")
