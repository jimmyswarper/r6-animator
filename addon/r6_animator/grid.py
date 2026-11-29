"""Snap keys to a frame grid, and reverse the selected keys."""
import bpy

from .common import control_fcurves, control_rig


def _snap(x, grid):
    return round(x / grid) * grid


def _rebuild(fc, keys):
    """Replace fc's keys with `keys`: list of (x, y, interp, (lt, rt), (ldx, ldy), (rdx, rdy))."""
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(keys))
    for kp, (x, y, interp, types, lh, rh, sel) in zip(fc.keyframe_points, keys):
        kp.co = (x, y)
        kp.interpolation = interp
        kp.handle_left_type, kp.handle_right_type = types
        kp.handle_left = (x + lh[0], y + lh[1])
        kp.handle_right = (x + rh[0], y + rh[1])
        kp.select_control_point = sel
    fc.update()


def _snapshot(kp):
    x, y = kp.co
    return (
        x, y, kp.interpolation, (kp.handle_left_type, kp.handle_right_type),
        (kp.handle_left.x - x, kp.handle_left.y - y),
        (kp.handle_right.x - x, kp.handle_right.y - y),
        kp.select_control_point,
    )


def snap_to_grid(scene, rig, grid):
    """Move every control key to the nearest multiple of `grid` frames.
    If two keys land on one frame the later one wins. Markers snap too."""
    grid = max(1, int(grid))
    moved = 0
    for fc in control_fcurves(rig):
        out = {}
        for kp in fc.keyframe_points:
            snap = _snapshot(kp)
            nx = _snap(snap[0], grid)
            if nx != snap[0]:
                moved += 1
            out[nx] = (nx,) + snap[1:]
        _rebuild(fc, [out[k] for k in sorted(out)])
    for m in scene.timeline_markers:
        m.frame = int(_snap(m.frame, grid))
    return moved


def reverse_selected(rig):
    """Mirror the timing of selected keys inside their own frame range."""
    fcs = control_fcurves(rig)
    xs = [kp.co.x for fc in fcs for kp in fc.keyframe_points if kp.select_control_point]
    if len(xs) < 2:
        return 0
    lo, hi = min(xs), max(xs)
    n = 0
    for fc in fcs:
        keys = []
        for kp in fc.keyframe_points:
            s = _snapshot(kp)
            if s[-1]:
                x = lo + hi - s[0]
                # handles swap sides when time runs backward
                s = (x, s[1], s[2], (s[3][1], s[3][0]), (-s[5][0], s[5][1]), (-s[4][0], s[4][1]), True)
                n += 1
            keys.append(s)
        keys.sort(key=lambda k: k[0])
        _rebuild(fc, keys)
    return n


class R6ANIM_OT_snap_to_grid(bpy.types.Operator):
    bl_idname = "r6anim.snap_to_grid"
    bl_label = "Snap Keys to Grid"
    bl_description = "Move every control key onto the frame grid"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return control_rig(context.scene) is not None

    def execute(self, context):
        scene = context.scene
        n = snap_to_grid(scene, control_rig(scene), scene.r6anim_key_grid)
        self.report({"INFO"}, f"Moved {n} keys onto a {scene.r6anim_key_grid}-frame grid")
        return {"FINISHED"}


class R6ANIM_OT_reverse_keys(bpy.types.Operator):
    bl_idname = "r6anim.reverse_keys"
    bl_label = "Reverse Selected Keys"
    bl_description = "Play the selected keys backward (Eclipse Ctrl+R)"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return control_rig(context.scene) is not None

    def execute(self, context):
        n = reverse_selected(control_rig(context.scene))
        if not n:
            self.report({"WARNING"}, "Select keys on at least 2 frames")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Reversed {n} keys")
        return {"FINISHED"}


classes = (R6ANIM_OT_snap_to_grid, R6ANIM_OT_reverse_keys)
