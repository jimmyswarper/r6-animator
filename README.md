# R6 Animator

An animator-first Blender build for Roblox R6 work. It runs your installed Blender 4.5 with its
own config folder, startup template and add-on, so your normal Blender setup is untouched.

## Build and launch

```bash
python3 build.py
open "dist/R6 Animator.app"
```

`build.py` fills `~/Library/Application Support/R6 Animator/` and writes the launcher.
Re-run it after changing the add-on.

## What's in it (Phase 1)

| Feature | Where |
|---|---|
| Startup: only Animation and Layout workspaces, Constant keys by default | `app_template/r6anim` |
| New animation from your rig (copies `~/Documents/Algorig.blend`, never edits it) | `rig.py` |
| Key Pose: keys every control on the frame and names it with a marker; shared key grid | `keypose.py` |
| Snap keys to a 1-30 frame grid; reverse selected keys | `grid.py` |
| Floor and clipping scan with jump-to-problem | `checks.py` |
| Export to `.rbxanim` with checks: no R15 bones, rig has keys, loop seam | `export.py` |
| Eclipse-style hotkeys | `keymap.py` |

Everything is in the 3D view sidebar (N), tab **R6**. Rig, folder and floor settings are in
Preferences > Add-ons > R6 Animator.

### Hotkeys (Pose mode unless noted)

| Key | Action |
|---|---|
| K | Key pose |
| Ctrl+E | Export |
| U / P | Reset rotation / position |
| Ctrl+Shift+V | Paste flipped |
| Shift+F / Shift+G | Previous / next keyframe (also Dope Sheet) |
| Ctrl+R | Reverse selected keys (Dope Sheet, Graph Editor) |

## Rig assumptions (Algorig)

- You animate `Rig (DONT EXPORT)`; export bakes `ExportArmature` (driven by Copy Transforms).
- Controls are the bones with custom shapes, minus the baker and prop helper collections.
- Floor is Blender Z = 0 (Roblox HumanoidRootPart.Y - 3).

## Export dependency

Export uses **Roblox Animations Importer/Exporter** by Cautioned (GPL-3.0), copied from your
Blender 4.5 extensions by `build.py`. It is not stored in this repo.

## Tests

```bash
tests/run_all.sh
```

12 headless tests run against a temp copy of the rig.

## Later phases

Phase 2: 6-joint dope sheet, mirror and bulk key tools, pose library, retiming, overlap,
loop builder, easing presets, playblast, onion skin.
Phase 3: in-betweens, smear, planted-foot IK, cutscene module exporter, silhouette camera,
reference video.
