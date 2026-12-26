# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-23, 1.06 M6's leftover) The right button pressed while a left drag runs cancels
the drag, as in Blender on a Mac.

Blender's keymap (`blender_default.py`): RIGHTMOUSE is CANCEL in "Transform Modal Map" and in the box
select's map ("Gesture Box"). A left drag started on a thing moves it (`transform.translate`), the
right button puts it back where it was, and letting both go confirms nothing.

The mouse's touch stays one touch in UIKit while its buttons change, so each sample carries the
buttons held then ("p1" the left one, "p3" both)."""

import time

import test_canvas_touches_anim as anim
import test_mouse_2d_editors as two
import test_mouse_buttons as mb
import test_mouse_checklist as mc
import test_mouse_checklist_more as more


def _drag_then_right(b, start, end, settle=0.8):
    """The left button down at `start`, the drag to `end`; there the right one pressed and let go
    with the left still held, then the left let go too."""
    (x0, y0), (x1, y1) = b._point(start), b._point(end)
    samples = [(0, 1, "b", x0, y0, "p1")]
    for i in range(1, 25):
        t = i / 24.0
        samples.append((16 * i, 1, "m", x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, "p1"))
    for i, held in enumerate(("p1", "p3", "p3", "p3", "p1", "p1", "p1")):
        samples.append((450 + 60 * i, 1, "m", x1 + 0.5 * (i % 2), y1, held))
    samples.append((900, 1, "e", x1, y1, "p1"))
    hit = b.touch(samples)
    time.sleep(settle)
    return hit


def _nothing_left(b):
    assert not b.py(mc.MODAL), "a tool still runs: %r" % b.py(mc.MODAL)
    opened = more._menu_open(b)
    more._close(b)
    assert not opened, "the right button opened a menu instead of only cancelling"


def test_in_the_3d_view_it_puts_the_gizmos_move_back(b):
    mc._cube(b)
    b.py(mc.MOVE_TOOL)
    time.sleep(0.5)
    b.views()
    arrow = b.py(mc.X_ARROW)
    assert arrow, "the Move gizmo's X arrow takes hold nowhere along X from the Cube"
    x, y = b.region_point(arrow[0], arrow[1])
    was = b.py(mc.LOCATION)
    try:
        _drag_then_right(b, (x, y), (x + 90.0, y - 40.0))
        now = b.py(mc.LOCATION)
        assert now == was, "the move was not cancelled: %r -> %r" % (was, now)
        _nothing_left(b)
        b.mouse_drag((x, y), (x + 90.0, y - 40.0), ms=500, settle=0.6)
        assert b.py(mc.LOCATION) != was, "a plain drag moves nothing either: this proves nothing"
    finally:
        mc._stop_modal(b)


def test_in_the_3d_view_it_drops_the_box_select(b):
    view = mb._setup(b, "TOUCH")
    b.py(mb.DESELECT)
    time.sleep(0.3)
    x0, y0, x1, y1 = view["cube"]
    start, end = (x0 - 60.0, y0 - 60.0), (x1 + 40.0, y1 + 40.0)
    _drag_then_right(b, start, end)
    assert b.py(more.SELECTED) == [], "the cancelled box selected %r" % b.py(more.SELECTED)
    _nothing_left(b)
    b.mouse_drag(start, end, ms=500, settle=0.6)
    assert b.py(more.SELECTED), "a plain drag selects nothing either: this proves nothing"


def test_in_the_graph_editor_it_puts_a_moved_key_back(b):
    x, y = two._graph(b)
    b.mouse_click((x, y), settle=0.5)
    was = b.py(anim.KEYS)
    _drag_then_right(b, (x, y), (x + 60.0, y - 20.0))
    now = b.py(anim.KEYS)
    assert now == was, "the key's move was not cancelled: %r -> %r" % (was, now)
    _nothing_left(b)


def test_in_the_dope_sheet_it_puts_a_moved_key_back(b):
    anim._editor(b, "DOPESHEET", "action.view_all")
    b.py(anim.DESELECT_KEYS)
    x, y = anim._dope_point(b, "DOPESHEET", 10)
    b.mouse_click((x, y), settle=0.5)
    was = b.py(anim.KEYS)
    _drag_then_right(b, (x, y), (x + 60.0, y))
    now = b.py(anim.KEYS)
    assert now == was, "the key's move was not cancelled: %r -> %r" % (was, now)
    _nothing_left(b)
