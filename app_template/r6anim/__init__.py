"""R6 Animator app template: animator-first startup for Blender.

- Keeps only the Animation and Layout workspaces (others are removed from the open file's UI).
- New keys default to Constant interpolation.
- Makes sure the R6 Animator and Roblox exporter add-ons are on.
"""
import addon_utils
import bpy
from bpy.app.handlers import persistent

KEEP = ("Animation", "Layout")
ADDONS = (
    "bl_ext.user_default.r6_animator",
    "bl_ext.user_default.roblox_animations_importer_exporter",
)


def workspaces_to_remove(names):
    return [n for n in names if n not in KEEP]


def _strip_step():
    """One workspace per tick: workspace.delete only removes the window's active one,
    and switching workspaces takes effect on the next event loop."""
    wm = bpy.context.window_manager
    if not wm.windows:
        return None
    win = wm.windows[0]
    kept = [bpy.data.workspaces[n] for n in KEEP if n in bpy.data.workspaces]
    if not kept:
        return None  # nothing safe to land on; leave the file alone
    unwanted = [w for w in bpy.data.workspaces if w.name not in KEEP]
    if not unwanted:
        if win.workspace.name != kept[0].name:
            win.workspace = kept[0]
        return None
    if win.workspace.name in KEEP:
        win.workspace = unwanted[0]
        return 0.05
    with bpy.context.temp_override(window=win):
        bpy.ops.workspace.delete()
    return 0.05


def apply_prefs():
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "CONSTANT"


def enable_addons():
    for mod in ADDONS:
        loaded, enabled = addon_utils.check(mod)
        if not enabled:
            try:
                addon_utils.enable(mod, default_set=True, handle_error=lambda e: print("R6 Animator:", e))
            except Exception as e:  # missing add-on must not break startup
                print("R6 Animator: could not enable", mod, e)


@persistent
def _on_load(*_):
    apply_prefs()
    if not bpy.app.background:
        bpy.app.timers.register(_strip_step, first_interval=0.2)


def _late_enable():
    enable_addons()
    return None


def register():
    apply_prefs()
    # the extensions system isn't ready while the template registers; enable once it is
    if not bpy.app.background:
        bpy.app.timers.register(_late_enable, first_interval=0.5)
    for h in (bpy.app.handlers.load_factory_startup_post, bpy.app.handlers.load_post):
        if _on_load not in h:
            h.append(_on_load)


def unregister():
    for h in (bpy.app.handlers.load_factory_startup_post, bpy.app.handlers.load_post):
        if _on_load in h:
            h.remove(_on_load)
