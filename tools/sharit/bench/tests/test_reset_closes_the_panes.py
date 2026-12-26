# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-24) Every test begins with the dock's panes closed.

The app keeps an open pane when a new 3D view comes, as it should for a person changing workspace.
The bench's reset loads a file, which is a new 3D view too: a test that left the N Panel open
(keyboard.keys_go_to_the_editor_last_touched presses N) gave it to every test after it."""

import time

import test_dock_width_follows as dw

SIDEBAR = ("result = [a.spaces.active.show_region_ui for a in bpy.context.window.screen.areas"
           " if a.type == 'VIEW_3D']")


def _open_panes(b):
    return [n for n in dw.PANES if b.py(dw.SET_PANE % (n, -1)) == 1]


def test_a_sidebar_opened_with_n_is_closed_by_the_reset(b):
    b.reset()
    assert b.py(SIDEBAR) == [False], "the sidebar is open at the start"
    b.tap(b.view3d_point(0.5, 0.25), settle=0.5)
    b.key("n", settle=1.0)
    assert b.py(SIDEBAR) == [True], "N did not open the sidebar"
    b.reset()
    time.sleep(1.0)  # (The pane that was kept opened the new view's sidebar a moment later.)
    assert b.py(SIDEBAR) == [False], "the sidebar is still open after the reset"
    assert _open_panes(b) == [], "open after the reset: %r" % _open_panes(b)


def test_every_pane_left_open_is_closed_by_the_reset(b):
    b.reset()
    for names in (("NPanel", "Addons"), ("Outliner", "Properties")):
        dw._panes(b, names)
        b.reset()
        time.sleep(1.0)
        assert _open_panes(b) == [], "%r left open: open after the reset: %r" % (
            names, _open_panes(b))
        assert b.py(SIDEBAR) == [False], "%r left open: the sidebar is open" % (names,)
