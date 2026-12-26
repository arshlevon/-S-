# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd and render, 12-25) What a finger touched is freed once it is gone: a window (Blender's
own Preferences) after it closed, a native canvas after its editor went. A `UITouch` keeps its
window for as long as anybody keeps the touch, lifted too; the window's own book of the fingers now
down (`pair_down`, `GHOST_WindowIOS.mm`) kept the last one, so each window touched and closed stayed
(some 63 MB). A canvas has such books too (`sharit_editor_canvas.mm`) and was freed all the same
(measured on the build before the fix): its tests hold that.

Judged by a weak reference to the window or view, which reads nil once it is freed. UIKit itself
keeps the last touch's window until the next touch (measured 12-04), so a tap in the main window
comes first, as a person goes on there."""

import time

import prefs_steps as prefs
import test_canvas_touches_node as node
import test_node_canvas_acts as acts
import test_node_walk as walk
import test_pencil_after_a_window as closed
from test_geometry_nodes import open_node_editor, steps

_CANVASES = r"""
_objc.object_getClassName.restype = ctypes.c_char_p
_objc.object_getClassName.argtypes = [ctypes.c_void_p]
def _all(array):
    return [_msg(array, b'objectAtIndex:', i, argtypes=(ctypes.c_ulong,))
            for i in range(_msg(array, b'count', restype=ctypes.c_ulong))]
def _under(view):
    found = [view] if _objc.object_getClassName(view) == b'SHCanvasView' else []
    for _v in _all(_msg(view, b'subviews')):
        found += _under(_v)
    return found
result = [c for w in _all(_msg(_scene, b'windows')) for c in _under(w)]
"""


def _watch(b, address):
    """A weak reference to the object at `address`, for `closed._closed_window_freed`."""
    b.py(b._OBJC + closed._WEAK + (
        "builtins._sharit_closed_window = ctypes.c_void_p(0)\n"
        "_objc.objc_initWeak(ctypes.addressof(builtins._sharit_closed_window), %d)\n"
        "result = 1" % address), window=False)


def _assert_freed(b, what):
    for _ in range(2):
        b.tap(b.view3d_point(0.5, 0.5))
    b.wait_until(lambda: closed._closed_window_freed(b), timeout=10.0, what=what + " freed")


def _open_touched_preferences(b):
    """Blender's own Preferences, its list dragged by a finger; where the finger was."""
    before = set(closed._windows(b))
    prefs.open_blender_by_script(b, "INTERFACE")
    time.sleep(1.0)
    new = [w for w in closed._windows(b) if w not in before]
    assert len(new) == 1, "Preferences' iPad window: %r" % (new,)
    _watch(b, new[0])
    top, bottom = closed._preferences_region_band(b)
    # (The list's left margin: no control there for the drag to change.)
    left = b.py("_w = bpy.context.window_manager.windows[-1]\n"
                "result = next(r.x for a in _w.screen.areas if a.type == 'PREFERENCES' "
                "for r in a.regions if r.type == 'WINDOW')", window=False) / b.scale
    at = (left + 5.0, (top + bottom) / 2.0)
    b.drag(at, (at[0], at[1] - 60.0), ms=300)
    return at


def test_a_window_a_finger_touched_is_freed_after_it_closes(b):
    _open_touched_preferences(b)
    b.tap(b.one(text="Done", cls="UIButton"))
    b.wait_gone(text="Done", cls="UIButton")
    time.sleep(1.0)
    _assert_freed(b, "the closed window")


def test_a_window_closed_while_another_finger_rests_on_it_is_freed(b):
    """The second finger is still down as the window closes, and lifts well after."""
    at = _open_touched_preferences(b)
    done = b.one(text="Done", cls="UIButton").center
    b.touch([(0, 2, "b", at[0], at[1]), (600, 1, "b", done[0], done[1]),
             (670, 1, "e", done[0], done[1]), (2500, 2, "e", at[0], at[1])])
    b.wait_gone(text="Done", cls="UIButton")
    time.sleep(1.0)
    _assert_freed(b, "the window closed under a resting finger")


def _touch_the_canvas(b, p):
    """The node editor's canvas tapped and dragged at `p`, and watched: the smallest one that holds
    the point (a canvas of another editor may lie elsewhere on screen)."""
    canvases = b.py(b._OBJC + _CANVASES)
    assert canvases, "no native canvas on screen"
    _watch(b, b.py(b._OBJC + (
        "def _at(c):\n"
        "    _r = _msg(c, b'convertRect:toView:', _msg(c, b'bounds', restype=_Rect), None,\n"
        "              restype=_Rect, argtypes=(_Rect, ctypes.c_void_p))\n"
        "    return _r.x <= %r <= _r.x + _r.w and _r.y <= %r <= _r.y + _r.h, _r.w * _r.h, c\n"
        "result = min(v[1:] for v in map(_at, %r) if v[0])[1]" % (p[0], p[1], canvases))))
    b.tap(p)
    b.drag(p, (p[0] + 40.0, p[1]), ms=300)
    assert not closed._closed_window_freed(b), "the canvas is gone while it is shown"


def test_a_canvas_a_finger_touched_is_freed_after_its_editor_goes(b):
    """The node editor full screen becomes a 3D view."""
    b.work_with("FINGERS")
    open_node_editor(b, node.SETUP)
    time.sleep(0.8)
    _touch_the_canvas(b, node._empty_place(b))
    b.py("_a = [a for a in bpy.context.window.screen.areas if a.type == 'NODE_EDITOR' and "
         "a.x >= 0][0]\n_a.type = 'VIEW_3D'\nresult = 1")
    time.sleep(1.5)
    _assert_freed(b, "the node editor's canvas")


def test_a_canvas_in_the_drawer_a_finger_touched_is_freed_after_the_drawer_closes(b):
    """As a person does: the node editor in the drawer, touched, the drawer closed, and the
    workspace left."""
    b.work_with("FINGERS")
    walk._open(b, acts.SETUP)
    _touch_the_canvas(b, acts._empty(b))
    steps.toggle(b, "Drawer")
    time.sleep(1.0)
    steps.switch_workspace(b, "Layout")
    time.sleep(1.5)
    _assert_freed(b, "the canvas of the drawer")
