"""blender -b --factory-startup -P render_fold.py -- <scene_dir>   renders fold_###.png from frames.json"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

SCENE = sys.argv[sys.argv.index("--") + 1]
sys.argv = ["x", "--", SCENE, "ref"]
HERE = Path(r"A:/AI-3D/transformers/vanguard_v2/render")
__file__ = str(HERE / "render.py")
src = (HERE / "render.py").read_text(encoding="utf-8")
exec(compile(src[:src.index('shot("match"')], "render_setup", "exec"))
data = json.loads((D / "frames.json").read_text(encoding="utf-8"))
scene.cycles.samples = 24
scene.render.resolution_x, scene.render.resolution_y = 1000, 640
parts = [(o, o.name.split("__")[0]) for o in scene.collection.objects if o.type == "MESH" and o is not floor]


def mat(rows):
    m = Matrix(rows)
    m.translation = m.translation * MM
    return m


bpy.context.view_layer.update()
pts = []
for fr in data["frames"]:
    for o, g in parts:
        m = mat(fr["mats"][g]) if g in fr["mats"] else Matrix()
        pts += [m @ Vector(c) for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
mid = (lo + hi) / 2
floor.location.z = -0.0002
grow = max((hi - lo).length / 2 / 0.19, 1.0)
for o in [o for o in scene.collection.objects if o.type == "LIGHT"]:
    rel = (o.location - Vector((0, 0, 0.15))) * grow
    o.location = mid + rel
    o.rotation_euler = (mid - o.location).to_track_quat("-Z", "Y").to_euler()
    o.data.energy, o.data.size = o.data.energy * grow * grow, o.data.size * grow
a, e = math.radians(-34), math.radians(30)
direction = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
forward = -direction
right = forward.cross(Vector((0, 0, 1))).normalized()
up = right.cross(forward)
xs, ys = [(p - mid).dot(right) for p in pts], [(p - mid).dot(up) for p in pts]
need = max(max(xs) - min(xs), (max(ys) - min(ys)) * 1000 / 640) * 1.14
cam.data.type, cam.data.ortho_scale = "ORTHO", need
cam.rotation_euler = forward.to_track_quat("-Z", "Y").to_euler()
cam.location = mid + right * ((max(xs) + min(xs)) / 2) + up * ((max(ys) + min(ys)) / 2 + need * 0.018) + direction * 3.0
for k, fr in enumerate(data["frames"]):
    for o, g in parts:
        o.matrix_world = mat(fr["mats"][g]) if g in fr["mats"] else Matrix()
        o.hide_render = g in fr.get("hide", [])
    scene.render.filepath = str(D / f"fold_{k:03d}.png")
    bpy.ops.render.render(write_still=True)
print("RENDER DONE")
