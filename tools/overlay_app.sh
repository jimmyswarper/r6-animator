#!/bin/bash
# Copy R6 Animator's Python UI and tools into a built app. Usage: tools/overlay_app.sh "path/R6 Animator.app"
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="$1"
RES=$(ls -d "$APP"/Contents/Resources/[0-9]*.[0-9]* | head -1)
SCRIPTS="$RES/scripts"
rm -rf "$SCRIPTS/addons_core/r6_animator"
rsync -a --exclude __pycache__ --exclude '*.pyc' "$ROOT/addon/r6_animator/" "$SCRIPTS/addons_core/r6_animator/"
rsync -a --exclude __pycache__ --exclude '*.pyc' "$ROOT/overlay/scripts/" "$SCRIPTS/"
echo "overlay installed into $SCRIPTS"
