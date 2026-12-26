# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-24, rules 36 and 36b of notes/ux-1221-toolbar) The Asset Browser's catalogs
show at first, and the bar's Catalogs button hides and restores them.

The user: "The catalog was hidden by default and i had to click a little small arrow to show it, it
should always show. And there doesn't seem to be one in the side bar ... i didn't see on side bar
version", then: "maybe it would be nice to have UI that would collapse and restore it".

Blender has a switch for the region the catalogs are in (manual: Asset Browser > Interface,
"Source List"; `space_data.show_region_toolbar`, View > Source List, T). Its startup file has it off
in Shading's File Browser, and the switch stays with
the editor: the list was gone in the drawer, with Blender's small arrow at the left edge. Now the
list shows unless the bar's button hid it: nothing else does."""

import time

import test_drawer_any_editor as any_editor
import test_drawer_headers_anim as anim
import test_drawer_name_picks as picks

# The catalogs' region in the drawer: [Blender's switch, its width in points].
REGION = """_as = [a for a in bpy.context.window.screen.areas if a.ui_type == 'ASSETS' and a.width > 9]
_a = max(_as, key=lambda a: a.width)
result = [_a.spaces.active.show_region_toolbar,
          [r.width for r in _a.regions if r.type == 'TOOLS'][0] * %f / bpy.context.window.width]
"""
# The assets' own width in the drawer, in points.
GRID = """_as = [a for a in bpy.context.window.screen.areas if a.ui_type == 'ASSETS' and a.width > 9]
_a = max(_as, key=lambda a: a.width)
result = [r.width for r in _a.regions if r.type == 'WINDOW'][0] * %f / bpy.context.window.width
"""
SWITCH_OFF = anim.SPACE % "ASSETS" + "_s.show_region_toolbar = False"
NARROWEST = 180.0  # (Never a sliver: 120 of Blender's units, 180 pt at Touch's scale.)


def _region(b):
    return b.py(REGION % b.one(cls="GHOSTUIWindow", shown=False).frame[2])


def _pick(b, name):
    """From the menu of the bar's name; with several tabs, of the tab showing (rule 37), or of the
    chevron that was before the tabs until then."""
    button = b.find(ident=picks.NAME) or b.find(ident="drawer.bar.pick")
    if not button:
        tabs = b.one(ident="drawer.bar.tabs")
        button = [s for s in b.find(cls="SKSegmentView", inside=tabs) if s.text == tabs.get("v")]
    for text in picks.GROUPS:
        group = [g for g in picks._menu(b, button[0]) if g.text == text]
        assert group, "no %r in the menu" % text
        rows = [r for r in any_editor._open_submenu(b, group[0]) if r.text == name]
        if rows:
            b.tap(rows[0])
            b.wait_gone(cls=picks.MENU_ROW)
            time.sleep(0.8)
            return
        picks.steps.close_list(b)
    raise AssertionError("no %r in the menu" % name)


def _list_shown(b, when):
    b.wait_until(lambda: b.find(text="Catalogs", cls="UITableView"), timeout=6.0,
                 what="%s: the catalog list beside the assets" % when)
    on, width = _region(b)
    assert on and width >= NARROWEST, "%s: Blender's region %r" % (when, (on, width))
    table = b.one(text="Catalogs", cls="UITableView")
    assert table.frame[2] >= NARROWEST, "%s: the list is %r" % (when, table.frame)


def test_the_list_shows_at_the_first_showing_in_shading_and_after_a_switch_away(b):
    """Shading's own File Browser has the switch off in Blender's startup file."""
    picks._drawer_open(b, "Shading")
    _pick(b, "File Browser")
    _pick(b, "Asset Browser")
    _list_shown(b, "Shading, the File Browser turned into the Asset Browser")
    _pick(b, "Shader Editor")
    _pick(b, "Asset Browser")
    _list_shown(b, "Shading, the Asset Browser again")


def test_the_list_shows_after_a_new_file(b):
    picks._drawer_open(b, "Shading")
    b.py("bpy.ops.wm.read_homefile()")
    time.sleep(2.0)
    picks._drawer_open(b, "Shading")
    _pick(b, "File Browser")
    _pick(b, "Asset Browser")
    _list_shown(b, "after a new file")


def _button(b):
    return b.one(ident="drawer.bar.catalogs")


def _list_hidden(b, when, wide):
    b.wait_until(lambda: not b.find(text="Catalogs", cls="UITableView"), timeout=6.0,
                 what="%s: the catalog list gone" % when)
    time.sleep(0.6)
    assert not _region(b)[0], "%s: Blender's region %r" % (when, _region(b))
    grid = b.py(GRID % b.one(cls="GHOSTUIWindow", shown=False).frame[2])
    assert grid > wide + NARROWEST, "%s: the assets have %r pt, had %r" % (when, grid, wide)
    # Blender's own reopen arrow lies at the left edge, grey on whatever is under it: a tap where
    # it was must not bring the list.
    b.tap(_arrow_place(b), settle=1.0)
    assert not b.find(text="Catalogs", cls="UITableView"), "%s: Blender's arrow opened the list" % when
    assert _button(b).get("v") == "hidden", "%s: the button says %r" % (when, _button(b).get("v"))


def _arrow_place(b):
    """Where Blender's arrow showed: 5 pt from the left, about 45 pt under the bar."""
    x, y, w, h = b.one(ident="drawer.bar").frame
    return (5.0, y + h + 45.0)


def test_the_button_hides_the_list_and_restores_it(b):
    anim._layout_with(b, "Asset Browser", "ASSETS")
    _list_shown(b, "Layout")
    wide = b.py(GRID % b.one(cls="GHOSTUIWindow", shown=False).frame[2])
    button = _button(b)
    assert button.text == "Catalogs", button.text
    assert button.get("v") == "shown", "the button says %r" % button.get("v")
    assert min(button.frame[2:]) >= 44.0, "the button is %r" % (button.frame,)
    menus = anim._in_bar(b, text="Menus", cls="SKButton").frame
    assert button.frame[0] < menus[0], "the button is not before the editor's own groups"
    b.tap(button)
    _list_hidden(b, "after a tap", wide)
    # A switch to the Timeline and back: the editor keeps what was chosen.
    _pick(b, "Timeline")
    b.wait_until(lambda: not b.find(ident="drawer.bar.catalogs"), timeout=5.0,
                 what="no Catalogs button for the Timeline")
    _pick(b, "Asset Browser")
    b.wait_for(ident="drawer.bar.catalogs", timeout=6.0)
    _list_hidden(b, "after the Timeline and back", wide)
    b.tap(_button(b))
    _list_shown(b, "after a second tap")


def test_a_file_keeps_a_hidden_list_and_a_new_file_shows_it(b):
    anim._layout_with(b, "Asset Browser", "ASSETS")
    b.tap(_button(b))
    b.wait_until(lambda: not b.find(text="Catalogs", cls="UITableView"), timeout=6.0,
                 what="the list hidden")
    path = b.py("import tempfile, os\nresult = os.path.join(tempfile.gettempdir(), 'catalogs.blend')")
    try:
        b.py("bpy.ops.wm.save_as_mainfile(filepath=%r, copy=True)" % path)
        b.py("bpy.ops.wm.read_homefile()")
        time.sleep(2.0)
        anim._layout_with(b, "Asset Browser", "ASSETS")
        _list_shown(b, "a new file")
        b.py("bpy.ops.wm.open_mainfile(filepath=%r, load_ui=True)" % path)
        time.sleep(2.0)
        if b.one(text="Drawer", cls="SKToggleButton").get("v") != "1":
            picks.steps.toggle(b, "Drawer")
        b.wait_for(ident="drawer.bar.catalogs", timeout=8.0)
        time.sleep(1.0)
        assert not b.find(text="Catalogs", cls="UITableView"), "the file's hidden list shows"
    finally:
        b.py("import os\nos.path.exists(%r) and os.remove(%r)\nresult = None" % (path, path))
        b.py("bpy.ops.wm.read_homefile()")
        time.sleep(2.0)


def test_blenders_switch_and_its_key_do_not_hide_the_list(b):
    anim._layout_with(b, "Asset Browser", "ASSETS")
    _list_shown(b, "Layout")
    b.py(SWITCH_OFF)
    time.sleep(1.0)
    _list_shown(b, "after the switch set off")
    grid = b.one(text="Catalogs", cls="UITableView").frame
    b.mouse_move((grid[0] + grid[2] + 300.0, grid[1] + 100.0))
    b.key("t", settle=1.0)
    _list_shown(b, "after T")


def test_a_mouse_drag_of_the_lists_edge_does_not_close_it(b):
    anim._layout_with(b, "Asset Browser", "ASSETS")
    _list_shown(b, "Layout")
    x, y, w, h = b.one(text="Catalogs", cls="UITableView").frame
    try:
        for edge in (x + w + 1.0, x + w - 1.0, x + w + 3.0):
            b.mouse_drag((edge, y + h / 2.0), (4.0, y + h / 2.0), ms=700, settle=0.8)
            if abs(_region(b)[1] - w) > 5.0:
                break
        on, width = _region(b)
        assert abs(width - w) > 5.0, "no drag took the list's edge: %r" % ((on, width),)
        _list_shown(b, "after its edge dragged to the left side")
    finally:
        x, y, now, h = b.one(text="Catalogs", cls="UITableView").frame
        b.mouse_drag((now + 1.0, y + h / 2.0), (w + 1.0, y + h / 2.0), ms=700, settle=0.8)


def test_the_drawers_view_menu_has_no_switch_for_the_list(b):
    anim._layout_with(b, "Asset Browser", "ASSETS")
    b.tap(anim._in_bar(b, text="Menus", cls="SKButton"))
    b.wait_until(lambda: [r for r in b.find(text="View", cls=picks.MENU_ROW)], timeout=5.0,
                 what="the bar's menus")
    time.sleep(0.5)
    rows = any_editor._open_submenu(b, b.find(text="View", cls=picks.MENU_ROW)[0])
    names = [r.text for r in rows]
    assert "Display Size" in names or len(names) >= 3, "the View menu's rows: %r" % names
    assert "Source List" not in names, "the View menu offers to hide the list: %r" % names
