#!/usr/bin/env python3
"""Assemble the R6 Animator distribution.

Creates a private Blender config folder (your normal Blender settings are untouched):
  ~/Library/Application Support/R6 Animator/
    extensions/user_default/r6_animator            (this repo's add-on)
    extensions/user_default/roblox_animations_importer_exporter   (copied from your Blender 4.5)
    scripts/startup/bl_app_templates_user/r6anim   (startup template)
    config/userpref.blend                          (add-ons enabled, Constant keys)
and writes dist/R6 Animator.app, a launcher for /Applications/Blender.app.

Usage: python3 build.py
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
BLENDER_APP = os.environ.get("BLENDER_APP", "/Applications/Blender.app")
BLENDER = os.path.join(BLENDER_APP, "Contents/MacOS/Blender")
USER_RES = os.path.expanduser("~/Library/Application Support/R6 Animator")
STOCK_USER = os.path.expanduser("~/Library/Application Support/Blender/4.5")
EXPORTER = "roblox_animations_importer_exporter"
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc")


def copytree(src, dst):
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=IGNORE)
    print("  copied", os.path.relpath(dst, USER_RES))


ENABLE_SCRIPT = f"""
import addon_utils, bpy
for mod in ("bl_ext.user_default.r6_animator", "bl_ext.user_default.{EXPORTER}"):
    try:
        addon_utils.enable(mod, default_set=True, handle_error=None)
        print("ENABLED", mod)
    except Exception as e:
        print("ENABLE_FAILED", mod, e)
bpy.context.preferences.edit.keyframe_new_interpolation_type = "CONSTANT"
bpy.context.preferences.use_preferences_save = True
bpy.ops.wm.save_userpref()
print("PREFS_SAVED")
"""

LAUNCHER = """#!/bin/bash
export BLENDER_USER_RESOURCES="$HOME/Library/Application Support/R6 Animator"
exec "{blender}" --app-template r6anim "$@"
"""

PLIST = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>R6 Animator</string>
  <key>CFBundleIdentifier</key><string>local.r6animator.launcher</string>
  <key>CFBundleExecutable</key><string>r6animator</string>
  <key>CFBundleIconFile</key><string>blender icon.icns</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>0.1.0</string>
</dict></plist>
"""


def write_launchers():
    script = LAUNCHER.format(blender=BLENDER)
    sh = os.path.join(ROOT, "launch", "R6 Animator.sh")
    os.makedirs(os.path.dirname(sh), exist_ok=True)
    with open(sh, "w") as f:
        f.write(script)
    os.chmod(sh, 0o755)

    app = os.path.join(ROOT, "dist", "R6 Animator.app", "Contents")
    if os.path.exists(os.path.dirname(app)):
        shutil.rmtree(os.path.dirname(app))
    os.makedirs(os.path.join(app, "MacOS"))
    os.makedirs(os.path.join(app, "Resources"))
    exe = os.path.join(app, "MacOS", "r6animator")
    with open(exe, "w") as f:
        f.write(script)
    os.chmod(exe, 0o755)
    with open(os.path.join(app, "Info.plist"), "w") as f:
        f.write(PLIST)
    icon = os.path.join(BLENDER_APP, "Contents/Resources/blender icon.icns")
    if os.path.exists(icon):
        shutil.copy2(icon, os.path.join(app, "Resources"))
    print("  wrote launch/R6 Animator.sh and dist/R6 Animator.app")


def main():
    if not os.path.exists(BLENDER):
        sys.exit(f"Blender not found at {BLENDER}")
    print("Building into", USER_RES)
    ext = os.path.join(USER_RES, "extensions", "user_default")
    os.makedirs(ext, exist_ok=True)
    copytree(os.path.join(ROOT, "addon", "r6_animator"), os.path.join(ext, "r6_animator"))

    stock_exporter = os.path.join(STOCK_USER, "extensions", "user_default", EXPORTER)
    if os.path.isdir(stock_exporter):
        copytree(stock_exporter, os.path.join(ext, EXPORTER))
        # its Python wheel (backports.zstd) lives in the shared extensions site-packages
        stock_local = os.path.join(STOCK_USER, "extensions", ".local")
        if os.path.isdir(stock_local):
            copytree(stock_local, os.path.join(USER_RES, "extensions", ".local"))
    else:
        print("  WARNING: Roblox Animations Importer/Exporter not found; export will be unavailable")

    copytree(os.path.join(ROOT, "app_template", "r6anim"),
             os.path.join(USER_RES, "scripts", "startup", "bl_app_templates_user", "r6anim"))

    env = dict(os.environ, BLENDER_USER_RESOURCES=USER_RES)
    out = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-expr", ENABLE_SCRIPT],
                         env=env, capture_output=True, text=True)
    for line in out.stdout.splitlines():
        if line.startswith(("ENABLED", "ENABLE_FAILED", "PREFS_SAVED")):
            print(" ", line)
    if "PREFS_SAVED" not in out.stdout:
        print(out.stdout[-2000:], out.stderr[-2000:])
        sys.exit("Saving preferences failed")

    # An app template ignores config/userpref.blend and uses its own userpref.blend
    shutil.copy2(os.path.join(USER_RES, "config", "userpref.blend"),
                 os.path.join(USER_RES, "scripts", "startup", "bl_app_templates_user", "r6anim", "userpref.blend"))
    print("  copied userpref.blend into the app template")

    write_launchers()
    print("Done. Open dist/R6 Animator.app (drag it to /Applications if you like).")


if __name__ == "__main__":
    main()
