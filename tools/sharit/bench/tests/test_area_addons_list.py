# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The Add-ons list in the other editors (-=S=- interface, 12-20, the user's top priority, its
second patch): a main editor full screen (here the Image Editor) has its Add-ons live while an
add-on has panels in its sidebar (since 12-21 the toolbar's Add-ons, its pane in the dock's
column; until then a row of the Editors list, in a popover): one row per add-on, by the panel
class's module, closed until tapped, its panels native when open.

As in the 3D view (`test_sidebar_addons_list.py`); the drawer's editor has it from its bar's
Sidebar button, in a popover (editors, 12-18: Blender's own sidebar is never offered there).

The add-on is the test's own: two Image Editor sidebar panels in two categories."""

import time

import test_channel_search as search
import test_drawer_regions as dr
import test_editors_native_chrome as chrome
import test_main_editor_sidebars as mes
import workspace_steps as steps

MODULE = "sharit_test_area_addons"
NAME = "SHARiT Test Area Add-ons"
ADDON_SOURCE = '''
bl_info = {"name": %r, "blender": (5, 0, 0), "category": "Image"}
import bpy


class IMAGE_PT_sharit_area_one(bpy.types.Panel):
    bl_space_type = 'IMAGE_EDITOR'
    bl_region_type = 'UI'
    bl_category = "SHARiT Area One"
    bl_label = "SHARiT Area Panel One"

    def draw(self, context):
        self.layout.prop(context.scene, "frame_start")


class IMAGE_PT_sharit_area_two(bpy.types.Panel):
    bl_space_type = 'IMAGE_EDITOR'
    bl_region_type = 'UI'
    bl_category = "SHARiT Area Two"
    bl_label = "SHARiT Area Panel Two"

    def draw(self, context):
        self.layout.prop(context.scene, "frame_end")


def register():
    bpy.utils.register_class(IMAGE_PT_sharit_area_one)
    bpy.utils.register_class(IMAGE_PT_sharit_area_two)


def unregister():
    bpy.utils.unregister_class(IMAGE_PT_sharit_area_two)
    bpy.utils.unregister_class(IMAGE_PT_sharit_area_one)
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
HEADER = "SKSectionHeader"


def _image_editor_full_screen(b):
    b.reset()
    dr._drawer(b, "IMAGE_EDITOR")
    b.py(mes.SETUP["IMAGE_EDITOR"])
    time.sleep(1.0)
    b.tap(b.wait_for(ident=search.FILL))
    b.wait_for(ident=search.MAIN_BAR)


def _leave(b):
    if steps.pane_shown(b, steps.ADDONS):
        steps.close_pane(b, steps.ADDONS)
    if b.native_popup_contents():
        b.tap((40, 200))
        b.wait_until(lambda: not b.native_popup_contents(), timeout=5.0,
                     what="the popover closed")
    b.tap(b.wait_for(ident=search.MAIN_EXIT))
    b.wait_for(ident=search.headers.BAR)


def _popover(b):
    """The Add-ons list's place: the toolbar's Add-ons pane (12-21), else the drawer bar's
    popover."""
    panes = [v for v in b.find(ident=steps.ADDONS_PANE) if v.visible[2] > 0]
    if panes:
        return panes[0]
    return [v for v in b.views(refresh=False) if v.cls in b.POPUP_CLASSES][-1]


def _headers(b):
    return [v for v in b.find(cls=HEADER, inside=_popover(b), shown=False) if v.text]


def test_add_ons_is_under_sidebar_in_another_editor_and_its_row_opens_its_panels(b):
    """The Image Editor full screen with the test's add-on: the toolbar's Add-ons is live;
    tapped, its pane holds one closed row, the add-on's name; a tap opens it with both panels
    (two categories) native; a second tap closes it."""
    assert b.py(ENABLE) is True, "the test's add-on is not enabled"
    try:
        _image_editor_full_screen(b)
        try:
            # (-=S=- interface, 12-21, U6: the toolbar's Add-ons, live here; its pane.)
            assert steps.pane_live(b, steps.NPANEL) and steps.pane_live(b, steps.ADDONS)
            chrome._blenders_own(b, "Add-ons")
            b.wait_until(lambda: steps.pane_contents(b, steps.ADDONS)[0], timeout=6.0,
                         what="the Add-ons list in its pane")
            rows = [h for h in _headers(b) if h.text == NAME]
            assert len(rows) == 1, [h.text for h in _headers(b)]
            names = {h.text for h in _headers(b)}
            assert "SHARiT Area Panel One" not in names, "the row is open before a tap"
            b.tap(rows[0], settle=0.6)
            b.wait_until(lambda: {"SHARiT Area Panel One", "SHARiT Area Panel Two"} <=
                         {h.text for h in _headers(b)}, timeout=6.0,
                         what="both panels under the open row (%r)" % (
                             [h.text for h in _headers(b)],))
            b.tap([h for h in _headers(b) if h.text == NAME][0], settle=0.6)
            b.wait_until(lambda: "SHARiT Area Panel One" not in {h.text for h in _headers(b)},
                         timeout=6.0, what="the row closed by a second tap")
            assert not chrome._region_shown(b, "IMAGE_EDITOR", "UI"), \
                "Blender's own sidebar opened"
        finally:
            _leave(b)
    finally:
        b.py(REMOVE)


def test_the_drawers_sidebar_button_offers_the_add_ons_list(b):
    """The drawer's Image Editor with the test's add-on: the bar's Sidebar button offers
    Sidebar and Add-ons (a menu, as the editor has both); Add-ons opens the list in the popover,
    the add-on's row opens on a tap with both panels native."""
    import test_pane_bar as pb
    assert b.py(ENABLE) is True, "the test's add-on is not enabled"
    try:
        b.reset()
        dr._drawer(b, "IMAGE_EDITOR")
        b.py(mes.SETUP["IMAGE_EDITOR"])
        time.sleep(1.0)
        button = b.wait_for(ident=pb.BAR + ".sidebar", timeout=6.0)
        b.tap(button, settle=0.8)
        rows = b.wait_until(lambda: [v for v in b.find(cls="SKOverlayRowCell") if v.visible[2] > 0],
                            timeout=5.0, what="the Sidebar button's menu")
        rows = sorted(rows, key=lambda v: v.frame[1])
        names = [v.text for v in rows]
        # (Its two rows, Sidebar then Add-ons, under the menu's title.)
        assert names[-2:] == ["Sidebar", "Add-ons"], names
        b.tap(next(v for v in rows if v.text == "Add-ons"), settle=0.8)
        b.wait_until(lambda: [p for p in b.native_popup_contents() if not p["empty"]],
                     timeout=6.0, what="the Add-ons list in its popover")
        row = [h for h in _headers(b) if h.text == NAME]
        assert len(row) == 1, [h.text for h in _headers(b)]
        b.tap(row[0], settle=0.6)
        b.wait_until(lambda: {"SHARiT Area Panel One", "SHARiT Area Panel Two"} <=
                     {h.text for h in _headers(b)}, timeout=6.0,
                     what="both panels under the open row (%r)" % ([h.text for h in _headers(b)],))
        assert not chrome._region_shown(b, "IMAGE_EDITOR", "UI"), "Blender's own sidebar opened"
        b.tap((40, 200))
        b.wait_until(lambda: not b.native_popup_contents(), timeout=5.0, what="the popover closed")
    finally:
        b.py(REMOVE)


POLL_FALSE_MODULE = "sharit_test_area_addons_hidden"
POLL_FALSE_SOURCE = '''
bl_info = {"name": "SHARiT Test Area Add-ons Hidden", "blender": (5, 0, 0), "category": "Animation"}
import bpy


class DOPESHEET_PT_sharit_hidden(bpy.types.Panel):
    bl_space_type = 'DOPESHEET_EDITOR'
    bl_region_type = 'UI'
    bl_category = "SHARiT Hidden"
    bl_label = "SHARiT Hidden Panel"

    @classmethod
    def poll(cls, context):
        return False

    def draw(self, context):
        self.layout.prop(context.scene, "frame_start")


def register():
    bpy.utils.register_class(DOPESHEET_PT_sharit_hidden)


def unregister():
    bpy.utils.unregister_class(DOPESHEET_PT_sharit_hidden)
'''
POLL_FALSE_ENABLE = ("import addon_utils, os\n"
                     "_d = bpy.utils.user_resource('SCRIPTS', path='addons', create=True)\n"
                     "open(os.path.join(_d, %r), 'w').write(%r)\n"
                     "addon_utils.modules_refresh()\n"
                     "addon_utils.enable(%r, default_set=True)\n"
                     "result = %r in {a.module for a in bpy.context.preferences.addons}\n"
                     % (POLL_FALSE_MODULE + ".py", POLL_FALSE_SOURCE, POLL_FALSE_MODULE,
                        POLL_FALSE_MODULE))
POLL_FALSE_REMOVE = ("import addon_utils, os\n"
                     "addon_utils.disable(%r, default_set=True)\n"
                     "_p = os.path.join(bpy.utils.user_resource('SCRIPTS', path='addons'), %r)\n"
                     "if os.path.exists(_p):\n    os.remove(_p)\n"
                     "result = 1\n" % (POLL_FALSE_MODULE, POLL_FALSE_MODULE + ".py"))


def test_an_add_on_whose_panels_do_not_show_here_brings_no_add_ons_entry(b):
    """An add-on whose only sidebar panel polls false in the Timeline (as glTF's and Pose
    Library's do in the Dope Sheet): the drawer's Timeline keeps no Sidebar button (it has no
    sidebar of its own), and full screen the toolbar's Add-ons is dimmed: nothing would
    show."""
    import test_pane_bar as pb
    assert b.py(POLL_FALSE_ENABLE) is True, "the test's add-on is not enabled"
    try:
        b.reset()
        dr._drawer(b, "TIMELINE")
        time.sleep(1.0)
        assert not [v for v in b.find(ident=pb.BAR + ".sidebar") if v.visible[2] > 0], \
            "the Timeline's bar shows a Sidebar button for an add-on whose panel never shows"
        b.tap(b.wait_for(ident=search.FILL))
        b.wait_for(ident=search.MAIN_BAR)
        try:
            # (-=S=- interface, 12-21, U6: the toolbar's Add-ons dimmed: nothing would show.)
            assert not steps.pane_live(b, steps.ADDONS), "the toolbar's Add-ons is live"
        finally:
            b.tap(b.wait_for(ident=search.MAIN_EXIT))
            b.wait_for(ident=search.headers.BAR)
    finally:
        b.py(POLL_FALSE_REMOVE)
