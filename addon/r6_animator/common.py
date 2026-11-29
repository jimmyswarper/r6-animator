"""Shared helpers: preferences, rig lookup, control bones, R6 part meshes."""
import os
import re
from types import SimpleNamespace

import bpy

ADDON_ID = __package__

PART_NAMES = ("Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg")

R15_NAMES = {
    "UpperTorso", "LowerTorso",
    "LeftUpperArm", "LeftLowerArm", "LeftHand",
    "RightUpperArm", "RightLowerArm", "RightHand",
    "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
    "RightUpperLeg", "RightLowerLeg", "RightFoot",
}

DEFAULTS = dict(
    rig_path=os.path.expanduser("~/Documents/Algorig.blend"),
    animations_dir=os.path.expanduser("~/Documents/R6 Animations"),
    control_rig="Rig (DONT EXPORT)",
    export_rig="ExportArmature",
    floor_z=0.0,
    clip_tolerance=0.05,
    level="BEGINNER",
    show_all=False,
)

# Bone collections that hold helper bones, never keyed by hand.
_HELPER_COLLECTION = re.compile(r"baker|prop", re.IGNORECASE)


def prefs():
    addon = bpy.context.preferences.addons.get(ADDON_ID)
    if addon is not None and addon.preferences is not None:
        return addon.preferences
    return SimpleNamespace(**DEFAULTS)


def _armature(scene, name):
    obj = scene.objects.get(name)
    return obj if obj is not None and obj.type == "ARMATURE" else None


def control_rig(scene):
    return _armature(scene, prefs().control_rig)


def export_rig(scene):
    return _armature(scene, prefs().export_rig)


def control_bones(rig):
    """Pose bones an animator keys: shaped controls outside helper collections."""
    out = []
    for pb in rig.pose.bones:
        if pb.custom_shape is None:
            continue
        if any(_HELPER_COLLECTION.search(c.name) for c in pb.bone.collections):
            continue
        out.append(pb)
    return out


def rotation_path(pb):
    if pb.rotation_mode == "QUATERNION":
        return "rotation_quaternion"
    if pb.rotation_mode == "AXIS_ANGLE":
        return "rotation_axis_angle"
    return "rotation_euler"


def bone_paths(pb):
    paths = []
    if not all(pb.lock_location):
        paths.append("location")
    paths.append(rotation_path(pb))
    if not all(pb.lock_scale):
        paths.append("scale")
    return paths


def control_fcurves(rig):
    """F-curves on the rig's action that belong to control bones."""
    ad = rig.animation_data
    if ad is None or ad.action is None:
        return []
    names = {pb.name for pb in control_bones(rig)}
    out = []
    for fc in ad.action.fcurves:
        m = re.match(r'pose\.bones\["(.+?)"\]', fc.data_path)
        if m and m.group(1) in names:
            out.append(fc)
    return out


def _under(obj, roots):
    p = obj.parent
    while p is not None:
        if p in roots:
            return True
        p = p.parent
    return False


def part_meshes(scene):
    """Map R6 part name -> mesh object (e.g. 'Model/Left Arm.Part')."""
    roots = {r for r in (control_rig(scene), export_rig(scene)) if r is not None}
    found = {}
    for part in PART_NAMES:
        pat = re.compile(r"(^|/)" + re.escape(part) + r"(\.Part)?(\.\d+)?$")
        for obj in scene.objects:
            if obj.type == "MESH" and pat.search(obj.name) and (not roots or _under(obj, roots)):
                found[part] = obj
                break
    return found
