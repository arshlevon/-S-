# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-24) Nothing in the drawer's bar is ever cut for good.

In UV Editing the drawer stands beside the UV Editor, half the window wide, or as narrow as 320 pt.
With several tabs, "+" and Catalogs in its bar, the editor's own groups at the right were cut by the
drawer's edge with nothing to say that they go on; at 320 pt they had next to no room at all. The
groups scroll sideways with the scroll light at an edge that hides more (the user's rules 35b, 35c);
in a narrow drawer the tabs, "+" and Catalogs stand first in the same row and scroll with it. Each
control must come whole into the bar, and the bar's own button stays in place."""

import time

import test_drawer_any_editor as drawer
import test_drawer_headers_anim as anim
import test_drawer_tabs_add as add

BAR, FILL, ADD, TABS = add.BAR, add.FILL, add.ADD, add.TABS
CATALOGS = "drawer.bar.catalogs"
CONTROLS = ("SKButton", "SKToggleButton", "SKPullDownButton", "SKSegmentView", "SHHeaderSearchField",
            "SKNumberField", "SKTextField")


def _lane(b):
    bar = b.one(ident=BAR)
    return (b.find(cls="SHPaneBarScrollView", inside=bar) or b.find(cls="UIScrollView", inside=bar))[0]


def _controls(b):
    """The bar's controls with any size, whether in sight or scrolled away: key -> view."""
    found = {}
    for v in b.find(inside=b.one(ident=BAR), shown=False):
        if v.cls in CONTROLS and v.frame[2] > 1.0 and v.frame[3] > 1.0 and not v.get("hidden"):
            found[(v.cls, v.get("id") or v.text or v.get("l") or "")] = v
    return found


def _whole(b, v, bar):
    x, _y, w, _h = v.frame
    return v.shown_fully and v.reachable and x >= bar[0] - 0.5 and x + w <= bar[0] + bar[2] + 0.5


def _drag(b, by):
    """The row dragged `by` points on (or back: under 0), as far as one drag within it goes."""
    x, y, w, h = _lane(b).visible
    assert w >= 100.0, "the bar's row has %.0f pt to scroll in" % w
    # (The first 10 pt of a drag are the finger's slack.)
    far = min(abs(by) + 10.0, w * 0.7)
    x0, x1 = (x + w * 0.85, x + w * 0.85 - far) if by > 0 else (x + w * 0.15, x + w * 0.15 + far)
    # (Slowly, so that the touch rests on a control first: the row must take it all the same.)
    b.drag((x0, y + h / 2.0), (x1, y + h / 2.0), ms=700, end_hold_ms=250, settle=0.3)
    b.wait_still(_lane(b))


def _all_come_whole(b, what):
    bar = b.one(ident=BAR).frame
    lane = _lane(b)
    want, seen = set(_controls(b)), set()
    assert len(want) >= 5, "%s: too few controls to mean anything: %r" % (what, want)
    hidden = lane["scroll"][2] - lane.frame[2]
    print("BAR", what, "%.0f wide, the row %.0f of %.0f" % (bar[2], lane.frame[2], lane["scroll"][2]),
          "light", lane.get("light"), "controls", sorted(want))
    if hidden > 1.0:
        assert lane["light"][3] > 0.0, "%s: %.0f pt lie hidden at the right with no light" % (what, hidden)
    for _ in range(24):
        fill = b.one(ident=FILL)
        assert _whole(b, fill, bar), "%s: Fill Screen is not whole: %r" % (what, fill)
        now = _controls(b)
        seen |= {k for k, v in now.items() if _whole(b, v, bar)}
        if seen >= want:
            break
        # As a person does: toward the nearest control not yet seen whole, until it is.
        x, _y, w, _h = _lane(b).frame
        off = [v.frame[0] + v.frame[2] - (x + w) if v.frame[0] + v.frame[2] > x + w
               else v.frame[0] - x for k, v in now.items() if k not in seen]
        assert off, "%s: gone from the bar: %r" % (what, sorted(want - seen))
        by = min(off, key=abs)
        _drag(b, by + (6.0 if by > 0 else -6.0))
    assert seen >= want, "%s: never whole in the bar: %r" % (what, sorted(want - seen))
    if hidden > 1.0:
        for _ in range(8):
            if _lane(b)["scroll"][0] < 1.0:
                break
            _drag(b, -1000)
        assert _lane(b)["scroll"][0] < 1.0, "%s: the row does not come back" % what


def _firsts(b, what):
    """The tabs, "+" where it shows, and Catalogs: first, 44 pt, whole with the row at its start."""
    row = sorted(b.find(cls="SKSegmentView", inside=b.one(ident=TABS)), key=lambda v: v.frame[0])
    row += b.find(ident=ADD) + b.find(ident=CATALOGS)
    bar = b.one(ident=BAR).frame
    for v in row:
        assert min(v.frame[2:]) >= 43.5, "%s: under 44 pt: %r" % (what, v)
        assert _whole(b, v, bar), "%s: not whole at the start: %r" % (what, v)
    xs = [v.frame[0] for v in row]
    assert xs == sorted(xs), "%s: out of order: %r" % (what, row)
    rest = [v.frame[0] for k, v in _controls(b).items()
            if v["a"] not in {r["a"] for r in row} and k[1] != FILL and k[1] != "drawer.bar.sidebar"]
    assert min(rest) > xs[-1], "%s: a group stands before them" % what


def _narrow(b):
    cx, cy = b.one(text="Drawer divider").center
    b.drag((cx, cy), (150.0, cy), ms=800)
    time.sleep(0.8)
    width = b.one(ident=BAR).frame[2]
    assert width < 340.0, "the drawer did not get narrow: %r" % width


def _tabs(b, count):
    """UV Editing's drawer with the Asset Browser showing, the last of `count` tabs."""
    add._start(b, "UV Editing")
    for name in ("Timeline", "Asset Browser")[3 - count:]:
        add._add(b, name)
    assert len(add._tabs(b)[0]) == count and add._tabs(b)[1] == "Asset Browser", add._tabs(b)
    b.wait_for(ident=CATALOGS, timeout=6.0)
    time.sleep(0.5)


def _at_both_widths(b, count):
    _tabs(b, count)
    for what in ("half", "narrowest"):
        if what == "narrowest":
            _narrow(b)
        _firsts(b, what)
        _all_come_whole(b, "%d tabs, %s" % (count, what))
        _firsts(b, what + ", scrolled back")


def test_three_tabs_beside_the_uv_editor(b):
    _at_both_widths(b, 3)


def test_two_tabs_and_the_plus_beside_the_uv_editor(b):
    _at_both_widths(b, 2)


def test_another_tab_starts_at_the_start_of_its_row(b):
    _tabs(b, 3)
    _drag(b, 100)
    assert _lane(b)["scroll"][0] > 40.0, "the row did not scroll"
    b.tap(add._segment(b, 0), settle=0.8)
    b.tap(add._segment(b, 2), settle=0.8)
    assert add._tabs(b)[1] == "Asset Browser", add._tabs(b)
    assert _lane(b)["scroll"][0] < 1.0, "the row opens scrolled away: %r" % (_lane(b)["scroll"],)


def test_a_wide_drawer_keeps_the_tabs_in_place_and_shows_no_light(b):
    anim._layout_with(b, "Asset Browser", "ASSETS")
    lane = _lane(b)
    assert lane["scroll"][2] <= lane.frame[2] + 1.0, "Layout's wide bar scrolls: %r" % (lane["scroll"],)
    assert not any(lane["light"]), "a light with nothing hidden: %r" % (lane["light"],)
    name = b.one(ident=add.NAME).frame
    assert name[0] + name[2] <= lane.frame[0], "the name is in the row of a wide bar"


def test_a_narrow_bar_goes_back_and_the_tabs_still_switch(b):
    _tabs(b, 3)
    _narrow(b)
    first = add._tabs(b)[0][0]
    b.tap(add._segment(b, 0), settle=0.8)
    assert add._tabs(b)[1] == first, add._tabs(b)
    b.tap(add._segment(b, 2), settle=0.8)
    assert add._tabs(b)[1] == "Asset Browser", add._tabs(b)
    cx, cy = b.one(text="Drawer divider").center
    b.drag((cx, cy), (cx + 500.0, cy), ms=800)
    time.sleep(0.8)
    tabs, lane = b.one(ident=TABS).frame, _lane(b).frame
    assert tabs[0] + tabs[2] <= lane[0], "wide again, the tabs are still in the row: %r, %r" % (tabs, lane)
    _firsts(b, "wide again")
