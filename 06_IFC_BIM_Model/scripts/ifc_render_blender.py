"""Blender: render the IfcCourse cut-away exported by ifc_render.py.  blender -b --python ifc_render_blender.py"""
import math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

R = Path(__file__).resolve().parents[1] / "outputs" / "render"
SAMPLE, VEX = "S13", 10.0
COL = {"surface course 40 mm": (0.18, 0.22, 0.28), "binder course AC 60 mm": (0.63, 0.68, 0.75),
       "regulating course": (0.87, 0.42, 0.13)}

d = np.load(R / f"{SAMPLE}_ifc_courses.npz")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
allv = []
for i, nm in enumerate(d["names"]):
    v = d[f"{i}_v"].copy()
    v[:, 2] *= VEX
    fa = d[f"{i}_f"]
    used = np.unique(fa)
    remap = -np.ones(len(v), int)
    remap[used] = np.arange(len(used))
    me = bpy.data.meshes.new(str(nm))
    me.from_pydata([tuple(p) for p in v[used]], [], [tuple(remap[t]) for t in fa])
    me.update()
    ob = bpy.data.objects.new(str(nm), me)
    bpy.context.collection.objects.link(ob)
    m = bpy.data.materials.new(str(nm))
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[c ** 2.2 for c in COL[str(nm)]], 1)
    b.inputs["Roughness"].default_value = 0.7
    ob.data.materials.append(m)
    allv.append(v[used])
V = np.vstack(allv)
lo, hi = V.min(0), V.max(0)
ctr = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
ext = float(np.linalg.norm(hi[:2] - lo[:2]))
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.95, 0.96, 0.98, 1)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3.0
sun.rotation_euler = (math.radians(45), 0, math.radians(120)); bpy.context.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam)
cam.data.lens = 28
# look at the start face (cut end) obliquely
st = d["start"].copy(); st[2] *= VEX
start = Vector(tuple(st))
fwd = Vector((ctr.x - start.x, ctr.y - start.y, 0)).normalized()        # along the road, from the cut face
side = Vector((-fwd.y, fwd.x, 0))
target = start + fwd * 6.0
cam.location = start - fwd * 9.0 + side * 4.0 + Vector((0, 0, 4.0))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1800, 1000
sc.view_settings.view_transform = "Standard"
sc.render.filepath = str(R / f"{SAMPLE}_ifc_raw.png")
bpy.ops.render.render(write_still=True)
print("rendered")
