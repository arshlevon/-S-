# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-23, A40) After typing in one of -=S=-'s native fields a tap or a click in the
3D view gives the keyboard back to Blender: the field ends, and the key window is Blender's with
its view holding the keyboard. Typing makes the overlay window the key window; it stayed so, and
half of the fields stayed open as well.

The holder is asked for itself: the bench's keys go to Blender's active window even when no view
holds the keyboard, which a real keyboard's need not do (`test_keys_after_a_click_off`)."""

import time

import prefs_steps as prefs
import sculpt_steps as s
import test_brushes
import test_channel_row_names as names
import test_channel_search as search
import test_core as core
import test_dopesheet_sidebar_drawer as ds
import test_drawer_headers as headers
import test_drawer_headers_anim as anim
import test_keys_after_a_click_off as keys
import test_keyboard
import test_material as material
import test_modifiers as tm
import test_outliner as ol
import test_sculpt_objects_panel as objects
import workspace_steps as steps


BLENDERS = ["GHOSTUIWindow", "GHOST_IOSViewController"]


def _z_acts(b):
    """Z opens its pie in the 3D view, and Esc closes it."""
    b.key("z", settle=0.8)
    opened = keys._open(b)
    b.key("ESC", settle=0.6)
    assert not keys._open(b), "Esc did not close what Z opened: %r" % keys._open(b)
    return opened


def _gives_back(b, open_field, typed=None, kept=None, style="TOUCH", at=(0.3, 0.75)):
    """`typed`: types it. `kept`: reads what became of it, to be `typed`'s "Zzq" or 7."""
    bad = []
    for how in ("a finger's tap", "a mouse's click"):
        b.reset(style)
        # The 3D view touched once: a key goes to the editor last touched, and the tap that closes a
        # popover is the popover's alone (in an app just started Z then had no editor to go to).
        b.tap(b.view3d_point(*at), settle=0.4)
        open_field(b)
        during = keys._holder(b)
        assert during[1] and during[1] != "GHOST_IOSViewController", \
            "nothing was open for typing: %r" % (during,)
        if typed:
            typed(b)
        point = b.view3d_point(*at)
        (b.tap if how == "a finger's tap" else b.mouse_click)(point, settle=0.8)
        after = keys._holder(b)
        print("KEYS", how, "typing", during, "after", after)
        if after != BLENDERS:
            bad.append("after %s the keyboard is %r (it was %r)" % (how, after, during))
            continue
        if kept:
            got = b.py(kept) if isinstance(kept, str) else kept(b)
            if got not in ("Zzq", 7.0):
                bad.append("after %s what was typed is not kept: %r" % (how, got))
        if not _z_acts(b):
            bad.append("after %s Z opened nothing" % how)
    assert not bad, "; ".join(bad)


def _zzq(b):
    b.key("A", cmd=True)
    b.type_keys("Zzq")


def _seven(b):
    pad = b.one(text="Number pad", cls="SKNumberPad")
    b.tap(b.one(text="7", cls="SKPadKey", inside=pad), settle=0.2)


CUBE = "result = [o.name for o in bpy.data.objects if o.type == 'MESH' and o.name in ('Cube', 'Zzq')][0]"
GROUP = ("result = bpy.data.objects['Cube'].animation_data.action.layers[0].strips[0].channelbag("
         "bpy.data.objects['Cube'].animation_data.action_slot).groups[0].name")


def _dope_sheet(b):
    b.py(ds.KEYS)
    steps.switch_workspace(b, "Animation")
    headers._pick_for_drawer(b, "Dope Sheet")
    time.sleep(0.6)


def _outliner_name(b):
    ol._open(b)
    b.double_tap(b.one(text="Cube", cls="UILabel", inside=ol._row(b, "Cube")))
    b.wait_until(lambda: ol._renaming(b), what="the Cube's name open for typing")


def _outliner_search(b):
    ol._open(b)
    b.tap([v for v in b.find(contains="Search") if v.cls in ("UIButton", "SKButton", "SKPointerButton") and
           v.frame[0] > 700][0], settle=0.6)


def _modifier_name(b):
    b.py("bpy.context.object.modifiers.new('', 'BEVEL')")
    tm.open_modifiers_tab(b)
    b.tap(tm.need(b, text="Modifier Name", cls="SKTextField"), settle=0.6)


def _number(b):
    core._open_properties(b)
    # Properties' own, the upper one: the sidebar (N) shows the same field, and `keyboard`'s test of
    # the editor last touched leaves it open.
    b.tap(min(b.find(text="Location Z", cls="SKNumberField"), key=lambda v: v.frame[1]))
    b.wait_for(cls="SKNumberPad")


def _channel_search(b):
    _dope_sheet(b)
    anim._native(b, "Dope Sheet")
    time.sleep(0.5)
    b.tap(search._field(b, headers.BAR), settle=0.6)


def _channel_name(b):
    _dope_sheet(b)
    b.py(ds.SPACE + "_s.ui_mode = 'ACTION'\n_a.tag_redraw()\nresult = 1\n")
    time.sleep(0.8)
    x, y, w, h = b.wait_for(text=names.NAME, cls="UILabel").frame
    b.double_tap((x + min(w, 60.0) * 0.5, y + h * 0.5))
    b.wait_for(ident=names.FIELD)


def _brush_search(b):
    b.tap(b.first(contains="Search", inside=test_brushes._shelf(b)), settle=0.6)


def _objects_name(b):
    objects._open(b)
    b.double_tap(objects._row(b, "Cube"))
    b.wait_for(ident="sculpt.objects.rename")


def _add_menus_search(b):
    b.tap(b.view3d_point(0.3, 0.75), settle=0.3)
    b.py(test_keyboard.ADD_MENU)  # (Begun by a key it has no field: A92.)
    b.tap(b.wait_for(cls="UISearchTextField"), settle=0.5)


def test_the_outliners_name(b):
    _gives_back(b, _outliner_name, _zzq, CUBE)


def test_the_outliners_search(b):
    _gives_back(b, _outliner_search, _zzq, lambda b: ''.join(
        v.get('t') or '' for v in b.find(ident='SHARiTOutlinerSearchField')))


def test_a_modifiers_name(b):
    _gives_back(b, _modifier_name, _zzq, "result = bpy.data.objects['Cube'].modifiers[0].name")


def test_a_number_on_the_pad(b):
    _gives_back(b, _number, _seven, "result = round(bpy.data.objects['Cube'].location[2], 4)")


def test_the_channel_search(b):
    _gives_back(b, _channel_search, _zzq, lambda b: b.py(search.FILTER % 'DOPESHEET')[0])


def test_a_channels_name(b):
    _gives_back(b, _channel_name, _zzq, GROUP)


def test_the_brush_search(b):
    _gives_back(b, _brush_search, _zzq, at=(0.5, 0.92))


def test_a_name_in_the_sculpt_objects_panel(b):
    _gives_back(b, _objects_name, _zzq, CUBE, style=s.SHARIT, at=(0.5, 0.92))


def test_the_add_menus_search(b):
    _gives_back(b, _add_menus_search, _zzq)


def test_esc_cancels_a_channels_name(b):
    b.reset("TOUCH")
    _channel_name(b)
    b.key("A", cmd=True)
    b.type_keys("Zzq")
    b.key("ESC", settle=0.6)
    b.wait_gone(ident=names.FIELD)
    assert b.find(text=names.NAME, cls="UILabel"), "Esc did not keep the channel's old name"
    assert keys._holder(b) == BLENDERS, keys._holder(b)


def test_a_plain_menu_closed_beside_it(b):
    """Nothing typed: a menu takes the keyboard while it shows (interface's point, 12-23)."""
    b.reset("TOUCH")
    b.mouse_click(b.view3d_point(0.3, 0.75), button="RIGHT", settle=0.8)
    assert b.find(cls="SKOverlayRowCell"), "the right click opened no menu"
    b.tap(b.view3d_point(0.15, 0.4), settle=0.8)
    assert not b.find(cls="SKOverlayRowCell"), "a tap beside the menu left it open"
    assert keys._holder(b) == BLENDERS, keys._holder(b)
    b.key("z", settle=0.8)
    assert keys._open(b), "Z opened nothing after the menu closed"
    b.key("ESC", settle=0.5)


def test_a_search_opened_from_a_menu_keeps_the_keyboard(b):
    """The menu lets go of the keyboard and the search it opens takes it: Blender's window must
    not take it in between (interface's point, 12-23)."""
    b.reset("TOUCH")
    b.tap(b.one(text="Menus", cls="SKButton"), settle=0.8)
    for name in ("Edit", "Menu Search..."):
        b.tap(b.one(text=name, cls="SKOverlayRowCell"), settle=0.8)
    b.wait_for(cls="SHSearchListView", timeout=5.0)
    took = b.type_keys("cube")
    assert not any(took), "Blender took keys meant for the search: %r" % took
    typed = [v.text for v in b.views() if v.cls.endswith("TextField") and v.text == "cube"]
    assert typed, "the search field did not get the text"
    b.key("ESC", settle=0.8)
    b.wait_gone(cls="SHSearchListView")
    assert keys._holder(b) == BLENDERS, keys._holder(b)


def test_esc_cancels_a_name_in_the_sculpt_objects_panel(b):
    b.reset(s.SHARIT)
    _objects_name(b)
    # (The row's name has no opacity while the field stands in for it: not in the list of views.)
    assert not b.find(ident="sculpt.objects.row.Cube"), "the row's name shows under the field"
    _zzq(b)
    b.key("ESC", settle=0.6)
    b.wait_gone(ident="sculpt.objects.rename")
    assert b.py(CUBE) == "Cube", "Esc renamed the Cube"
    assert b.find(ident="sculpt.objects.row.Cube"), "the row's name is still hidden"
    assert keys._holder(b) == BLENDERS, keys._holder(b)


def test_return_renames_in_the_sculpt_objects_panel(b):
    b.reset(s.SHARIT)
    _objects_name(b)
    _zzq(b)
    b.key("RETURN", settle=0.6)
    b.wait_until(lambda: b.py(CUBE) == "Zzq", what="Return renaming the Cube")
    assert keys._holder(b) == BLENDERS, keys._holder(b)


def test_the_colour_pickers_hex_field(b):
    def hex_field(b):
        b.tap(material._material_tab(b))
        b.tap(b.wait_for(text="Base Color", cls="SKColorSwatch"))
        picker = b.wait_for(cls="SKColorPicker")
        b.wait_still(picker)
        if not b.find(cls="UITextField", inside=b.one(cls="SKColorPicker")):
            # (The picker keeps its last tab: the second time it opens at Hex.)
            b.tap(b.first(text="Hex", inside=b.one(cls="SKColorPicker")), settle=0.8)
        b.tap(b.wait_for(cls="UITextField", inside=b.one(cls="SKColorPicker")), settle=0.6)
    _gives_back(b, hex_field, at=(0.3, 0.85))


def test_the_preferences_search_then_done(b):
    """The sheet has its own window: the keyboard is back when it closes."""
    b.reset("TOUCH")
    prefs.open_native(b)
    prefs.show_section(b, "Add-ons")
    b.tap(b.first(cls="SKTextField", inside=b.one(ident=prefs.DETAIL)), settle=0.6)
    during = keys._holder(b)
    assert during[1] == "SKKitTextField", "nothing was open for typing: %r" % (during,)
    prefs.close_native(b)
    time.sleep(0.6)
    assert keys._holder(b) == BLENDERS, "(it was %r) %r" % (during, keys._holder(b))
    assert _z_acts(b), "Z opened nothing after Preferences closed"


def test_the_file_name_field_then_cancel(b):
    """The sheet has its own window: the keyboard is back when it closes."""
    b.reset("TOUCH")
    b.py("bpy.ops.wm.save_as_mainfile('INVOKE_DEFAULT')")
    b.wait_still(b.wait_for(ident="files.name", timeout=8.0))
    time.sleep(0.6)  # (UIKit takes no touch while a sheet is still presenting.)
    b.tap(b.one(ident="files.name"), settle=0.8)
    during = keys._holder(b)
    assert during[1] == "SKKitTextField", "nothing was open for typing: %r" % (during,)
    assert b._reset_file_selector(), "no file selector was open"
    assert keys._holder(b) == BLENDERS, "(it was %r) %r" % (during, keys._holder(b))
    assert _z_acts(b), "Z opened nothing after the file sheet closed"
