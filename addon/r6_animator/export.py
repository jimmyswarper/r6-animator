"""Roblox export with guardrails, wrapping the 'Roblox Animations Importer/Exporter'
add-on (object.rbxanims_bake_file). Bakes the export armature, never the control rig."""
import bpy
from bpy.props import StringProperty
from bpy_extras.io_utils import ExportHelper

from .common import R15_NAMES, control_fcurves, control_rig, export_rig, prefs

LOOP_TOL = 1e-3


def exporter_available():
    return hasattr(bpy.types, "OBJECT_OT_rbxanims_bake_file") or \
        "rbxanims_bake_file" in dir(bpy.ops.object)


def _pose_matrices(context, arm, frame):
    context.scene.frame_set(frame)
    ev = arm.evaluated_get(context.evaluated_depsgraph_get())
    return {pb.name: pb.matrix.copy() for pb in ev.pose.bones}


def loop_seam(context, arm):
    """Return (bone, difference) of the worst first/last frame mismatch, or None."""
    scene = context.scene
    keep = scene.frame_current
    try:
        a = _pose_matrices(context, arm, scene.frame_start)
        b = _pose_matrices(context, arm, scene.frame_end)
    finally:
        scene.frame_set(keep)
    worst = None
    for name, m in a.items():
        diff = max(abs(x - y) for ra, rb in zip(m, b[name]) for x, y in zip(ra, rb))
        if diff > LOOP_TOL and (worst is None or diff > worst[1]):
            worst = (name, diff)
    return worst


def pre_export_errors(context):
    """Everything that must be fixed before export. Empty list means OK."""
    scene = context.scene
    p = prefs()
    errors = []
    rig, arm = control_rig(scene), export_rig(scene)
    if rig is None:
        errors.append(f"Control rig '{p.control_rig}' not found")
    if arm is None:
        errors.append(f"Export armature '{p.export_rig}' not found")
        return errors
    if rig is not None and arm.name == rig.name:
        errors.append("Export armature is the control rig; it must be the baked export armature")
    r15 = sorted(R15_NAMES & {b.name for b in arm.data.bones})
    if r15:
        errors.append("R15 bones on an R6 export: " + ", ".join(r15))
    if rig is not None and not any(len(fc.keyframe_points) for fc in control_fcurves(rig)):
        errors.append("The rig has no keys")
    if scene.r6anim_loop and not errors:
        seam = loop_seam(context, arm)
        if seam:
            errors.append(f"Loop seam: frame {scene.frame_start} and frame {scene.frame_end} "
                          f"differ on '{seam[0]}' by {seam[1]:.3f}. Make the first and last keys match")
    return errors


def bake_to_file(context, filepath):
    """Run guardrails, then the third-party bake. Returns (ok, message)."""
    if not exporter_available():
        return False, "Install and enable 'Roblox Animations Importer/Exporter' first"
    errors = pre_export_errors(context)
    if errors:
        return False, " | ".join(errors)
    scene = context.scene
    settings = getattr(scene, "rbx_anim_settings", None)
    if settings is None:
        return False, "Roblox exporter settings missing on this scene"
    settings.rbx_anim_armature = export_rig(scene).name
    res = bpy.ops.object.rbxanims_bake_file(filepath=filepath)
    if "FINISHED" not in res:
        return False, "Exporter failed (see the Info log)"
    return True, f"Exported {filepath}"


class R6ANIM_OT_export(bpy.types.Operator, ExportHelper):
    bl_idname = "r6anim.export"
    bl_label = "Export R6 Animation"
    bl_description = "Check the animation, then bake the export armature to .rbxanim"

    filename_ext = ".rbxanim"
    filter_glob: StringProperty(default="*.rbxanim", options={"HIDDEN"})

    def invoke(self, context, event):
        errors = pre_export_errors(context)
        if errors:
            for e in errors:
                self.report({"ERROR"}, e)
            return {"CANCELLED"}
        return ExportHelper.invoke(self, context, event)

    def execute(self, context):
        ok, msg = bake_to_file(context, self.filepath)
        self.report({"INFO"} if ok else {"ERROR"}, msg)
        return {"FINISHED"} if ok else {"CANCELLED"}


classes = (R6ANIM_OT_export,)
