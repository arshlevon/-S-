# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The bench's own `reset()`: the puck a test before dragged somewhere is home again. Its place is
kept across launches ("a moved puck stays moved"), and its dot near the 3D view's middle took the
next test's finger (LAND69, copy 1: `two_fingers_in_tools.one_finger_during_a_transform_drives_the_
tool_not_the_view` dragged the dot, not the selection)."""


def _dot(b):
    x, y, w, h = b.one(cls="SKPuck").frame
    return x + w / 2.0, y + h / 2.0


def test_a_puck_left_in_the_view_is_home_after_a_reset(b):
    b.reset()
    home = _dot(b)
    centre = b.view3d_point(0.5, 0.5)
    b.drag(home, (centre[0] + 25.0, centre[1] + 27.0), ms=600)
    left = _dot(b)
    assert abs(left[0] - centre[0]) < 60.0 and abs(left[1] - centre[1]) < 60.0, (
        "the drag did not move the puck: %r" % (left,))
    b.reset()
    now = _dot(b)
    print("PUCK home %r left %r after %r" % (home, left, now))
    assert abs(now[0] - home[0]) < 3.0 and abs(now[1] - home[1]) < 3.0, (
        "the puck is still where the test before left it: %r" % (now,))
