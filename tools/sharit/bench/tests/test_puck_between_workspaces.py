# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""A puck the person dragged stands where they left it, also after a workspace whose drawer took
its place (usd, 12-25). UV Editing's drawer on the left moved the dot beside it, the tool column
moved it on, and that second move was read as the person's own: back in Layout the dot stood in the
middle of the 3D view, and in every workspace after it too."""

import time

import workspace_steps as steps


def _dot(b):
    x, y, w, h = b.one(cls="SKPuck").frame
    return x + w / 2.0, y + h / 2.0


def test_a_puck_the_person_moved_is_in_its_place_again_after_uv_editing(b):
    b.reset()
    steps.switch_workspace(b, "Layout")
    home = _dot(b)
    try:
        b.drag(home, (home[0], b.view3d_point(0.5, 0.5)[1]), ms=700)
        time.sleep(0.8)
        put = _dot(b)
        assert home[1] - put[1] > 200.0, "the drag did not move the puck: %r" % (put,)
        for name in ("UV Editing", "Shading"):
            steps.switch_workspace(b, name)
            time.sleep(1.0)
            there = _dot(b)
            assert name != "UV Editing" or there[0] - put[0] > 200.0, (
                "UV Editing's drawer did not move the puck: %r" % (there,))
            steps.switch_workspace(b, "Layout")
            time.sleep(1.2)
            now = _dot(b)
            assert abs(now[0] - put[0]) < 4.0 and abs(now[1] - put[1]) < 4.0, (
                "after %s the puck stands at %r, the person left it at %r" % (name, now, put))
    finally:
        steps.switch_workspace(b, "Layout")
        b.reset()  # (Its saved place goes, and it is home again.)
