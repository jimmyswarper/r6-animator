"""Per-frame floor and clipping scan for R6 parts.

Floor: a part's lowest vertex below floor_z (Blender z=0 is Roblox HumanoidRootPart.Y - 3).
Clip: a limb sampled inside the torso or head box by more than the tolerance.
Uses evaluated vertex bounding boxes, not object origins (R6 part origins are not centers).
"""
import itertools

import bpy
from bpy.props import FloatProperty, IntProperty, StringProperty
from mathutils import Vector

from .common import part_meshes, prefs

CLIP_PAIRS = (
    ("Left Arm", "Torso"), ("Right Arm", "Torso"),
    ("Left Leg", "Torso"), ("Right Leg", "Torso"),
    ("Left Arm", "Head"), ("Right Arm", "Head"),
)

_T = (0.0, 0.5, 1.0)


def _box(obj_eval):
    bb = [Vector(c) for c in obj_eval.bound_box]
    lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    return lo, hi


def _samples(obj_eval):
    """27 world-space points spread through the part's box."""
    lo, hi = _box(obj_eval)
    mw = obj_eval.matrix_world
    return [mw @ Vector((lo.x + (hi.x - lo.x) * a, lo.y + (hi.y - lo.y) * b, lo.z + (hi.z - lo.z) * c))
            for a, b, c in itertools.product(_T, _T, _T)]


def _penetration(points, obj_eval):
    """Deepest distance any point sits inside obj_eval's box (0 if none inside)."""
    lo, hi = _box(obj_eval)
    inv = obj_eval.matrix_world.inverted()
    depth = 0.0
    for p in points:
        q = inv @ p
        d = min(q.x - lo.x, hi.x - q.x, q.y - lo.y, hi.y - q.y, q.z - lo.z, hi.z - q.z)
        depth = max(depth, d)
    return depth


def scan_frame(depsgraph, parts, floor_z, tol):
    issues = []
    ev = {name: obj.evaluated_get(depsgraph) for name, obj in parts.items()}
    pts = {name: _samples(o) for name, o in ev.items()}
    for name, p in pts.items():
        low = min(v.z for v in p)
        if low < floor_z - tol:
            issues.append(("FLOOR", name, floor_z - low))
    for limb, body in CLIP_PAIRS:
        if limb in ev and body in ev:
            d = _penetration(pts[limb], ev[body])
            if d > tol:
                issues.append(("CLIP", f"{limb} in {body}", d))
    return issues


def scan(context, frame_start=None, frame_end=None):
    """Scan every frame. Returns list of (frame, kind, part, depth)."""
    scene = context.scene
    p = prefs()
    parts = part_meshes(scene)
    if not parts:
        return None
    fs = scene.frame_start if frame_start is None else frame_start
    fe = scene.frame_end if frame_end is None else frame_end
    keep = scene.frame_current
    out = []
    try:
        for f in range(fs, fe + 1):
            scene.frame_set(f)
            dg = context.evaluated_depsgraph_get()
            out.extend((f,) + i for i in scan_frame(dg, parts, p.floor_z, p.clip_tolerance))
    finally:
        scene.frame_set(keep)
    return out


class R6ANIM_Issue(bpy.types.PropertyGroup):
    frame: IntProperty()
    kind: StringProperty()
    part: StringProperty()
    depth: FloatProperty()


class R6ANIM_UL_issues(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        icon = "TRIA_DOWN_BAR" if item.kind == "FLOOR" else "MOD_PHYSICS"
        layout.label(text=f"{item.frame}: {item.part}  {item.depth:.2f}", icon=icon)


class R6ANIM_OT_scan(bpy.types.Operator):
    bl_idname = "r6anim.scan"
    bl_label = "Check Floor & Clipping"
    bl_description = "Scan every frame for parts under the floor or limbs inside the torso/head"

    def execute(self, context):
        res = scan(context)
        scene = context.scene
        scene.r6anim_issues.clear()
        if res is None:
            self.report({"ERROR"}, "No R6 part meshes found under the rig")
            return {"CANCELLED"}
        for f, kind, part, depth in res:
            it = scene.r6anim_issues.add()
            it.frame, it.kind, it.part, it.depth = f, kind, part, depth
        frames = len({r[0] for r in res})
        self.report({"INFO"} if not res else {"WARNING"},
                    "Clean: no floor or clipping problems" if not res
                    else f"{len(res)} problems on {frames} frames")
        return {"FINISHED"}


class R6ANIM_OT_jump_issue(bpy.types.Operator):
    bl_idname = "r6anim.jump_issue"
    bl_label = "Jump to Problem"
    bl_description = "Go to the frame of the selected problem"

    def execute(self, context):
        scene = context.scene
        i = scene.r6anim_issue_index
        if not (0 <= i < len(scene.r6anim_issues)):
            return {"CANCELLED"}
        scene.frame_set(scene.r6anim_issues[i].frame)
        return {"FINISHED"}


classes = (R6ANIM_Issue, R6ANIM_UL_issues, R6ANIM_OT_scan, R6ANIM_OT_jump_issue)
