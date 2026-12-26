# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-23, Track M; finished by editors, 12-23, A10) The mouse lines of the hands checklist
(`notes/sculpt-1214-pointer/HANDS_CHECKLIST.md`) that no test played yet, in Touch. A mouse
behaves as Blender's mouse (the user's rule for 1.06); what Blender does is read from its keymap
(`blender_default.py`) and its manual, never from memory:

- view3d.select (`_template_view3d_select`, left click select): Shift and a click toggle the
  clicked object in the selection (`toggle`); Ctrl and a click select by the object's center
  (`center`, `object`); Alt and a click list what is under the click (`enumerate`), and with
  one object there select it.
- The wheel (the "View2D" keymap): it zooms a 2D editor; with Ctrl it scrolls sideways
  (`view2d.scroll_left/right`), with Shift up and down (`view2d.scroll_up/down`). Over the 3D
  view Ctrl or Shift and the wheel do nothing in 5.3's own keymap.
- A right click (`context_menu_event`, RIGHTMOUSE PRESS with left click select) opens each
  editor's context menu: Dope Sheet `DOPESHEET_MT_context_menu`, Graph `GRAPH_MT_context_menu`,
  NLA `NLA_MT_context_menu`, the node editors `NODE_MT_context_menu`, the Sequencer
  `SEQUENCER_MT_context_menu`, the Text editor `TEXT_MT_context_menu`, the Console
  `CONSOLE_MT_context_menu`, the Info editor `INFO_MT_context_menu`, the File Browser
  `FILEBROWSER_MT_context_menu`.
- A double click on an Outliner row renames it (`outliner.item_rename`, DOUBLE_CLICK).
- A left drag on a Dope Sheet's empty canvas is its box select (`action.select_box`, tweak).
- The middle button only navigates (orbit, pan, zoom with a drag): a middle click selects and
  moves nothing. A mouse's side buttons (Button4/5) are bound to nothing in the 3D view.

Pointers: the bench's mouse touch (`mouse_click`/`mouse_drag`: UIKit's pointer touch with the
button mask) where UIKit decides (native views), GHOST's pointer path (`GHOST_iosBenchPointer`,
window points) for Blender's own window."""

import time

import test_canvas_touches_anim as anim
import test_input_table as rows
import test_mouse_buttons as mb
import test_mouse_checklist as mc
import test_mouse_middle_and_menus as mm
import test_mouse_wheel as mw
import test_outliner as ol
import workspace_steps as ws

MIDDLE = 4
LOCATION = "result = [round(v, 4) for v in bpy.data.objects['Cube'].location]"
VIEW3D = ("_a = max([a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D'],"
          " key=lambda a: a.width * a.height)\n_v = _a.spaces.active.region_3d\n"
          "result = [round(_v.view_distance, 4)] + [round(v, 4) for v in _v.view_location]"
          " + [round(v, 4) for v in _v.view_rotation]")
SELECTED = "result = sorted(o.name for o in bpy.context.selected_objects)"
ACTIVE = "result = bpy.context.view_layer.objects.active and bpy.context.view_layer.objects.active.name"
SPHERE = ("bpy.ops.mesh.primitive_uv_sphere_add(radius=0.6, location=(0.0, 2.6, 0.0))\n"
          "bpy.context.active_object.name = 'Ball'\n"
          "bpy.ops.object.select_all(action='DESELECT')\n"
          "bpy.data.objects['Cube'].select_set(True)\n"
          "bpy.context.view_layer.objects.active = bpy.data.objects['Cube']\n"
          "result = 1")
CENTER = ("from bpy_extras.view3d_utils import location_3d_to_region_2d as _2d\n"
          "_s = %r\n_w = bpy.context.window\n"
          "_a = max([a for a in _w.screen.areas if a.type == 'VIEW_3D'], key=lambda a: a.width * a.height)\n"
          "_r = [r for r in _a.regions if r.type == 'WINDOW'][0]\n"
          "_p = _2d(_r, _a.spaces.active.region_3d, bpy.data.objects[%r].matrix_world.translation)\n"
          "result = [(_r.x + _p.x) / _s, (_w.height - _r.y - _p.y) / _s]")
CTRL, SHIFT = mw.CTRL, mw.SHIFT
ALT = (0xE2, 1 << 19)


def _center(b, name="Cube"):
    return tuple(b.py(CENTER % (b.scale, name)))


def _click(b, at, buttons=mb.PRIMARY):
    x, y = at
    return mb._pointer(b, [("move", x, y, 0), ("down", x, y, buttons), ("up", x, y, 0)])


def _key_click(b, key, at):
    return mw._with_key(b, key, lambda bit: _click(b, at))


def _layout(b):
    mb._setup(b, "TOUCH")
    time.sleep(0.3)


def _menu_open(b):
    """A menu, as Touch shows one: the kit's rows or popover, or a system context menu."""
    if b.find(cls=ws.MENU_ROW) or b.find(cls="SKPopoverContainer"):
        return True
    return any("ContextMenu" in v["c"] for v in b.views())


def _close(b):
    if _menu_open(b):
        b.key("ESC", settle=0.4)
    if _menu_open(b):
        b.reset("TOUCH")


# ---------------------------------------------------------------------------- line 11


def test_line11_a_mouse_click_on_the_cube_selects_it_and_on_empty_space_deselects(b):
    view = mb._setup(b, "TOUCH")
    b.py(mb.DESELECT)
    time.sleep(0.3)
    assert all(_click(b, _center(b))), "Blender's window did not take the click"
    b.wait_until(lambda: b.py(SELECTED) == ["Cube"], timeout=5.0,
                 what="the click on the cube selecting it (now %r)" % b.py(SELECTED))
    (x, y), _ = mb._corner_outside(view)
    _click(b, (x, y))
    b.wait_until(lambda: b.py(SELECTED) == [], timeout=5.0,
                 what="the click on empty space deselecting (now %r)" % b.py(SELECTED))


# ---------------------------------------------------------------------------- line 21


def test_line21_shift_and_a_mouse_click_add_an_object_to_the_selection(b):
    _layout(b)
    b.py(SPHERE)
    time.sleep(0.5)
    took = _key_click(b, SHIFT, _center(b, "Ball"))
    assert all(took), "Blender's window did not take the click: %r" % took
    b.wait_until(lambda: b.py(SELECTED) == ["Ball", "Cube"], timeout=5.0,
                 what="Shift and a click adding the ball (now %r)" % b.py(SELECTED))
    assert b.py(ACTIVE) == "Ball", "the ball is not the active object: %r" % b.py(ACTIVE)


def test_line21_ctrl_and_a_mouse_click_select_by_the_center(b):
    _layout(b)
    b.py(mb.DESELECT)
    time.sleep(0.3)
    took = _key_click(b, CTRL, _center(b))
    assert all(took), "Blender's window did not take the click: %r" % took
    b.wait_until(lambda: b.py(SELECTED) == ["Cube"], timeout=5.0,
                 what="Ctrl and a click selecting the cube (now %r)" % b.py(SELECTED))


def test_line21_alt_and_a_mouse_click_select_the_one_object_there(b):
    """With Emulate 3 Button Mouse off, Blender's default (on, Alt and the left button are the
    middle one: a click then selects nothing, as it should)."""
    b.py(mm.EMULATE % False)
    try:
        _layout(b)
        b.py(mb.DESELECT)
        time.sleep(0.3)
        took = _key_click(b, ALT, _center(b))
        assert all(took), "Blender's window did not take the click: %r" % took
        time.sleep(0.6)
        opened = _menu_open(b)
        _close(b)
        assert b.py(SELECTED) == ["Cube"], (
            "Alt and a click on the cube selected %r (a menu open: %r)" % (b.py(SELECTED), opened))
    finally:
        _close(b)


def test_line21_ctrl_or_shift_and_the_wheel_do_nothing_over_the_3d_view(b):
    view = mb._setup(b, "TOUCH")
    x, y = mw._middle(view)
    before = b.py(VIEW3D)
    took = [mw._with_key(b, key, lambda bit: mw._wheel(b, x, y, 2, flags=bit))
            for key in (CTRL, SHIFT)]
    time.sleep(0.6)
    assert took == [1, 1], "Blender's window did not take the wheel: %r" % took
    assert b.py(VIEW3D) == before, "Ctrl or Shift and the wheel moved the view: %r -> %r" % (
        before, b.py(VIEW3D))


# ---------------------------------------------------------------------------- line 10


def test_line10_a_middle_click_selects_and_moves_nothing(b):
    _layout(b)
    b.py(mb.DESELECT)
    time.sleep(0.3)
    before = (b.py(SELECTED), b.py(LOCATION), b.py(VIEW3D))
    took = _click(b, _center(b), buttons=MIDDLE)
    time.sleep(0.6)
    assert all(took), "Blender's window did not take the middle click: %r" % took
    after = (b.py(SELECTED), b.py(LOCATION), b.py(VIEW3D))
    assert after == before, "a middle click changed something: %r -> %r" % (before, after)


# ---------------------------------------------------------------------------- line 29


def test_line29_a_mouses_side_buttons_do_nothing_in_the_3d_view(b):
    _layout(b)
    at = _center(b)
    before = (b.py(SELECTED), b.py(LOCATION), b.py(VIEW3D))
    for button in (8, 16):
        b.touch([(0, 1, "b", at[0], at[1], "p%d" % button),
                 (70, 1, "e", at[0], at[1], "p%d" % button)])
        time.sleep(0.4)
    assert b.alive(), "the app went away"
    after = (b.py(SELECTED), b.py(LOCATION), b.py(VIEW3D))
    assert after == before, "a side button changed something: %r -> %r" % (before, after)
    assert not _menu_open(b), "a side button opened a menu"


# ---------------------------------------------------------------------------- line 22


def test_line22_after_the_mouse_a_finger_still_orbits_and_the_pencil_still_selects(b):
    view = mb._setup(b, "TOUCH")
    start, end = mb._corner_outside(view)
    mb._pointer(b, mb._drag(start, end))
    _click(b, start)
    b.mouse_click(start)
    time.sleep(0.4)
    b.py(mb.DESELECT)
    before = b.py(VIEW3D)
    x, y = mw._middle(view)
    b.drag((x - 80, y), (x + 80, y), ms=400)
    time.sleep(0.5)
    assert b.py(VIEW3D)[4:] != before[4:], "a finger's drag no longer orbits after the mouse"
    b.pencil_tap(_center(b), settle=0.6)
    b.wait_until(lambda: b.py(SELECTED) == ["Cube"], timeout=5.0,
                 what="the Pencil's tap selecting the cube after the mouse (now %r)" %
                 b.py(SELECTED))


# ---------------------------------------------------------------------------- lines 2 and 4


def test_lines2_and_4_the_wheel_over_the_outliner_properties_and_tools_is_left_to_them(b):
    ol._open(b)
    b.tap(b.one(text="Properties", cls="SKToggleButton"), settle=0.8)
    time.sleep(0.5)
    # (-=S=- editors: the part of a section that shows; the middle of one cut by the card's foot
    # was a point below the card, over Blender's window.)
    sections = [v.get("vis") for v in b.find(cls="SKSection") if v.get("vis")[3] >= 60]
    assert sections, "Properties shows no section"
    targets = {
        "Outliner": ol._row(b, "Cube").frame,
        "Properties": max(sections, key=lambda f: f[3]),
        "the tool column": [v for v in b.find(cls="SKButton")
                            if v.frame[0] < 80 and 150 < v.frame[1] < 700][0].frame,
    }
    before = b.py(VIEW3D)
    took = {name: mw._wheel(b, x + w / 2.0, y + h / 2.0, 2)
            for name, (x, y, w, h) in targets.items()}
    time.sleep(0.5)
    assert took == {name: 0 for name in targets}, "Blender's window took a wheel over %r" % took
    assert b.py(VIEW3D) == before, "the 3D view moved under a wheel over a native view"


# ---------------------------------------------------------------------------- line 8


def test_line8_a_mouse_right_click_on_an_outliner_row_opens_its_menu(b):
    ol._open(b)
    b.mouse_click(ol._row(b, "Cube"), button="RIGHT", settle=1.0)
    opened = _menu_open(b)
    _close(b)
    assert opened, "a right click on the Cube's row opened no menu"


def test_line8_a_number_field_has_its_menu_for_a_right_click(b):
    """The field's context menu is UIKit's own; the Mac shows it outside the app's views, so what
    it offers is read (`system_menu(held=True)`). That the click opens it is UIKit's part."""
    ol._open(b)
    b.tap(b.one(text="Properties", cls="SKToggleButton"), settle=0.8)
    fields = b.find(cls="SKNumberField")
    assert fields, "Properties shows no number field"
    def titles(items):
        return [t for i in items for t in [i["title"]] + titles(i.get("children") or []) if t]
    offered = titles(b.system_menu(fields[0], held=True))
    assert any("Keyframe" in t for t in offered), "the field's menu has no keyframe row: %r" % offered


# ---------------------------------------------------------------------------- line 26


def test_line26_a_mouse_click_on_a_tool_picks_it_the_first_time(b):
    view = mb._setup(b, "TOUCH")
    assert view["tool"] == "builtin.select_box"
    move = b.one(text="Move", cls="SKButton")
    b.mouse_click(move, settle=0.6)
    assert mb._view(b)["tool"] == "builtin.move", "one click on Move left the tool %r" % (
        mb._view(b)["tool"],)


def test_line26_a_mouse_click_on_an_outliner_switch_works_the_first_time(b):
    ol._open(b)
    hidden = "result = bpy.data.objects['Cube'].hide_get()"
    assert b.py(hidden) is False
    b.mouse_click(ol._switch(b, "Cube", "Temporarily hide in viewport"), settle=0.6)
    b.wait_until(lambda: b.py(hidden) is True, timeout=3.0,
                 what="one click on the Cube's eye hiding it")


# ---------------------------------------------------------------------------- a double click


def test_a_mouse_double_click_on_an_outliner_row_opens_its_name(b):
    ol._open(b)
    x, y = b._point(b.one(text="Cube", cls="UILabel", inside=ol._row(b, "Cube")))
    b.touch([(0, 1, "b", x, y, "p1"), (60, 1, "e", x, y, "p1"),
             (180, 1, "b", x, y, "p1"), (240, 1, "e", x, y, "p1")])
    b.wait_until(lambda: ol._renaming(b), timeout=5.0, what="the Cube's name open for typing")
    # (Left open it kept the keyboard, and a test much later failed for it: A40.)
    b.mouse_click(b.view3d_point(0.3, 0.75))
    b.wait_until(lambda: not ol._renaming(b), what="the name closed by a click elsewhere")


# ---------------------------------------------------------------------------- line 3, 2D editors


def _node_editor(b):
    b.reset("TOUCH")
    rows._workspace(b, "Animation")
    b.py(anim.TURN % "ShaderNodeTree")
    time.sleep(1.0)
    b.py((anim.IN % "ShaderNodeTree") + "bpy.ops.node.view_all()")
    time.sleep(0.6)
    return rows._region_center(b, "NODE_EDITOR", native=True)


def _view2d(b, ui_type):
    return b.py(anim.VIEW % ui_type)


def test_line3_the_wheel_over_the_dope_sheet_zooms_its_frames(b):
    anim._editor(b, "DOPESHEET", "action.view_all")
    x, y = rows._region_center(b, "DOPESHEET_EDITOR", native=True)
    before = _view2d(b, "DOPESHEET")
    assert mw._wheel(b, x, y, 2) == 1, "Blender's window did not take the wheel"
    width = lambda v: v[2] - v[0]
    b.wait_until(lambda: width(_view2d(b, "DOPESHEET")) < width(before) - 1e-3, timeout=5.0,
                 what="the Dope Sheet zooming in (shows %r)" % (before,))


def test_line3_the_wheel_over_the_node_editor_zooms_it(b):
    x, y = _node_editor(b)
    before = _view2d(b, "ShaderNodeTree")
    assert mw._wheel(b, x, y, 2) == 1, "Blender's window did not take the wheel"
    width = lambda v: v[2] - v[0]
    b.wait_until(lambda: width(_view2d(b, "ShaderNodeTree")) < width(before) - 1e-3,
                 timeout=5.0, what="the node editor zooming in (shows %r)" % (before,))


def _scrolls(b, key, axis):
    x, y = _node_editor(b)
    before = _view2d(b, "ShaderNodeTree")
    took = mw._with_key(b, key, lambda bit: [mw._wheel(b, x, y, 2, flags=bit) for _ in range(2)])
    assert took == [1, 1], took
    b.wait_until(lambda: abs(_view2d(b, "ShaderNodeTree")[axis] - before[axis]) > 1e-3,
                 timeout=5.0, what="the node editor scrolling (shows %r)" % (before,))
    after = _view2d(b, "ShaderNodeTree")
    w0, w1 = before[2] - before[0], after[2] - after[0]
    assert abs(w1 - w0) < 1e-2 * max(abs(w0), 1.0), "it zoomed: %r -> %r" % (before, after)


def test_line3_ctrl_and_the_wheel_scroll_the_node_editor_sideways(b):
    _scrolls(b, CTRL, 0)


def test_line3_shift_and_the_wheel_scroll_the_node_editor_up_and_down(b):
    _scrolls(b, SHIFT, 1)


# ---------------------------------------------------------------------------- a drag in a 2D editor


def test_a_mouse_left_drag_on_the_dope_sheets_empty_canvas_box_selects_keys(b):
    """From beside a key, across it: Blender's box, which selects it (the Pencil's own path,
    `test_canvas_touches_anim._pencil_box`; higher up is the time ruler, which scrubs)."""
    anim._editor(b, "DOPESHEET", "action.view_all")
    b.py(anim.DESELECT_KEYS)
    x, y = anim._dope_point(b, "DOPESHEET", 10.0)
    keys = b.py(anim.KEYS)
    b.mouse_drag((x - 40.0, y + 14.0), (x + 30.0, y - 14.0), ms=500, settle=0.6)
    assert b.py(anim.KEYS_SELECTED) >= 1, "the mouse's box selected no key"
    assert b.py(anim.KEYS) == keys, "a key moved: %r" % b.py(anim.KEYS)


# ---------------------------------------------------------------------------- the drawer's editors

# The editors of the drawer whose main region Blender's keymap gives a right-click menu.
DRAWER_MENUS = (
    ("DOPESHEET", "DOPESHEET_EDITOR"), ("FCURVES", "GRAPH_EDITOR"), ("NLA_EDITOR", "NLA_EDITOR"),
    ("ShaderNodeTree", "NODE_EDITOR"), ("SEQUENCE_EDITOR", "SEQUENCE_EDITOR"),
    ("TEXT_EDITOR", "TEXT_EDITOR"), ("CONSOLE", "CONSOLE"), ("INFO", "INFO"),
)  # (-=S=- editors: not FILES, which in Touch is iPadOS's own browser.)
REGION = ("_a = max([a for a in bpy.context.screen.areas if a.ui_type == %r],"
          " key=lambda a: a.width * a.height)\n"
          "_r = [r for r in _a.regions if r.type == 'WINDOW' and r.width > 8][0]\n"
          "result = [_r.x, _r.y, _r.width, _r.height]")


def _right_click_in(b, ui_type):
    b.reset("TOUCH")
    if ui_type == "DOPESHEET":
        b.py(anim.KEYED)
    rows._workspace(b, "Animation")
    b.py(anim.TURN % ui_type)
    if ui_type == "SEQUENCE_EDITOR":  # (Its menu's poll: no menu in a scene without a sequence.)
        b.py("_s = bpy.context.scene\n_s.sequence_editor_create()\n"
             "bpy.context.workspace.sequencer_scene = _s")
    time.sleep(1.2)
    x, y, w, h = b.py(REGION % ui_type)
    at = b.region_point(x + w / 2.0, y + h / 2.0)
    b.mouse_click(at, button="RIGHT", settle=1.0)
    opened = _menu_open(b) or any(r.get("popup") for r in b.blender_drawn())
    _close(b)
    assert opened, "a right click in the %s opened no menu" % ui_type


def _make(ui_type):
    def test(b):
        _right_click_in(b, ui_type)
    test.__name__ = "test_a_mouse_right_click_in_the_drawers_%s_opens_its_menu" % ui_type.lower()
    return test


for _ui, _space in DRAWER_MENUS:
    globals()["test_a_mouse_right_click_in_the_drawers_%s_opens_its_menu" % _ui.lower()] = \
        _make(_ui)


# ---------------------------------------------------------------------------- line 18


def _box(b, name, at, half=14):
    """The colors on screen around `at` (points): 29 x 29 samples a point apart."""
    pic = b.picture(name)
    s = b.picture_scale(pic, b.screen[2])
    ox, oy = b.screen[0], b.screen[1]
    return [b.picture_rgb(pic, int((at[0] + i - ox) * s), int((at[1] + j - oy) * s))[:3]
            for i in range(-half, half + 1) for j in range(-half, half + 1)]


def _changed(p, q):
    return sum(1 for a, c in zip(p, q) if max(abs(x - y) for x, y in zip(a, c)) > 24)


def test_line18_the_gizmos_arrow_lights_up_under_the_pointer_and_goes_out(b):
    """Blender draws the part under the pointer in its highlight color. The pointer away from it,
    on it, and away again."""
    mc._cube(b)
    b.py(mc.MOVE_TOOL)
    time.sleep(0.5)
    b.views()
    arrow = b.py(mc.X_ARROW)
    assert arrow, "the Move gizmo's X arrow takes hold nowhere along X from the Cube"
    at = b.region_point(arrow[0], arrow[1])
    away = b.view3d_point(0.3, 0.8)
    b.mouse_move(away, settle=0.6)
    off = _box(b, "line18_off", at)
    b.mouse_move(at, settle=0.6)
    on = _box(b, "line18_on", at)
    b.mouse_move(away, settle=0.6)
    off_again = _box(b, "line18_off_again", at)
    noise, lit = _changed(off, off_again), _changed(off, on)
    assert lit > 20 and lit > 4 * noise, (
        "the arrow looks the same under the pointer: %d of %d samples changed (%d with the pointer "
        "away both times)" % (lit, len(on), noise))
