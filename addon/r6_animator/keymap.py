"""Eclipse-style hotkeys (from Eclipse Animator's shortcut list), added on top of Blender's."""
import bpy

# (keymap name, space type, operator, key, modifiers, properties)
BINDINGS = (
    ("Pose", "EMPTY", "r6anim.key_pose", "K", {}, {}),
    ("Pose", "EMPTY", "r6anim.check_and_export", "E", {"ctrl": True}, {}),
    ("Pose", "EMPTY", "pose.rot_clear", "U", {}, {}),            # Eclipse: reset orientation
    ("Pose", "EMPTY", "pose.loc_clear", "P", {}, {}),            # Eclipse: reset motor position
    ("Pose", "EMPTY", "pose.paste", "V", {"ctrl": True, "shift": True}, {"flipped": True}),
    ("Pose", "EMPTY", "screen.keyframe_jump", "F", {"shift": True}, {"next": False}),
    ("Pose", "EMPTY", "screen.keyframe_jump", "G", {"shift": True}, {"next": True}),
    ("Dopesheet", "DOPESHEET_EDITOR", "r6anim.reverse_keys", "R", {"ctrl": True}, {}),
    ("Dopesheet", "DOPESHEET_EDITOR", "screen.keyframe_jump", "F", {"shift": True}, {"next": False}),
    ("Dopesheet", "DOPESHEET_EDITOR", "screen.keyframe_jump", "G", {"shift": True}, {"next": True}),
    ("Graph Editor", "GRAPH_EDITOR", "r6anim.reverse_keys", "R", {"ctrl": True}, {}),
)

_items = []


def register():
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is None:  # background mode
        return
    for km_name, space, idname, key, mods, props in BINDINGS:
        km = kc.keymaps.new(name=km_name, space_type=space)
        kmi = km.keymap_items.new(idname, key, "PRESS", **mods)
        for k, v in props.items():
            setattr(kmi.properties, k, v)
        _items.append((km, kmi))


def unregister():
    for km, kmi in _items:
        km.keymap_items.remove(kmi)
    _items.clear()
