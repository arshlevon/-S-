# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-22, beta 1.06 Track M: M2) A mouse wheel is Blender's wheel at the pointer,
in both styles (the user's rule for 1.06: "a mouse behaves as Blender's mouse"; the hands run of
12-22: "The wheel does nothing" over the 3D view, with a key held, and in Bevel: lines 1, 21, 24).

Blender's keymap (`blender_default.py`): the wheel zooms the 3D view and a 2D editor; over a 2D
editor Ctrl and the wheel scroll it sideways, Shift and the wheel up and down. (Ctrl or Shift and
the wheel pan the 3D view in Blender's legacy keymap only: in 5.3's own, nothing.) Native views keep their own scrolling (M6): a wheel
over one is UIKit's for that view, never Blender's as well.

How the bench gives a wheel: `GHOST_iosBenchPointer("wheel", ...)` (`GHOST_WindowIOS.mm`), the
method UIKit's wheel recognizer calls (the bench cannot make UIKit's scroll event); a key held
with it as the bench's keyboard holds one (`GHOST_iosBenchKey`), as a hand does. sculpt's
`test_mouse_checklist.py` has lines 1 and 24's wheel by `bench.wheel`."""

import time

import test_mouse_buttons as mb

WHEEL = ("import ctypes\n"
         "_f = ctypes.CDLL(None).GHOST_iosBenchPointer\n"
         "_f.restype = ctypes.c_int\n"
         "_f.argtypes = [ctypes.c_char_p, ctypes.c_float, ctypes.c_float, ctypes.c_int,\n"
         "               ctypes.c_float, ctypes.c_float, ctypes.c_uint32]\n"
         "result = _f(b'wheel', %r, %r, 0, %r, %r, %d)")
# The main 3D view's distance and where it looks (its pan).
VIEW = ("_w = bpy.context.window\n"
        "_a = max([a for a in _w.screen.areas if a.type == 'VIEW_3D'], key=lambda a: a.width * a.height)\n"
        "_v = _a.spaces.active.region_3d\n"
        "result = {'distance': _v.view_distance, 'location': list(_v.view_location),\n"
        "          'rotation': list(_v.view_rotation)}")
CTRL, SHIFT = (0xE0, 1 << 18), (0xE1, 1 << 17)


def _wheel(b, x, y, lines, sideways=0.0, flags=0):
    return b.py(WHEEL % (float(x), float(y), float(sideways), float(lines), flags))


def _with_key(b, key, fn):
    usage, bit = key
    b._keyboard(["down %d %d - -" % (usage, bit)])
    try:
        return fn(bit)
    finally:
        b._keyboard(["up %d 0 - -" % usage])


def _middle(view):
    x0, y0, x1, y1 = view["area"]
    return (x0 + x1) / 2.0, (y0 + y1) / 2.0 + 40.0


def _zooms(b, style):
    view = mb._setup(b, style)
    x, y = _middle(view)
    before = b.py(VIEW)
    assert _wheel(b, x, y, 2) == 1, "Blender's window did not take the wheel"
    b.wait_until(lambda: b.py(VIEW)["distance"] < before["distance"], timeout=5.0,
                 what="the wheel zooming in (distance %r)" % before["distance"])
    closer = b.py(VIEW)["distance"]
    assert _wheel(b, x, y, -2) == 1
    b.wait_until(lambda: b.py(VIEW)["distance"] > closer, timeout=5.0,
                 what="the wheel towards you zooming out")
    assert b.py(VIEW)["rotation"] == before["rotation"], "the wheel turned the view"


def test_the_wheel_zooms_the_3d_view_in_and_out_in_touch(b):
    _zooms(b, "TOUCH")


def test_the_wheel_zooms_the_3d_view_in_and_out_in_desktop(b):
    _zooms(b, "CLASSIC")


# The Timeline's WINDOW region in window points, and the frames it shows (its left and right).
TIMELINE = ("_s = %r\n"
            "_w = bpy.context.window\n"
            "_a = [a for a in _w.screen.areas if a.type == 'DOPESHEET_EDITOR' and a.ui_type == 'TIMELINE']\n"
            "_r = [r for r in _a[0].regions if r.type == 'WINDOW'][0] if _a else None\n"
            "result = None if _r is None else {\n"
            "    'at': [(_r.x + _r.width / 2) / _s, (_w.height - _r.y - _r.height / 2) / _s],\n"
            "    'shows': [_r.view2d.region_to_view(0, 0)[0], _r.view2d.region_to_view(_r.width, 0)[0]]}")


def _timeline(b):
    """Layout in Desktop (Blender draws its Timeline there); its region and the frames shown."""
    b.reset("CLASSIC")
    got = b.py(TIMELINE % (b.scale,))
    assert got, "no Timeline in Layout"
    return got


def test_the_wheel_over_the_timeline_zooms_it_in_desktop(b):
    """As Blender: the wheel over a 2D editor zooms it (`view2d.zoom_in`)."""
    before = _timeline(b)
    x, y = before["at"]
    assert _wheel(b, x, y, 2) == 1
    width = lambda t: t["shows"][1] - t["shows"][0]
    b.wait_until(lambda: width(b.py(TIMELINE % (b.scale,))) < width(before) - 1e-3, timeout=5.0,
                 what="the Timeline zooming in (shows %r)" % (before["shows"],))


def test_ctrl_and_the_wheel_scroll_the_timeline_sideways_in_desktop(b):
    """Checklist lines 3 and 21: with Ctrl held the wheel is Blender's Ctrl and wheel
    (`view2d.scroll_left`/`scroll_right`): the Timeline scrolls sideways and keeps its zoom. (In
    the 3D view Blender 5.3's keymap gives Ctrl and the wheel nothing but in its legacy keymap.)"""
    before = _timeline(b)
    x, y = before["at"]
    took = _with_key(b, CTRL, lambda bit: [_wheel(b, x, y, 2, flags=bit) for _ in range(2)])
    assert took == [1, 1], took
    b.wait_until(lambda: abs(b.py(TIMELINE % (b.scale,))["shows"][0] - before["shows"][0]) > 1e-3,
                 timeout=5.0, what="the Timeline scrolling (shows %r)" % (before["shows"],))
    after = b.py(TIMELINE % (b.scale,))
    w0, w1 = before["shows"][1] - before["shows"][0], after["shows"][1] - after["shows"][0]
    assert abs(w1 - w0) < 1e-2 * max(w0, 1.0), "Ctrl and the wheel zoomed the Timeline (%r -> %r)" % (
        before["shows"], after["shows"])


def test_a_wheel_over_a_native_control_is_left_to_it(b):
    """M6: the toolbar's Drawer button lies over Blender's window: a wheel there is UIKit's (its
    views scroll as they did), and Blender's window gets nothing."""
    mb._setup(b, "TOUCH")
    x, y, w, h = b.one(text="Drawer", cls="SKToggleButton").frame
    before = b.py(VIEW)
    assert _wheel(b, x + w / 2.0, y + h / 2.0, 2) == 0, "Blender's window took a wheel over a native view"
    time.sleep(0.5)
    assert b.py(VIEW)["distance"] == before["distance"], "the 3D view zoomed"
