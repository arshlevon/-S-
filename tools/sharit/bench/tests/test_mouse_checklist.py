# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- The user's hands checklist with one mouse, as bench tests (1.06 Track M, sculpt 12-22).

The user ran `notes/sculpt-1214-pointer/HANDS_CHECKLIST.md` on an iPad on 12-22 with one mouse (a
wheel, a middle button, side buttons) and no trackpad. Each test here is one of its lines that
does not yet do what Blender does, as the user saw it, so the test fails today and turns green
with editors' M1 to M4 (the roadmap's Track M). The mouse comes from the test bed
(`test_mouse_bench.py`): buttons as UIKit's pointer touches (`bench.mouse_click`,
`bench.mouse_drag`); the wheel through GHOST's pointer path (`bench.wheel`: the request's `ghost`
line calls editors' `GHOST_iosBenchPointer`, the method their M2 scroll recognizer calls; until
it answers, the wheel tests fail on "no wheel path in the app yet").

- 12: a left drag on the Move tool's arrow moves the object (today it orbits the view).
- 5: a right click on an object opens a context menu (today nothing).
- 28: G, then a right click, cancels the move (today the move goes on).
- 24: in Bevel, the wheel changes the segments and a right click cancels it (today neither).
- 1: the wheel over the 3D view zooms it (today nothing).

The trackpad's lines (14 to 17, 27) wait (the user, 12-22: "we'll build this without trackpad
support, add it later")."""

import time

import workspace_steps as ws

OBJECT = "o = bpy.data.objects['Cube']\n"
LOCATION = OBJECT + "result = [round(v, 4) for v in o.location]\n"
VIEW = ("_a = max((a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D'),"
        " key=lambda a: a.width * a.height)\n_v = _a.spaces.active.region_3d\n")
ROTATION = VIEW + "result = [round(v, 4) for v in _v.view_rotation]\n"
DISTANCE = VIEW + "result = round(_v.view_distance, 4)\n"
MODAL = ("result = [o.bl_idname for o in bpy.context.window.modal_operators]\n")
SEGMENTS = ("result = [o.properties.segments for o in bpy.context.window.modal_operators"
            " if o.bl_idname == 'MESH_OT_bevel']\n")
NO_WHEEL = "no wheel path in the app yet (editors: GHOST_iosBenchPointer, M1; the wheel, M2)"
FACES = OBJECT + "o.update_from_editmode()\nresult = len(o.data.polygons)\n"

MOVE_TOOL = ("import bpy\n" + VIEW +
             "with bpy.context.temp_override(area=_a):\n"
             "    bpy.ops.wm.tool_set_by_id(name='builtin.move')\n"
             "_a.spaces.active.show_gizmo = True\n_a.spaces.active.show_gizmo_tool = True\n"
             "_a.tag_redraw()\nresult = 1\n")

# The Cube in Edit Mode, edge select, with only its edge from (1, 1, -1) to (1, 1, 1) selected.
ONE_EDGE = (OBJECT + "import bmesh\n"
            "bpy.context.view_layer.objects.active = o\no.select_set(True)\n"
            "if o.mode != 'EDIT':\n    bpy.ops.object.mode_set(mode='EDIT')\n"
            "bpy.context.tool_settings.mesh_select_mode = (False, True, False)\n"
            "_bm = bmesh.from_edit_mesh(o.data)\n"
            "for _s in (_bm.faces, _bm.edges, _bm.verts):\n"
            "    for _x in _s:\n        _x.select_set(False)\n"
            "for _e in _bm.edges:\n"
            "    if all(abs(v.co.x - 1.0) < 1e-4 and abs(v.co.y - 1.0) < 1e-4 for v in _e.verts):\n"
            "        _e.select_set(True)\n"
            "bmesh.update_edit_mesh(o.data)\n"
            "result = [o.mode, sum(1 for _e in _bm.edges if _e.select)]\n")


def _cube(b):
    """Touch, the startup Cube selected and active, Blender's pointer over it (a finger's tap)."""
    b.reset("TOUCH")
    at = b.world_point((0.0, 0.0, 0.0))
    b.tap(at, settle=0.4)
    assert b.py(OBJECT + "result = o.select_get()"), "the tap did not select the Cube"
    return at


def _stop_modal(b):
    """Leaves no running tool for the next test (Escape, as a keyboard's)."""
    if b.py(MODAL):
        b.key("ESC", settle=0.4)


def _a_menu_is_open(b):
    """A context menu: Touch's native one (its rows) or Blender's own (a popup region)."""
    if b.find(cls=ws.MENU_ROW):
        return True
    return any(r.get("popup") for r in b.blender_drawn())


def _close_menus(b):
    if _a_menu_is_open(b):
        b.key("ESC", settle=0.4)


# Where the Move gizmo's X arrow takes hold: along the X axis as the view shows it, from the
# Cube's middle outward, the first point Blender's own gizmo pick gives to the transform gizmo
# (window pixels), a little further out; None if none.
X_ARROW = (VIEW + "import _sharit_frame\n"
           "from bpy_extras.view3d_utils import location_3d_to_region_2d\n"
           "_r = [r for r in _a.regions if r.type == 'WINDOW'][0]\n"
           "_o = bpy.data.objects['Cube'].location\n"
           "_p0 = location_3d_to_region_2d(_r, _v, _o)\n"
           "_p1 = location_3d_to_region_2d(_r, _v, _o + type(_o)((1.0, 0.0, 0.0)))\n"
           "_d = (_p1 - _p0).normalized()\n"
           "result = None\n"
           "for _t in range(20, 400, 3):\n"
           "    _q = _p0 + _d * _t\n"
           "    _g = _sharit_frame.gizmo_part_at(int(_r.x + _q.x), int(_r.y + _q.y))\n"
           "    if _g and _g[0] == 'VIEW3D_GGT_xform_gizmo':\n"
           "        result = [_r.x + _q.x + _d.x * 6.0, _r.y + _q.y + _d.y * 6.0, _g[1]]\n"
           "        break\n")


# ---------------------------------------------------------------------------- line 12


def test_a_mouse_left_drag_on_the_move_gizmos_arrow_moves_the_object(b):
    _cube(b)
    b.py(MOVE_TOOL)
    time.sleep(0.5)
    b.views()
    arrow = b.py(X_ARROW)
    assert arrow, "the Move gizmo's X arrow takes hold nowhere along X from the Cube"
    start = b.region_point(arrow[0], arrow[1])
    rotation, location = b.py(ROTATION), b.py(LOCATION)
    b.mouse_drag(start, (start[0] + 90.0, start[1] - 40.0), button="LEFT", ms=500)
    time.sleep(0.5)
    _stop_modal(b)
    # (The Cube moved, not "no orbit": on the iPad today the drag orbits, as indirect input is off
    # and a mouse's press comes as a direct touch; the bench's touch is already a pointer's and
    # neither orbits nor moves. The view's turn is said, not asserted.)
    assert b.py(LOCATION) != location, (
        "line 12: the mouse's left drag on the Move gizmo did not move the Cube (at %r; the view"
        " %s)" % (b.py(LOCATION), "turned" if b.py(ROTATION) != rotation else "kept still"))


# ---------------------------------------------------------------------------- line 5


def test_a_mouse_right_click_on_an_object_opens_a_context_menu(b):
    at = _cube(b)
    b.mouse_click(at, button="RIGHT", settle=0.8)
    try:
        assert _a_menu_is_open(b), "line 5: a right click on the Cube opened no menu"
    finally:
        _close_menus(b)


# ---------------------------------------------------------------------------- line 28


def test_a_mouse_right_click_cancels_a_move_started_with_g(b):
    at = _cube(b)
    location = b.py(LOCATION)
    b.key("g", settle=0.4)
    try:
        assert "TRANSFORM_OT_translate" in b.py(MODAL), "G started no move"
        b.mouse_click(at, button="RIGHT", settle=0.5)
        assert not b.py(MODAL), "line 28: the move goes on after a right click: %r" % b.py(MODAL)
        assert b.py(LOCATION) == location, "line 28: the Cube did not go back to %r" % location
    finally:
        _stop_modal(b)


# ---------------------------------------------------------------------------- line 24


def _bevel(b):
    at = _cube(b)
    got = b.py(ONE_EDGE)
    assert got == ["EDIT", 1], "the Cube's one edge is not selected (mode, edges: %r)" % (got,)
    faces = b.py(FACES)
    b.key("b", ctrl=True, settle=0.5)
    assert b.py(SEGMENTS), "Ctrl B started no Bevel (running: %r)" % b.py(MODAL)
    return at, faces


def _back_to_object_mode(b):
    _stop_modal(b)
    b.py("if bpy.context.object and bpy.context.object.mode != 'OBJECT':\n"
         "    bpy.ops.object.mode_set(mode='OBJECT')\nresult = 1\n")


def test_in_bevel_the_mouse_wheel_changes_the_segments(b):
    at, _ = _bevel(b)
    try:
        before = b.py(SEGMENTS)[0]
        took = b.wheel(at, steps=1)
        assert took is not None, NO_WHEEL
        time.sleep(0.4)
        assert b.py(SEGMENTS) == [before + 1], (
            "line 24: the wheel left Bevel's segments at %r (were %d)" % (b.py(SEGMENTS), before))
    finally:
        _back_to_object_mode(b)


def test_in_bevel_a_mouse_right_click_cancels_it(b):
    at, faces = _bevel(b)
    try:
        b.mouse_click(at, button="RIGHT", settle=0.5)
        assert not b.py(SEGMENTS), "line 24: Bevel goes on after a right click"
        assert b.py(FACES) == faces, "line 24: the right click kept a bevel (%d faces, were %d)" % (
            b.py(FACES), faces)
    finally:
        _back_to_object_mode(b)


# ---------------------------------------------------------------------------- line 1


def test_the_mouse_wheel_over_the_3d_view_zooms_it(b):
    at = _cube(b)
    distance = b.py(DISTANCE)
    took = b.wheel(at, steps=2)
    assert took is not None, NO_WHEEL
    time.sleep(0.5)
    assert b.py(DISTANCE) < distance, (
        "line 1: the wheel did not zoom the 3D view in (distance %r, was %r)"
        % (b.py(DISTANCE), distance))
