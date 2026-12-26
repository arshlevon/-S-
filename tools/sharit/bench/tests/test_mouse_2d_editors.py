# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-23, Track M; for the 1.06 docs) A mouse's three buttons in the 2D editors of
Touch, and two drawing tools under a mouse.

What each button does is Blender's (`blender_default.py`, left click select):
- UV Editor: a left drag with Select Box boxes UVs (`uv.select_box`), the middle button pans
  (`image.view_pan`) and with Ctrl zooms (`image.view_zoom`), a right click opens
  `IMAGE_MT_uvs_context_menu`.
- Image Editor: in Paint a left drag paints (`paint.image_paint`), the middle button pans. A right
  click opens `VIEW3D_PT_paint_texture_context_menu` in Paint; in View, without a mask, it is
  bound to nothing.
- Graph Editor: a left click on a key selects it (`graph.clickselect`), a left drag on it moves it
  (`transform.translate`), the middle button pans (`view2d.pan`), a right click opens
  `GRAPH_MT_context_menu`.
- Annotate Line in Curves Sculpt and Vertex Smear for Grease Pencil: each tool's own test
  (`test_tools_sculpt_curves.py`, `test_tools_vertex_grease_pencil.py`: same scene, same drag,
  same judging), its Pencil's drag made by a mouse."""

import time

import test_canvas_touches as canvas
import test_canvas_touches_anim as anim
import test_mouse_wheel as mw
import workspace_steps as ws


def _menu(b):
    return bool(b.find(cls=ws.MENU_ROW) or b.find(cls="SKPopoverContainer"))


def _right_click(b, at):
    """Whether a right click there opens a menu; closed again."""
    assert not _menu(b), "a menu was open before the right click"
    b.mouse_click(at, button="RIGHT", settle=1.0)
    opened = _menu(b)
    if opened:
        b.key("ESC", settle=0.5)
    return opened


# ---------------------------------------------------------------------------- the UV Editor


def _uv(b):
    b.reset("TOUCH")
    center = canvas._uv_editor(b)
    canvas._uv_tool(b, "builtin.select_box")
    canvas._uv_select_all(b, "DESELECT")
    return center


def test_uv_editor_a_mouse_left_drag_box_selects(b):
    _uv(b)
    view = b.py(canvas.VIEW)
    b.mouse_drag(canvas._uv_point(b, -0.3, -0.3), canvas._uv_point(b, 1.3, 1.3), ms=600, settle=0.6)
    assert b.py(canvas.UV_SELECTED) > 0, "the mouse's box selected nothing"
    assert not canvas._moved(b.py(canvas.VIEW), view), "the left drag moved the view"


def test_uv_editor_a_mouse_middle_drag_pans(b):
    x, y = _uv(b)
    view = b.py(canvas.VIEW)
    b.mouse_drag((x, y), (x + 80.0, y + 30.0), button="MIDDLE", ms=500, settle=0.6)
    assert canvas._moved(b.py(canvas.VIEW), view), "the middle drag did not pan"
    assert b.py(canvas.UV_SELECTED) == 0, "the middle drag selected UVs"


UV_ZOOM = ("r = [r for a in bpy.context.screen.areas if a.type == 'IMAGE_EDITOR'"
           " for r in a.regions if r.type == 'WINDOW'][0]\n"
           "p, q = r.view2d.view_to_region(0, 0, clip=False), r.view2d.view_to_region(1, 0, clip=False)\n"
           "result = abs(q[0] - p[0])")


def test_uv_editor_ctrl_and_a_mouse_middle_drag_zoom(b):
    x, y = _uv(b)
    before = b.py(UV_ZOOM)
    mw._with_key(b, mw.CTRL, lambda bit: b.mouse_drag(
        (x, y), (x, y - 120.0), button="MIDDLE", ms=500, settle=0.6))
    after = b.py(UV_ZOOM)
    assert abs(after - before) > 0.05 * before, "Ctrl and the middle drag did not zoom: %r -> %r" % (
        before, after)


def test_uv_editor_a_mouse_right_click_opens_its_menu(b):
    at = _uv(b)
    assert _right_click(b, at), "a right click in the UV Editor opened no menu"


# ---------------------------------------------------------------------------- the Image Editor


def _paint(b):
    b.reset("TOUCH")
    return canvas._paint_canvas(b)




def test_image_editor_a_mouse_left_drag_paints(b):
    x, y = _paint(b)
    view, pixels = b.py(canvas.VIEW), b.py(canvas.PIXELS)
    b.mouse_drag((x - 60.0, y), (x + 60.0, y), ms=600, settle=0.8)
    assert b.py(canvas.PIXELS) != pixels, "the mouse's drag painted nothing"
    assert not canvas._moved(b.py(canvas.VIEW), view), "the left drag moved the view"


def test_image_editor_a_mouse_middle_drag_pans(b):
    x, y = _paint(b)
    view, pixels = b.py(canvas.VIEW), b.py(canvas.PIXELS)
    b.mouse_drag((x, y), (x + 80.0, y + 30.0), button="MIDDLE", ms=500, settle=0.6)
    assert canvas._moved(b.py(canvas.VIEW), view), "the middle drag did not pan"
    assert b.py(canvas.PIXELS) == pixels, "the middle drag painted"


def test_image_editor_a_mouse_right_click_opens_the_brush_menu_in_paint(b):
    at = _paint(b)
    pixels = b.py(canvas.PIXELS)
    opened = _right_click(b, at)
    assert b.py(canvas.PIXELS) == pixels, "the right click painted"
    assert opened, "a right click in the Image Editor's Paint mode opened no menu"


# ---------------------------------------------------------------------------- the Graph Editor

SELECTED_KEYS = anim.FCURVE + ("result = [round(k.co.x, 2) for k in fc.keyframe_points"
                               " if k.select_control_point]")


def _graph(b):
    """The Cube's keys framed in the Graph Editor, none selected. The key at frame 10, on
    screen."""
    b.reset("TOUCH")
    anim._editor(b, "FCURVES", "graph.view_all")
    b.py(anim.DESELECT_KEYS)
    time.sleep(0.4)
    return anim._point(b, "FCURVES", 10.0, 1.0)


def _graph_view(b):
    return b.py(anim.VIEW % "FCURVES")


def test_graph_editor_a_mouse_click_selects_a_key(b):
    key = _graph(b)
    b.mouse_click(key, settle=0.6)
    assert b.py(SELECTED_KEYS) == [10.0], "a click on the key at 10 selected %r" % (
        b.py(SELECTED_KEYS),)


def test_graph_editor_a_mouse_left_drag_moves_a_key(b):
    x, y = _graph(b)
    keys, view = b.py(anim.KEYS), _graph_view(b)
    b.mouse_click((x, y), settle=0.5)
    b.mouse_drag((x, y), (x + 60.0, y - 20.0), ms=500, settle=0.6)
    after = b.py(anim.KEYS)
    assert after[1] != keys[1] and after[0] == keys[0] and after[2] == keys[2], (
        "the drag on the middle key: %r -> %r" % (keys, after))
    assert _graph_view(b) == view, "the left drag moved the view"


def test_graph_editor_a_mouse_middle_drag_pans(b):
    x, y = _graph(b)
    keys, view = b.py(anim.KEYS), _graph_view(b)
    b.mouse_drag((x, y), (x + 80.0, y + 30.0), button="MIDDLE", ms=500, settle=0.6)
    assert _graph_view(b) != view, "the middle drag did not pan"
    assert b.py(anim.KEYS) == keys, "the middle drag moved keys"


def test_graph_editor_a_mouse_right_click_opens_its_menu(b):
    at = _graph(b)
    assert _right_click(b, at), "a right click in the Graph Editor opened no menu"
