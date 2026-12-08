# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Undo and Redo while a bottom drawer is dragged (the user, 12-06: dragging the Dope Sheet or the
Timeline "is smooth, but the Undo/Redo pair pop and snap up and down").

Undo and Redo stay at their own place, the gap under the tool column, while the drawer grows,
until its top edge comes the gap (10 pt) under them; then they are pushed up with it, their
bottom the gap above the drawer's top at every step; dragged back down, they follow it down and
settle at their own place again, and the tool column's cut with them, at any height (12-06: no
half-row steps of its faded edge). `sharit_touch_layout.mm`: `sk_placeUndo`, `sk_snapToolColumn`,
called with the drawer in the same pass (`sk_refreshDrawerRoom`). Animation's drawer (the Dope Sheet), dragged by its
divider in steps, as a person does."""

import time

import workspace_steps as steps

GAP = 10.0
STEP = 50.0


def _undo_glass(b):
    """Undo and Redo's glass: the one that holds both buttons."""
    undo, redo = b.one(text="Undo", cls="SKButton"), b.one(text="Redo", cls="SKButton")
    ux, uy = undo.frame[0], undo.frame[1]
    rb = redo.frame[1] + redo.frame[3]
    glasses = [v for v in b.find(cls="SKGlassView")
               if v.frame[0] <= ux and v.frame[1] <= uy and v.frame[1] + v.frame[3] >= rb and
               v.frame[2] < 80]
    assert glasses, "no glass around Undo and Redo"
    return min(glasses, key=lambda v: v.frame[3]).frame


def _drawer_top(b):
    """The drawer's top edge: the middle of its divider's hairline."""
    d = b.one(text="Drawer divider").frame
    return d[1] + d[3] / 2.0


def _drag_divider(b, by):
    d = b.one(text="Drawer divider")
    cx, cy = d.center
    b.drag((cx, cy), (cx, cy + by), ms=600)
    time.sleep(0.6)


def _check(b, home, label):
    glass = _undo_glass(b)
    top = _drawer_top(b)
    bottom = glass[1] + glass[3]
    home_bottom = home[1] + home[3]
    if top - GAP >= home_bottom - 0.5:
        assert abs(glass[1] - home[1]) <= 0.5, (
            "%s: the drawer's top at %.1f is below Undo (bottom %.1f), yet Undo moved from %.1f to "
            "%.1f" % (label, top, home_bottom, home[1], glass[1]))
    else:
        assert abs(bottom - (top - GAP)) <= 1.0, (
            "%s: the drawer's top at %.1f, Undo's bottom at %.1f (want %.1f)" % (
                label, top, bottom, top - GAP))
        # (12-06) And the column's cut with it, at any height, not at half rows: its scroll ends
        # the gap above Undo, so its faded edge moves as smoothly as Undo does.
        scrolls = b.find(cls="SHToolScrollView")
        if scrolls:
            sx, sy, sw, sh = scrolls[0].frame
            assert abs(sy + sh - (glass[1] - GAP)) <= 1.0, (
                "%s: the column ends at %.1f, Undo's top at %.1f (want the column at %.1f)" % (
                    label, sy + sh, glass[1], glass[1] - GAP))
    return top


def test_undo_stays_then_rides_the_drawer_up_and_back(b):
    steps.switch_workspace(b, "Animation")
    # Undo's own place: with the drawer closed.
    if b.one(text="Drawer", cls="SKToggleButton").get("v") == "1":
        steps.toggle(b, "Drawer")
    time.sleep(0.8)
    home = _undo_glass(b)
    steps.toggle(b, "Drawer")
    b.wait_for(text="Drawer divider", timeout=5.0)
    time.sleep(0.8)
    _check(b, home, "the drawer opened")
    tops, pushed = [], False
    for i in range(14):
        before = _drawer_top(b)
        _drag_divider(b, -STEP)
        if abs(_drawer_top(b) - before) < 1.0:
            break  # (Its tallest.)
        tops.append(_check(b, home, "up, step %d" % (i + 1)))
        pushed = pushed or tops[-1] - GAP < home[1] + home[3] - 0.5
    assert pushed, "the drawer never reached Undo (tops %r, Undo at %r)" % (tops, home)
    for i in range(14):
        before = _drawer_top(b)
        _drag_divider(b, STEP)
        if not b.find(text="Drawer divider"):
            break  # (Dragged below its shortest: it closed.)
        if abs(_drawer_top(b) - before) < 1.0:
            break
        _check(b, home, "down, step %d" % (i + 1))
    glass = _undo_glass(b)
    assert abs(glass[1] - home[1]) <= 0.5, "Undo did not settle at its place: %r, was %r" % (
        glass, home)
