"""Key-pose-first workflow: key every control on one frame, name it with a marker,
and keep all controls on one shared key grid."""
import bpy
from bpy.props import StringProperty

from .common import bone_paths, control_bones, control_fcurves, control_rig


def _set_marker(scene, frame, name):
    for m in scene.timeline_markers:
        if m.frame == frame:
            m.name = name
            return m
    return scene.timeline_markers.new(name, frame=frame)


def key_pose(scene, rig, frame, name="", interpolation="CONSTANT"):
    """Key all control bones of `rig` at `frame`. Returns the number of bones keyed."""
    bones = control_bones(rig)
    for pb in bones:
        for path in bone_paths(pb):
            pb.keyframe_insert(path, frame=frame, group=pb.name)
    for fc in control_fcurves(rig):
        for kp in fc.keyframe_points:
            if abs(kp.co.x - frame) < 1e-4:
                kp.interpolation = interpolation
        fc.update()
    if name:
        _set_marker(scene, frame, name)
    return len(bones)


def key_frames(rig):
    frames = set()
    for fc in control_fcurves(rig):
        frames.update(round(kp.co.x, 3) for kp in fc.keyframe_points)
    return sorted(frames)


def unify_keys(rig):
    """Give every control f-curve a key on every frame any control is keyed on.
    New keys keep the curve's current value and the interpolation of the key before."""
    frames = key_frames(rig)
    added = 0
    for fc in control_fcurves(rig):
        have = {round(kp.co.x, 3) for kp in fc.keyframe_points}
        for f in frames:
            if f in have:
                continue
            prev = [kp for kp in fc.keyframe_points if kp.co.x < f]
            interp = prev[-1].interpolation if prev else "CONSTANT"
            kp = fc.keyframe_points.insert(f, fc.evaluate(f), options={"FAST"})
            kp.interpolation = interp
            added += 1
        fc.update()
    return added


class R6ANIM_OT_key_pose(bpy.types.Operator):
    bl_idname = "r6anim.key_pose"
    bl_label = "Key Pose"
    bl_description = "Key every rig control on this frame and name the pose with a marker"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(name="Pose name", default="")

    @classmethod
    def poll(cls, context):
        return control_rig(context.scene) is not None

    def execute(self, context):
        scene = context.scene
        rig = control_rig(scene)
        name = self.name or scene.r6anim_pose_name
        n = key_pose(scene, rig, scene.frame_current, name)
        unify_keys(rig)
        self.report({"INFO"}, f"Keyed {n} controls on frame {scene.frame_current}")
        return {"FINISHED"}


class R6ANIM_OT_unify_keys(bpy.types.Operator):
    bl_idname = "r6anim.unify_keys"
    bl_label = "Share Key Grid"
    bl_description = "Put every control on the same key frames"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return control_rig(context.scene) is not None

    def execute(self, context):
        n = unify_keys(control_rig(context.scene))
        self.report({"INFO"}, f"Added {n} keys")
        return {"FINISHED"}


classes = (R6ANIM_OT_key_pose, R6ANIM_OT_unify_keys)
