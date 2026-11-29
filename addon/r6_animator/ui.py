"""Sidebar (N panel) 'R6' tab in the 3D view."""
import bpy

from .common import control_rig, export_rig, prefs
from .export import exporter_available
from .shell import LEVELS, level, on_level_change


class _R6Panel:
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "R6"


class R6ANIM_PT_main(_R6Panel, bpy.types.Panel):
    bl_label = "R6 Animator"

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        layout.operator("r6anim.new_animation", icon="FILE_NEW")
        rig, arm = control_rig(scene), export_rig(scene)
        col = layout.column(align=True)
        col.label(text=f"Rig: {rig.name if rig else 'not found (' + prefs().control_rig + ')'}",
                  icon="CHECKMARK" if rig else "ERROR")
        col.label(text=f"Export: {arm.name if arm else 'not found'}",
                  icon="CHECKMARK" if arm else "ERROR")
        layout.label(text=f"{scene.render.fps} fps  |  frames {scene.frame_start}-{scene.frame_end}")


class R6ANIM_PT_keys(_R6Panel, bpy.types.Panel):
    bl_label = "Key Poses"
    bl_parent_id = "R6ANIM_PT_main"

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        layout.prop(scene, "r6anim_pose_name", text="Name")
        layout.operator("r6anim.key_pose", icon="KEYFRAME_HLT").name = ""
        if level() != "BEGINNER":
            layout.operator("r6anim.unify_keys", icon="ALIGN_JUSTIFY")
        row = layout.row(align=True)
        row.prop(scene, "r6anim_key_grid", text="Grid")
        row.operator("r6anim.snap_to_grid", text="Snap", icon="SNAP_ON")
        layout.operator("r6anim.reverse_keys", icon="ARROW_LEFTRIGHT")


class R6ANIM_PT_checks(_R6Panel, bpy.types.Panel):
    bl_label = "Floor & Clipping"
    bl_parent_id = "R6ANIM_PT_main"

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        layout.operator("r6anim.check", icon="CHECKMARK")
        if level() != "BEGINNER":
            layout.operator("r6anim.scan", text="List Every Problem", icon="VIEWZOOM")
        if len(scene.r6anim_issues):
            layout.template_list("R6ANIM_UL_issues", "", scene, "r6anim_issues",
                                 scene, "r6anim_issue_index", rows=4)
            layout.operator("r6anim.jump_issue", icon="FRAME_NEXT")


class R6ANIM_PT_export(_R6Panel, bpy.types.Panel):
    bl_label = "Export"
    bl_parent_id = "R6ANIM_PT_main"

    def draw(self, context):
        layout = self.layout
        layout.prop(context.scene, "r6anim_loop")
        if not exporter_available():
            layout.label(text="Needs Roblox Animations Exporter", icon="ERROR")
        layout.operator("r6anim.check_and_export", icon="EXPORT")


class R6ANIM_PT_settings(_R6Panel, bpy.types.Panel):
    bl_label = "Rig Settings"
    bl_parent_id = "R6ANIM_PT_main"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return level() == "ADVANCED"

    def draw(self, context):
        p = prefs()
        if not hasattr(p, "bl_rna"):
            return
        for name in ("control_rig", "export_rig", "floor_z", "clip_tolerance"):
            self.layout.prop(p, name)


class R6ANIM_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    rig_path: bpy.props.StringProperty(
        name="R6 rig file", subtype="FILE_PATH", default="~/Documents/Algorig.blend")
    animations_dir: bpy.props.StringProperty(
        name="New animations folder", subtype="DIR_PATH", default="~/Documents/R6 Animations")
    control_rig: bpy.props.StringProperty(name="Control rig object", default="Rig (DONT EXPORT)")
    export_rig: bpy.props.StringProperty(name="Export armature object", default="ExportArmature")
    floor_z: bpy.props.FloatProperty(name="Floor height (Blender Z)", default=0.0)
    clip_tolerance: bpy.props.FloatProperty(name="Clip tolerance (studs)", default=0.05, min=0.0)
    level: bpy.props.EnumProperty(name="Level", items=LEVELS, default="BEGINNER", update=on_level_change,
                                  description="How much of Blender to show")
    show_all: bpy.props.BoolProperty(name="Show all Blender tools", default=False, update=on_level_change,
                                     description="Show every stock Blender menu and tab, whatever the level")

    def draw(self, context):
        row = self.layout.row()
        row.prop(self, "level")
        row.prop(self, "show_all")
        for p in ("rig_path", "animations_dir", "control_rig", "export_rig", "floor_z", "clip_tolerance"):
            self.layout.prop(self, p)


classes = (R6ANIM_Preferences, R6ANIM_PT_main, R6ANIM_PT_keys, R6ANIM_PT_checks, R6ANIM_PT_export,
           R6ANIM_PT_settings)
