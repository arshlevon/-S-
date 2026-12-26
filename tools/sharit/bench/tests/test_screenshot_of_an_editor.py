# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Save Screenshot (Editor) saves the editor's part of the window (interface, 12-25).

On the iPad it closed the app: Touch's main editor is one pixel larger than the window each way
(`frame_area_rect`), and the row past the picture was read, past the end of its memory. The bench's
picture has room behind it, so nothing closed there: the saved picture was one pixel too large
instead, which is what these tests see. (`screenshot_exec`, `screendump.cc`)
"""

import os
import struct
import time

import workspace_steps as steps

AREAS = ("w = bpy.context.window_manager.windows[0]\n"
         "result = [[w.width, w.height], [[a.type, a.x, a.y, a.width, a.height] "
         "for a in w.screen.areas]]")
SHOT = ("w = bpy.context.window_manager.windows[0]\n"
        "with bpy.context.temp_override(window=w, area=w.screen.areas[%d]):\n"
        "    try:\n"
        "        result = [list(bpy.ops.screen.screenshot_area(filepath=%r, "
        "check_existing=False)), '']\n"
        "    except RuntimeError as e:\n"
        "        result = [[], str(e)]")


def _size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", head[:8]
    return struct.unpack(">II", head[16:24])


def _every_editor(b, what):
    """Each editor of the screen saved: as large as its part in the window, or, for one that is
    not on the screen, a report and no file. The number on the screen."""
    window, areas = b.py(AREAS, window=False)
    shown = 0
    path = os.path.join(b.docs, "sharit_editor.png")
    for i, (kind, x, y, w, h) in enumerate(areas):
        part = (min(x + w, window[0]) - max(x, 0), min(y + h, window[1]) - max(y, 0))
        if os.path.exists(path):
            os.remove(path)
        did, said = b.py(SHOT % (i, path), window=False)
        print("SHOT", what, kind, "area", [x, y, w, h], "window", window, did, said.strip())
        assert b.alive(), "the app closed (%s, %s)" % (what, kind)
        if min(part) <= 0:
            assert "not on the screen" in said, (what, kind, did, said)
            assert not os.path.exists(path), "a picture of %s, which is not shown" % kind
            continue
        shown += 1
        assert did == ["FINISHED"], (what, kind, did, said)
        size = _size(path)
        os.remove(path)
        assert size == part, "%s, %s: the picture is %r, its part of the window %r" % (
            what, kind, size, part)
    return shown


def test_in_touch_the_picture_is_the_editors_part_of_the_window(b):
    b.reset("TOUCH")
    assert _every_editor(b, "Touch") == 1, "more than the 3D view on the screen"


def test_in_touch_with_a_pane_and_the_drawer_open(b):
    b.reset("TOUCH")
    steps.switch_workspace(b, "Layout")
    for name in ("Outliner", "Drawer"):
        if b.one(text=name, cls="SKToggleButton").get("v") != "1":
            steps.toggle(b, name)
    time.sleep(0.6)
    assert _every_editor(b, "Touch, a pane and the drawer") >= 3


def test_in_desktop_the_picture_is_the_editors_part_of_the_window(b):
    b.reset("CLASSIC")
    try:
        time.sleep(1.0)
        assert _every_editor(b, "Desktop") >= 3
    finally:
        b.reset("TOUCH")


# The asset preview's capture over a 3D view (`screenshot_preview_exec`, `asset_ops.cc`).

BROWSER = """
_w = bpy.context.window_manager.windows[0]
_v = max((a for a in _w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height)
_o = [a for a in _w.screen.areas if a.type != 'VIEW_3D']
_a = next((a for a in _o if a.ui_type == 'ASSETS'), None) or \\
    max(_o, key=lambda a: a.width * a.height)
"""
PREPARE = BROWSER + """
_a.ui_type = 'ASSETS'
_v.spaces.active.show_region_toolbar = True
bpy.data.objects['Cube'].asset_mark()
result = 1
"""
LOCAL = BROWSER + """
_p = _a.spaces.active.params
result = None
if _p:
    _p.asset_library_reference = 'LOCAL'
    _r = next(r for r in _a.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=_w, area=_a, region=_r):
        _a.spaces.active.activate_asset_by_id(bpy.data.objects['Cube'])
        result = bpy.context.asset.name if bpy.context.asset else None
"""
VIEW = BROWSER + """
_r = next(r for r in _v.regions if r.type == 'WINDOW')
result = [[_v.x, _v.y, _v.width, _v.height], [_r.x, _r.y, _r.width, _r.height],
          [_w.width, _w.height]]
"""
CAPTURE = BROWSER + """
_r = next(r for r in _a.regions if r.type == 'WINDOW')
with bpy.context.temp_override(window=_w, area=_a, region=_r):
    _a.spaces.active.activate_asset_by_id(bpy.data.objects['Cube'])
    try:
        _d = list(bpy.ops.asset.screenshot_preview(p1=%r, p2=%r, force_square=False))
        _e = ''
    except RuntimeError as e:
        _d, _e = [], str(e)
_i = bpy.data.objects['Cube'].preview
result = [_d, _e, list(_i.image_size) if _i else None]
"""


def _capture_to_the_edge(b, what):
    """From the view's middle to its area's upper right corner: the picture is the part of the
    view's own region, in its proportions."""
    b.py(PREPARE)  # (With the window: the toolbar's switch needs it.)
    b.wait_until(lambda: b.py(LOCAL, window=False) == "Cube", timeout=10.0, what="the asset picked")
    (x, y, w, h), (rx, ry, rw, rh), window = b.py(VIEW, window=False)
    p1 = [x + w // 2, y + h // 4]
    p2 = [min(x + w, window[0]) - 1, min(y + h, window[1]) - 1]
    did, said, size = b.py(CAPTURE % (p1, p2), window=False)
    print("PREVIEW", what, [x, y, w, h], [rx, ry, rw, rh], p1, p2, did, said.strip(), size)
    assert b.alive() and did == ["FINISHED"], (what, did, said)
    part = (min(p2[0] + 1, rx + rw) - p1[0], min(p2[1] + 1, ry + rh) - p1[1])
    k = 256.0 / max(part)
    assert max(size) == 256 and abs(size[0] - part[0] * k) <= 1.0 and \
        abs(size[1] - part[1] * k) <= 1.0, "%s: the preview is %r, the view's part %r" % (
            what, size, part)
    return (rw, rh) != (w, h), [x, y, w, h], [rx, ry, rw, rh]


def test_an_assets_preview_captured_to_the_views_edge(b):
    """In Touch, and in Desktop with no region overlap: there the headers and the toolbar take
    their own room, and the view's picture is smaller than its area."""
    b.reset("TOUCH")
    try:
        _capture_to_the_edge(b, "Touch")
        b.reset("CLASSIC")
        overlap = b.py("s = bpy.context.preferences.system\nresult = s.use_region_overlap\n"
                       "s.use_region_overlap = False")
        try:
            time.sleep(1.0)
            smaller, area, region = _capture_to_the_edge(b, "Desktop, no overlap")
            assert smaller, "the view's region is as large as its area"
            # A strip of the view's own part, two pixels wide: a report, not an icon of no width.
            x, y, w, h = region
            assert x - area[0] >= 16, "no toolbar beside the view: %r in %r" % (region, area)
            did, said, _ = b.py(CAPTURE % ([area[0], y + h // 4], [x + 1, y + h - 1]),
                                window=False)
            assert b.alive() and not did and "Invalid" in said, (did, said)
        finally:
            b.py("bpy.context.preferences.system.use_region_overlap = %r" % overlap)
    finally:
        b.reset("TOUCH")
