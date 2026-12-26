# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-25, tester report T1, A12) Keyboard shortcuts go on working after typing in a
native field and a tap or a mouse click on another of -=S=-'s own controls. A tap in the 3D view
ended the typing (`test_typing_gives_the_keyboard_back`); one on an Outliner row, a tool or a
Properties tab did not: the next X or Z was typed into the field.

After each tap elsewhere: the keyboard is Blender's view's, a Z and an X then typed are not in the
field, and what was typed before the tap is kept and shows in the field.

Typing goes on where the touch belongs to the field's own popover, menu, list, picker or sheet.
(The on-screen keyboard has a window of its own; the bench, with a hardware keyboard, has none.)"""

import time

import test_channel_search as search
import test_core as core
import test_drawer_headers_anim as anim
import test_keys_after_a_click_off as keys
import test_material as material
import test_modifiers as tm
import test_outliner as ol
import test_tool_column_full_height as column
import test_typing_gives_the_keyboard_back as native

MODIFIER = "result = bpy.data.objects['Cube'].modifiers[0].name"
ASSETS = ("result = [a.spaces.active.params.filter_search for a in "
          "bpy.context.window_manager.windows[0].screen.areas if a.ui_type == 'ASSETS'][0]")


def _outliner_row(b):
    # (The search also shows the object's mesh, of the same name, in the row under it.)
    row = min(b.find(text="Cube", cls="SHOutlinerRowView"), key=lambda v: v.frame[1])
    return b.one(text="Cube", cls="UILabel", inside=row)


def _tool(b):
    return [v for v in column._tool_buttons(b) if v.get("id") == "builtin.cursor"][0]


def _tab(b):
    return b.one(text="Object", cls="SKTabButton")


def _asset_search(b):
    anim._layout_with(b, "Asset Browser", "ASSETS")
    b.tap(search._field(b, "drawer.bar"), settle=0.6)


def _shows_query(b):
    return "".join(v.get("t") or "" for v in b.find(ident="SHARiTOutlinerSearchField"))


def _shows_modifier(b):
    box = tm.need(b, text="Modifier Name", cls="SKTextField")
    return b.one(cls="SKKitTextField", inside=box).get("t")


def _shows_asset_search(b):
    return search._field(b, "drawer.bar").get("t")


def _close_what_opened(b):
    if keys._open(b) == keys.ALERT:
        core._header_step(b, "dialog:cancel")
        time.sleep(1.0)
    elif keys._open(b):
        b.key("ESC", settle=0.6)


def _ends_the_typing(b, open_field, text, kept, elsewhere, shows=None):
    bad = []
    for how in ("a finger's tap", "a mouse's click"):
        b.reset("TOUCH")
        b.tap(b.view3d_point(0.3, 0.75), settle=0.4)
        open_field(b)
        during = keys._holder(b)
        assert during[1] and during != native.BLENDERS, "no field has the keyboard: %r" % (during,)
        b.key("A", cmd=True)
        b.type_keys(text, settle=0.8)
        assert keys._holder(b) == during, "the typing ended before the tap"
        (b.tap if how == "a finger's tap" else b.mouse_click)(elsewhere(b), settle=0.8)
        after = keys._holder(b)
        print("KEYS", how, "typing", during, "after", after)
        if after != native.BLENDERS:
            bad.append("after %s the keyboard is still %r" % (how, after))
        for key in ("z", "x"):
            b.key(key, settle=0.8)
            print("KEYS", key, "opened", keys._open(b))
            _close_what_opened(b)
            got = [f(b) for f in (kept, shows) if f]
            if got != [text] * len(got):
                bad.append("after %s and %s: kept and shown %r, not %r" % (how, key, got, text))
    assert not bad, "; ".join(bad)


def _modifier(b):
    return b.py(MODIFIER)


def test_the_outliners_search_then_a_row(b):
    """The tester's own steps, as we read them: the mesh found and picked in the Outliner, then
    a shortcut."""
    _ends_the_typing(b, native._outliner_search, "Cub", _shows_query, _outliner_row)


def test_the_outliners_search_then_a_tool(b):
    _ends_the_typing(b, native._outliner_search, "Cub", _shows_query, _tool)


def test_a_modifiers_name_then_a_tool(b):
    _ends_the_typing(b, native._modifier_name, "Zzq", _modifier, _tool, _shows_modifier)


def test_a_modifiers_name_then_a_properties_tab(b):
    """A guard: the change of page takes the field away, which ended the typing before too."""
    _ends_the_typing(b, native._modifier_name, "Zzq", _modifier, _tab)


def test_the_asset_search_then_a_tool(b):
    _ends_the_typing(b, _asset_search, "Cub", lambda b: b.py(ASSETS), _tool, _shows_asset_search)


def test_the_outliners_name_then_a_row(b):
    """Its own watcher ends it (A40)."""
    def other(b):
        return b.one(text="Sphere", cls="UILabel", inside=ol._row(b, "Sphere"))
    _ends_the_typing(b, native._outliner_name, "Zzq",
                     lambda b: "Zzq" if b.py("result = 'Zzq' in bpy.data.objects") else "", other)


def _goes_on(b, touch):
    """`touch` leaves the keyboard where it is, and a letter then typed is not Blender's."""
    during = keys._holder(b)
    assert during[1] and during != native.BLENDERS, "nothing has the keyboard: %r" % (during,)
    touch(b)
    time.sleep(0.6)
    after = keys._holder(b)
    assert after == during, "the touch ended the typing: %r, was %r" % (after, during)
    took = b.type_keys("1")
    assert not any(took), "Blender took a key meant for the field: %r" % (took,)


def _drag_in(cls=None, ident=None):
    """A finger's short drag that begins and ends in that view: it picks nothing there."""
    def drag(b):
        x, y, w, h = b.first(**({"cls": cls} if cls else {"ident": ident})).frame
        b.drag((x + w * 0.5, y + h * 0.8), (x + w * 0.5, y + h * 0.8 - 30.0), ms=300)
    return drag


def test_a_tap_in_the_field_itself_keeps_the_typing(b):
    b.reset("TOUCH")
    native._modifier_name(b)
    _goes_on(b, lambda b: b.tap(tm.need(b, text="Modifier Name", cls="SKTextField")))


def test_a_touch_in_the_add_menu_keeps_its_search(b):
    b.reset("TOUCH")
    native._add_menus_search(b)
    _goes_on(b, _drag_in(cls="SKPopoverContainer"))


def test_a_touch_in_the_menu_search_list_keeps_its_field(b):
    b.reset("TOUCH")
    b.tap(b.view3d_point(0.3, 0.75), settle=0.4)
    b.key("F3", settle=0.8)
    b.wait_for(cls="SHSearchListView", timeout=5.0)
    _goes_on(b, _drag_in(cls="SHSearchListView"))
    b.key("ESC", settle=0.6)


def test_a_tap_in_the_color_picker_keeps_hex(b):
    b.reset("TOUCH")
    b.tap(material._material_tab(b))
    b.tap(b.wait_for(text="Base Color", cls="SKColorSwatch"))
    b.wait_still(b.wait_for(cls="SKColorPicker"))
    if not b.find(cls="UITextField", inside=b.one(cls="SKColorPicker")):
        b.tap(b.first(text="Hex", inside=b.one(cls="SKColorPicker")), settle=0.8)
    b.tap(b.wait_for(cls="UITextField", inside=b.one(cls="SKColorPicker")), settle=0.6)

    # The mode that is already chosen: a touch in the picker that changes nothing there.
    _goes_on(b, lambda b: b.tap(b.first(text="Hex", inside=b.one(cls="SKColorPicker"))))
    assert b.find(cls="SKColorPicker"), "the picker closed"


def test_the_number_pads_keys_go_on(b):
    b.reset("TOUCH")
    native._number(b)
    during = keys._holder(b)
    for name in ("7", "5"):
        b.tap(b.one(text=name, cls="SKPadKey", inside=b.one(cls="SKNumberPad")), settle=0.3)
        assert keys._holder(b) == during, "the pad's %s: %r, was %r" % (
            name, keys._holder(b), during)
    b.tap(b.view3d_point(0.3, 0.75), settle=0.8)
    z = b.py("result = round(bpy.data.objects['Cube'].location[2], 3)")
    assert z == 75.0, "7 and 5 on the pad gave %r" % z


def test_a_touch_in_the_file_sheet_keeps_the_name(b):
    b.reset("TOUCH")
    b.py("bpy.ops.wm.save_as_mainfile('INVOKE_DEFAULT')")
    try:
        name = b.wait_for(ident="files.name", timeout=8.0)
        b.wait_still(name)
        time.sleep(0.6)
        b.tap(b.one(ident="files.name"), settle=0.8)
        x, y, w, _h = b.one(ident="files.name").frame
        _goes_on(b, lambda b: b.tap((x + w * 0.5, y - 14.0)))
    finally:
        b._reset_file_selector()
