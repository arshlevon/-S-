# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-24, UX rule 39) The puck lies over the dock wherever a person puts it. With
its middle on the panes' width edge, or on the gap between two panes, a drag of its middle is the
puck's: it moved the edge under it and the puck stayed."""

import time

import test_dock_pane_heights as heights


def _puck(b):
    found = [v for v in b.find(cls="SKPuck") if v.get("vis", [0, 0, 0, 0])[2] > 0]
    assert len(found) == 1, "one puck is shown: %r" % found
    return found[0]


def _open(b):
    b.reset()
    heights._open(b)
    b.py("import bpy\nbpy.context.preferences.view.show_touch_puck = True\nresult = None")
    b.work_with("FINGERS")
    b.dock_edge(default=True)
    time.sleep(0.8)


def _put(b, x, y):
    """The puck's middle at (x, y), and where it came to lie."""
    b.drag(_puck(b).center, (x, y), ms=700, end_hold_ms=300, settle=0.8)
    at = _puck(b).center
    # (Its middle may come to lie some points beside the finger; within the edge's 22 pt will do.)
    assert abs(at[0] - x) < 20.0 and abs(at[1] - y) < 20.0, "the puck lies at %r, not %r" % (
        at, (x, y))
    return at


def test_the_puck_on_the_width_edge_is_dragged_and_not_the_edge(b):
    _open(b)
    home = _puck(b).center
    try:
        e = b.dock_edge()
        at = _put(b, e["x"], home[1] - 250.0)
        assert b.dock_edge()["width"] == e["width"], "putting the puck there moved the edge"
        b.drag(at, (at[0] - 150.0, at[1]), ms=500, settle=0.8)
        assert b.dock_edge()["width"] == e["width"], "the puck's drag moved the edge"
        now = _puck(b).center
        assert abs(now[0] - at[0] + 150.0) < 14.0, "the puck went from %r to %r" % (at, now)
    finally:
        b.drag(_puck(b).center, home, ms=700, end_hold_ms=300, settle=0.8)
        heights._close(b)
        b.reset()


def test_the_puck_on_a_gap_is_dragged_and_not_the_gap(b):
    _open(b)
    home = _puck(b).center
    try:
        gap = heights._handles(b)[0]
        at = _put(b, heights._middle(b), gap.y)
        assert heights._handles(b)[0].above == gap.above, "putting the puck there moved the gap"
        b.drag(at, (at[0], at[1] + 90.0), ms=500, settle=0.8)
        assert heights._handles(b)[0].above == gap.above, "the puck's drag moved the gap"
        now = _puck(b).center
        assert abs(now[1] - at[1] - 90.0) < 14.0, "the puck went from %r to %r" % (at, now)
    finally:
        b.drag(_puck(b).center, home, ms=700, end_hold_ms=300, settle=0.8)
        heights._close(b)
        b.reset()
