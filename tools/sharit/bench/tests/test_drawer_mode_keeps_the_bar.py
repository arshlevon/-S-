# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-24, A68: the review of LAND59 to LAND62, findings 1, 6 and 9) A mode
picked in the drawer changes its own tab and nothing else: no other tab goes or comes, and the
bar stays where it was scrolled to. The catalog list over a narrow drawer's assets is closed when
the drawer is opened again."""

import time

import test_drawer_bar_never_cut as bar
import test_drawer_name_picks as picks
import test_drawer_nothing_twice as twice
import test_drawer_tabs_add as add
import test_narrow_catalogs_and_lit_asset as narrow
import workspace_steps as steps
from workspace_steps import MENU_ROW

AREAS = ("result = [(a.ui_type, getattr(a.spaces.active, 'ui_mode', '')) for a in "
         "bpy.context.window_manager.windows[0].screen.areas]")


def _pick(b, source, name):
    rows = [r for r in picks._menu(b, source) if r.text == name]
    assert rows, "no %r in the tab's menu" % name
    b.tap(rows[0])
    b.wait_gone(cls=MENU_ROW)
    time.sleep(0.8)


def _showing(b, nth):
    """The view a tap on which opens the menu: the `nth` tab, or the name with one tab."""
    return add._segment(b, nth) if b.find(ident=add.TABS) else b.one(ident=picks.NAME)


def _masking(b):
    """VFX's Masking with its drawer open. (No tab is tapped: that alone would write the tabs.)"""
    b.reset()
    b.py(twice.READ % "VFX", timeout=60.0)
    time.sleep(1.5)
    b.py(twice.SHOW % "Masking")
    time.sleep(1.2)
    assert twice._open_drawer(b), "no drawer in Masking"


def _startup(b):
    b.py(twice.READ % "", timeout=60.0)
    time.sleep(1.0)
    b.reset()


def test_a_mode_picked_leaves_the_other_tabs(b):
    try:
        _masking(b)
        names, showing = add._tabs(b)
        print("MASKING", names, showing, b.py(AREAS))
        assert showing == "Mask" and "Dope Sheet" in names, (names, showing)
        nth = names.index(showing)
        _pick(b, _showing(b, nth), "Dope Sheet")
        got = add._tabs(b)[0]
        want = names[:nth] + ["Dope Sheet"] + names[nth + 1:]
        assert got == want, "Dope Sheet picked: the tabs are %r, were %r" % (got, names)
        _pick(b, _showing(b, nth), "Mask")
        assert add._tabs(b) == (names, showing), "back: %r, was %r" % (add._tabs(b), names)
    finally:
        _startup(b)


def test_a_mode_picked_brings_no_tab_that_was_left_out(b):
    """With two Dope Sheets one is left out of the tabs; a mode picked in the other leaves it
    out."""
    try:
        _masking(b)
        b.py("for _a in bpy.context.window_manager.windows[0].screen.areas:\n"
             "    if _a.ui_type == 'DOPESHEET':\n"
             "        _a.spaces.active.ui_mode = 'DOPESHEET'\n"
             "result = 1")
        time.sleep(1.0)
        names, showing = add._tabs(b)
        areas = b.py(AREAS)
        print("TWO DOPE SHEETS", names, showing, areas)
        assert len([a for a in areas if a[0] == "DOPESHEET"]) == 2, areas
        assert showing == "Dope Sheet" and names.count("Dope Sheet") == 1, (names, showing)
        nth = names.index(showing)
        _pick(b, _showing(b, nth), "Action Editor")
        got = add._tabs(b)[0]
        want = names[:nth] + ["Action Editor"] + names[nth + 1:]
        assert got == want, "the tabs are %r, were %r" % (got, names)
    finally:
        _startup(b)


def test_the_catalog_list_over_the_assets_is_closed_when_the_drawer_opens_again(b):
    wide = narrow._beside(b)
    try:
        width = narrow._narrow(b)
        narrow._open_over(b, width)
        steps.toggle(b, "Drawer")
        b.wait_gone(ident=picks.NAME)
        steps.toggle(b, "Drawer")
        b.wait_for(ident="drawer.bar.catalogs", timeout=6.0)
        time.sleep(1.0)
        assert not b.find(**narrow.TABLE), "opened again, the list is still over the assets"
        assert narrow.shown._button(b).get("v") == "hidden", narrow.shown._button(b).get("v")
        narrow._open_over(b, width)
    finally:
        narrow._divider(b, wide)
        b.reset()


def test_a_mode_picked_leaves_the_bar_where_it_was_scrolled_to(b):
    picks._drawer_open(b, "UV Editing")
    add._from_menu(b, b.one(ident=picks.NAME), "Dope Sheet")
    lane = bar._lane(b)
    assert lane["scroll"][2] > lane.frame[2] + 60.0, "the bar has nothing to scroll: %r" % (
        lane["scroll"],)
    bar._drag(b, 40)
    before = bar._lane(b)["scroll"][0]
    assert before > 20.0, "the bar did not scroll: %r" % before
    _pick(b, b.one(ident=picks.NAME), "Action Editor")
    assert b.one(ident=picks.NAME).text == "Action Editor", b.one(ident=picks.NAME).text
    after = bar._lane(b)["scroll"][0]
    assert abs(after - before) <= 1.0, "the bar went from %.0f to %.0f pt" % (before, after)
    # Another editor still starts at the start of its row.
    add._from_menu(b, b.one(ident=picks.NAME), "Graph Editor")
    assert bar._lane(b)["scroll"][0] < 1.0, "another editor opens scrolled away"
