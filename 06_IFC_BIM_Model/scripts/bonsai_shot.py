"""
Helper for Blender's Python console: full-resolution window screenshots for the paper.
  exec(open(r'...\\bonsai_shot.py').read())
  shot('name')          # captures the whole Blender window 5 s later (switch workspace meanwhile)
"""
import bpy

SHOT_DIR = r"C:\Users\Hamad Ali\Documents\Paper from thesis\Paper_Pipeline\06_IFC_BIM_Model\outputs\screenshots"


def shot(name, delay=5.0):
    def f():
        w = bpy.context.window_manager.windows[0]
        with bpy.context.temp_override(window=w, screen=w.screen, area=w.screen.areas[0]):
            bpy.ops.screen.screenshot(filepath=f"{SHOT_DIR}\\{name}.png")
        print("saved", name)
        return None
    bpy.app.timers.register(f, first_interval=delay)


bpy.context.preferences.view.ui_scale = 1.35
for s in bpy.data.screens:
    for a in s.areas:
        if a.type == "VIEW_3D":
            for sp in a.spaces:
                if sp.type == "VIEW_3D":
                    sp.clip_end, sp.clip_start = 200000.0, 0.05
print("bonsai_shot ready")
