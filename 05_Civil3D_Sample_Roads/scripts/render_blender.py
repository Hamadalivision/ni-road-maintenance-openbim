"""
Blender (5.x) headless render of the sample-road scenes prepared by render_prep.py.

  blender -b --python render_blender.py

LiDAR terrain (grey-green, vertical exaggeration VEX) with the carriageway on top, coloured by the
regulating thickness needed to restore cross-fall (band rule). Writes outputs/render/<name>_raw.png;
render_compose.py adds the colour bar and labels.
"""
import math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent if "__file__" in dir() else Path.cwd()
RDIR = HERE.parent / "outputs" / "render"
VEX = 3.0          # vertical exaggeration
VIEW = {"S12_roundabout": (-0.35, -0.55, 0.9), "S01_M2_motorway": (-0.45, -0.6, 0.8)}
DIST = {"S12_roundabout": 2.3, "S01_M2_motorway": 0.75, "S13_A_single": 1.0}
LIFT = 0.04        # road drawn 4 cm above terrain (after exaggeration) to avoid z-fighting
# regulating thickness colour stops (mm, sRGB) - must match render_compose.py
STOPS = [(0, (0.80, 0.80, 0.80)), (10, (1.00, 0.93, 0.60)), (30, (0.99, 0.60, 0.25)),
         (60, (0.85, 0.20, 0.10)), (100, (0.45, 0.00, 0.05))]


def srgb_to_lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def cmap(mm):
    xs = np.array([s[0] for s in STOPS], float)
    cs = np.array([s[1] for s in STOPS], float)
    out = np.stack([np.interp(np.clip(mm, 0, xs[-1]), xs, cs[:, k]) for k in range(3)], -1)
    return srgb_to_lin(out)


def make_mesh(name, v, f):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in v], [], [tuple(q) for q in f])
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    return ob, me


def material(name, base=None, attr=None, rough=0.8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    if attr:
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_name = attr
        a.attribute_type = "GEOMETRY"
        nt.links.new(a.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*base, 1.0)
    return m


def scene(name):
    d = np.load(RDIR / f"{name}.npz")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    tv = d["terrain_v"].copy(); tv[:, 2] *= VEX
    rv = d["road_v"].copy(); rv[:, 2] = rv[:, 2] * VEX + LIFT
    terr, _ = make_mesh("terrain", tv, d["terrain_f"])
    terr.data.materials.append(material("terrain", base=srgb_to_lin((0.55, 0.62, 0.50)), rough=0.95))
    road, me = make_mesh("road", rv, d["road_f"])
    col = me.color_attributes.new("reg", "FLOAT_COLOR", "POINT")
    rgb = cmap(d["road_c"])
    col.data.foreach_set("color", np.c_[rgb, np.ones(len(rgb))].ravel().astype(np.float32))
    road.data.materials.append(material("road", attr="reg", rough=0.6))
    # world and light
    world = bpy.data.worlds.new("w"); sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.92, 0.94, 0.97, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    sun_d = bpy.data.lights.new("sun", "SUN"); sun_d.energy = 3.5; sun_d.angle = math.radians(8)
    sun = bpy.data.objects.new("sun", sun_d); bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), 0, math.radians(135))
    # camera: oblique, framed on the road
    lo, hi = rv.min(0), rv.max(0)
    ctr = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    ext = float(max(hi[0] - lo[0], hi[1] - lo[1]))
    cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 50; cam_d.clip_end = 10000
    cam = bpy.data.objects.new("cam", cam_d); bpy.context.collection.objects.link(cam)
    dirn = Vector(VIEW.get(name, (-0.55, -0.75, 0.62))).normalized()
    cam.location = ctr + dirn * ext * DIST.get(name, 1.25)
    cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    # render settings
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1800, 1100
    sc.view_settings.view_transform = "Standard"
    sc.render.film_transparent = False
    sc.render.filepath = str(RDIR / f"{name}_raw.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name)


for nm in ["S12_roundabout", "S01_M2_motorway", "S13_A_single"]:
    scene(nm)
