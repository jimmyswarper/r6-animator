"""The R6 Animator shell: one UI for beginners and advanced animators.

Level (Beginner / Intermediate / Advanced) decides how much of Blender is on screen.
Nothing is removed: stock draw functions are wrapped, never replaced for good, and
"Show all Blender tools" (or unregistering) puts every stock menu and tab back.
"""
import bpy

from .common import prefs

LEVELS = (
    ("BEGINNER", "Beginner", "Big buttons, only the tools you need to animate"),
    ("INTERMEDIATE", "Intermediate", "Adds key tools, workspace tabs and the full menus"),
    ("ADVANCED", "Advanced", "All of Blender, plus a compact R6 toolbar"),
)
ANIM_WORKSPACES = ("Animation", "Layout")


def level():
    p = prefs()
    if getattr(p, "show_all", False):
        return "ADVANCED"
    return getattr(p, "level", "BEGINNER")


def is_simple():
    return level() == "BEGINNER"


# ---------------------------------------------------------------- R6 toolbar
def draw_r6_bar(layout, context, compact=False):
    """Play, Key Pose, Snap, Reverse, Check, Export: the whole animation loop in one row."""
    lvl = level()
    scene = context.scene
    playing = bool(context.screen and context.screen.is_animation_playing)
    row = layout.row(align=False)
    row.scale_x = 1.15 if lvl == "BEGINNER" else 1.0
    show_keys = lvl == "BEGINNER"  # more buttons above Beginner: hotkeys live in tooltips there

    def btn(op, text, icon, hotkey=""):
        label = "" if compact else (f"{text}  {hotkey}" if hotkey and show_keys else text)
        return row.operator(op, text=label, icon=icon)

    btn("screen.animation_play", "Pause" if playing else "Play", "PAUSE" if playing else "PLAY", "Space")
    kp = btn("r6anim.key_pose", "Key Pose", "KEYFRAME_HLT", "K")
    kp.name = ""
    if lvl != "BEGINNER" and not compact:
        sub = row.row(align=True)
        sub.prop(scene, "r6anim_key_grid", text="Grid")
        sub.operator("r6anim.snap_to_grid", text="Snap", icon="SNAP_ON")
    else:
        btn("r6anim.snap_to_grid", "Snap", "SNAP_ON")
    btn("r6anim.reverse_keys", "Reverse", "ARROW_LEFTRIGHT", "Ctrl R")
    if lvl != "BEGINNER" and not compact:
        btn("r6anim.unify_keys", "Line Up Keys", "ALIGN_JUSTIFY")
        row.prop(scene, "r6anim_loop", text="Loop", toggle=True, icon="FILE_REFRESH")
    btn("r6anim.check", "Check", "CHECKMARK")
    btn("r6anim.check_and_export", "Export", "EXPORT", "Ctrl E")


def draw_level_switch(layout, context):
    p = prefs()
    if not hasattr(p, "bl_rna"):  # add-on prefs not available (tests without registration)
        return
    row = layout.row(align=True)
    sub = row.row(align=True)
    sub.enabled = not p.show_all
    sub.prop(p, "level", text="")
    row.prop(p, "show_all", text="", icon="HIDE_OFF" if p.show_all else "HIDE_ON",
             toggle=True)


# ---------------------------------------------------------------- wrapped stock UI
_originals = {}


def _wrap(cls, attr, make):
    orig = getattr(cls, attr)
    _originals[(cls, attr)] = orig
    setattr(cls, attr, make(orig))


def _topbar_left(orig):
    def draw_left(self, context):
        lvl = level()
        layout = self.layout
        if lvl == "ADVANCED":
            orig(self, context)
            layout.separator()
            draw_r6_bar(layout, context, compact=True)
            return
        if lvl == "BEGINNER":
            row = layout.row(align=True)
            row.menu("TOPBAR_MT_file")
            row.menu("TOPBAR_MT_edit")
            row.menu("TOPBAR_MT_help")
        else:
            bpy.types.TOPBAR_MT_editor_menus.draw_collapsible(context, layout)
            layout.separator()
            row = layout.row(align=True)
            for name in ANIM_WORKSPACES:
                ws = bpy.data.workspaces.get(name)
                if ws is not None:
                    row.operator("r6anim.switch_workspace", text=name,
                                 depress=context.window.workspace == ws).name = name
        layout.separator(factor=2)
        draw_r6_bar(layout, context)
    return draw_left


def _topbar_right(orig):
    def draw_right(self, context):
        draw_level_switch(self.layout, context)
        if level() == "ADVANCED":
            orig(self, context)
        else:  # reports already show in the status bar; keep the top row for the R6 bar
            self.layout.template_running_jobs()
    return draw_right


def _view3d_menus(orig):
    def draw(self, context):
        if not is_simple() or context.mode not in {"POSE", "OBJECT"}:
            return orig(self, context)
        layout = self.layout
        layout.menu("VIEW3D_MT_view")
        layout.menu("VIEW3D_MT_select_" + context.mode.lower())
        if context.mode == "POSE":
            layout.menu("VIEW3D_MT_pose")
    return draw


def _wraps():
    T = bpy.types
    return (
        (T.TOPBAR_HT_upper_bar, "draw_left", _topbar_left),
        (T.TOPBAR_HT_upper_bar, "draw_right", _topbar_right),
        (T.VIEW3D_MT_editor_menus, "draw", _view3d_menus),
    )


class R6ANIM_OT_switch_workspace(bpy.types.Operator):
    bl_idname = "r6anim.switch_workspace"
    bl_label = "Switch Workspace"
    bl_options = {"INTERNAL"}

    name: bpy.props.StringProperty()

    def execute(self, context):
        ws = bpy.data.workspaces.get(self.name)
        if ws is None:
            return {"CANCELLED"}
        context.window.workspace = ws
        return {"FINISHED"}


def on_level_change(_prefs, context):
    for win in context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


classes = (R6ANIM_OT_switch_workspace,)


def register():
    for cls, attr, make in _wraps():
        if (cls, attr) not in _originals:
            _wrap(cls, attr, make)


def unregister():
    for (cls, attr), orig in _originals.items():
        setattr(cls, attr, orig)
    _originals.clear()
