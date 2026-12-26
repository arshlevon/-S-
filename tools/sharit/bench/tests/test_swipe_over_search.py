# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""A finger that swipes a bar over its search field does not begin typing in it (A79).

Found by the landing of 12-24: after a test that scrolls the drawer's bar, Ctrl and the Pencil's
squeeze opened no menu. The swipe had crossed the Asset Browser's Search, the cursor stood in it,
and the field kept the hardware keyboard: no key reached Blender, in the next file either, until a
tap elsewhere. A tap on the field is what begins typing; and a field that goes out of sight (its
drawer closed, another workspace, another file) gives the keyboard back."""

import time

import test_brushes as brushes
import test_channel_search as channels
import test_drawer_headers as headers
import test_drawer_headers_anim as anim
import test_drawer_tabs_add as add
import test_input_table as table
import test_keys_after_a_click_off as keyboard
import test_material as material
import test_outliner as outliner
import test_search
import prefs_steps as prefs
import workspace_steps as steps

FIELD = "SHHeaderSearchField"
# A slow drag, a quick swipe, and one between: (ms, rest at its end).
SWIPES = ((700, 250), (150, 0), (350, 0))
EDITING = "UIStandardTextCursorView"  # (The cursor of a field that is typed in.)


def _keys_reach_blender(b):
    """Ctrl alone, pressed and let go: whether Blender took it."""
    usage, bit = b.MODIFIERS["ctrl"]
    down = b._keyboard(["down %d %d - -" % (usage, bit)])
    b._keyboard(["up %d 0 - -" % usage])
    return down[0]


def _key_arrives(b, what, text):
    """Z typed: Blender has it (kept from doing anything there) and the field has not."""
    before = text()
    table._record(b)
    b.py("bpy.app.driver_namespace['sharit_events_keep'] = ['Z']", window=False)
    try:
        table._clear(b)
        b.key("z")
        got = table._events(b)
    finally:
        b.py("bpy.app.driver_namespace['sharit_events_keep'] = []", window=False)
    assert "Z/PRESS" in table._kinds(got), "%s: Z did not reach Blender: %r" % (what, got)
    now = text()
    assert now == before, "%s: %r landed in the search" % (what, now)


def _scrolled(b, at):
    """How far the row `at` is scrolled and how much of it is hidden (None: no row named)."""
    if at is None:
        return None
    row = b.first(**at)
    return round(row["scroll"][0]), round(row["scroll"][2] - row.frame[2])


def _swipes(b, what, field, text, at=None):
    """Each swipe, to the left and to the right, begun on the field: it is not typed in."""
    assert _keys_reach_blender(b), "%s: the keys did not reach Blender before a swipe" % what
    for ms, rest in SWIPES:
        for by in (-90.0, 90.0):
            if at is not None:
                _bring_in_sight(b, at)
            v = field()
            x, y, w, h = v.visible
            # (From where the swipe has the field under it all the way, as far as it goes.)
            p = (x + w * (0.8 if by < 0 else 0.2), y + h / 2.0)
            before = _scrolled(b, at)
            b.drag(p, (p[0] + by, p[1]), ms=ms, end_hold_ms=rest, settle=0.4)
            ok = _keys_reach_blender(b)
            print("SWIPE", what, ms, "ms", by, "keys reach Blender", ok, "the row", before,
                  "to", _scrolled(b, at))
            if by < 0 and before and before[1] - before[0] >= 15:
                assert _scrolled(b, at)[0] - before[0] >= 10, "%s: the row did not scroll" % what
            assert ok, "%s: a swipe of %d ms over the search took the keyboard" % (what, ms)
            assert not b.find(cls=EDITING), "%s: the cursor stands in the search" % what
    _key_arrives(b, what, text)


BAR_ROW = dict(cls="SHPaneBarScrollView")


def _bar_field(b):
    return lambda: b.one(cls=FIELD, inside=b.one(ident=anim.BAR))


def _bring_in_sight(b, row=BAR_ROW):
    """The row scrolled, as a person does it, until its search field is whole."""
    for _ in range(20):
        lane = b.first(**row).visible
        found = b.find(cls=FIELD, inside=b.first(**row), shown=False)
        if found and found[0].reachable and found[0].shown_fully:
            return
        x = found[0].frame[0] if found else 1e4
        by = 80.0 if x < lane[0] else -80.0
        at, y = lane[0] + lane[2] * 0.5, lane[1] + lane[3] / 2.0
        b.drag((at, y), (at + by, y), ms=600, end_hold_ms=250, settle=0.3)
    raise AssertionError("the search field did not come into sight")


def _assets(b, workspace="UV Editing"):
    """The drawer of `workspace` with the Asset Browser, its search in sight."""
    add._start(b, workspace)
    add._add(b, "Asset Browser")
    b.wait_for(cls=FIELD, inside=b.one(ident=anim.BAR), shown=False, timeout=6.0)
    time.sleep(0.5)
    _bring_in_sight(b)


ASSET_TEXT = ("_a = [a for a in bpy.context.window.screen.areas if a.ui_type == 'ASSETS'][0]\n"
              "result = _a.spaces.active.params.filter_search")


def _typing(b, field):
    """The field tapped and typed in: the tap begins typing, as before."""
    b.tap(field(), settle=0.6)
    assert not _keys_reach_blender(b), "a tap on the search does not begin typing"
    test_search.keys(b, "cu")
    b.wait_until(lambda: b.py(ASSET_TEXT) == "cu", timeout=5.0, what="the search typed")


def _back(b, what):
    b.wait_until(lambda: _keys_reach_blender(b), timeout=4.0,
                 what="%s: the keys back with Blender" % what)


def test_a_swipe_over_the_asset_browsers_search_types_nothing(b):
    _assets(b)
    _swipes(b, "Asset Browser", _bar_field(b), lambda: b.py(ASSET_TEXT), BAR_ROW)


def test_a_swipe_over_the_channel_search_types_nothing(b):
    """The Dope Sheet's, the Graph Editor's and the NLA's, in the drawer's bar."""
    for name, kind in (("Dope Sheet", "DOPESHEET"), ("Graph Editor", "FCURVES"),
                       ("Nonlinear Animation", "NLA_EDITOR")):
        if kind == "DOPESHEET":
            b.reset()
            steps.switch_workspace(b, "Animation")
            headers._pick_for_drawer(b, name)
        else:
            anim._layout_with(b, name, kind)
        b.py(channels.KEYS)
        anim._native(b, name)
        b.wait_for(cls=FIELD, inside=b.one(ident=anim.BAR), shown=False, timeout=6.0)
        time.sleep(0.5)
        _bring_in_sight(b)
        _swipes(b, name, _bar_field(b), lambda: b.py(channels.FILTER % kind)[0], BAR_ROW)


def test_the_file_browsers_bar_has_no_field_to_swipe(b):
    """In Touch the drawer's File Browser is iPadOS's own: no Folder or Search of the header's (in
    Folder the end of typing changes the folder). A bar that gets them back is swiped here."""
    anim._layout_with(b, "File Browser", "FILES")
    time.sleep(1.5)
    found = b.find(cls=FIELD, shown=False)
    print("FILE BROWSER", found, [v.text for v in b.find(inside=b.one(ident=anim.BAR))])
    assert not found, found


def test_a_swipe_over_the_full_screen_editors_search_types_nothing(b):
    """Fill Screen: the Graph Editor's search is in the top row; in a narrow window too."""
    try:
        for size in (None, (834, 1000)):
            if size:
                b.size_window(*size)
            anim._layout_with(b, "Graph Editor", "FCURVES")
            b.py(channels.KEYS)
            b.tap(b.one(ident=channels.FILL))
            b.wait_for(ident=channels.MAIN_BAR)
            time.sleep(0.9)
            _swipes(b, "Graph Editor full screen, %r" % (size,), lambda: b.one(cls=FIELD),
                    lambda: b.py(channels.FILTER % "FCURVES")[0], dict(cls="SHHeaderScrollView"))
    finally:
        b.size_window(1376, 1032)


def _held_by_a_field(b, what, field, ways):
    """Swipes begun on `field`, where the keyboard is not Blender's anyway (a popover)."""
    taken = []
    for ms, rest in SWIPES:
        for dx, dy in ways:
            c = field().center
            b.drag(c, (c[0] + dx, c[1] + dy), ms=ms, end_hold_ms=rest, settle=0.4)
            held = keyboard._holder(b)
            print("SWIPE", what, ms, "ms", (dx, dy), "held by", held)
            if held[1] and "Field" in held[1]:
                taken.append((ms, dx, dy, held))
                return taken
    return taken


def test_a_swipe_over_the_color_pickers_hex_types_nothing(b):
    b.tap(material._material_tab(b))
    b.tap(b.wait_for(text="Base Color", cls="SKColorSwatch"))
    b.wait_still(b.wait_for(cls="SKColorPicker"))
    if not b.find(cls="UITextField", inside=b.one(cls="SKColorPicker")):
        b.tap(b.first(text="Hex", inside=b.one(cls="SKColorPicker")), settle=0.8)
    taken = _held_by_a_field(b, "Hex", lambda: b.one(cls="UITextField",
                                                     inside=b.one(cls="SKColorPicker")),
                             ((-80.0, 0.0), (0.0, -60.0), (0.0, 60.0)))
    assert not taken, taken


def test_a_swipe_over_a_lists_filter_types_nothing(b):
    b.tap(material._material_tab(b))
    b.tap(b.wait_for(text="Filter Options"), settle=0.8)
    taken = _held_by_a_field(b, "list filter", lambda: b.one(cls="UISearchTextField"),
                             ((-80.0, 0.0), (0.0, -60.0), (0.0, 60.0)))
    assert not taken, taken


def test_a_swipe_over_the_brushes_search_types_nothing(b):
    shelf = brushes._shelf(b)
    tiles = len(b.find(cls="SKPreviewTile", inside=shelf))
    _swipes(b, "Brushes", lambda: b.one(cls="UISearchTextField",
                                        inside=b.one(cls="SHAssetShelfView")),
            lambda: "" if len(b.find(cls="SKPreviewTile")) == tiles else "something")


def test_a_swipe_over_the_preferences_search_types_nothing(b):
    b.py("bpy.context.window_manager.addon_search = ''\nresult = 1")
    prefs.open_native(b)
    try:
        prefs.show_section(b, "Add-ons")
        time.sleep(1.0)
        _swipes(b, "Preferences, Add-ons",
                lambda: b.first(cls="SKTextField", inside=b.one(ident=prefs.DETAIL)),
                lambda: b.py("result = bpy.context.window_manager.addon_search"))
    finally:
        prefs.close_native(b)


OUTLINER_FIELD = "SHARiTOutlinerSearchField"


def _outliner_search(b):
    """The Outliner's search open with a word typed and entered: its field stays in the header."""
    outliner._open(b)
    b.tap(b.one(ident="SHARiTOutlinerSearch"), settle=0.6)
    test_search.keys(b, "Cube")


def _outliner_text(b):
    return b.one(ident=OUTLINER_FIELD).get("t")


def test_a_swipe_over_the_outliners_search_types_nothing(b):
    _outliner_search(b)
    b.key("RETURN", settle=0.6)
    print("OUTLINER after Return", keyboard._holder(b))
    if not _keys_reach_blender(b):
        b.tap(table._free_point(b), settle=0.6)
    _back(b, "the Outliner's search entered")
    _swipes(b, "Outliner", lambda: b.one(ident=OUTLINER_FIELD), lambda: _outliner_text(b))


def test_closing_the_outliner_gives_the_keyboard_back(b):
    _outliner_search(b)
    assert not _keys_reach_blender(b), "the Outliner's search is not typed in"
    b.tap(b.one(text="Outliner", cls="SKToggleButton"), settle=1.0)
    b.wait_gone(ident=OUTLINER_FIELD)
    _back(b, "the Outliner closed")


def test_a_tap_types_and_closing_the_drawer_gives_the_keyboard_back(b):
    _assets(b)
    _typing(b, _bar_field(b))
    steps.toggle(b, "Drawer")
    b.wait_gone(ident=anim.BAR)
    _back(b, "the drawer closed by its button")


def test_another_workspace_gives_the_keyboard_back(b):
    """The other workspace's drawer shows an Asset Browser too: the same bar, another editor."""
    _assets(b, "Layout")
    steps.switch_workspace(b, "UV Editing")  # (No reset: Layout keeps its own.)
    if b.one(text="Drawer", cls="SKToggleButton").get("v") != "1":
        steps.toggle(b, "Drawer")
    b.wait_for(ident=anim.BAR, timeout=8.0)
    add._add(b, "Asset Browser")
    time.sleep(0.8)
    _bring_in_sight(b)
    _typing(b, _bar_field(b))
    b.py("bpy.context.window.workspace = bpy.data.workspaces['Layout']")
    time.sleep(1.0)
    _back(b, "another workspace")
    assert not b.py(ASSET_TEXT), "the text went to the other workspace's Asset Browser"


def test_another_file_gives_the_keyboard_back(b):
    _assets(b)
    _typing(b, _bar_field(b))
    b.py("bpy.ops.wm.read_homefile(use_factory_startup=True)", timeout=60.0, window=False)
    time.sleep(1.5)
    _back(b, "another file")
