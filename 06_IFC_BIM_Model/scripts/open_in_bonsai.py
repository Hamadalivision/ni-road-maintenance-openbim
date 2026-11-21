"""
Open an IFC file in Blender with the Bonsai add-on (for screenshots of the model in a BIM tool).
  blender --python open_in_bonsai.py -- <path to .ifc>
"""
import sys
import bpy
import addon_utils

path = sys.argv[sys.argv.index("--") + 1]
for mod in addon_utils.modules():
    if mod.__name__.endswith("bonsai"):
        addon_utils.enable(mod.__name__, default_set=True)
        print("enabled", mod.__name__)


def load():
    bpy.ops.bim.load_project(filepath=path)
    print("loaded", path)
    return None


bpy.app.timers.register(load, first_interval=2.0)
