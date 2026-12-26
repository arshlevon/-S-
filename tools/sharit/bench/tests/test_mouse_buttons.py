# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-20, beta 1.06 Track M: M1 and M7) A mouse's buttons are Blender's mouse
buttons, in both styles (the user's rule for 1.06: "a mouse behaves as Blender's mouse").

Blender's manual (Selecting, Select Box): with the Select Box tool, a left drag from empty space
draws a box and selects what is inside it; a left click on empty space deselects everything.
Before 1.06 a click was a finger's tap and a left drag on empty space orbited, as a finger does.

How the bench gives a pointer: `GHOST_iosBenchPointer` (`GHOST_WindowIOS.mm`), where UIKit's
pointer touches (`UITouchTypeIndirectPointer`, with `UIEvent.buttonMask`) reach Blender's window;
the Mac bench cannot make UIKit's pointer events (sculpt, 12-15). Points are the window's.
A native control over Blender's window takes the pointer itself (UIKit's hit-test): the entry
then says so, and Blender gets nothing."""

import time

import workspace_steps as steps

POINTER = ("import ctypes\n"
           "_f = ctypes.CDLL(None).GHOST_iosBenchPointer\n"
           "_f.restype = ctypes.c_int\n"
           "_f.argtypes = [ctypes.c_char_p, ctypes.c_float, ctypes.c_float, ctypes.c_int,\n"
           "               ctypes.c_float, ctypes.c_float, ctypes.c_uint32]\n"
           "result = [_f(_k.encode(), _x, _y, _b, 0.0, 0.0, 0) == 1 for _k, _x, _y, _b in %r]")
PRIMARY = 1

# The main 3D view's cube on screen, in window points (top-left origin), the view's rotation,
# the active tool and what is selected.
VIEW = ("from bpy_extras.view3d_utils import location_3d_to_region_2d as _2d\n"
        "from mathutils import Vector as _V\n"
        "_s = %r\n"
        "_w = bpy.context.window\n"
        "_a = max([a for a in _w.screen.areas if a.type == 'VIEW_3D'], key=lambda a: a.width * a.height)\n"
        "_r = [r for r in _a.regions if r.type == 'WINDOW'][0]\n"
        "_v = _a.spaces.active.region_3d\n"
        "_ob = bpy.data.objects['Cube']\n"
        "_p = [_2d(_r, _v, _ob.matrix_world @ _V(c)) for c in _ob.bound_box]\n"
        "_pts = [((_r.x + p.x) / _s, (_w.height - _r.y - p.y) / _s) for p in _p]\n"
        "_box = [min(p[0] for p in _pts), min(p[1] for p in _pts),\n"
        "        max(p[0] for p in _pts), max(p[1] for p in _pts)]\n"
        "_area = [_r.x / _s, (_w.height - _r.y - _r.height) / _s,\n"
        "         (_r.x + _r.width) / _s, (_w.height - _r.y) / _s]\n"
        "with bpy.context.temp_override(window=_w, area=_a, region=_r):\n"
        "    _tool = bpy.context.workspace.tools.from_space_view3d_mode('OBJECT').idname\n"
        "result = {'cube': _box, 'area': _area, 'rotation': list(_v.view_rotation),\n"
        "          'tool': _tool, 'selected': sorted(o.name for o in bpy.context.selected_objects)}")
DESELECT = "bpy.ops.object.select_all(action='DESELECT')\nresult = 0"
SELECT_CUBE = ("bpy.ops.object.select_all(action='DESELECT')\n"
               "bpy.data.objects['Cube'].select_set(True)\n"
               "result = 0")


def _pointer(b, steps_):
    """Gives the bench's pointer: (kind, x, y, buttons) each; returns what Blender took."""
    return b.py(POINTER % (list(steps_),))


def _view(b):
    return b.py(VIEW % (b.scale,))


def _drag(start, end, n=8):
    (x0, y0), (x1, y1) = start, end
    out = [("move", x0, y0, 0), ("down", x0, y0, PRIMARY)]
    out += [("drag", x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, PRIMARY)
            for i in range(1, n + 1)]
    return out + [("up", x1, y1, 0)]


def _corner_outside(view, margin=60.0):
    """A point of the 3D view's empty space above and left of the cube, and one below and right
    of it, both inside the view."""
    x0, y0, x1, y1 = view["cube"]
    ax0, ay0, ax1, ay1 = view["area"]
    start = (max(ax0 + 20, x0 - margin), max(ay0 + 80, y0 - margin))
    end = (min(ax1 - 20, x1 + margin), min(ay1 - 20, y1 + margin))
    return start, end


def _setup(b, style):
    b.reset(style)
    if style == "TOUCH":
        steps.switch_workspace(b, "Layout")
    view = _view(b)
    assert view["tool"] == "builtin.select_box", view["tool"]
    return view


def _left_drag_box_selects(b, style):
    view = _setup(b, style)
    b.py(DESELECT)
    time.sleep(0.3)
    start, end = _corner_outside(view)
    took = _pointer(b, _drag(start, end))
    assert all(took), "Blender's window did not take the pointer: %r" % took
    b.wait_until(lambda: _view(b)["selected"] == ["Cube"], timeout=5.0,
                 what="the box selects the cube (now %r)" % _view(b)["selected"])
    after = _view(b)
    assert after["rotation"] == view["rotation"], \
        "the left drag turned the view (a finger's orbit): %r -> %r" % (view["rotation"],
                                                                        after["rotation"])


def _left_click_on_empty_space_deselects(b, style):
    view = _setup(b, style)
    b.py(SELECT_CUBE)
    time.sleep(0.3)
    (x, y), _ = _corner_outside(view)
    took = _pointer(b, [("move", x, y, 0), ("down", x, y, PRIMARY), ("up", x, y, 0)])
    assert all(took), "Blender's window did not take the pointer: %r" % took
    b.wait_until(lambda: _view(b)["selected"] == [], timeout=5.0,
                 what="the click deselects (now %r)" % _view(b)["selected"])


def test_a_mouse_left_drag_on_empty_space_box_selects_in_touch(b):
    _left_drag_box_selects(b, "TOUCH")


def test_a_mouse_left_drag_on_empty_space_box_selects_in_desktop(b):
    _left_drag_box_selects(b, "CLASSIC")


def test_a_mouse_left_click_on_empty_space_deselects_in_touch(b):
    _left_click_on_empty_space_deselects(b, "TOUCH")


def test_a_mouse_click_on_a_native_control_is_left_to_it(b):
    """The toolbar's Drawer button lies over Blender's window: UIKit gives it the click, and
    Blender's window gets nothing."""
    _setup(b, "TOUCH")
    x, y, w, h = b.one(text="Drawer", cls="SKToggleButton").frame
    cx, cy = x + w / 2.0, y + h / 2.0
    took = _pointer(b, [("move", cx, cy, 0), ("down", cx, cy, PRIMARY), ("up", cx, cy, 0)])
    assert took == [False, False, False], "Blender's window took a click on a native button: %r" % took


# The cube's origin on screen (window points), and where it is.
ORIGIN = ("from bpy_extras.view3d_utils import location_3d_to_region_2d as _2d\n"
          "_s = %r\n"
          "_w = bpy.context.window\n"
          "_a = max([a for a in _w.screen.areas if a.type == 'VIEW_3D'], key=lambda a: a.width * a.height)\n"
          "_r = [r for r in _a.regions if r.type == 'WINDOW'][0]\n"
          "_ob = bpy.data.objects['Cube']\n"
          "_p = _2d(_r, _a.spaces.active.region_3d, _ob.matrix_world.translation)\n"
          "result = {'at': [(_r.x + _p.x) / _s, (_w.height - _r.y - _p.y) / _s],\n"
          "          'location': list(_ob.location)}")
MOVE_TOOL = ("_w = bpy.context.window\n"
             "_a = max([a for a in _w.screen.areas if a.type == 'VIEW_3D'], key=lambda a: a.width * a.height)\n"
             "with bpy.context.temp_override(window=_w, area=_a):\n"
             "    bpy.ops.wm.tool_set_by_id(name='builtin.move')\n"
             "result = 0")


def _gizmo_drag_moves_the_cube(b, style):
    """Checklist line 12 (the user, 12-22: "the arrow highlights under the pointer, but the drag
    orbits the view"): with the Move tool, a left drag from the gizmo's centre (its free move)
    moves the cube and turns no view."""
    view = _setup(b, style)
    b.py(SELECT_CUBE + "\nbpy.context.view_layer.objects.active = bpy.data.objects['Cube']")
    b.py(MOVE_TOOL)
    time.sleep(0.5)
    before = b.py(ORIGIN % (b.scale,))
    x, y = before["at"]
    took = _pointer(b, _drag((x, y), (x + 120.0, y + 40.0), n=10))
    assert all(took), "Blender's window did not take the pointer: %r" % took
    b.wait_until(lambda: b.py(ORIGIN % (b.scale,))["location"] != before["location"], timeout=5.0,
                 what="the cube moved (still at %r)" % (before["location"],))
    assert _view(b)["rotation"] == view["rotation"], "the drag on the gizmo turned the view"


def test_a_mouse_left_drag_on_the_move_gizmo_moves_the_cube_in_touch(b):
    _gizmo_drag_moves_the_cube(b, "TOUCH")


def test_a_mouse_left_drag_on_the_move_gizmo_moves_the_cube_in_desktop(b):
    _gizmo_drag_moves_the_cube(b, "CLASSIC")


SECONDARY_AS_THE_BENCH_GIVES_IT = 3  # UIKit sets the primary with the secondary (sculpt's M0).


def _right_click_cancels_a_move(b, style):
    """Checklist line 28 (the user, 12-22: "The right click does nothing (the move is not
    cancelled)"): G moves the cube with the pointer; a right click (the buttons as UIKit gives
    them: the primary with the secondary) cancels it, as Blender's right button does, and is no
    left click (nothing is selected or deselected)."""
    _setup(b, style)
    b.py(SELECT_CUBE + "\nbpy.context.view_layer.objects.active = bpy.data.objects['Cube']")
    time.sleep(0.3)
    before = b.py(ORIGIN % (b.scale,))
    x, y = before["at"]
    _pointer(b, [("move", x, y, 0)])
    b.key("g")
    _pointer(b, [("move", x + 10.0 * i, y + 4.0 * i, 0) for i in range(1, 9)])
    b.wait_until(lambda: b.py(ORIGIN % (b.scale,))["location"] != before["location"], timeout=5.0,
                 what="G moving the cube")
    took = _pointer(b, [("down", x + 80.0, y + 32.0, SECONDARY_AS_THE_BENCH_GIVES_IT),
                        ("up", x + 80.0, y + 32.0, 0)])
    assert all(took), took
    b.wait_until(lambda: b.py(ORIGIN % (b.scale,))["location"] == before["location"], timeout=5.0,
                 what="the right click cancels the move (at %r, was %r)" % (
                     b.py(ORIGIN % (b.scale,))["location"], before["location"]))
    assert _view(b)["selected"] == ["Cube"], "the right click changed the selection"


def test_a_mouse_right_click_cancels_a_move_in_touch(b):
    _right_click_cancels_a_move(b, "TOUCH")


def test_a_mouse_right_click_cancels_a_move_in_desktop(b):
    _right_click_cancels_a_move(b, "CLASSIC")
