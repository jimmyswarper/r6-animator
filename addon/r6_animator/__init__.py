"""R6 Animator: animator tools for Roblox R6 rigs in Blender."""

# Used when bundled inside the R6 Animator app (scripts/addons_core); the extension
# build (blender_manifest.toml) ignores it.
bl_info = {
    "name": "R6 Animator",
    "author": "R6 Animator contributors",
    "version": (0, 2, 0),
    "blender": (4, 5, 0),
    "location": "Top bar and 3D View > Sidebar > R6",
    "description": "Animator-first tools and UI for Roblox R6 rigs",
    "category": "Animation",
}
import bpy
from bpy.props import BoolProperty, CollectionProperty, IntProperty, StringProperty

from . import checks, export, grid, keymap, keypose, report, rig, shell, ui

_modules = (checks, rig, keypose, grid, export, report, shell, ui)


def _classes():
    for m in _modules:
        yield from m.classes


def register():
    for c in _classes():
        bpy.utils.register_class(c)
    S = bpy.types.Scene
    S.r6anim_pose_name = StringProperty(name="Pose name", default="")
    S.r6anim_key_grid = IntProperty(name="Key grid", default=1, min=1, max=30,
                                    description="Frames between allowed key positions")
    S.r6anim_loop = BoolProperty(name="Looping animation", default=False,
                                 description="Block export unless the first and last frames match")
    S.r6anim_issues = CollectionProperty(type=checks.R6ANIM_Issue)
    S.r6anim_issue_index = IntProperty()
    keymap.register()
    shell.register()


def unregister():
    shell.unregister()
    keymap.unregister()
    S = bpy.types.Scene
    for p in ("r6anim_pose_name", "r6anim_key_grid", "r6anim_loop", "r6anim_issues", "r6anim_issue_index"):
        delattr(S, p)
    for c in reversed(list(_classes())):
        bpy.utils.unregister_class(c)
