# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-24, A67) The drawer's one tab as its icon alone where the bar is too narrow.

At 320 pt the tab's name left half the Catalogs button in the bar, the only way to the catalogs
there. Where the tab, "+" and Catalogs do not fit whole beside Fill Screen, the tab shows its icon
only (44 pt; VoiceOver still says the name); its name comes back with the room."""

import time

import test_catalogs_shown_and_hidden as shown
import test_drawer_bar_never_cut as bar_test
import test_drawer_name_picks as picks
import test_drawer_tabs_add as add

BAR, NAME, ADD, FILL, CATALOGS = add.BAR, add.NAME, add.ADD, add.FILL, bar_test.CATALOGS


def _to(b, x):
    cx, cy = b.one(text="Drawer divider").center
    b.drag((cx, cy), (x, cy), ms=800)
    time.sleep(0.8)
    return b.one(ident=BAR).frame[2]


def _start(b):
    picks._drawer_open(b, "UV Editing")
    shown._pick(b, "Asset Browser")
    b.wait_for(ident=CATALOGS, timeout=6.0)
    time.sleep(0.5)
    return b.one(text="Drawer divider").center[0]


def _all_whole(b, width):
    """The tab, "+", Catalogs and Fill Screen: whole in the bar, 44 pt, none over another."""
    bar = b.one(ident=BAR).frame
    row = [b.one(ident=i) for i in (NAME, ADD, CATALOGS, FILL)]
    for v in row:
        assert min(v.frame[2:]) >= 43.5, "%.0f pt: under 44 pt: %r" % (width, v)
        assert bar_test._whole(b, v, bar), "%.0f pt: not whole: %r" % (width, v)
    for one, two in zip(row, row[1:]):
        assert one.frame[0] + one.frame[2] <= two.frame[0], "%.0f pt: %r, %r" % (width, one, two)


def test_in_a_narrow_drawer_the_tab_is_its_icon_and_catalogs_is_whole(b):
    wide = _start(b)
    try:
        before = b.one(ident=NAME).frame[2]
        width = _to(b, 150.0)
        assert width < 340.0, "the drawer did not get narrow: %r" % width
        _all_whole(b, width)
        b.shot("drawer_tab_as_icon")
        name = b.one(ident=NAME)
        assert name.frame[2] <= 60.0, "the tab still has its name: %r" % (name.frame,)
        icon = max(b.find(cls="UIImageView", inside=name), key=lambda v: v.frame[2])
        off = icon.center[0] - name.center[0]
        assert abs(off) <= 1.0, "the icon is %.1f pt off the tab's middle" % off
        assert (name.text, name.get("v")) == ("Asset Browser", "editor"), "VoiceOver: %r" % name
        b.tap(b.one(ident=CATALOGS))
        b.wait_for(text="Catalogs", cls="UITableView", timeout=6.0)
        b.tap(b.one(ident=CATALOGS), settle=0.8)
        _to(b, wide)
        after = b.one(ident=NAME).frame[2]
        assert abs(after - before) < 1.0, "wide again: %.0f pt, it was %.0f" % (after, before)
    finally:
        _to(b, wide)
        b.reset()


def test_the_icon_alone_opens_the_editors_and_takes_the_next_ones_name(b):
    wide = _start(b)
    try:
        _to(b, 150.0)
        shown._pick(b, "Timeline")
        name = b.one(ident=NAME)
        assert name.text == "Timeline", "the tab after a pick: %r" % name
        assert name.frame[2] > 60.0, "without Catalogs there is room for the name: %r" % name
        shown._pick(b, "Asset Browser")
        time.sleep(0.8)
        _all_whole(b, 320.0)
        _to(b, wide)
        assert b.one(ident=NAME).frame[2] > 100.0, "no name in the wide drawer"
    finally:
        _to(b, wide)
        b.reset()


def test_the_name_stands_wherever_it_has_the_room(b):
    wide = _start(b)
    widths = []
    try:
        for x in (460.0, 380.0, 330.0, 190.0, 170.0, 150.0):
            width = _to(b, x)
            _all_whole(b, width)
            widths.append((round(width), round(b.one(ident=NAME).frame[2])))
        print("(bar, tab) pt: %r" % widths)
        assert all(tab > 100 for bar, tab in widths if bar >= 360), "no name: %r" % widths
    finally:
        _to(b, wide)
        b.reset()
