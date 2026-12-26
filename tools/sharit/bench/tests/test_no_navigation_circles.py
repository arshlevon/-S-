# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-25) No navigation circles in Touch's 2D editors. The user, with a picture of the
UV Editor in the drawer: "We don't need these circles for navigation we can use our fingers. Remove
them." Blender's Zoom and Pan buttons (`view2d_gizmo_navigate.cc`) stood at the top right of the
Image, UV and Movie Clip editors and the Sequencer's preview.

Judged by sight: the editor's picture with its own Navigate setting off and on. In Touch they are
the same, so no file or script brings the circles back; in Desktop the circles stay. Two
fingers still pan and zoom."""

import os
import time

import pixels
import test_canvas_touches as canvas
import test_canvas_touches_clip as clip
import test_canvas_touches_seq as seq
import test_drawer_regions as drawers
import test_mouse_2d_editors as mouse

UI = "a.ui_type == %r"
AREA = "_a = [a for a in bpy.context.window_manager.windows[0].screen.areas if %s][0]\n"
SET = AREA + ("_s = _a.spaces.active\n_s.show_gizmo = True\n_s.show_gizmo_navigate = %r\n"
              "_a.tag_redraw()\nresult = _s.show_gizmo_navigate")
REGION = AREA + ("_r = max((r for r in _a.regions if r.type in ('WINDOW', 'PREVIEW') and r.height > 8),\n"
                 "        key=lambda r: (r.type == 'PREVIEW', r.width * r.height))\n"
                 "_w = bpy.context.window_manager.windows[0]\n"
                 "result = [_r.x, _r.y, _r.width, _r.height, _w.width, _w.height]")


def _differ(b, area, what, picture):
    """In the editor `area` (a condition on `a`), how many pixels of its main region the Navigate setting changes."""
    x, y, w, h, win_w, win_h = b.py(REGION % area, window=False)
    shots = []
    for on in (False, True):
        assert b.py(SET % (area, on), window=False) is on
        time.sleep(1.0)
        shots.append(picture("%s_%s" % (what, "on" if on else "off")))
    (pw, ph, off, bpp, bpc), (_, _, on, _, _) = shots
    k = pw / float(win_w)
    x0, x1 = max(0, int(x * k)), min(pw, int((x + w) * k))
    y0, y1 = max(0, int(ph - (y + h) * k)), min(ph, int(ph - y * k))
    assert x1 - x0 > 60 and y1 - y0 > 60, "the editor is not on screen: %r" % ((x0, x1, y0, y1),)
    changed = 0
    for row in range(y0, y1):
        p, q = off[row][x0 * bpp:x1 * bpp], on[row][x0 * bpp:x1 * bpp]
        if p != q:
            changed += sum(1 for i in range(0, len(p), bpp)
                           if any(abs(p[i + c * bpc] - q[i + c * bpc]) > 8 for c in range(3)))
    print("CIRCLES", what, "pixels changed by Navigate:", changed)
    return changed


def _none(b, area, what):
    changed = _differ(b, area, what, b.picture)
    assert changed < 20, "%s: Navigate changes %d pixels: its circles show" % (what, changed)


def test_none_in_the_uv_editor(b):
    b.reset("TOUCH")
    canvas._uv_editor(b)
    _none(b, UI % "UV", "uv_main")


def test_none_in_the_image_editor(b):
    b.reset("TOUCH")
    canvas._paint_canvas(b)
    ui_type = b.py("result = [a.ui_type for a in bpy.context.screen.areas if a.type == 'IMAGE_EDITOR'][0]")
    b.py("[a for a in bpy.context.screen.areas if a.type == 'IMAGE_EDITOR'][0].ui_type = "
         "'IMAGE_EDITOR'\nresult = None")
    time.sleep(0.8)
    print("the area was", ui_type)
    _none(b, UI % "IMAGE_EDITOR", "image_main")


def test_none_in_the_drawers_uv_and_image_editors(b):
    for ui_type in ("UV", "IMAGE_EDITOR"):
        b.reset("TOUCH")
        drawers._drawer(b, ui_type)
        _none(b, UI % ui_type, "drawer_%s" % ui_type.lower())


def test_none_in_the_drawers_clip_editor(b):
    b.reset("TOUCH")
    drawers._drawer(b, "CLIP_EDITOR")
    b.py(clip.CLIP + "\n" + AREA % (UI % "CLIP_EDITOR") +
         "_a.spaces.active.clip = bpy.data.movieclips[0]\n_a.tag_redraw()\nresult = None")
    time.sleep(1.0)
    _none(b, UI % "CLIP_EDITOR", "drawer_clip")


def test_none_in_the_sequencers_preview(b):
    """The preview in a main area, with a strip's image in it (with no scene it draws nothing)."""
    seq._video_editing(b)
    _none(b, "a.type == 'SEQUENCE_EDITOR' and a.spaces.active.view_type == 'PREVIEW'",
          "main_preview")


def test_the_desktop_style_keeps_them(b):
    """Looked for where they stand, at the main region's top right: 876 bright pixels with them, 0
    without. (Not two pictures compared, as in Touch: on the bench Desktop at rest often keeps its
    old picture after a setting changed, with or without this patch.)"""
    b.reset("CLASSIC")
    try:
        area = UI % "UV"
        b.py("_w = bpy.context.window_manager.windows[0]\n"
             "_w.workspace = bpy.data.workspaces['UV Editing']\nresult = None", window=False)
        time.sleep(2.0)
        assert b.py(AREA % area + "_s = _a.spaces.active\nresult = [_s.show_gizmo, "
                    "_s.show_gizmo_navigate, bpy.context.preferences.view.show_navigate_ui]",
                    window=False) == [True] * 3, "the circles are not switched on"
        x, y, w, h, win_w, _ = b.py(REGION % area, window=False)
        path = os.path.join(b.docs, "sharit_circles_desktop.png")
        b.py("_w = bpy.context.window_manager.windows[0]\n"
             "with bpy.context.temp_override(window=_w):\n"
             "    bpy.ops.screen.screenshot(filepath=%r)\nresult = None" % path, window=False)
        pw, ph, rows, bpp, bpc = pixels.load(path)
        os.remove(path)
        k = pw / float(win_w)
        right, top = int((x + w) * k), int(ph - (y + h) * k)
        bright = sum(1 for j in range(top, top + 260) for i in range(right - 100, right - 34)
                     if rows[j][i * bpp] > 90)
        print("CIRCLES uv_desktop bright pixels:", bright)
        assert bright > 200, "Desktop's circles are gone: %d bright pixels" % bright
    finally:
        b.reset()


def test_two_fingers_still_pan_and_zoom_the_uv_view(b):
    for how in ("FINGERS", "PENCIL"):
        b.reset("TOUCH")
        x, y = canvas._uv_editor(b)
        b.work_with(how)
        view = b.py(canvas.VIEW)
        b.two_finger_drag((x, y), (x + 80.0, y + 40.0), settle=0.6)
        assert canvas._moved(b.py(canvas.VIEW), view, by=20.0), "%s: two fingers did not pan" % how
        size = b.py(mouse.UV_ZOOM)
        b.pinch((x, y), 120.0, 240.0, settle=0.6)
        assert b.py(mouse.UV_ZOOM) > 1.3 * size, "%s: the pinch did not zoom" % how
