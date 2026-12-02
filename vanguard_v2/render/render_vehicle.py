"""Vehicle / mode renders, auto-framed.  Usage: blender -b --factory-startup -P render_vehicle.py -- <scene_dir> <ref|user> <set>
set = truck (hero, rear34, left, front, rear, top) or robot (front, back, three_quarter, rear34)."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
KIND = sys.argv[-1]
sys.argv = sys.argv[:-1]
src = (HERE / "render.py").read_text(encoding="utf-8")
exec(compile(src[:src.index('shot("match"')], "render_setup", "exec"))

floor.location.z = -0.0002
meshes = [o for o in scene.collection.objects if o.type == "MESH" and o is not floor]
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
mid = (lo + hi) / 2
radius = (hi - lo).length / 2
lights = [(o, o.location.copy(), o.data.energy, o.data.size) for o in scene.collection.objects if o.type == "LIGHT"]
grow = max(radius / 0.19, 1.0)


def view(name, az, el, res=(1400, 900), lens=85, ortho=False, fill=1.04):
    a, e = math.radians(az), math.radians(el)
    direction = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    for light, loc, energy, size in lights:
        rel = (loc - Vector((0, 0, 0.15))) * grow
        light.location = mid + Vector((rel.x * math.cos(a) - rel.y * math.sin(a), rel.x * math.sin(a) + rel.y * math.cos(a),
                                       rel.z))
        light.rotation_euler = (mid - light.location).to_track_quat("-Z", "Y").to_euler()
        light.data.energy, light.data.size = energy * grow * grow, size * grow
    scene.render.resolution_x, scene.render.resolution_y = res
    forward = -direction
    right = forward.cross(Vector((0, 0, 1))) if abs(forward.z) < 0.999 else Vector((1, 0, 0))
    right.normalize()
    up = right.cross(forward)
    xs = [(p - mid).dot(right) for p in pts]
    ys = [(p - mid).dot(up) for p in pts]
    aspect = res[0] / res[1]
    need = max(max(xs) - min(xs), (max(ys) - min(ys)) * aspect) * fill
    centre = mid + right * ((max(xs) + min(xs)) / 2) + up * ((max(ys) + min(ys)) / 2)
    cam.rotation_euler = forward.to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type, cam.data.ortho_scale = "ORTHO", need if aspect >= 1 else need / aspect
        cam.location = centre + direction * 2.0
    else:
        cam.data.type, cam.data.lens = "PERSP", lens
        half = math.atan(18.0 / lens)                      # 36 mm sensor on the longer image side
        span = need if aspect >= 1 else need / aspect
        cam.location = centre + direction * (span / 2 / math.tan(half) + radius * 0.55)
    scene.render.filepath = str(D / f"v_{PAL}_{name}.png")
    bpy.ops.render.render(write_still=True)


if KIND == "truck":
    view("hero", -38, 17)
    view("rear34", 140, 20)
    view("left", 90, 2, (1600, 700), ortho=True)
    view("front", 0, 4, (900, 900), ortho=True)
    view("rear", 180, 4, (900, 900), ortho=True)
    view("top", 90, 89.9, (1600, 700), ortho=True)
else:
    view("front", 0, 5, (1300, 1100))
    view("back", 180, 6, (1300, 1100))
    view("three_quarter", -32, 12, (1300, 1100))
    view("rear34", 148, 14, (1300, 1100))
print("RENDER DONE")
