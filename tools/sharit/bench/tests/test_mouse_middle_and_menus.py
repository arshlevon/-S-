# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-22, beta 1.06 Track M: M3 and M4's checks) A mouse's middle and right
buttons are Blender's, in both styles (the user's rule for 1.06: "a mouse behaves as Blender's
mouse").

M3, Blender's keymap (`blender_default.py`, the 3D view's navigation): a middle drag orbits, with
Shift it pans, with Ctrl it zooms; with Preferences > Input > Emulate 3 Button Mouse, Alt and a
left drag orbit (the checklist's line 23, a mouse without a middle button). The hands run of
12-22 (line 9: "ORBITS (not expected)"): before 1.06 iPadOS made the middle button's press a
finger's touch, and Touch orbited with it as with a finger; with M1 the press is Blender's middle
button, and Blender's keymap orbits.

M4's checks (M1 made the right button Blender's): a right click opens Blender's context menu, as
Touch's native menu, on empty space (line 6) and in Edit Mode (the mesh's own menu); on a tool in
the tool column (line 7) it is the column's (UIKit gives a click on a native view to it), never a
click in the 3D view.

The pointer goes through UIKit as a real one does (`bench.mouse_drag`, `mouse_click`: a pointer's
touch with its buttons, sculpt's M0); a key is held as the bench's keyboard holds one."""

import time

import test_mouse_buttons as mb
import test_mouse_checklist as mc
import workspace_steps as ws

CTRL, SHIFT, ALT = (0xE0, 1 << 18), (0xE1, 1 << 17), (0xE2, 1 << 19)
VIEW = ("_a = max((a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D'),"
        " key=lambda a: a.width * a.height)\n_v = _a.spaces.active.region_3d\n"
        "result = {'rotation': [round(v, 4) for v in _v.view_rotation],\n"
        "          'location': [round(v, 4) for v in _v.view_location],\n"
        "          'distance': round(_v.view_distance, 4)}")
EMULATE = ("_i = bpy.context.preferences.inputs\n"
           "_was = _i.use_mouse_emulate_3_button\n"
           "_i.use_mouse_emulate_3_button = %r\n"
           "result = _was")
SELECTED = "result = sorted(o.name for o in bpy.context.selected_objects)"


def _hold(b, key, fn):
    usage, bit = key
    b._keyboard(["down %d %d - -" % (usage, bit)])
    try:
        return fn()
    finally:
        b._keyboard(["up %d 0 - -" % usage])


def _empty_space(b, style):
    """`style`, the main 3D view's two points of empty space (around the Cube), and its view."""
    view = mb._setup(b, style)
    start, end = mb._corner_outside(view)
    return start, end, b.py(VIEW)


def _drag(b, style, button, key=None):
    start, end, before = _empty_space(b, style)
    if key is None:
        b.mouse_drag(start, end, button=button, ms=500, settle=0.6)
    else:
        _hold(b, key, lambda: b.mouse_drag(start, end, button=button, ms=500, settle=0.6))
    return before, b.py(VIEW)


def _middle_orbits(b, style):
    before, after = _drag(b, style, "MIDDLE")
    assert after["rotation"] != before["rotation"], "the middle drag did not orbit"
    assert b.py(SELECTED) == [] or b.py(SELECTED) == ["Cube"], b.py(SELECTED)


def test_a_middle_drag_orbits_in_touch(b):
    _middle_orbits(b, "TOUCH")


def test_a_middle_drag_orbits_in_desktop(b):
    _middle_orbits(b, "CLASSIC")


def test_shift_and_a_middle_drag_pan(b):
    before, after = _drag(b, "TOUCH", "MIDDLE", SHIFT)
    assert after["location"] != before["location"], "Shift and the middle drag did not pan"
    assert after["rotation"] == before["rotation"], "Shift and the middle drag orbited"


def test_ctrl_and_a_middle_drag_zoom(b):
    before, after = _drag(b, "TOUCH", "MIDDLE", CTRL)
    assert after["distance"] != before["distance"], "Ctrl and the middle drag did not zoom"
    assert after["rotation"] == before["rotation"], "Ctrl and the middle drag orbited"


def test_with_emulate_3_button_mouse_alt_and_a_left_drag_orbit(b):
    """Line 23: a mouse without a middle button, as Blender's Preferences offer."""
    b.reset("TOUCH")
    b.py(EMULATE % True)
    try:
        before, after = _drag(b, "TOUCH", "LEFT", ALT)
        assert after["rotation"] != before["rotation"], "Alt and a left drag did not orbit"
    finally:
        # (Off, Blender's default, not "as it was": a run cut short here once left it on in the
        # bench's preferences, and every run after put that back; Alt and a click then failed.)
        b.py(EMULATE % False)


# ---------------------------------------------------------------------------- M4's checks


def _menu_rows(b):
    return [r.text for r in b.find(cls=ws.MENU_ROW) if r.text]


def _right_click_menu(b, at):
    b.mouse_click(at, button="RIGHT", settle=1.0)
    rows = _menu_rows(b)
    popups = [r for r in b.blender_drawn() if r.get("popup")]
    mc._close_menus(b)
    return rows, popups


def test_a_right_click_on_empty_space_opens_the_context_menu_natively(b):
    """Line 6: Blender's Object Context Menu, as Touch's native menu; nothing Blender draws."""
    start, _, _ = _empty_space(b, "TOUCH")
    selected = b.py(SELECTED)
    rows, popups = _right_click_menu(b, start)
    assert rows, "a right click on empty space opened no menu"
    assert not popups, "Blender drew the menu: %r" % popups
    assert b.py(SELECTED) == selected, "the right click changed the selection (a left click)"


def test_a_right_click_in_edit_mode_opens_the_meshs_own_menu_natively(b):
    at = mc._cube(b)
    try:
        assert b.py(mc.ONE_EDGE)[0] == "EDIT"
        time.sleep(0.4)
        rows, popups = _right_click_menu(b, at)
        assert rows, "a right click in Edit Mode opened no menu"
        assert not popups, "Blender drew the menu: %r" % popups
        assert "Subdivide" in rows, "not the mesh's context menu: %r" % rows[:12]
    finally:
        mc._back_to_object_mode(b)


def test_a_right_click_on_a_tool_is_the_columns_never_the_3d_views(b):
    """Line 7: the tool column is a native view over Blender's window: a right click on a tool is
    UIKit's for it (its own menu where it has one) and never reaches the 3D view (nothing selected
    or deselected, no Blender menu, no tool changed)."""
    mb._setup(b, "TOUCH")
    b.py(mb.SELECT_CUBE)
    time.sleep(0.3)
    tools = [v for v in b.find(text="Move") if v.frame[0] < 160]
    assert tools, "no Move tool in the tool column"
    tool = mb._view(b)["tool"]
    rows, popups = _right_click_menu(b, tools[0])
    assert not popups, "Blender drew a menu: %r" % popups
    assert b.py(SELECTED) == ["Cube"], "the right click on a tool reached the 3D view"
    assert mb._view(b)["tool"] == tool, "the right click on a tool picked it"
