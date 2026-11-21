"""
Blender Python console helper for the supplementary Bonsai screenshots.
  exec(open(r'...\\bonsai_console.py').read())
  load('sample')  or  load('network')       # opens the IFC file with Bonsai (namespace resets after loading)
  pick('S13')                               # selects and frames the S13 course objects, makes one active
  shot('name')                              # full-window screenshot after 4 s (from bonsai_shot.py)
"""
import bpy
import addon_utils

OUTS = r"C:\Users\Hamad Ali\Documents\Paper from thesis\Paper_Pipeline\06_IFC_BIM_Model\outputs"
FILES = {"sample": OUTS + r"\NI_sample_roads.ifc", "network": OUTS + r"\NI_road_network.ifc"}
for mod in addon_utils.modules():
    if mod.__name__.endswith("bonsai") and not addon_utils.check(mod.__name__)[1]:   # enable once only
        addon_utils.enable(mod.__name__, default_set=True)
exec(open(OUTS.replace("outputs", "scripts") + r"\bonsai_shot.py").read())


def load(which):
    path = FILES[which]

    def f():
        bpy.ops.bim.load_project(filepath=path)
        print("loaded", path)
        return None
    bpy.app.timers.register(f, first_interval=0.5)


def view3d():
    w = bpy.context.window_manager.windows[0]
    for a in w.screen.areas:
        if a.type == "VIEW_3D":
            return w, a, [r for r in a.regions if r.type == "WINDOW"][0]


def pick(token, active_contains="surface", prefix="IfcCourse"):
    objs = [o for o in bpy.context.view_layer.objects if token in o.name and o.name.startswith(prefix)]
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    act = next((o for o in objs if active_contains in o.name), objs[0] if objs else None)
    if act:
        bpy.context.view_layer.objects.active = act
    w, a, r = view3d()
    with bpy.context.temp_override(window=w, area=a, region=r):
        bpy.ops.view3d.view_selected()
    print("picked", [o.name for o in objs][:6], "active:", act.name if act else None)


def props(context="OBJECT"):
    w = bpy.context.window_manager.windows[0]
    for a in w.screen.areas:
        if a.type == "PROPERTIES":
            a.spaces[0].context = context


print("bonsai_console ready: load('sample'|'network'), pick(token), props('OBJECT'|'SCENE'), shot(name)")
