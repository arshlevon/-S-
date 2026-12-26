# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""An add-on's sidebar panel tagged for a mode shows in that mode only, as Blender shows it
(interface, 12-09; a fault in what shipped in 1.03).

Blender's rule (`panel_add_check` in `area.cc`, with the 3D view sidebar's contexts,
`ED_view3d_buttons_contexts`): a panel whose `bl_context` is set ("mesh_edit") is drawn only
while the mode is that one; a panel without one, in every mode. In 1.03 the dock rail's list of
add-on categories (`sharit_addon_sidebar.cc`) and the layout reader's read of a category
(`sharit_panels.mm`) skipped the rule: a category whose only panels were for Edit Mode was a tab
in Object Mode that opened empty, and a mode's panel showed in every mode.

The add-on is the test's own (one text file in the user's add-ons folder), two categories:
- "SHARiT Edit Only": one panel tagged for Edit Mesh (the scene's Start Frame).
- "SHARiT Mixed": one panel without a tag (the scene's End Frame) and one tagged for Edit Mesh
  (the scene's Frame Step).
Each panel reads whole, so the add-on's row in the sidebar's Add-ons list shows it natively
(since 12-20, `test_sidebar_addons_list.py`; until then the 3D sidebar's More menu, and until
12-13 a tab in the dock's rail, the user's 12-12 "It's not for add-ons"). The row holds both
categories' panels; the rule decides which of them show."""

import time

import test_addon_sidebar as sidebar

MODULE = "sharit_test_panels_mode"
EDIT_ONLY = "SHARiT Edit Only"
MIXED = "SHARiT Mixed"
ADDON_SOURCE = '''
bl_info = {"name": "SHARiT Test Panels Mode", "blender": (5, 0, 0), "category": "3D View"}
import bpy


class VIEW3D_PT_sharit_mode_edit_only(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = %r
    bl_context = "mesh_edit"
    bl_label = "Edit Only Panel"

    def draw(self, context):
        self.layout.prop(context.scene, "frame_start")


class VIEW3D_PT_sharit_mode_untagged(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = %r
    bl_label = "Untagged Panel"

    def draw(self, context):
        self.layout.prop(context.scene, "frame_end")


class VIEW3D_PT_sharit_mode_mixed_edit(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = %r
    bl_context = "mesh_edit"
    bl_label = "Edit Mode Panel"

    def draw(self, context):
        self.layout.prop(context.scene, "frame_step")


_classes = (VIEW3D_PT_sharit_mode_edit_only, VIEW3D_PT_sharit_mode_untagged,
            VIEW3D_PT_sharit_mode_mixed_edit)


def register():
    for c in _classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(_classes):
        bpy.utils.unregister_class(c)
''' % (EDIT_ONLY, MIXED, MIXED)

ENABLE = ("import addon_utils, os\n"
          "_d = bpy.utils.user_resource('SCRIPTS', path='addons', create=True)\n"
          "open(os.path.join(_d, %r), 'w').write(%r)\n"
          "addon_utils.modules_refresh()\n"
          "addon_utils.enable(%r, default_set=True)\n"
          "result = %r in {a.module for a in bpy.context.preferences.addons}\n"
          % (MODULE + ".py", ADDON_SOURCE, MODULE, MODULE))
REMOVE = ("import addon_utils, os\n"
          "addon_utils.disable(%r, default_set=True)\n"
          "_p = os.path.join(bpy.utils.user_resource('SCRIPTS', path='addons'), %r)\n"
          "if os.path.exists(_p):\n    os.remove(_p)\n"
          "result = 1\n" % (MODULE, MODULE + ".py"))
OBJECT = ("bpy.context.view_layer.objects.active = bpy.data.objects['Cube']\n"
          "bpy.ops.object.mode_set(mode='OBJECT')\nresult = bpy.context.mode")
EDIT = ("bpy.context.view_layer.objects.active = bpy.data.objects['Cube']\n"
        "bpy.ops.object.mode_set(mode='EDIT')\nresult = bpy.context.mode")
HEADER = "SKSectionHeader"


def _side_headers(b, **how):
    """The Add-ons pane's headers (the toolbar's Add-ons, 12-21)."""
    import workspace_steps as steps
    return steps.pane_views(b, steps.ADDONS, cls=HEADER, **how)


NAME = "SHARiT Test Panels Mode"


def _open_row(b):
    """The add-on's row in the sidebar's Add-ons list, opened (and never a tab in the rail)."""
    import test_sidebar_addons_list as al
    assert not sidebar.rail_tabs(b, text=EDIT_ONLY), "%r is a tab in the dock's rail" % EDIT_ONLY
    al.open_row(b, NAME)


def _shows(b, label, shown, what):
    # (The list is read again at each refresh: a mode change shows in it a moment after.)
    b.wait_until(lambda: bool(_side_headers(b, text=label)) == shown, timeout=6.0, what=what)


def test_a_panel_for_edit_mode_alone_shows_in_edit_mode_only(b):
    """Object Mode: the Edit-only category's panel is not in the add-on's row (its untagged one
    is); Edit Mode: it shows natively; Object Mode again: gone again."""
    b.reset()
    b.py(sidebar.HIDE)
    sidebar._open_properties(b)
    try:
        assert b.py(OBJECT) == "OBJECT"
        assert b.py(ENABLE) is True, "the test's add-on is not enabled"
        _open_row(b)
        _shows(b, "Untagged Panel", True, "the untagged panel in Object Mode")
        time.sleep(0.8)
        assert not _side_headers(b, text="Edit Only Panel"), \
            "the panel for Edit Mode alone shows in Object Mode"
        assert b.py(EDIT) == "EDIT_MESH"
        _shows(b, "Edit Only Panel", True, "the Edit-only panel in Edit Mode")
        assert b.py(OBJECT) == "OBJECT"
        _shows(b, "Edit Only Panel", False, "the Edit-only panel gone in Object Mode")
    finally:
        b.py(OBJECT)
        b.py(REMOVE)
        b.py(sidebar.HIDE)


def test_a_panel_for_edit_mode_shows_in_edit_mode_only_and_an_untagged_one_in_every_mode(b):
    """The mixed category: Object Mode shows the untagged panel, not the Edit Mode one; Edit Mode
    shows both."""
    b.reset()
    b.py(sidebar.HIDE)
    sidebar._open_properties(b)
    try:
        assert b.py(OBJECT) == "OBJECT"
        assert b.py(ENABLE) is True, "the test's add-on is not enabled"
        _open_row(b)
        _shows(b, "Untagged Panel", True, "the untagged panel in Object Mode")
        assert not _side_headers(b, text="Edit Mode Panel"), \
            "the panel for Edit Mode shows in Object Mode"
        assert b.py(EDIT) == "EDIT_MESH"
        _shows(b, "Edit Mode Panel", True, "the Edit Mode panel in Edit Mode")
        assert _side_headers(b, text="Untagged Panel"), "the untagged panel is gone in Edit Mode"
    finally:
        b.py(OBJECT)
        b.py(REMOVE)
        b.py(sidebar.HIDE)
