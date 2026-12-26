# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-24, the user's rule 41 of notes/ux-1221-toolbar) No Asset Library in the right
toolbar: its icon and its dock pane are gone; the Asset Browser is an editor for the drawer.

The user: "One cosmetic change, remove the asset library icon from the right tool bar. Users can use
the drawer."

Builds until 12-24 saved files with that pane's editor: an Asset Browser of its own, made by Touch's
split of the main editor along its foot, its place marked on the screen (`sharit_assets_pane`: how
many editors there were, and which). Such a file opens without trouble: that editor stays hidden, is
not the main editor, nor the drawer's own choice, nor a tab, until the person picks the Asset
Browser in the drawer."""

import time

import test_dock_stack as ds
import test_drawer_any_editor as any_editor
import test_drawer_name_picks as picks
import test_drawer_tabs_add as tabs
import test_main_editor_stays as old
import workspace_steps as steps
from workspace_steps import READ_SCREEN

STRIP = ("Outliner", "Properties", "N Panel", "Add-ons", "Drawer")
GONE = ("Asset Browser", "Asset Library")
MODES = ("EDIT", "SCULPT", "VERTEX_PAINT", "WEIGHT_PAINT", "TEXTURE_PAINT", "OBJECT")
MODE = ("_v = [a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D'][0]\n"
        "_r = [r for r in _v.regions if r.type == 'WINDOW'][0]\n"
        "bpy.context.view_layer.objects.active = bpy.data.objects['Cube']\n"
        "with bpy.context.temp_override(area=_v, region=_r):\n"
        "    bpy.ops.object.mode_set(mode=%r)\nresult = 1")


def _strip(b):
    """The right toolbar's icons, top to bottom."""
    x = b.one(text="Outliner", cls="SKToggleButton").center[0]
    icons = [v for v in b.find(cls="SK*") if v.cls.endswith("Button") and v.reachable and
             abs(v.center[0] - x) < 2.0]
    return sorted(icons, key=lambda v: v.frame[1])


def _no_icon(b, where):
    strip = _strip(b)
    names = [v.text for v in strip]
    assert not [n for n in names if n in GONE], "%s: the toolbar has %r" % (where, names)
    mine = [v for v in strip if v.text in STRIP]
    assert [v.text for v in mine] == list(STRIP), "%s: the toolbar reads %r" % (where, names)
    steps_ = [round(q.center[1] - p.center[1], 1) for p, q in zip(mine, mine[1:])]
    assert max(steps_) - min(steps_) <= 1.0 and 43.0 <= min(steps_), \
        "%s: the icons are not evenly spaced: %r" % (where, steps_)
    assert not b.find(ident="dock.assets.card", shown=False), "%s: an Asset Library pane" % where


def test_no_workspace_has_an_asset_library_icon(b):
    b.reset()
    for name in tabs.WORKSPACES:
        steps.switch_workspace(b, name)
        time.sleep(0.4)
        _no_icon(b, name)


def test_no_mode_has_an_asset_library_icon(b):
    b.reset()
    steps.switch_workspace(b, "Layout")
    try:
        for mode in MODES:
            b.py(MODE % mode)
            time.sleep(0.8)
            _no_icon(b, mode)
    finally:
        b.reset()


def test_the_frame_has_no_such_pane_and_the_add_ons_list_no_such_row(b):
    b.reset()
    assert b.py(ds.SET % ("Assets", -1)) == -1, "the frame still has an Assets pane"
    steps.open_pane(b, steps.ADDONS)
    try:
        time.sleep(0.6)
        pane = b.one(ident=steps.ADDONS_PANE)
        rows = [v.text for v in b.find(inside=pane, shown=False) if v.text]
        assert not [t for t in rows if t in GONE], "the Add-ons list offers %r" % rows
    finally:
        steps.close_pane(b, steps.ADDONS)


def _shown(b):
    now = b.py(READ_SCREEN)
    w, h = now["window"]
    return [a["ui_type"] for a in now["areas"]
            if a["rect"][0] >= 0 and a["rect"][1] >= 0 and min(a["rect"][2:]) >= 64 and
            a["rect"][0] + a["rect"][2] <= w + 1 and a["rect"][1] + a["rect"][3] <= h + 1]


def _drawer(b):
    if b.one(text="Drawer", cls="SKToggleButton").get("v") != "1":
        steps.toggle(b, "Drawer")
    b.wait_for(ident=tabs.BAR, timeout=8.0)
    time.sleep(0.8)


def _hidden_until_picked(b, ui_type):
    old.open_old_file(b, "Layout", (ui_type,))
    try:
        _no_icon(b, "the file opened")
        assert _shown(b) == ["VIEW_3D"], "on screen in the file opened: %r" % _shown(b)
        _drawer(b)
        assert ui_type not in _shown(b), "the drawer shows %r" % _shown(b)
        assert tabs._tabs(b) == (["Timeline"], "Timeline"), tabs._tabs(b)
        count = len(b.py(tabs.AREAS))
        for name, want in (("Asset Browser", "ASSETS"), ("Timeline", "TIMELINE")):
            tabs._from_menu(b, b.one(ident=picks.NAME), name)
            tabs._shows(b, want)
            tabs._wait_tabs(b, [name], name)
        # (The old editor is the one shown: no further split of the 3D view for it.)
        assert len(b.py(tabs.AREAS)) == count, "another editor was made: %r" % b.py(tabs.AREAS)
    finally:
        tabs._clean(b)


def test_the_old_panes_editor_in_a_file_stays_hidden_until_it_is_picked(b):
    _hidden_until_picked(b, "ASSETS")


def test_the_old_panes_editor_turned_into_files_stays_hidden_too(b):
    _hidden_until_picked(b, "FILES")


def test_the_old_panes_editor_is_in_no_workspace_the_main_one_or_a_tab(b):
    for name in ("Shading", "Animation", "Compositing", "Scripting"):
        try:
            old.open_old_file(b, name)
            assert "ASSETS" not in _shown(b), "%s shows %r" % (name, _shown(b))
            _drawer(b)
            assert "Asset Browser" not in tabs._tabs(b)[0], "%s: tabs %r" % (name, tabs._tabs(b))
            assert "ASSETS" not in _shown(b), "%s with its drawer: %r" % (name, _shown(b))
        finally:
            tabs._clean(b)


def test_the_drawers_asset_browser_has_its_catalogs(b):
    picks._drawer_open(b, "Layout")
    try:
        picks._pick(b, b.one(ident=picks.NAME), "Asset Browser")
        b.wait_until(lambda: any_editor._drawer_types(b) == ["ASSETS"], timeout=6.0,
                     what="the drawer's Asset Browser")
        b.wait_for(text="Catalogs", cls="UITableView", timeout=8.0)
        assert b.one(ident="drawer.bar.catalogs").reachable, "no Catalogs button"
    finally:
        b.reset()
