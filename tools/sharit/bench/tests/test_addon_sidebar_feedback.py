# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-20, the master's brief) An add-on's sidebar panel that polls on the
sidebar's own state never makes Touch open and shut.

The user's report (12-20, a sculpting add-on on the iPad): "popping open and shutting". Measured on
the bench with the user's file: the native 3D sidebar and Blender's own UI region traded places
every few turns, Blender's region 1276 px wide, then 1, then 1276, with no finger down. That add-on's
sidebar panel shows only while its own N panel is not "visible", and
that reads `show_region_ui and region.width > 1`. Touch shows a category the reader cannot read
whole in Blender's own region (decision 43: an add-on's own drawing stays as Blender draws it):
- Blender's region shut: the panel polls true, it is not read whole, so Blender draws it.
- Blender's region open (wide): the panel polls false, the category reads empty, so the native
  sidebar takes the place back and Blender's region shuts.
Each answer undid the other. The decision now holds while the category stays the same.

The add-on here does what that add-on's panel does: its 3D sidebar panel polls true only while the
sidebar region is 1 px or less, and draws a popover (not read whole yet)."""

import collections
import time

import workspace_steps as steps

MODULE = "sharit_bench_sidebar_feedback"
CATEGORY = "Bench Feedback"
SOURCE = '''bl_info = {"name": "Bench Sidebar Feedback", "blender": (4, 2, 0), "category": "3D View"}
import bpy


class SHARIT_BENCH_PT_feedback(bpy.types.Panel):
    bl_label = "Bench Feedback Panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = %r

    @classmethod
    def poll(cls, context):
        # As that add-on's panel: only while its own drawing is not "visible", that is
        # while the sidebar region is shut (1 px wide).
        region = next((r for r in context.area.regions if r.type == 'UI'), None) if context.area else None
        return region is not None and region.width <= 1

    def draw(self, context):
        self.layout.popover("VIEW3D_PT_shading")


def register():
    bpy.utils.register_class(SHARIT_BENCH_PT_feedback)


def unregister():
    bpy.utils.unregister_class(SHARIT_BENCH_PT_feedback)
''' % CATEGORY

INSTALL = '''import os, addon_utils
_d = bpy.utils.user_resource('SCRIPTS', path="addons", create=True)
with open(os.path.join(_d, %r + ".py"), "w") as _f:
    _f.write(%r)
addon_utils.modules_refresh()
bpy.ops.preferences.addon_enable(module=%r)
result = %r in bpy.context.preferences.addons
''' % (MODULE, SOURCE, MODULE, MODULE)

REMOVE = '''import os, addon_utils
if %r in bpy.context.preferences.addons:
    bpy.ops.preferences.addon_disable(module=%r)
_p = os.path.join(bpy.utils.user_resource('SCRIPTS', path="addons"), %r + ".py")
if os.path.exists(_p):
    os.remove(_p)
addon_utils.modules_refresh()
result = %r in bpy.context.preferences.addons
''' % (MODULE, MODULE, MODULE, MODULE)

UI_WIDTH = ("_a = max([a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D'],\n"
            "         key=lambda a: a.width * a.height)\n"
            "result = [r.width for r in _a.regions if r.type == 'UI'][0]")


ADDON_NAME = "Bench Sidebar Feedback"


def _pick_for_blenders_sidebar(b):
    """The add-on's category, as a person picks it (interface, 12-20): the Add-ons list (the
    toolbar's Add-ons since 12-21), the add-on's row, its panel's "Show in Blender's Sidebar"."""
    import test_sidebar_addons_list as al
    al.open_addons(b)
    row = lambda: al._side(b, text=ADDON_NAME, cls=al.PANEL)
    b.wait_until(row, timeout=6.0, what="the add-on's row in the Add-ons list")
    b.tap(row()[0], settle=0.6)
    button = b.wait_for(timeout=6.0, ident="addons.show_in_blenders_sidebar")
    b.tap(button, settle=0.6)


def _native_sidebar_shown(b):
    return any(v.visible for v in b.find(ident="view3d-sidebar", shown=False))


def test_an_add_ons_panel_polling_on_the_sidebars_width_leaves_touch_still(b):
    b.reset()
    steps.switch_workspace(b, "Layout")
    assert b.py(INSTALL) is True
    try:
        _pick_for_blenders_sidebar(b)
        time.sleep(1.0)  # (The pick settles: Blender's region or the native panel, once.)
        widths, shown = collections.Counter(), collections.Counter()
        end = time.time() + 3.0
        while time.time() < end:
            widths[b.py(UI_WIDTH)] += 1
            shown[_native_sidebar_shown(b)] += 1
            time.sleep(0.05)
        assert len(widths) == 1 and len(shown) == 1, \
            "Touch opened and shut by itself: Blender's sidebar region %r px wide, the native " \
            "sidebar shown %r (times seen)" % (dict(widths), dict(shown))
    finally:
        b.py(REMOVE)


def test_the_sidebars_add_ons_list_is_never_handed_to_blenders_region(b):
    """With the add-on's category held for Blender's region (above), the toolbar's Add-ons shows
    the list natively in its own pane (-=S=- interface, 12-21, with editors: its own pane since
    U6, no longer the sidebar's place), the add-on's row in it, and Blender's region holds still
    at one width: the list is never Blender-drawn, and showing it moves nothing."""
    import test_sidebar_addons_list as al
    b.reset()
    steps.switch_workspace(b, "Layout")
    assert b.py(INSTALL) is True
    try:
        _pick_for_blenders_sidebar(b)
        time.sleep(1.0)
        al.open_addons(b)
        time.sleep(1.0)
        widths = collections.Counter()
        end = time.time() + 2.0
        while time.time() < end:
            widths[b.py(UI_WIDTH)] += 1
            time.sleep(0.05)
        assert len(widths) == 1, "Blender's sidebar region moved under the Add-ons pane: %r px" % (
            dict(widths),)
        assert steps.pane_shown(b, steps.ADDONS), "the Add-ons pane does not show"
        assert al._side(b, text=ADDON_NAME, cls=al.PANEL), "the add-on's row is not in the pane"
    finally:
        b.py(REMOVE)
