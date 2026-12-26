# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-25) A menu row's context menu in Touch has no Assign, Change or Remove
Shortcut: the first two opened a box of Blender's that waits for a key."""

import test_menu_context as rows

ADD = "mesh.primitive_quad_sphere_add"
CLEAN = """
for km in bpy.context.window_manager.keyconfigs.user.keymaps:
    for k in [k for k in km.keymap_items if k.idname == %r]:
        km.keymap_items.remove(k)
result = 1""" % ADD
GIVE = """
km = bpy.context.window_manager.keyconfigs.user.keymaps['Object Mode']
km.keymap_items.new(%r, 'F7', 'PRESS', ctrl=True, shift=True)
result = 1""" % ADD


def _context_rows(b):
    """The rows of Add > Mesh > Quad Sphere's context menu, by a resting finger."""
    x, y = rows._open_mesh_menu(b).center
    b.touch([(0, 1, "b", x, y)] + [(t, 1, "m", x, y) for t in range(100, 1000, 100)] +
            [(1000, 1, "e", x, y)])
    b.wait_for(text="Add to Quick Favorites", cls=rows.ROW, timeout=5.0)
    return rows._rows(b)


def test_a_rows_context_menu_has_no_shortcut_rows(b):
    b.reset()
    try:
        b.py(CLEAN)
        for given in (False, True):
            if given:
                b.py(GIVE)
            shown = _context_rows(b)
            b.shot("shortcut_rows_%s" % ("given" if given else "none"))
            assert not [t for t in shown if "Shortcut" in t], (given, shown)
            rows._close_menus(b)
    finally:
        rows._close_menus(b)
        b.py(CLEAN)
        b.reset()
