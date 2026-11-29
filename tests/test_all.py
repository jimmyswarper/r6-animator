"""Headless tests. Run: tests/run_all.sh  (opens a temp copy of the rig file)."""
import json
import math
import os
import sys
import tempfile
import traceback
import zlib

import addon_utils
import bpy
from mathutils import Quaternion

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "addon"))
sys.path.insert(0, os.path.join(ROOT, "app_template"))

import r6_animator  # noqa: E402
from r6_animator import checks, common, export, grid, keymap, keypose, report, rig, shell  # noqa: E402

TMP = tempfile.mkdtemp(prefix="r6test_")
results = []


def test(fn):
    results.append(fn)
    return fn


def set_pref(name, value):
    """Works whether the add-on runs with real preferences (inside the app) or the fallback."""
    common.DEFAULTS[name] = value
    p = common.prefs()
    if hasattr(p, "bl_rna"):
        setattr(p, name, value)


def ctx():
    return bpy.context


def scene():
    return bpy.context.scene


def crig():
    return common.control_rig(scene())


def clear_anim():
    r = crig()
    if r.animation_data:
        r.animation_data.action = None
    scene().timeline_markers.clear()
    for pb in r.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- rig
@test
def rig_is_found():
    assert crig() is not None, "control rig missing"
    assert common.export_rig(scene()) is not None, "export armature missing"
    assert len(common.control_bones(crig())) >= 10
    assert set(common.part_meshes(scene())) == set(common.PART_NAMES)


@test
def joint_pivots_match_r6():
    bones = common.export_rig(scene()).data.bones
    want = {"Right Arm": (1, 0, 3.5), "Left Arm": (-1, 0, 3.5), "Right Leg": (1, 0, 2),
            "Left Leg": (-1, 0, 2), "Head": (0, 0, 4), "Torso": (0, 0, 3)}
    for name, xyz in want.items():
        got = tuple(bones[name].head_local)
        assert all(abs(a - b) < 1e-4 for a, b in zip(got, xyz)), f"{name} at {got}"


@test
def new_animation_copies_rig_safely():
    set_pref("animations_dir", TMP)
    p = rig.copy_rig("My Walk!")
    assert p.endswith("My Walk.blend") and os.path.getsize(p) > 1000
    try:
        rig.copy_rig("My Walk")
        raise AssertionError("second copy should refuse to overwrite")
    except FileExistsError:
        pass


# ---------------------------------------------------------------- key poses
@test
def key_pose_shared_grid_constant():
    clear_anim()
    s, r = scene(), crig()
    keypose.key_pose(s, r, 0, "Contact")
    r.pose.bones["Torso!"].location = (0, 0, -0.3)
    keypose.key_pose(s, r, 10, "Down")
    # a stray key on one bone only, then unify
    r.pose.bones["head!"].keyframe_insert("rotation_quaternion", frame=5)
    added = keypose.unify_keys(r)
    assert added > 0
    fcs = common.control_fcurves(r)
    assert fcs
    frames = {tuple(round(k.co.x) for k in fc.keyframe_points) for fc in fcs}
    assert frames == {(0, 5, 10)}, frames
    keyed_by_pose = [k for fc in fcs for k in fc.keyframe_points if round(k.co.x) in (0, 10)]
    assert all(k.interpolation == "CONSTANT" for k in keyed_by_pose)
    assert {(m.frame, m.name) for m in s.timeline_markers} == {(0, "Contact"), (10, "Down")}


@test
def snap_to_grid_moves_keys():
    clear_anim()
    s, r = scene(), crig()
    for f in (0, 4, 7, 11):
        keypose.key_pose(s, r, f)
    s.timeline_markers.new("m", frame=7)
    grid.snap_to_grid(s, r, 3)
    for fc in common.control_fcurves(r):
        xs = [k.co.x for k in fc.keyframe_points]
        assert all(x % 3 == 0 for x in xs), xs
        assert xs == sorted(set(xs))
    assert s.timeline_markers[0].frame == 6


@test
def reverse_selected_keys():
    clear_anim()
    s, r = scene(), crig()
    keypose.key_pose(s, r, 0)
    r.pose.bones["Torso!"].location = (0, 0, -0.5)
    keypose.key_pose(s, r, 10)
    for fc in common.control_fcurves(r):
        for k in fc.keyframe_points:
            k.select_control_point = True
    assert grid.reverse_selected(r) > 0
    fc = next(fc for fc in common.control_fcurves(r)
              if 'Torso!' in fc.data_path and fc.data_path.endswith("location") and fc.array_index == 2)
    assert abs(fc.evaluate(0) + 0.5) < 1e-4 and abs(fc.evaluate(10)) < 1e-4


# ---------------------------------------------------------------- checks
@test
def scan_clean_rest_pose():
    clear_anim()
    assert checks.scan(ctx(), 0, 3) == []


@test
def scan_finds_floor_and_clip_on_right_frames():
    clear_anim()
    s, r = scene(), crig()
    keypose.key_pose(s, r, 0)
    r.pose.bones["Torso!"].location = (0, 0, -0.5)
    keypose.key_pose(s, r, 10)
    r.pose.bones["Torso!"].location = (0, 0, 0)
    r.pose.bones["upperarmik.R"].rotation_quaternion = Quaternion((0, 1, 0), math.radians(90))
    keypose.key_pose(s, r, 20)
    res = checks.scan(ctx(), 0, 20)
    floor_frames = {f for f, k, *_ in res if k == "FLOOR"}
    clip_frames = {f for f, k, p, _ in res if k == "CLIP" and p.startswith("Right Arm")}
    assert floor_frames == set(range(10, 20)), floor_frames      # constant hold 10..19
    assert clip_frames == {20}, clip_frames


# ---------------------------------------------------------------- export
@test
def export_guardrails():
    clear_anim()
    s, r = scene(), crig()
    assert export.pre_export_errors(ctx()) == ["The rig has no keys"]
    s.frame_start, s.frame_end = 0, 10
    keypose.key_pose(s, r, 0)
    r.pose.bones["Torso!"].location = (0, 0, -0.3)
    keypose.key_pose(s, r, 10)
    s.r6anim_loop = True
    errs = export.pre_export_errors(ctx())
    assert len(errs) == 1 and errs[0].startswith("Loop seam"), errs
    s.r6anim_loop = False
    assert export.pre_export_errors(ctx()) == []
    # R15 bone on the export armature is refused
    arm_data = bpy.data.armatures.new("R15Test")
    obj = bpy.data.objects.new("R15Test", arm_data)
    s.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    b = arm_data.edit_bones.new("UpperTorso")
    b.tail = (0, 0, 1)
    bpy.ops.object.mode_set(mode="OBJECT")
    set_pref("export_rig", "R15Test")
    try:
        errs = export.pre_export_errors(ctx())
        assert any("R15 bones" in e and "UpperTorso" in e for e in errs), errs
    finally:
        set_pref("export_rig", "ExportArmature")
        bpy.data.objects.remove(obj)


@test
def export_writes_rbxanim():
    assert export.exporter_available(), "Roblox Animations Importer/Exporter not enabled"
    clear_anim()
    s, r = scene(), crig()
    s.frame_start, s.frame_end = 0, 10
    keypose.key_pose(s, r, 0)
    r.pose.bones["Torso!"].location = (0, 0, -0.3)
    keypose.key_pose(s, r, 10)
    path = os.path.join(TMP, "walk.rbxanim")
    ok, msg = export.bake_to_file(ctx(), path)
    assert ok, msg
    data = json.loads(zlib.decompress(open(path, "rb").read()))
    assert data["kfs"] and data["t"] > 0, list(data)


# ---------------------------------------------------------------- keymap / template
@test
def keymap_operators_exist():
    for _, _, idname, *_ in keymap.BINDINGS:
        cat, op = idname.split(".")
        assert op in dir(getattr(bpy.ops, cat)), idname


@test
def template_keeps_animation_workspaces():
    import r6anim
    names = ["Animation", "Layout", "Modeling", "Sculpting", "UV Editing", "Shading"]
    assert r6anim.workspaces_to_remove(names) == ["Modeling", "Sculpting", "UV Editing", "Shading"]
    r6anim.apply_prefs()
    assert bpy.context.preferences.edit.keyframe_new_interpolation_type == "CONSTANT"


# ---------------------------------------------------------------- phase 2 shell / plain English
@test
def plain_english_messages():
    assert report.frame_ranges([9, 3, 4, 5]) == "3-5, 9"
    rows = [(f, "FLOOR", "Left Leg", 0.4) for f in range(10, 20)] + [(20, "CLIP", "Right Arm in Torso", 0.31)]
    out = report.describe_issues(rows)
    assert out[0] == ("Left Leg goes 0.40 studs under the floor on frames 10-19.", 10), out
    assert out[1] == ("Right Arm passes 0.31 studs into the Torso on frame 20.", 20), out
    assert "Key Pose (K)" in report.friendly_error("The rig has no keys")
    assert "loop" in report.friendly_error("Loop seam: frame 0 and frame 10 differ").lower()


@test
def check_finds_blockers_and_warnings():
    clear_anim()
    errs, warns = report.run_check(ctx())
    assert any("nothing to export" in e for e in errs), errs
    s, r = scene(), crig()
    s.frame_start, s.frame_end = 0, 20
    keypose.key_pose(s, r, 0)
    r.pose.bones["upperarmik.R"].rotation_quaternion = Quaternion((0, 1, 0), math.radians(90))
    keypose.key_pose(s, r, 20)
    errs, warns = report.run_check(ctx())
    assert errs == [], errs
    assert any("Right Arm passes" in t for t, _ in warns), warns


@test
def shell_wraps_and_restores_stock_ui():
    T = bpy.types
    assert T.TOPBAR_HT_upper_bar.draw_left is not shell._originals[(T.TOPBAR_HT_upper_bar, "draw_left")]
    assert shell.level() == "BEGINNER"
    set_pref("show_all", True)
    assert shell.level() == "ADVANCED"
    set_pref("show_all", False)
    set_pref("level", "INTERMEDIATE")
    assert shell.level() == "INTERMEDIATE"
    set_pref("level", "BEGINNER")
    orig = shell._originals[(T.VIEW3D_MT_editor_menus, "draw")]
    shell.unregister()
    assert T.VIEW3D_MT_editor_menus.draw is orig
    shell.register()
    for op in ("check", "check_and_export", "switch_workspace", "goto_frame"):
        assert op in dir(bpy.ops.r6anim), op


def main():
    addon_utils.enable("bl_ext.user_default.roblox_animations_importer_exporter", default_set=False)
    if not addon_utils.check("r6_animator")[1]:  # the app turns it on itself
        r6_animator.register()
    failed = 0
    for fn in results:
        try:
            fn()
            print(f"PASS {fn.__name__}")
        except Exception:
            failed += 1
            print(f"FAIL {fn.__name__}")
            traceback.print_exc()
    print(f"RESULT {len(results) - failed}/{len(results)} passed")
    sys.exit(1 if failed else 0)


main()
