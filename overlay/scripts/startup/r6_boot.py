"""R6 Animator app startup (ships inside R6 Animator.app, not used by stock Blender).

- Turns on the built-in R6 Animator add-on.
- First run only: Constant keys by default.
- Brings over the Roblox Animations Importer/Exporter from your normal Blender 4.5 if it
  isn't installed here yet (R6 Animator keeps its own settings folder), then enables it.
- New files open on the Animation workspace.
"""
import os
import shutil

import addon_utils
import bpy
from bpy.app.handlers import persistent

R6_ADDON = "r6_animator"
EXPORTER = "roblox_animations_importer_exporter"
EXPORTER_MOD = "bl_ext.user_default." + EXPORTER
STOCK_USER = os.path.expanduser("~/Library/Application Support/Blender/4.5")


def _log(*a):
    print("R6 Animator:", *a)


def enable(mod):
    if addon_utils.check(mod)[1]:
        return True
    try:
        return addon_utils.enable(mod, default_set=True, handle_error=lambda e: _log(e)) is not None
    except Exception as e:  # a missing add-on must never break startup
        _log("could not enable", mod, e)
        return False


def first_run():
    cfg = bpy.utils.user_resource("CONFIG")
    return not os.path.exists(os.path.join(cfg, "userpref.blend"))


def import_exporter():
    """Copy the exporter from stock Blender's extensions into ours. Returns True if present."""
    dst_root = bpy.utils.user_resource("EXTENSIONS", path="user_default", create=True)
    dst = os.path.join(dst_root, EXPORTER)
    if os.path.isdir(dst):
        return True
    src = os.path.join(STOCK_USER, "extensions", "user_default", EXPORTER)
    if not os.path.isdir(src):
        return False
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(src, dst, ignore=ignore)
    local_src = os.path.join(STOCK_USER, "extensions", ".local")
    local_dst = os.path.join(os.path.dirname(dst_root), ".local")
    if os.path.isdir(local_src) and not os.path.exists(local_dst):
        shutil.copytree(local_src, local_dst, ignore=ignore)  # the exporter's Python wheel
    _log("copied the Roblox exporter from your Blender 4.5")
    return True


def _late_setup():
    enable(R6_ADDON)
    try:
        if import_exporter():
            if not addon_utils.check(EXPORTER_MOD)[1]:
                bpy.ops.extensions.repo_refresh_all()
            enable(EXPORTER_MOD)
    except Exception as e:
        _log("exporter setup skipped:", e)
    return None


def _open_animation_workspace():
    ws = bpy.data.workspaces.get("Animation")
    wm = bpy.context.window_manager
    if ws is not None and wm.windows:
        wm.windows[0].workspace = ws
    return None


@persistent
def _on_load(*_):
    # Add-ons can only be enabled once Blender has set up its add-on paths, which happens
    # after startup scripts register; the first file load is the earliest safe point.
    _late_setup()


@persistent
def _on_factory_startup(*_):
    if not bpy.app.background:
        bpy.app.timers.register(_open_animation_workspace, first_interval=0.1)


_HANDLERS = (
    (bpy.app.handlers.load_post, _on_load),
    (bpy.app.handlers.load_factory_startup_post, _on_load),
    (bpy.app.handlers.load_factory_startup_post, _on_factory_startup),
)


def register():
    if first_run():
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "CONSTANT"
    for h, fn in _HANDLERS:
        if fn not in h:
            h.append(fn)
    if not bpy.app.background:
        bpy.app.timers.register(_late_setup, first_interval=0.5)


def unregister():
    for h, fn in _HANDLERS:
        if fn in h:
            h.remove(fn)
