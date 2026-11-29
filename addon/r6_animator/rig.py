"""Start a new animation from the user's R6 rig file (Algorig by default).

The rig file is copied, never opened in place, so it can't be overwritten.
"""
import os
import re
import shutil

import bpy
from bpy.props import StringProperty

from .common import prefs


def safe_name(name):
    name = re.sub(r"[^\w\- ]+", "", name).strip()
    return name or "Untitled"


def new_animation_path(name):
    p = prefs()
    return os.path.join(os.path.expanduser(p.animations_dir), safe_name(name) + ".blend")


def copy_rig(name):
    """Copy the rig file to the animations folder. Returns the new path."""
    src = os.path.expanduser(prefs().rig_path)
    if not os.path.isfile(src):
        raise FileNotFoundError(f"Rig file not found: {src}")
    dst = new_animation_path(name)
    if os.path.exists(dst):
        raise FileExistsError(f"Already exists: {dst}")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    return dst


class R6ANIM_OT_new_animation(bpy.types.Operator):
    bl_idname = "r6anim.new_animation"
    bl_label = "New R6 Animation"
    bl_description = "Copy your R6 rig file to a new animation file and open it"

    name: StringProperty(name="Name", default="Walk")

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        try:
            path = copy_rig(self.name)
        except (FileNotFoundError, FileExistsError) as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        bpy.ops.wm.open_mainfile(filepath=path)
        self.report({"INFO"}, f"Opened {path}")
        return {"FINISHED"}


classes = (R6ANIM_OT_new_animation,)
