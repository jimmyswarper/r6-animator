"""One-click Check and Check & Export, with results in plain English."""
import bpy
from bpy.props import IntProperty

from .checks import scan
from .common import prefs
from .export import exporter_available, pre_export_errors


def frame_ranges(frames):
    """[3,4,5,9] -> '3-5, 9'"""
    frames = sorted(set(frames))
    out, start, prev = [], None, None
    for f in frames:
        if start is None:
            start = prev = f
        elif f == prev + 1:
            prev = f
        else:
            out.append((start, prev))
            start = prev = f
    if start is not None:
        out.append((start, prev))
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in out)


def _frames_word(frames):
    return ("frame " if len(set(frames)) == 1 else "frames ") + frame_ranges(frames)


def friendly_error(msg):
    """Turn a guardrail message into a sentence a beginner can act on."""
    if msg == "The rig has no keys":
        return "There's nothing to export yet. Pose the character and press Key Pose (K)."
    if msg.startswith("Loop seam"):
        return ("This animation is set to loop, but the last frame doesn't match the first. "
                "Copy the first pose onto the last frame, or turn off Looping.")
    if msg.startswith("R15 bones"):
        names = msg.split(":", 1)[1].strip() if ":" in msg else ""
        return f"This rig has R15 body parts ({names}). Roblox R6 animations can only use the 6 R6 parts."
    if msg.startswith("Control rig"):
        return (f"Can't find the rig '{prefs().control_rig}' in this file. Open one of your animation "
                "files, or start with New Animation.")
    if msg.startswith("Export armature '"):
        return (f"Can't find the export armature '{prefs().export_rig}'. It comes with the R6 rig file; "
                "start with New Animation.")
    if msg.startswith("Export armature is the control rig"):
        return "The export armature is set to the control rig. Point it at ExportArmature in Preferences."
    return msg


def describe_issues(issues):
    """(frame, kind, part, depth) rows -> [(sentence, first_frame)] grouped by problem."""
    groups = {}
    for frame, kind, part, depth in issues:
        g = groups.setdefault((kind, part), [[], 0.0])
        g[0].append(frame)
        g[1] = max(g[1], depth)
    out = []
    for (kind, part), (frames, depth) in sorted(groups.items(), key=lambda kv: min(kv[1][0])):
        when = _frames_word(frames)
        if kind == "FLOOR":
            text = f"{part} goes {depth:.2f} studs under the floor on {when}."
        else:
            limb, _, body = part.partition(" in ")
            text = f"{limb} passes {depth:.2f} studs into the {body} on {when}."
        out.append((text, min(frames)))
    return out


def run_check(context):
    """Returns (blocking errors, warnings) as plain-English lists.
    Errors stop export; warnings (floor, clipping) are allowed with 'Export anyway'."""
    errors = [friendly_error(e) for e in pre_export_errors(context)]
    if not exporter_available():
        errors.append("The Roblox exporter add-on isn't installed. Install 'Roblox Animations "
                      "Importer/Exporter' in Preferences > Get Extensions, then try again.")
    res = scan(context)
    warnings = [] if res is None else describe_issues(res)
    return errors, warnings


class R6ANIM_OT_goto_frame(bpy.types.Operator):
    bl_idname = "r6anim.goto_frame"
    bl_label = "Go to Frame"
    bl_description = "Jump to this frame"
    bl_options = {"INTERNAL"}

    frame: IntProperty()

    def execute(self, context):
        context.scene.frame_set(self.frame)
        return {"FINISHED"}


class _CheckPopup:
    """Shared popup body. Subclasses decide what happens when everything is clean."""
    export_after = False

    def invoke(self, context, event):
        self.errors, self.warnings = run_check(context)
        if not self.errors and not self.warnings:
            if self.export_after:
                return bpy.ops.r6anim.export("INVOKE_DEFAULT")
            self.report({"INFO"}, "All good: no floor, clipping or export problems")
            return {"FINISHED"}
        return context.window_manager.invoke_popup(self, width=520)

    def execute(self, context):
        return {"FINISHED"}

    def draw(self, context):
        layout = self.layout
        if self.errors:
            layout.label(text="Fix these before exporting:", icon="ERROR")
            box = layout.box()
            for e in self.errors:
                _wrapped(box, e)
        if self.warnings:
            layout.label(text="Worth a look (Roblox will still play it):", icon="INFO")
            box = layout.box()
            for text, frame in self.warnings[:12]:
                row = box.row()
                row.label(text=text)
                row.operator("r6anim.goto_frame", text="Go", icon="FRAME_NEXT").frame = frame
            if len(self.warnings) > 12:
                box.label(text=f"...and {len(self.warnings) - 12} more. See R6 > Floor & Clipping.")
        if self.export_after and not self.errors:
            layout.operator("r6anim.export", text="Export anyway", icon="EXPORT")


def _wrapped(layout, text, width=80):
    line = ""
    for word in text.split():
        if len(line) + len(word) + 1 > width:
            layout.label(text=line)
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        layout.label(text=line)


class R6ANIM_OT_check(_CheckPopup, bpy.types.Operator):
    bl_idname = "r6anim.check"
    bl_label = "Check Animation"
    bl_description = "Look for parts under the floor, limbs inside the body, and anything that would block export"


class R6ANIM_OT_check_and_export(_CheckPopup, bpy.types.Operator):
    bl_idname = "r6anim.check_and_export"
    bl_label = "Check & Export"
    bl_description = "Check the animation, then save it as .rbxanim for Roblox"
    export_after = True


classes = (R6ANIM_OT_goto_frame, R6ANIM_OT_check, R6ANIM_OT_check_and_export)
