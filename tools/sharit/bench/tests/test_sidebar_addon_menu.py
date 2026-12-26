# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The native 3D sidebar's tab row never grows with add-ons (interface, 12-09; the user: "if we
have a bunch of add-ons ... we can't just have the top bar really, really long"), and since 12-20
the add-ons are in one place, the sidebar's Add-ons list (the master's word; the More button of
12-09 is gone).

Wanted:
- The tab row holds only the categories with a panel of Blender's own; add-ons don't change its
  tabs or their widths, and there is no More button.
- The add-on's one row in the Add-ons list holds both of its categories' panels ("SHARiT Alpha"
  and "SHARiT Beta"); the N Panel keeps the tab row (the toolbar's icons since 12-21).

The add-on is the test's own (one text file in the user's add-ons folder): categories "SHARiT
Alpha" and "SHARiT Beta" (each one panel with one setting, read whole), and "SHARiT Edit Mode"
(a panel tagged for Edit Mesh)."""

import time

from test_sidebar_blender_buttons import EDIT, N_OPEN, OBJECT, _open_sidebar

MODULE = "sharit_test_sidebar_menu"
ALPHA, BETA, EDIT_ONLY = "SHARiT Alpha", "SHARiT Beta", "SHARiT Edit Mode"
ADDON_SOURCE = '''
bl_info = {"name": "SHARiT Test Sidebar Menu", "blender": (5, 0, 0), "category": "3D View"}
import bpy


class VIEW3D_PT_sharit_menu_alpha(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = %r
    bl_label = "Alpha Panel"

    def draw(self, context):
        self.layout.prop(context.scene, "frame_start")


class VIEW3D_PT_sharit_menu_beta(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = %r
    bl_label = "Beta Panel"

    def draw(self, context):
        self.layout.prop(context.scene, "frame_end")


class VIEW3D_PT_sharit_menu_edit(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = %r
    bl_context = "mesh_edit"
    bl_label = "Edit Mode Panel"

    def draw(self, context):
        self.layout.prop(context.scene, "frame_step")


_classes = (VIEW3D_PT_sharit_menu_alpha, VIEW3D_PT_sharit_menu_beta, VIEW3D_PT_sharit_menu_edit)


def register():
    for c in _classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(_classes):
        bpy.utils.unregister_class(c)
''' % (ALPHA, BETA, EDIT_ONLY)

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
# (The choice is Blender's record of the tabs chosen, `ARegion.panels_category_active`, which
# Python doesn't reach: `active_panel_category` asks the region's last layout, and the native
# panel's region isn't laid out. So it is read from what the panel shows.)


def _tabs(b):
    """The tab row's tabs: their names and frames."""
    strip = b.one(ident="view3d-sidebar.tabs")
    return [(v.get("t") or v.get("l"), tuple(v.frame))
            for v in b.find(cls="SKTabButton", inside=strip, shown=False)]


def _headers(b):
    """The section headers of both panes, the N Panel's and Add-ons' (12-21), as they show."""
    out = set()
    for pane in ("view3d-sidebar", "addons-pane"):
        for side in b.find(ident=pane):
            if side.visible[2] > 0:
                out |= {v.text for v in b.find(cls="SKSectionHeader", inside=side, shown=False)}
    return out


def test_add_ons_leave_the_tab_row_alone_and_are_one_row_in_the_add_ons_list(b):
    import test_sidebar_addons_list as al
    b.reset()
    b.py(REMOVE)
    assert b.py(OBJECT) == "OBJECT"
    _open_sidebar(b)
    time.sleep(0.6)
    before = _tabs(b)
    assert [t for t, _ in before][:3] == ["Item", "Tool", "View"], before
    try:
        assert b.py(ENABLE) is True, "the test's add-on is not enabled"
        time.sleep(1.2)
        # The tab row: the same tabs, the same widths, and no More button.
        after = _tabs(b)
        assert [t for t, _ in after] == [t for t, _ in before], (before, after)
        assert all(abs(f0[2] - f1[2]) <= 0.5 for (_, f0), (_, f1) in zip(before, after)), \
            (before, after)
        assert al.no_more_button(b), "a More button at the sidebar's tab row"
        # The Add-ons list: one row, both categories' panels under it (not Edit Mode's).
        al.open_row(b, "SHARiT Test Sidebar Menu")
        b.wait_until(lambda: {"Alpha Panel", "Beta Panel"} <= _headers(b), timeout=6.0,
                     what="both categories' panels under the add-on's row (%r)" % (
                         sorted(str(h) for h in _headers(b)),))
        assert "Edit Mode Panel" not in _headers(b), "the Edit Mode panel in Object Mode"
        # The N Panel: the tab row, no add-on's panel in it (the Add-ons pane closed first).
        import workspace_steps as steps
        steps.close_pane(b, steps.ADDONS)
        steps.open_pane(b, steps.NPANEL)
        b.wait_for(ident="view3d-sidebar.tabs", timeout=5.0)
        assert "Alpha Panel" not in _headers(b)
    finally:
        b.py(REMOVE)
        b.py(OBJECT)
        if any(b.py(N_OPEN)):
            b.key("n")
