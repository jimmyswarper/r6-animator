#!/bin/bash
export BLENDER_USER_RESOURCES="$HOME/Library/Application Support/R6 Animator"
exec "/Applications/Blender.app/Contents/MacOS/Blender" --app-template r6anim "$@"
