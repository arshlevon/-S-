# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-24, A65) A finger that rests on the gap between two panes, or on the panes'
width edge, and then drags still resizes: Blender's own hold (0.45 s) does not begin there. A row's own
hold beside the edge stays the row's."""

import test_dock_pane_heights as heights
import test_resize_reach_lets_holds_through as holds


def test_a_finger_that_rests_on_the_gap_and_then_drags_moves_it(b):
    try:
        holds._outliner(b)
        gap = heights._handles(b)[0]
        x = heights._middle(b)
        b.drag((x, gap.y), (x, gap.y + 60.0), ms=600, hold_ms=1000, settle=0.8)
        moved = heights._handles(b)[0].above - gap.above
        assert abs(moved - 60.0) <= 4.0, "a 60 pt drag after a rest moved the gap by %.0f pt" % moved
    finally:
        holds._end(b)


def test_a_finger_that_rests_on_the_width_edge_and_then_drags_moves_it(b):
    try:
        e = holds._outliner(b)
        y = e["top"] + (e["bottom"] - e["top"]) * 0.7
        x = e["x"] - 3.0
        b.drag((x, y), (x - 50.0, y), ms=600, hold_ms=1000, settle=0.8)
        grew = b.dock_edge()["width"] - e["width"]
        assert abs(grew - 50.0) <= 4.0, "a 50 pt drag after a rest widened by %.0f pt" % grew
    finally:
        holds._end(b)


def test_a_finger_that_rests_in_the_viewport_beside_the_edge_still_moves_it(b):
    """16 pt from the edge, over the 3D View: this worked before too, and stays."""
    try:
        e = holds._outliner(b)
        y = e["top"] + (e["bottom"] - e["top"]) * 0.7
        x = e["x"] - 16.0
        b.drag((x, y), (x - 50.0, y), ms=600, hold_ms=1000, settle=0.8)
        grew = b.dock_edge()["width"] - e["width"]
        assert abs(grew - 50.0) <= 4.0, "a 50 pt drag after a rest widened by %.0f pt" % grew
    finally:
        holds._end(b)


def test_a_hold_on_a_row_right_at_the_width_edge_opens_its_menu(b):
    """4 pt into the Outliner: only Blender's hold gives way at the edge, never a row's."""
    try:
        e = holds._outliner(b)
        row = holds._row(b, "Cube")
        assert not b.find(cls=holds.MENU)
        holds._hold(b, e["x"] + 4.0, row.center[1])
        assert b.find(cls=holds.MENU), "a hold 4 pt in from the edge opened no menu"
        assert b.dock_edge()["width"] == e["width"], "the hold moved the edge"
    finally:
        holds._end(b)
