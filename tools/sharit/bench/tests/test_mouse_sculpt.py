# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- Sculpt Mode and the paint modes under a mouse (1.06 Track M, sculpt's part, 12-22).

The user's rule for 1.06: "a mouse behaves as Blender's mouse", in both styles. What Blender's
own keymap (`blender_default.py`, the default left-click-select keymap) does with a mouse in
these modes:

- **A left drag strokes with the active brush** (`km_sculpt`, `km_vertex_paint`,
  `km_weight_paint`: the brush's stroke on LEFTMOUSE). A mouse has no pressure: Blender takes a
  mouse's event at full pressure (`WM_event_tablet_data`: 1.0 for a mouse), so the stroke has
  the brush's own strength and size, as a Pencil pressed fully.
- **A right click opens the mode's context panel**: `params.context_menu_event` is RIGHTMOUSE
  PRESS (not the legacy W), and `_template_items_context_panel` gives
  `VIEW3D_PT_sculpt_context_menu`, `VIEW3D_PT_paint_vertex_context_menu` and
  `VIEW3D_PT_paint_weight_context_menu`.
- **The wheel zooms the view**: none of these keymaps binds a wheel, so it falls through to the
  3D view's own (`view3d.zoom`, WHEELIN/OUT).
- **F and Shift F** (`_template_paint_radial_control`): `wm.radial_control` for the size and the
  strength; the pointer's move sets it, a left click confirms it, a right click cancels it
  (`WM_OT_radial_control`'s modal map).
- **Hover**: Blender's cursor, and so the brush's circle, follows a mouse moved with no button
  held.

The mouse is the bench's (`test_mouse_bench.py`): a stroke is UIKit's own pointer touch
(`bench.mouse_drag`, through editors' pointer recognizer); hover moves, clicks and the wheel go
through `GHOST_iosBenchPointer` (`bench.pointer`), the method the recognizers call."""

import time

import sculpt_steps as s
import workspace_steps as ws

STYLES = (s.TOUCH, s.SHARIT)
VIEW = ("_a = max((a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D'),"
        " key=lambda a: a.width * a.height)\n_v = _a.spaces.active.region_3d\n")
DISTANCE = VIEW + "result = round(_v.view_distance, 4)\n"
MODAL = "result = [o.bl_idname for o in bpy.context.window.modal_operators]\n"

# The active brush's size and strength in a paint mode (`%s`: sculpt, vertex_paint,
# weight_paint), as the stroke takes them (unified settings when they are on: in 5.3 the brush
# says so, `brush.use_unified_size`, as properties_paint_common.py reads it).
BRUSH = ("_p = getattr(bpy.context.tool_settings, %r)\n_b = _p.brush\n"
         "_u = getattr(_p, 'unified_paint_settings', None) or "
         "bpy.context.tool_settings.unified_paint_settings\n"
         "_size = _u.size if getattr(_b, 'use_unified_size', _u.use_unified_size) else _b.size\n"
         "_strength = (_u.strength if getattr(_b, 'use_unified_strength', _u.use_unified_strength)"
         " else _b.strength)\n"
         "result = [_size, round(_strength, 4)]\n")
PRESSURE_ON = ("_b = bpy.context.tool_settings.sculpt.brush\n"
               "_b.use_pressure_strength = True\n_b.use_pressure_size = False\nresult = 1\n")

# Where Blender's cursor is: the window's current event, as an operator invoked from Python is
# given it (window pixels from the bottom left).
WHERE = r'''
if not hasattr(bpy.types, "SHARIT_OT_bench_cursor"):
    class SHARIT_OT_bench_cursor(bpy.types.Operator):
        bl_idname = "sharit.bench_cursor"
        bl_label = "Bench cursor"
        def invoke(self, context, event):
            bpy.app.driver_namespace["sharit_cursor"] = [event.mouse_x, event.mouse_y]
            return {'FINISHED'}
    bpy.utils.register_class(SHARIT_OT_bench_cursor)
with bpy.context.temp_override(window=bpy.context.window):
    bpy.ops.sharit.bench_cursor('INVOKE_DEFAULT')
result = bpy.app.driver_namespace.get("sharit_cursor")
'''
WIN_HEIGHT = "result = bpy.context.window.height\n"


def _sculpt_ball(b, style):
    b.reset(style)
    s.ball(b, level=5)
    s.sculpt_mode(b)
    s.brush(b, "Draw")
    b.py(PRESSURE_ON)


def _mouse_stroke(b, start, end, ms=600):
    p0, p1 = s.at(b, *start), s.at(b, *end)
    b.mouse_drag(p0, p1, button="LEFT", ms=ms, settle=0.6)


def _a_menu_is_open(b):
    """A menu (the kit's rows), the kit's popover (the paint modes' context menus are panels,
    `wm.call_panel`, which Touch shows natively: `sharit_popups.mm`), or Blender's own popup."""
    if b.find(cls=ws.MENU_ROW) or b.find(cls="SKPopoverContainer"):
        return True
    # (Outside Touch a panel's popover is Blender's own: a block with no area, `blender_ui`;
    # `blender_drawn` is empty there.)
    return (any(r.get("popup") for r in b.blender_drawn()) or
            any(not blk.get("area") for blk in b.blender_ui()))


def _close(b):
    if _a_menu_is_open(b) or b.py(MODAL):
        b.key("ESC", settle=0.4)


def _cursor(b):
    """Blender's cursor in screen points (top-left origin)."""
    x, y = b.py(WHERE)
    h = b.py(WIN_HEIGHT)
    return x / b.scale, (h - y) / b.scale


# ---------------------------------------------------------------------------- a left drag strokes


def _left_drag_sculpts_at_full_pressure(b, style):
    _sculpt_ball(b, style)
    s.snap(b, "mouse")
    _mouse_stroke(b, (-0.35, 0.4), (0.35, 0.4))
    mouse = s.diff(b, "mouse")
    assert mouse["moved"] > 0, "a mouse's left drag in Sculpt Mode moved nothing: %r" % mouse
    s.snap(b, "full")
    s.stroke(b, (-0.35, -0.4), (0.35, -0.4), pressure=1.0)
    full = s.diff(b, "full")
    s.snap(b, "light")
    s.stroke(b, (-0.35, 0.0), (0.35, 0.0), pressure=0.25)
    light = s.diff(b, "light")
    assert full["sum"] > light["sum"] * 1.5, (
        "the brush does not take the Pencil's pressure here (full %.3f, light %.3f): the "
        "comparison says nothing" % (full["sum"], light["sum"]))
    ratio = mouse["sum"] / full["sum"]
    assert 0.6 < ratio < 1.6, (
        "a mouse's stroke is not as a full press (mouse %.3f, Pencil at 1.0 %.3f, at 0.25 %.3f)"
        % (mouse["sum"], full["sum"], light["sum"]))


def test_a_mouse_left_drag_sculpts_as_a_full_press_in_touch(b):
    _left_drag_sculpts_at_full_pressure(b, s.TOUCH)


def test_a_mouse_left_drag_sculpts_as_a_full_press_in_sharit(b):
    _left_drag_sculpts_at_full_pressure(b, s.SHARIT)


# ---------------------------------------------------------------------------- the paint modes

VERTEX_PAINT = (
    "_o = bpy.data.objects['Cube']\n"
    "bpy.context.view_layer.objects.active = _o\n"
    "if not _o.data.color_attributes:\n"
    "    _o.data.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')\n"
    "_o.data.color_attributes.active_color = _o.data.color_attributes[0]\n"
    "for _d in _o.data.color_attributes[0].data:\n    _d.color = (1.0, 1.0, 1.0, 1.0)\n"
    "bpy.ops.object.mode_set(mode='VERTEX_PAINT')\n"
    "bpy.context.tool_settings.vertex_paint.brush.color = (1.0, 0.0, 0.0)\n"
    "bpy.ops.ed.undo_push(message='vertex paint')\nresult = bpy.context.mode\n")
COLORS_CHANGED = (
    "_o = bpy.data.objects['Cube']\n"
    "result = sum(1 for _d in _o.data.color_attributes[0].data if _d.color[1] < 0.95)\n")
WEIGHT_PAINT = (
    "_o = bpy.data.objects['Cube']\n"
    "bpy.context.view_layer.objects.active = _o\n"
    "_g = _o.vertex_groups.get('G') or _o.vertex_groups.new(name='G')\n"
    "_g.add(range(len(_o.data.vertices)), 0.0, 'REPLACE')\n"
    "bpy.ops.object.mode_set(mode='WEIGHT_PAINT')\n"
    "bpy.ops.ed.undo_push(message='weight paint')\nresult = bpy.context.mode\n")
WEIGHTS_CHANGED = (
    "_o = bpy.data.objects['Cube']\n"
    "_i = _o.vertex_groups['G'].index\n"
    "result = sum(1 for _v in _o.data.vertices for _w in _v.groups if _w.group == _i and "
    "_w.weight > 0.05)\n")


def _paint_ball(b, style, setup):
    b.reset(style)
    s.ball(b, level=4)
    return b.py(setup)


def test_a_mouse_left_drag_paints_in_vertex_paint(b):
    assert _paint_ball(b, s.TOUCH, VERTEX_PAINT) == "PAINT_VERTEX"
    _mouse_stroke(b, (-0.5, 0.0), (0.5, 0.0))
    assert b.py(COLORS_CHANGED) > 0, "a mouse's left drag painted no color"


def test_a_mouse_left_drag_paints_in_weight_paint(b):
    assert _paint_ball(b, s.TOUCH, WEIGHT_PAINT) == "PAINT_WEIGHT"
    _mouse_stroke(b, (-0.5, 0.0), (0.5, 0.0))
    assert b.py(WEIGHTS_CHANGED) > 0, "a mouse's left drag painted no weight"


# ---------------------------------------------------------------------------- a right click


def _right_click_opens_a_menu(b, where):
    assert not _a_menu_is_open(b), "a menu was open before the right click"
    b.mouse_click(where, button="RIGHT", settle=0.8)
    try:
        assert _a_menu_is_open(b), "a right click opened no context menu"
    finally:
        _close(b)


def test_a_mouse_right_click_in_sculpt_mode_opens_its_context_menu_in_touch(b):
    _sculpt_ball(b, s.TOUCH)
    _right_click_opens_a_menu(b, s.at(b, 0.0, 0.0))


def test_a_mouse_right_click_in_sculpt_mode_opens_its_context_menu_in_sharit(b):
    _sculpt_ball(b, s.SHARIT)
    _right_click_opens_a_menu(b, s.at(b, 0.0, 0.0))


def test_a_mouse_right_click_in_vertex_paint_opens_its_context_menu(b):
    assert _paint_ball(b, s.TOUCH, VERTEX_PAINT) == "PAINT_VERTEX"
    _right_click_opens_a_menu(b, s.at(b, 0.0, 0.0))


def test_a_mouse_right_click_in_weight_paint_opens_its_context_menu(b):
    assert _paint_ball(b, s.TOUCH, WEIGHT_PAINT) == "PAINT_WEIGHT"
    _right_click_opens_a_menu(b, s.at(b, 0.0, 0.0))


def test_a_mouse_right_click_in_sculpt_mode_sculpts_nothing(b):
    _sculpt_ball(b, s.TOUCH)
    s.snap(b, "right")
    b.mouse_click(s.at(b, 0.0, 0.0), button="RIGHT", settle=0.8)
    _close(b)
    assert s.diff(b, "right")["moved"] == 0, "a right click sculpted"


# ---------------------------------------------------------------------------- the wheel


def test_the_mouse_wheel_in_sculpt_mode_zooms_the_view(b):
    _sculpt_ball(b, s.TOUCH)
    s.snap(b, "wheel")
    distance = b.py(DISTANCE)
    took = b.wheel(s.at(b, 0.0, 0.0), steps=2)
    assert took, "Blender's window did not take the wheel (%r)" % (took,)
    time.sleep(0.5)
    assert b.py(DISTANCE) < distance, "the wheel did not zoom in (distance %r, was %r)" % (
        b.py(DISTANCE), distance)
    assert s.diff(b, "wheel")["moved"] == 0, "the wheel sculpted"


# ---------------------------------------------------------------------------- F and Shift F


def _radial(b, shift, confirm):
    """F (or Shift F) with Blender's cursor on the ball, the mouse moved 80 points right, then a
    left click (`confirm`) or a right click. Returns the brush's [size, strength] before and
    after."""
    _sculpt_ball(b, s.TOUCH)
    middle = s.at(b, 0.0, 0.0)
    b.mouse_move(middle)
    before = b.py(BRUSH % "sculpt")
    b.key("f", shift=shift, settle=0.4)
    try:
        assert "WM_OT_radial_control" in b.py(MODAL), "F started no radial control: %r" % (
            b.py(MODAL),)
        x, y = middle
        for i in range(1, 9):
            b.mouse_move((x + 10.0 * i, y), settle=0.03)
        time.sleep(0.2)
        button = 1 if confirm else 2
        b.pointer("down", (x + 80.0, y), buttons=button)
        b.pointer("up", (x + 80.0, y), buttons=0, settle=0.4)
        assert not b.py(MODAL), "the radial control is still running after the click"
    finally:
        _close(b)
    return before, b.py(BRUSH % "sculpt")


def test_f_and_a_mouse_move_and_left_click_set_the_brush_size(b):
    before, after = _radial(b, shift=False, confirm=True)
    assert after[0] != before[0], "the size stayed %r" % (before[0],)


def test_shift_f_and_a_mouse_move_and_left_click_set_the_strength(b):
    before, after = _radial(b, shift=True, confirm=True)
    assert after[1] != before[1], "the strength stayed %r" % (before[1],)


def test_f_and_a_mouse_right_click_keep_the_size(b):
    before, after = _radial(b, shift=False, confirm=False)
    assert after == before, "the right click kept a change: %r -> %r" % (before, after)


# ---------------------------------------------------------------------------- hover


def test_the_brush_cursor_follows_a_mouse_with_no_button_held(b):
    _sculpt_ball(b, s.TOUCH)
    s.snap(b, "hover")
    for where in (s.at(b, -0.4, 0.2), s.at(b, 0.3, -0.3)):
        took = b.mouse_move(where, settle=0.2)
        assert took, "Blender's window did not take the move (%r)" % (took,)
        got = _cursor(b)
        assert abs(got[0] - where[0]) < 2.0 and abs(got[1] - where[1]) < 2.0, (
            "Blender's cursor is at %r, the mouse at %r" % (got, where))
    assert s.diff(b, "hover")["moved"] == 0, "a move with no button sculpted"
