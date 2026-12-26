# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-23, the master's W1 and W2 from the user's run on build L) The mouse wheel
in the 2D editors as in Blender on a Mac.

W2: "the middle mouse wheel does not zoom ... in the timeline" (the Animation workspace, whose
drawer shows the Dope Sheet in 5.3). In Touch the Timeline's, Dope Sheet's and Graph Editor's main
region is a native canvas, and its two-finger pan took the wheel's scroll as a pan. Blender's
keymap (View2D): the wheel zooms (`view2d.zoom_in`/`zoom_out`). The tests turn the wheel inside
that region, through the canvas as UIKit's scroll goes.

W1: Shift and the mouse wheel are Blender's Shift and the vertical wheel.

The user, with a real mouse: Shift and the wheel scrolled the Timeline and the Graph Editor
sideways. The pointer log showed why: with Shift held iPadOS itself turns the wheel sideways (the
lines carry dx and no dy), and the scroll's own modifier flags don't say Shift. macOS does the
same, and Blender's Cocoa code turns such a step back into Shift and the vertical wheel by its
own modifier state (`GHOST_SystemCocoa.mm`). Blender's keymap (`blender_default.py`, View2D):
Shift and the wheel is `view2d.scroll_up`/`scroll_down`; a sideways wheel
(WHEELLEFTMOUSE/WHEELRIGHTMOUSE) is `scroll_left`/`scroll_right`.

The test holds Shift on the keyboard only (Blender's key state, as on the iPad) and turns the
wheel sideways with no flags on the wheel, as iPadOS gives it."""

import test_drawer_headers_anim as anim
import test_drawer_name_picks as names
import test_mouse_wheel as mw

GRAPH = ("_s = %r\n"
         "_w = bpy.context.window\n"
         "_a = [a for a in _w.screen.areas if a.ui_type == 'FCURVES']\n"
         "_r = [r for r in _a[0].regions if r.type == 'WINDOW'][0] if _a else None\n"
         "result = None if _r is None else {\n"
         "    'at': [(_r.x + _r.width / 2) / _s, (_w.height - _r.y - _r.height / 2) / _s],\n"
         "    'corner': list(_r.view2d.region_to_view(0, 0))}")


def _graph(b):
    """Layout in Desktop, its Timeline made a Graph Editor; its region and its view's corner."""
    b.reset("CLASSIC")
    b.py("_w = bpy.context.window\n"
         "_a = [a for a in _w.screen.areas if a.type == 'DOPESHEET_EDITOR' and a.ui_type == 'TIMELINE'][0]\n"
         "_a.ui_type = 'FCURVES'")
    got = b.py(GRAPH % (b.scale,))
    assert got, "no Graph Editor"
    return got


def test_shift_held_and_a_sideways_wheel_scroll_the_graph_editor_up_or_down(b):
    before = _graph(b)
    x, y = before["at"]
    took = mw._with_key(b, mw.SHIFT, lambda _bit: [mw._wheel(b, x, y, 0, sideways=1, flags=0)
                                                   for _ in range(3)])
    assert took == [1, 1, 1], took
    b.wait_until(lambda: abs(b.py(GRAPH % (b.scale,))["corner"][1] - before["corner"][1]) > 1e-4,
                 timeout=5.0, what="the Graph Editor scrolling up or down (corner %r)" % (
                     before["corner"],))
    after = b.py(GRAPH % (b.scale,))
    assert abs(after["corner"][0] - before["corner"][0]) < 1e-4, \
        "Shift and the wheel scrolled sideways: %r -> %r" % (before["corner"], after["corner"])


def test_a_sideways_wheel_with_no_modifier_still_scrolls_sideways(b):
    """(A trackpad-less sideways wheel, a tilt wheel: Blender's WHEELLEFT/RIGHT, unchanged.)"""
    before = _graph(b)
    x, y = before["at"]
    took = [mw._wheel(b, x, y, 0, sideways=1, flags=0) for _ in range(3)]
    assert took == [1, 1, 1], took
    b.wait_until(lambda: abs(b.py(GRAPH % (b.scale,))["corner"][0] - before["corner"][0]) > 1e-4,
                 timeout=5.0, what="the Graph Editor scrolling sideways (corner %r)" % (
                     before["corner"],))


# The animation editor on screen: its mode, its main region's middle, the frames it shows.
ANIM = ("_s = %r\n"
        "_w = bpy.context.window\n"
        "_a = [a for a in _w.screen.areas if a.type == 'DOPESHEET_EDITOR' and a.width > 100\n"
        "      and a.height > 40 and a.y >= 0 and a.x >= 0 and a.x < _w.width]\n"
        "_r = [r for r in _a[0].regions if r.type == 'WINDOW'][0] if _a else None\n"
        "result = None if _r is None else {\n"
        "    'mode': _a[0].ui_type,\n"
        "    'at': [(_r.x + _r.width / 2) / _s, (_w.height - _r.y - _r.height / 2) / _s],\n"
        "    'shows': [_r.view2d.region_to_view(0, 0)[0], _r.view2d.region_to_view(_r.width, 0)[0]]}")


def _zooms_in_the_drawer(b, workspace):
    """The wheel turned three lines away from you inside the drawer's animation editor (Touch):
    Blender's zoom in, at the pointer."""
    names._drawer_open(b, workspace)
    before = b.py(ANIM % (b.scale,))
    assert before, "no animation editor in %s's drawer" % workspace
    x, y = before["at"]
    width = lambda t: t["shows"][1] - t["shows"][0]
    took = [mw._wheel(b, x, y, 1) for _ in range(3)]
    assert took == [1, 1, 1], "the wheel over the %s was not Blender's: %r" % (before["mode"], took)
    b.wait_until(lambda: width(b.py(ANIM % (b.scale,))) < width(before) * 0.95, timeout=5.0,
                 what="the %s zooming in (it showed %r)" % (before["mode"], before["shows"]))


def test_the_wheel_zooms_the_animation_workspaces_drawer_in_touch(b):
    _zooms_in_the_drawer(b, "Animation")


def test_the_wheel_zooms_layouts_timeline_in_touch(b):
    _zooms_in_the_drawer(b, "Layout")


def test_a_wheel_over_the_catalog_list_is_the_lists(b):
    """A native list over an editor scrolls itself: the drawer's Asset Browser catalogs."""
    anim._layout_with(b, "Asset Browser", "ASSETS")
    table = b.wait_for(text="Catalogs", cls="UITableView", timeout=8.0)
    x, y, w, h = table.frame
    assert mw._wheel(b, x + w / 2.0, y + h / 2.0, 1) == 0, "Blender took the list's wheel"
