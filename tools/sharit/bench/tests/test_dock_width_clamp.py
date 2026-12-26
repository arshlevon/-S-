# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-21, the user's rule 14) The dock's column is never so wide that the viewport
keeps less than 400 pt beside the tool column, whatever asks for the width.

Rule 14 (notes/ux-1221-toolbar/PLAN.md): the panes' column is dragged from 280 pt to as wide as
leaves the viewport 400 pt. Sculpt's drag found the widest clamp wrong about one run in three
(the 400 pt counted from x 26, not from the tool column's right edge at 66.5): a window resize
clamps without a drag too, so the frame's own clamp is tested here, through the frame alone
(`SHARIT_benchDockWidth`, `sharit_screen_frame.cc`), many times, across workspace switches (each
lays the screen and the native chrome out again)."""

import time

import test_dock_stack as ds
import workspace_steps as steps

WIDTH = ("import ctypes\n"
         "_f = ctypes.CDLL(None).SHARIT_benchDockWidth\n"
         "_f.argtypes = [ctypes.c_float]\n"
         "_f.restype = ctypes.c_float\n"
         "result = float(_f(%r))")
VIEWPORT = 400.0


def _tool_column_right(b):
    """The tool column's right edge: its own container (`SHToolsMerge`, the tools' glass and the
    Tools button's), in any mode."""
    merge = b.one(cls="SHToolsMerge")
    return merge.frame[0] + merge.frame[2]


def test_the_widest_column_asked_while_the_tool_column_glows_leaves_the_viewport_400_pt(b):
    """The fault's own conditions (the trace of 12-21): the tool column's scroll glow
    (`tools.scroll.glow`, which reaches past the column) shows while a finger drags the column in
    Sculpt Mode; the widest column asked then was clamped from the glow's edge, not the column's,
    and nothing laid it out again after. The finger rests on the column while the width is asked;
    once it lifts, the viewport must keep 400 pt beside the column's own glass."""
    import threading
    import sculpt_steps as s
    b.reset()
    s.ball(b)
    s.sculpt_mode(b)
    found = []
    try:
        ds._set(b, "Outliner", True)
        for attempt in range(3):
            b.py(WIDTH % (340.0,))
            time.sleep(0.6)
            column = b.one(cls="SHToolScrollView")
            sx, sy, sw, sh = column.frame
            assert column.get("scroll") and column["scroll"][3] > sh + 1, \
                "the tool column does not scroll here: %r" % (column.get("scroll"),)
            x = sx + sw / 2
            finger = threading.Thread(target=lambda: b.drag((x, sy + sh * 0.8), (x, sy + sh * 0.3),
                                                            ms=500, end_hold_ms=2500, settle=0.0))
            finger.start()
            time.sleep(1.0)
            glowing = any(v.get("id") == "tools.scroll.glow" for v in b.views(refresh=True))
            b.py(WIDTH % (4000.0,))
            finger.join(timeout=15.0)
            time.sleep(1.5)
            slot = ds._slots(b)["Outliner"]
            found.append((glowing, round(slot[0] - _tool_column_right(b), 1)))
        assert any(g for g, _ in found), "the glow never showed during the drag: %r" % found
        assert all(abs(v - VIEWPORT) < 1.5 for _, v in found), \
            "the viewport beside the tool column after a widest ask during the glow: %r" % found
    finally:
        b.py(WIDTH % (340.0,))
        ds._close_all(b)
