"""
Headless Blender GPU render of a scene.json from cad/blockout.py.
Usage: blender -b --factory-startup -P render/render.py -- <scene_dir> <user|ref>
Writes <scene_dir>/<palette>_{match,front,side,back,three_quarter}.png
"match" uses a low perspective camera similar to the reference image.
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
D, PAL = Path(argv[0]), argv[1]
MM = 0.001
desc = json.loads((D / "scene.json").read_text(encoding="utf-8"))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "OPTIX"
scene.cycles.device = "GPU"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1000, 1316
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.17, 0.17, 0.21, 1)

mats = {}
for key, rgb in desc[f"{PAL}_colours"].items():
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = 0.34
    b.inputs["Metallic"].default_value = 0.5 if key == "G" else 0.12
    if key == "L" and PAL == "ref":
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = 0.75
    bev = m.node_tree.nodes.new("ShaderNodeBevel")
    bev.inputs["Radius"].default_value = 0.0004
    m.node_tree.links.new(bev.outputs["Normal"], b.inputs["Normal"])
    mats[key] = m

for p in desc["parts"]:
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=p["stl"])
    ob = (set(bpy.data.objects) - before).pop()
    ob.name = p["name"]
    ob.data.transform(Matrix.Scale(MM, 4))
    ob.data.materials.append(mats[p["color"]])

bpy.ops.mesh.primitive_plane_add(size=6.0)
floor = bpy.context.active_object
fm = bpy.data.materials.new("floor")
fm.use_nodes = True
fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.16, 0.19, 1)
fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5
floor.data.materials.append(fm)


def area(loc, energy, size, colour=(1, 1, 1)):
    ld = bpy.data.lights.new("a", "AREA")
    ld.energy, ld.size, ld.color = energy, size, colour
    lo = bpy.data.objects.new("a", ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector((0, 0, 0.15)) - lo.location).to_track_quat("-Z", "Y").to_euler()


area((0.69, -0.94, 0.78), 17.0, 0.44)
area((-0.88, -0.56, 0.44), 7.0, 0.75, (0.86, 0.9, 1.0))
area((-0.38, 0.81, 0.69), 14.0, 0.44, (1.0, 0.93, 0.86))
area((0.95, 0.30, 0.30), 7.5, 0.5)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_start = 0.01


def shot(name, eye, target, lens=None, ortho=None):
    cam.data.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cam.data.ortho_scale = ortho
    else:
        cam.data.lens = lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(D / f"{PAL}_{name}.png")
    bpy.ops.render.render(write_still=True)


shot("match", (0.0, -1.19, 0.20), (0.0, 0.0, 0.160), lens=105)
shot("three_quarter", (0.72, -0.95, 0.30), (0.0, 0.0, 0.156), lens=105)
shot("side", (1.4, 0.0, 0.158), (0.0, 0.0, 0.158), ortho=0.348)
shot("back", (0.0, 1.19, 0.21), (0.0, 0.0, 0.160), lens=105)
shot("bust", (0.27, -0.62, 0.300), (0.0, -0.005, 0.248), lens=150)
shot("lower", (0.30, -0.78, 0.17), (0.02, 0.0, 0.085), lens=135)
print("RENDER DONE")
