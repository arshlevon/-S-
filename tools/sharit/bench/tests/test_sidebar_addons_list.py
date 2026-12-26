# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The sidebar's Add-ons list (-=S=- interface, 12-20, the user's top priority): "make one that
just says add-ons under sidebar ... the whole thing to be the list of add-ons, and you can just
click on the one you want and it'll expand."

Since 12-21 (the user's U6) the toolbar's Add-ons icon opens it, a pane in the dock's column
(until then Editors > Blender's Own > Add-ons, in the sidebar's place). One row per add-on with
panels in the 3D view's sidebar, by the panel class's module (Blender's `PanelType.owner_id`,
the add-on's package), not by category: an add-on with panels in two categories has one row.
A row is closed until tapped; open, it shows the add-on's panels natively (the layout reader);
a second tap closes it.

The add-on is the test's own (a legacy one-file add-on in the user's add-ons folder): two panels,
each in a category of its own (`bl_region_type = 'UI'`, `bl_category`)."""

import test_addon_sidebar as sidebar
import workspace_steps as steps

MODULE = "sharit_test_addons_list"
NAME = "SHARiT Test Add-ons List"
ADDON_SOURCE = '''
bl_info = {"name": %r, "blender": (5, 0, 0), "category": "3D View"}
import bpy


class VIEW3D_PT_sharit_test_list_one(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "SHARiT List One"
    bl_label = "SHARiT List Panel One"

    def draw(self, context):
        self.layout.prop(context.object, "pass_index")


class VIEW3D_PT_sharit_test_list_two(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "SHARiT List Two"
    bl_label = "SHARiT List Panel Two"

    def draw(self, context):
        self.layout.prop(context.object, "hide_render", text="Hide Render")


def register():
    bpy.utils.register_class(VIEW3D_PT_sharit_test_list_one)
    bpy.utils.register_class(VIEW3D_PT_sharit_test_list_two)


def unregister():
    bpy.utils.unregister_class(VIEW3D_PT_sharit_test_list_two)
    bpy.utils.unregister_class(VIEW3D_PT_sharit_test_list_one)
''' % NAME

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
PANEL = "SKSectionHeader"


def _side(b, **how):
    """Views inside the Add-ons pane (-=S=- interface, 12-21, U6: the toolbar's Add-ons)."""
    return steps.pane_views(b, steps.ADDONS, **how)


def open_addons(b):
    """The toolbar's Add-ons, as a finger opens it (until 12-21 Editors > Add-ons): the pane
    showing the list."""
    pane = steps.open_pane(b, steps.ADDONS)
    b.wait_for(text="Add-ons", ident="addons-pane.title", timeout=6.0)
    return pane


def _row(b):
    found = _side(b, text=NAME, cls=PANEL)
    return found[0] if found else None


def headers(b, **how):
    """The section headers in the sidebar's panel (the add-ons' rows and their panels)."""
    return _side(b, cls=PANEL, **how)


def open_row(b, name):
    """The toolbar's Add-ons (unless its pane shows), and the add-on's row `name` opened (unless it
    is): its panels shown under it."""
    open_addons(b)
    row = b.wait_until(lambda: headers(b, text=name), timeout=6.0,
                       what="%r's row in the Add-ons list" % name)[0]
    if (row.get("v") or "") != "Expanded":
        b.tap(row, settle=0.6)
    return row


def no_more_button(b):
    """No More menu at the sidebar's tab row: the add-ons are in the list only."""
    return not [v for v in b.find(ident="view3d-sidebar.more") if v.visible[2] > 0]


def test_the_toolbar_has_n_panel_and_add_ons_and_add_ons_opens_its_pane(b):
    """-=S=- (interface, 12-21, the user's U6) The toolbar: N Panel and Add-ons after Properties,
    44 pt to a touch; the Editors list has no Blender's Own group any more. A tap on Add-ons:
    its pane in the dock's column (left of the toolbar, which stays where it was), the icon lit;
    a second tap closes it."""
    b.reset()
    b.py(sidebar.HIDE)
    try:
        npanel, addons = steps.pane_icon(b, steps.NPANEL), steps.pane_icon(b, steps.ADDONS)
        props = b.one(text="Properties", cls="SKToggleButton")
        assert props.frame[1] < npanel.frame[1] < addons.frame[1], (props, npanel, addons)
        for icon in (npanel, addons):
            assert icon.reachable and icon.frame[2] >= 38.0 - 0.5, icon
        assert "Blender's Own" not in steps.editors_list(b), "the Editors list has Blender's Own"
        steps.close_list(b)
        column_x = npanel.frame[0]
        pane = open_addons(b)
        assert pane.frame[0] + pane.frame[2] <= column_x + 0.5, (pane, column_x)
        assert abs(steps.pane_icon(b, steps.ADDONS).frame[0] - column_x) < 0.5, \
            "the toolbar moved for the pane"
        assert steps.pane_lit(b, steps.ADDONS), "the Add-ons icon is not lit"
        steps.close_pane(b, steps.ADDONS)
    finally:
        b.py(sidebar.HIDE)


def test_an_add_on_with_two_categories_is_one_closed_row(b):
    """The test's add-on (two panels, two categories): one row, its name, closed (neither
    panel's control shows)."""
    b.reset()
    b.py(sidebar.HIDE)
    try:
        assert b.py(ENABLE) is True, "the test's add-on is not enabled"
        open_addons(b)
        b.wait_until(lambda: _row(b), timeout=6.0, what="the add-on's row in the list")
        assert len(_side(b, text=NAME, cls=PANEL)) == 1, "more than one row for the add-on"
        assert not _side(b, text="Pass Index"), "the row is open before a tap"
        assert not _side(b, text="SHARiT List Panel Two"), "the row is open before a tap"
    finally:
        b.py(REMOVE)
        b.py(sidebar.HIDE)


def test_a_tap_opens_the_row_with_both_panels_native_and_a_second_tap_closes_it(b):
    """A tap on the row: both panels (from both categories) under it, their controls native
    (Pass Index sets the object's); a second tap closes the row."""
    b.reset()
    b.py(sidebar.HIDE)
    try:
        assert b.py(ENABLE) is True, "the test's add-on is not enabled"
        open_addons(b)
        b.wait_until(lambda: _row(b), timeout=6.0, what="the add-on's row in the list")
        b.tap(_row(b), settle=0.6)
        b.wait_until(lambda: _side(b, text="SHARiT List Panel One", cls=PANEL) and
                     _side(b, text="SHARiT List Panel Two", cls=PANEL),
                     timeout=6.0, what="both panels under the open row")
        assert _side(b, text="Pass Index", cls="SKNumberField"), "Pass Index is not native"
        assert _side(b, text="Hide Render"), "Panel Two's control is not shown"
        b.tap(_row(b), settle=0.6)
        b.wait_until(lambda: not _side(b, text="Pass Index", cls="SKNumberField"),
                     timeout=6.0, what="the row closed by a second tap")
    finally:
        b.py(REMOVE)
        b.py(sidebar.HIDE)
