# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""
Adding and closing the drawer's tabs (Touch; the user's rule 37, 12-24: "I picked timeline and asset
browsers still shows ... this shouldn't happen automatically but I like the idea of being able to
choose more than one. Make a + symbol some where by the names to add another drawer").

A workspace starts with its own tabs (`test_drawer_tabs.py`: Layout one, Shading several). No tab
comes by itself: a pick from the name's menu changes what the tab shows, and the editor the dock's
Asset Browser pane made (gone, rule 41) is never one (`test_no_asset_library_icon.py`). The bar's
"+" offers the same list; its pick is one more tab, and shows. Three are the most. A tap on another
tab shows it; on the one showing it opens the menu, with Close Tab last. Each tab keeps its editor
as it was left. The tabs are the workspace's, saved in the file.
"""

import time

import test_dock_stack as ds
import test_drawer_any_editor as drawer
import test_drawer_name_picks as picks
import test_drawer_tabs as dt
import workspace_steps as steps
from workspace_steps import MENU_ROW, READ_SCREEN

BAR, NAME, TABS, FILL = "drawer.bar", "drawer.bar.name", "drawer.bar.tabs", "drawer.bar.fill"
ADD = "drawer.bar.add"
SEGMENT = "SKSegmentView"
WORKSPACES = ("Layout", "UV Editing", "Texture Paint", "Shading", "Animation", "Rendering",
              "Compositing", "Geometry Nodes", "Scripting")
AREAS = "result = [a.ui_type for a in bpy.context.window_manager.windows[0].screen.areas]"
FILE = "import os\n_p = os.path.expanduser('~/Documents/bench_drawer_tabs.blend')\n"
# The editor of a type that is on screen, its main region.
SHOWN = ("_w = bpy.context.window_manager.windows[0]\n"
         "_a = [a for a in _w.screen.areas if a.ui_type == %r and a.height > 64][0]\n"
         "_r = [r for r in _a.regions if r.type == 'WINDOW'][0]\n"
         "_s = _a.spaces.active\n")
VIEW = SHOWN + "result = [round(v, 1) for v in _r.view2d.region_to_view(0, 0)]"
PAN = SHOWN + ("with bpy.context.temp_override(window=_w, area=_a, region=_r):\n"
               "    bpy.ops.view2d.pan(deltax=%d, deltay=0)\nresult = 1")


def _start(b, workspace="Layout"):
    picks._drawer_open(b, workspace)


def _tabs(b):
    """The tabs' names, first to last, and the one showing."""
    tabs = b.find(ident=TABS)
    if not tabs:
        name = b.one(ident=NAME).text
        return [name], name
    segments = sorted(b.find(cls=SEGMENT, inside=tabs[0], refresh=False), key=lambda v: v.frame[0])
    return [s.text for s in segments], tabs[0].get("v")


def _segment(b, nth):
    return sorted(b.find(cls=SEGMENT, inside=b.one(ident=TABS)), key=lambda v: v.frame[0])[nth]


def _wait_tabs(b, names, showing):
    b.wait_until(lambda: _tabs(b) == (names, showing), timeout=6.0,
                 what="the tabs %r, %s showing (%r)" % (names, showing, _tabs(b)))
    time.sleep(0.4)


def _shows(b, ui_type):
    b.wait_until(lambda: drawer._drawer_types(b) == [ui_type], timeout=6.0,
                 what="%s in the drawer (%r)" % (ui_type, drawer._drawer_types(b)))


def _from_menu(b, view, name):
    """`name` picked from the menu that a tap on `view` opens."""
    for text in picks.GROUPS:
        groups = [g for g in picks._menu(b, view) if g.text == text]
        assert groups, "no %r in the menu" % text
        rows = [r for r in drawer._open_submenu(b, groups[0]) if r.text == name]
        if rows:
            b.tap(rows[0])
            b.wait_gone(cls=MENU_ROW)
            time.sleep(0.8)
            return
        steps.close_list(b)
    raise AssertionError("no %r in the menu" % name)


def _add(b, name):
    _from_menu(b, b.one(ident=ADD), name)


def _two(b, name="Asset Browser", workspace="Layout"):
    """The workspace's drawer with a second tab `name`, showing; the first tab's name."""
    _start(b, workspace)
    first = _tabs(b)[0]
    assert len(first) == 1, first
    _add(b, name)
    _wait_tabs(b, first + [name], name)
    return first[0]


def _close_tab(b):
    showing = _tabs(b)[1]
    names = _tabs(b)[0]
    row = picks._menu(b, _segment(b, names.index(showing)))[-1]
    assert row.text == "Close Tab", "the menu's last row is %r" % row.text
    b.tap(row)
    b.wait_gone(cls=MENU_ROW)
    time.sleep(0.8)


def _plus(b, what):
    """The "+" right after the name or the last tab, 44 pt, in reach."""
    tabs = b.find(ident=TABS)
    before, plus = tabs[0] if tabs else b.one(ident=NAME), b.one(ident=ADD)
    gap = plus.frame[0] - (before.frame[0] + before.frame[2])
    assert 0.0 <= gap <= 12.0, "%s: the + is %.0f pt after the last tab" % (what, gap)
    assert plus.frame[2] >= 43.5 and plus.frame[3] >= 43.5, "the + is under 44 pt: %r" % plus
    assert plus.reachable and plus.shown_fully, plus
    assert plus.get("l") == "Add drawer tab", plus.get("l")


def test_the_plus_is_there_in_every_workspace_under_three_tabs(b):
    b.reset()
    for name in WORKSPACES:
        steps.switch_workspace(b, name)
        dt._open_drawer(b)
        time.sleep(0.4)
        names = _tabs(b)[0]
        assert "Asset Browser" not in names, "%s starts with %r" % (name, names)
        if len(names) < 3:
            _plus(b, name)
        else:
            assert not b.find(ident=ADD), "%s: a + beside %r" % (name, names)


def test_a_pick_from_the_names_menu_leaves_one_tab(b):
    """The user's steps in Layout."""
    _start(b)
    for name, ui_type in (("Asset Browser", "ASSETS"), ("Timeline", "TIMELINE")):
        _from_menu(b, b.one(ident=NAME), name)
        _shows(b, ui_type)
        _wait_tabs(b, [name], name)


def test_a_workspaces_own_tabs_stay_and_a_pick_adds_none(b):
    """Shading: an editor another tab shows goes to that tab; a new one takes the showing tab."""
    _start(b, "Shading")
    try:
        names, now = _tabs(b)
        assert len(names) > 1, names
        other = [n for n in names if n != now][0]
        _from_menu(b, _segment(b, names.index(now)), other)
        _wait_tabs(b, names, other)
        _from_menu(b, _segment(b, names.index(other)), "Python Console")
        _shows(b, "CONSOLE")
        left = ["Python Console" if n == other else n for n in names]
        _wait_tabs(b, left, "Python Console")
        # The workspace's own tabs close too, down to one, which has no Close Tab.
        while len(_tabs(b)[0]) > 1:
            count = len(_tabs(b)[0])
            _close_tab(b)
            assert len(_tabs(b)[0]) == count - 1, _tabs(b)
            _plus(b, "Shading")
        assert [r.text for r in picks._menu(b, b.one(ident=NAME))] == picks.GROUPS
        steps.close_list(b)
        # A closed one is a pick away.
        _add(b, other)
        assert _tabs(b)[1] == other and len(_tabs(b)[0]) == 2, _tabs(b)
    finally:
        b.reset()


def _open_file(b):
    b.py(FILE + "bpy.ops.wm.open_mainfile(filepath=_p, load_ui=True)\nresult = 1", timeout=30.0)
    time.sleep(2.0)
    if b.one(text="Drawer", cls="SKToggleButton").get("v") != "1":
        steps.toggle(b, "Drawer")
    b.wait_for(ident=BAR, timeout=8.0)
    time.sleep(0.6)


def _clean(b):
    ds._close_all(b)
    b.reset()
    b.py(FILE + "for _f in (_p, _p + '1'):\n    os.path.exists(_f) and os.remove(_f)\nresult = 1")


def test_plus_adds_the_picked_editor_and_shows_it(b):
    _start(b)
    groups = picks._menu(b, b.one(ident=ADD))
    assert [g.text for g in groups] == picks.GROUPS, [g.text for g in groups]
    steps.close_list(b)
    _add(b, "Asset Browser")
    _shows(b, "ASSETS")
    _wait_tabs(b, ["Timeline", "Asset Browser"], "Asset Browser")
    _plus(b, "two tabs")
    # Three are the most, and no chevron stands before them (rule 30).
    _add(b, "Python Console")
    _shows(b, "CONSOLE")
    _wait_tabs(b, ["Timeline", "Asset Browser", "Python Console"], "Python Console")
    assert not b.find(ident=ADD), "a + beside three tabs"
    assert not b.find(ident="drawer.bar.pick"), "a chevron before the tabs"
    assert not b.find(ident=NAME), "the name shows beside the tabs"


def test_going_back_and_forth_keeps_each_editor_as_it_was(b):
    _two(b)
    try:
        b.py(SHOWN % "ASSETS" + "_s.params.filter_search = 'bench'\n"
             "_s.params.display_type = 'LIST_HORIZONTAL'\nresult = 1")
        b.tap(_segment(b, 0))
        _shows(b, "TIMELINE")
        before = b.py(VIEW % "TIMELINE")
        b.py(PAN % ("TIMELINE", 200))
        time.sleep(0.5)
        panned = b.py(VIEW % "TIMELINE")
        assert abs(panned[0] - before[0]) > 1.0, "the Timeline did not move: %r" % (panned,)
        for _ in range(2):
            b.tap(_segment(b, 1))
            _shows(b, "ASSETS")
            assert b.one(ident=TABS).get("v") == "Asset Browser"
            kept = b.py(SHOWN % "ASSETS" +
                        "result = [_s.params.filter_search, _s.params.display_type]")
            assert kept == ["bench", "LIST_HORIZONTAL"], "the Asset Browser has %r" % (kept,)
            b.tap(_segment(b, 0))
            _shows(b, "TIMELINE")
            time.sleep(0.4)
            now = b.py(VIEW % "TIMELINE")
            assert abs(now[0] - panned[0]) < 1.0, "the Timeline is at %r, was %r" % (now, panned)
    finally:
        b.reset()


def test_the_same_editor_twice_each_with_its_own_view(b):
    _two(b, "Timeline")
    try:
        b.py(PAN % ("TIMELINE", 300))
        time.sleep(0.5)
        second = b.py(VIEW % "TIMELINE")
        b.tap(_segment(b, 0), settle=1.0)
        first = b.py(VIEW % "TIMELINE")
        assert abs(first[0] - second[0]) > 1.0, "both show %r" % (first,)
        b.tap(_segment(b, 1), settle=1.0)
        assert abs(b.py(VIEW % "TIMELINE")[0] - second[0]) < 1.0
        assert b.py(AREAS).count("TIMELINE") == 2, b.py(AREAS)
    finally:
        b.reset()


def test_a_tap_on_the_tab_showing_opens_its_menu_and_a_pick_changes_that_tab(b):
    _two(b)
    try:
        rows = [r.text for r in picks._menu(b, _segment(b, 1))]
        assert rows == picks.GROUPS + ["Close Tab"], rows
        steps.close_list(b)
        assert _tabs(b) == (["Timeline", "Asset Browser"], "Asset Browser")
        _from_menu(b, _segment(b, 1), "Python Console")
        _shows(b, "CONSOLE")
        _wait_tabs(b, ["Timeline", "Python Console"], "Python Console")
        # The other tab's editor picked in this one: that tab shows, neither is lost.
        _from_menu(b, _segment(b, 1), "Timeline")
        _wait_tabs(b, ["Timeline", "Python Console"], "Timeline")
        # With one tab the menu has no Close Tab.
        _close_tab(b)
        rows = [r.text for r in picks._menu(b, b.one(ident=NAME))]
        assert rows == picks.GROUPS, rows
        steps.close_list(b)
    finally:
        b.reset()


def test_close_tab_leaves_the_other_and_plus_again_makes_no_more_editors(b):
    _two(b)
    try:
        areas = len(b.py(AREAS))
        for nth, left in ((1, "Timeline"), (0, "Asset Browser")):
            if _tabs(b)[1] != _tabs(b)[0][nth]:
                b.tap(_segment(b, nth), settle=0.8)
            _close_tab(b)
            _wait_tabs(b, [left], left)
            _shows(b, "TIMELINE" if left == "Timeline" else "ASSETS")
            assert b.find(ident=ADD), "no + after Close Tab"
            if left == "Timeline":
                _add(b, "Asset Browser")
                _wait_tabs(b, ["Timeline", "Asset Browser"], "Asset Browser")
        for name in ("Python Console", "Info", "Text Editor"):
            _add(b, name)
            _wait_tabs(b, ["Asset Browser", name], name)
            _close_tab(b)
        assert len(b.py(AREAS)) == areas, "editors pile up: %r, were %d" % (b.py(AREAS), areas)
    finally:
        b.reset()


def test_the_tabs_are_saved_in_the_file_and_a_new_file_has_one(b):
    _two(b)
    try:
        b.tap(_segment(b, 0), settle=0.8)
        _wait_tabs(b, ["Timeline", "Asset Browser"], "Timeline")
        b.py(FILE + "bpy.ops.wm.save_as_mainfile(filepath=_p, copy=True)\nresult = 1")
        b.reset()
        _start(b)
        assert _tabs(b) == (["Timeline"], "Timeline"), "a new file has %r" % (_tabs(b),)
        _open_file(b)
        _wait_tabs(b, ["Timeline", "Asset Browser"], "Timeline")
        _shows(b, "TIMELINE")
        b.tap(_segment(b, 1))
        _shows(b, "ASSETS")
    finally:
        _clean(b)


def test_each_workspace_has_its_own_tabs(b):
    _two(b)
    try:
        steps.switch_workspace(b, "Animation")
        if not b.find(ident=BAR):
            steps.toggle(b, "Drawer")
        time.sleep(0.6)
        assert len(_tabs(b)[0]) == 1, "Animation has Layout's: %r" % (_tabs(b),)
        steps.switch_workspace(b, "Layout")
        time.sleep(0.6)
        _wait_tabs(b, ["Timeline", "Asset Browser"], "Asset Browser")
        _shows(b, "ASSETS")
    finally:
        b.reset()


def test_fill_screen_fills_the_tab_showing_and_back(b):
    _two(b)
    try:
        b.tap(b.one(ident=FILL), settle=1.0)
        assert b.one(ident="main.bar.name").text == "Asset Browser"
        b.tap(b.one(ident="main.bar.exit"), settle=1.0)
        _wait_tabs(b, ["Timeline", "Asset Browser"], "Asset Browser")
        _shows(b, "ASSETS")
    finally:
        b.reset()


def _fits(b):
    """The tabs, Fill Screen and the editor's groups in the bar: each in reach."""
    bar, tabs, fill = b.one(ident=BAR), b.one(ident=TABS), b.one(ident=FILL)
    assert tabs.frame[0] >= bar.frame[0] and tabs.frame[3] >= 43.5, tabs
    assert tabs.frame[0] + tabs.frame[2] <= fill.frame[0], (tabs, fill)
    if len(_tabs(b)[0]) < 3:
        _plus(b, "long names")
    for nth in range(len(_tabs(b)[0])):
        s = _segment(b, nth)
        assert s.reachable and s.shown_fully and s.frame[2] >= 43.5, s
    assert fill.reachable and fill.shown_fully, fill
    groups = [v for v in b.find(cls="SK*", inside=bar, refresh=False)
              if (v.get("id") or "").startswith("header:")]
    assert groups, "no groups of the editor's in the bar"
    for g in groups:
        assert g.frame[0] >= tabs.frame[0] + tabs.frame[2] - 0.5, "%r is under the tabs" % (g,)
    assert [g for g in groups if g.reachable], "none of the editor's groups is in reach"


def test_long_names_leave_the_bars_other_controls_in_reach(b):
    _start(b)
    try:
        _from_menu(b, b.one(ident=NAME), "Nonlinear Animation")
        _add(b, "Geometry Node Editor")
        assert len(_tabs(b)[0]) == 2, _tabs(b)
        _fits(b)
        b.shot("drawer_two_long_tabs")
        _add(b, "Python Console")
        assert len(_tabs(b)[0]) == 3, _tabs(b)
        _fits(b)
        b.shot("drawer_three_tabs")
    finally:
        b.reset()


def test_two_tabs_fit_a_side_drawer(b):
    _two(b, "Image Editor", "UV Editing")
    try:
        _fits(b)
    finally:
        b.reset()


def test_an_outliner_as_the_second_tab_leaves_the_docks_its_own(b):
    _two(b, "Outliner")
    try:
        b.tap(_segment(b, 0))
        _shows(b, "TIMELINE")
        ds._close_all(b)
        b.tap(b.one(text="Outliner", cls="SKToggleButton"), settle=1.0)
        b.wait_for(text="Cube", cls="SHOutlinerRowView")
        assert _tabs(b) == (["Timeline", "Outliner"], "Timeline"), _tabs(b)
    finally:
        ds._close_all(b)
        b.reset()


def test_a_drag_from_a_tab_resizes_the_drawer_and_switches_nothing(b):
    """The divider's touch zone reaches into the bar: a drag up that starts on the other tab makes
    the drawer taller and leaves its editor; one from the tab showing opens no menu."""
    _two(b)
    try:
        for nth in (0, 1):
            state = b.py(READ_SCREEN)
            tall = max(a["rect"][3] for a in state["areas"] if a["ui_type"] == "ASSETS")
            x, y = _segment(b, nth).center[0], b.one(ident=BAR).frame[1] + 10.0
            by = -80.0 if nth == 0 else 80.0
            b.drag((x, y), (x, y + by), ms=500)
            time.sleep(0.6)
            _shows(b, "ASSETS")
            state = b.py(READ_SCREEN)
            now = max(a["rect"][3] for a in state["areas"] if a["ui_type"] == "ASSETS")
            grew = (now - tall) / b.scale
            assert 60.0 <= abs(grew) <= 100.0 and grew * by < 0, "the drawer grew %.0f pt" % grew
            assert not b.find(cls=MENU_ROW), "the drag opened the menu"
    finally:
        b.reset()
