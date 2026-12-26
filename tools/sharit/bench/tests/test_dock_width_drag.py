# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- The panes' column dragged wider and narrower at its leading edge (UX rule 14, sculpt
12-21; the user: "use your finger and touch, or your pencil or your mouse ... and click, tap, and
drag to make it wider ... the same way you do the drawer").

ONE width for the column; a sideways drag that goes down within 22 pt of the edge (a 44 pt zone)
sets it; 280 pt at the narrowest, as wide as leaves the viewport 400 pt; a double tap puts the
default back. The Outliner and Properties lay out at any width, and the 3D view's region gives
the column its room. The frame keeps the width (`frame_set_dock_width`, editors'); the edge is
`sharit_dock_edge.mm`."""

import time

NARROWEST = 280.0
VIEWPORT_LEAST = 400.0


def _open_both(b):
    b.reset("TOUCH")
    b.dock_edge(default=True)
    for name in ("Outliner", "Properties"):
        b.tap(b.one(text=name, cls="SKToggleButton"), settle=0.6)
    b.wait_for(text="Cube", cls="SHOutlinerRowView")
    time.sleep(0.5)
    e = b.dock_edge()
    assert e["shown"] == 1, "with the Outliner and Properties open the edge is not shown: %r" % e
    return e


def _close_both(b):
    b.dock_edge(default=True)
    b.reset("TOUCH")


def _drag(b, e, dx, pencil=False):
    """A sideways drag from the edge's zone, 6 pt into the viewport, at the column's middle."""
    y = (e["top"] + e["bottom"]) / 2.0
    start = (e["x"] - 6.0, y)
    end = (e["x"] - 6.0 + dx, y)
    if pencil:
        b.pencil_path([start, end], ms=500)
    else:
        b.drag(start, end, ms=500)
    time.sleep(0.6)
    return b.dock_edge()


def _drag_to_left(b, e, pencil=False):
    """A sideways drag from the edge's zone to x 120: past the widest, and clear of the tool
    column (a drag ending over the tool column: see the hand-off's finding)."""
    return _drag(b, e, 120.0 - (e["x"] - 6.0), pencil)


def _region_width(b):
    """The 3D view's region width in screen points."""
    x, y, w, h = b.view3d()["region"]
    return b.region_point(x + w, y)[0] - b.region_point(x, y)[0]


def test_a_drag_at_the_edge_widens_and_narrows_the_panes(b):
    e = _open_both(b)
    try:
        wide = _drag(b, e, -80.0)
        back = _drag(b, wide, 80.0)
    finally:
        _close_both(b)
    assert abs(wide["width"] - (e["width"] + 80.0)) <= 6.0, (
        "dragged 80 pt toward the viewport, the column went from %.0f to %.0f pt" % (
            e["width"], wide["width"]))
    assert abs(wide["x"] - (e["x"] - 80.0)) <= 6.0, "the edge did not follow: %r" % wide
    assert abs(back["width"] - e["width"]) <= 6.0, (
        "dragged back, the column is %.0f pt, not %.0f" % (back["width"], e["width"]))


def test_the_width_stops_at_280_and_where_the_viewport_keeps_400(b):
    e = _open_both(b)
    try:
        narrow = _drag(b, e, 300.0)
        narrow2 = _drag(b, narrow, 60.0)
        b.dock_edge(default=True)
        time.sleep(0.4)
        e2 = b.dock_edge()
        wide = _drag_to_left(b, e2)
        region = _viewport_room(b, wide)
        wide2 = _drag_to_left(b, wide)
    finally:
        _close_both(b)
    assert abs(narrow["width"] - NARROWEST) <= 1.0 and abs(narrow2["width"] - NARROWEST) <= 1.0, (
        "the narrowest is %.0f then %.0f pt, not 280" % (narrow["width"], narrow2["width"]))
    assert region >= VIEWPORT_LEAST - 1.0, "at the widest the viewport is %.0f pt" % region
    assert wide2["width"] <= wide["width"] + 1.0, "past the widest it grew: %r %r" % (wide, wide2)
    assert wide["width"] > e2["width"] + 50.0, "the widest is no wider than the default: %r" % wide


def test_a_double_tap_on_the_edge_puts_the_default_width_back(b):
    e = _open_both(b)
    try:
        wide = _drag(b, e, -100.0)
        y = (wide["top"] + wide["bottom"]) / 2.0
        b.double_tap((wide["x"] - 6.0, y), settle=0.8)
        after = b.dock_edge()
    finally:
        _close_both(b)
    assert abs(after["width"] - after["default"]) <= 1.0, (
        "after a double tap the column is %.0f pt, the default %.0f" % (after["width"],
                                                                       after["default"]))


def _laid_inside(b, e):
    """The Outliner's rows and Properties' tab rail stand inside, or beside, the column."""
    rows = [v for v in b.find(cls="SHOutlinerRowView") if v.visible[2] > 0]
    left, right = e["x"], e["x"] + e["width"]
    bad = [v for v in rows if v.frame[0] < left - 1.0 or v.frame[0] + v.frame[2] > right + 1.0]
    return rows, bad


def test_the_outliner_and_properties_lay_out_at_280_and_at_the_widest(b):
    e = _open_both(b)
    try:
        narrow = _drag(b, e, 400.0)
        rows_n, bad_n = _laid_inside(b, narrow)
        b.dock_edge(default=True)
        time.sleep(0.4)
        wide = _drag_to_left(b, b.dock_edge())
        rows_w, bad_w = _laid_inside(b, wide)
        props = [v for v in b.find(cls="SKSection") if v.frame[0] >= wide["x"] - 1.0]
    finally:
        _close_both(b)
    assert rows_n and not bad_n, "at 280 pt the Outliner's rows stand outside it: %r" % bad_n
    assert rows_w and not bad_w, "at the widest the Outliner's rows stand outside it: %r" % bad_w
    assert props, "at the widest Properties shows no panel in the column"


def _viewport_room(b, e):
    """The viewport left of the column, beside the tool column: from the tool column's right edge
    to the column's leading edge. (Blender's 3D region itself is the window's whole width: the
    panes lie over it, as they did before the drag.)"""
    # (The tool column's sections: glass groups at the window's left edge, under the top row; not
    # the puck's dot beside Undo, which is glass too.)
    tools = [v for v in b.find(cls="SKGlassView") if v.frame[0] < 30 and v.frame[1] > 90
             and 0 < v.frame[2] < 100]
    right = max(v.frame[0] + v.frame[2] for v in tools)
    return e["x"] - right


def test_the_viewport_beside_the_column_keeps_its_room(b):
    e = _open_both(b)
    try:
        before = _viewport_room(b, e)
        wide = _drag(b, e, -100.0)
        after = _viewport_room(b, wide)
        widest = _drag_to_left(b, wide)
        least = _viewport_room(b, widest)
    finally:
        _close_both(b)
    assert abs((before - after) - (wide["width"] - e["width"])) <= 2.0, (
        "the column grew %.0f pt and the viewport beside it went from %.0f to %.0f" % (
            wide["width"] - e["width"], before, after))
    assert least >= VIEWPORT_LEAST - 1.0, (
        "at the widest the viewport beside the tool column is %.0f pt" % least)


def test_a_pencil_drag_at_the_edge_widens_the_panes(b):
    e = _open_both(b)
    try:
        wide = _drag(b, e, -60.0, pencil=True)
    finally:
        _close_both(b)
    assert abs(wide["width"] - (e["width"] + 60.0)) <= 6.0, (
        "a Pencil drag of 60 pt took the column from %.0f to %.0f pt" % (e["width"],
                                                                        wide["width"]))
