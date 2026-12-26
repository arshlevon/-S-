# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""An add-on's sidebar category the layout reader reads whole shows natively (interface with
editors, 12-08; the user's "Blender-drawn today, native after", the native half; route changed
12-13).

Until 12-13 the category was a tab in the dock's tab rail and showed in the dock's Properties.
The user, 12-12: the rail is for Properties' own tabs, not add-ons. Since 12-20 the add-on is
reached in the Add-ons list (the toolbar's Add-ons pane since 12-21; the More menu of 12-09 is
gone, the master's word: one place for add-ons): its row, opened, shows its panels natively when
the reader (`sharit_layout_reader.cc`) reads them whole, read and run in the main 3D view's
sidebar region, as Blender draws and runs them there; the N Panel keeps the sidebar's own
tabs.

The add-on is the test's own (a legacy one-file add-on in the user's add-ons folder): one panel
in a category of its own (`bl_region_type = 'UI'`, `bl_category`), the object's Pass Index and a
button that runs its operator, whose poll asks for the 3D view (`context.area.type`), as many
sidebar operators do."""

import time

import test_addon_sidebar as sidebar
import test_property_fields as pf

MODULE = "sharit_test_sidebar_native"
CATEGORY = "SHARiT Native"
ADDON_SOURCE = '''
bl_info = {"name": "SHARiT Test Sidebar Native", "blender": (5, 0, 0), "category": "3D View"}
import bpy


class SHARIT_OT_test_native_bump(bpy.types.Operator):
    bl_idname = "sharit_test.native_bump"
    bl_label = "Bump"
    bl_options = {'REGISTER'}

    @classmethod
    def poll(cls, context):
        return context.area is not None and context.area.type == 'VIEW_3D'

    def execute(self, context):
        context.scene["sharit_test_native_bump"] = context.scene.get("sharit_test_native_bump", 0) + 1
        return {'FINISHED'}


class VIEW3D_PT_sharit_test_native(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = %r
    bl_label = "SHARiT Native Panel"

    def draw(self, context):
        self.layout.prop(context.object, "pass_index")
        self.layout.operator("sharit_test.native_bump", text="Bump")


def register():
    bpy.utils.register_class(SHARIT_OT_test_native_bump)
    bpy.utils.register_class(VIEW3D_PT_sharit_test_native)


def unregister():
    bpy.utils.unregister_class(VIEW3D_PT_sharit_test_native)
    bpy.utils.unregister_class(SHARIT_OT_test_native_bump)
''' % CATEGORY

ENABLE = ("import addon_utils, os\n"
          "_d = bpy.utils.user_resource('SCRIPTS', path='addons', create=True)\n"
          "open(os.path.join(_d, %r), 'w').write(%r)\n"
          "addon_utils.modules_refresh()\n"
          "addon_utils.enable(%r, default_set=True)\n"
          "bpy.context.scene['sharit_test_native_bump'] = 0\n"
          "result = %r in {a.module for a in bpy.context.preferences.addons}\n"
          % (MODULE + ".py", ADDON_SOURCE, MODULE, MODULE))
REMOVE = ("import addon_utils, os\n"
          "addon_utils.disable(%r, default_set=True)\n"
          "_p = os.path.join(bpy.utils.user_resource('SCRIPTS', path='addons'), %r)\n"
          "if os.path.exists(_p):\n    os.remove(_p)\n"
          "result = 1\n" % (MODULE, MODULE + ".py"))
BUMPS = "result = bpy.context.scene.get('sharit_test_native_bump', 0)"


def _side(b, **how):
    """Views inside the Add-ons pane (the toolbar's Add-ons, 12-21), none while it is closed."""
    import workspace_steps as steps
    return steps.pane_views(b, steps.ADDONS, **how)


def test_an_add_ons_sidebar_category_read_whole_shows_natively_in_the_add_ons_list(b):
    import test_sidebar_addons_list as al
    b.py(sidebar.HIDE)
    sidebar._open_properties(b)
    try:
        assert b.py(ENABLE) is True, "the test's add-on is not enabled"
        sidebar.no_addon_in_rail(b, CATEGORY)
        assert al.no_more_button(b), "a More menu at the sidebar's tabs"
        al.open_row(b, "SHARiT Test Sidebar Native")
        b.wait_until(lambda: _side(b, text="SHARiT Native Panel", cls="SKSectionHeader"),
                     timeout=6.0, what="the add-on's panel natively in the list")
        # Its button runs the add-on's operator, in the 3D view's sidebar (its poll passes).
        b.tap(_side(b, text="Bump", cls="SKButton")[0], settle=0.6)
        b.wait_until(lambda: b.py(BUMPS) == 1, timeout=5.0,
                     what="the add-on's Bump run from the list")
        # Its Pass Index sets the object's.
        b.py("bpy.context.object.pass_index = 0\nresult = 0")
        pf._pad(b, _side(b, text="Pass Index", cls="SKNumberField")[0], ["4", "Done"])
        b.wait_until(lambda: b.py("result = bpy.context.object.pass_index") == 4,
                     what="Pass Index 4 from the list")
        # The Add-ons pane closed: the panel goes with it; the N Panel shows the sidebar's own tabs.
        import workspace_steps as steps
        steps.close_pane(b, steps.ADDONS)
        b.wait_until(lambda: not _side(b, text="SHARiT Native Panel", cls="SKSectionHeader"),
                     timeout=6.0, what="the add-on's panel gone with its pane")
        steps.open_pane(b, steps.NPANEL)
        b.wait_for(ident="view3d-sidebar.tabs", timeout=5.0)
        assert al.no_more_button(b), "a More menu at the sidebar's tabs"
        sidebar.no_addon_in_rail(b, CATEGORY, settle=0.0)
    finally:
        b.py(REMOVE)
        b.py(sidebar.HIDE)
