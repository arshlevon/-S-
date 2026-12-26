# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- The panes' column's leading edge under a mouse (Track M, UX rule 14: "or your mouse
... and click ... and drag to make it wider"). The finger and Pencil tests are
`test_dock_width_drag.py`; these use the mouse's touch (`UITouchTypeIndirectPointer`, the
button mask), which is what UIKit hands the edge's recognizers from a mouse."""

import time

from test_dock_width_drag import _close_both, _open_both


def _mouse_drag(b, e, dx):
    y = (e["top"] + e["bottom"]) / 2.0
    b.mouse_drag((e["x"] - 6.0, y), (e["x"] - 6.0 + dx, y), ms=500)
    time.sleep(0.6)
    return b.dock_edge()


def test_a_mouse_left_drag_at_the_edge_widens_and_narrows_the_panes(b):
    e = _open_both(b)
    try:
        wide = _mouse_drag(b, e, -80.0)
        seen = dict(b.last_mouse or {})
        back = _mouse_drag(b, wide, 80.0)
    finally:
        _close_both(b)
    assert abs(wide["width"] - (e["width"] + 80.0)) <= 6.0, (
        "a mouse drag of 80 pt toward the viewport took the column from %.0f to %.0f pt "
        "(UIKit saw %r)" % (e["width"], wide["width"], seen))
    assert abs(back["width"] - e["width"]) <= 6.0, (
        "dragged back, the column is %.0f pt, not %.0f" % (back["width"], e["width"]))


def test_a_mouse_double_click_on_the_edge_puts_the_default_width_back(b):
    e = _open_both(b)
    try:
        wide = _mouse_drag(b, e, -100.0)
        y = (wide["top"] + wide["bottom"]) / 2.0
        b.mouse_click((wide["x"] - 6.0, y), settle=0.05)
        b.mouse_click((wide["x"] - 6.0, y), settle=0.8)
        after = b.dock_edge()
    finally:
        _close_both(b)
    assert abs(wide["width"] - after["default"]) > 50.0, "the drag did not widen it: %r" % wide
    assert abs(after["width"] - after["default"]) <= 1.0, (
        "after a mouse double click the column is %.0f pt, the default %.0f" % (
            after["width"], after["default"]))
