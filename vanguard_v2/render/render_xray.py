"""See-through joint map: joint hardware solid orange, everything else faint glass.
Usage: blender -b --factory-startup -P render_xray.py -- <scene_dir> ref robot"""
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
source = (HERE / "render_vehicle.py").read_text(encoding="utf-8")
source = source.replace('HERE = Path(__file__).resolve().parent\n', '')


def paint():
    def mat(name, rgb, alpha, glow):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (*rgb, 1.0)
        b.inputs["Alpha"].default_value = alpha
        b.inputs["Roughness"].default_value = 0.5
        b.inputs["Emission Color"].default_value = (*rgb, 1.0)
        b.inputs["Emission Strength"].default_value = glow
        if alpha < 1 and hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
        return m
    solid = mat("joint", (1.0, 0.22, 0.0), 1.0, 0.7)
    glass = mat("glass", (0.55, 0.65, 0.8), 0.035, 0.0)
    for o in bpy.context.scene.collection.objects:
        if o.type == "MESH" and o.name != "floor" and o is not floor_ref[0]:
            o.data.materials.clear()
            o.data.materials.append(solid if "__j_" in o.name else glass)


floor_ref = [None]
source = source.replace('floor.location.z = -0.0002\n', 'floor.location.z = -0.0002\nfloor_ref[0] = floor\npaint()\n')
exec(compile(source, "xray", "exec"))
