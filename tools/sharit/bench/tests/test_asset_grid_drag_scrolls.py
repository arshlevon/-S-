# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-23, A36) A finger's drag in the Asset Browser's grid scrolls it, wherever it
starts, and selects nothing.

A drag begun between two columns of assets drew Blender's box select and left an asset selected.
Blender's keymap has `file.select_box` on a left drag ("File Browser Main") and `view2d.pan` on a
trackpad's pan ("View2D Buttons List"); a finger sent both. From Blender's manual: Editors > File
Browser > Selecting (a box drag with the left button selects) and Editors > Asset Browser (an asset
is dragged from the grid into the 3D view).

A finger held still and then dragged still picks the asset up (the user's G1 of 11-18, hold and
drag), and a mouse's left drag and the Pencil's still box select."""

import time

import test_asset_browser_bar as bar
import test_asset_catalogs as apc
import test_dock_stack as ds
import test_input_table as table
import test_keys_after_a_click_off as keys_after
import test_search as search

LOOK = apc.ASSETS + """_r = [r for r in _a.regions if r.type == 'WINDOW'][0]
with bpy.context.temp_override(area=_a, region=_r, space_data=_s):
    result = [_r.view2d.region_to_view(0, 0)[1], sorted(x.name for x in (bpy.context.selected_assets or [])),
              [_r.x, _r.y, _r.width, _r.height], bpy.context.window.height]
"""
SET = apc.ASSETS + """_p = _s.params
_p.asset_library_reference = 'ESSENTIALS'
_p.asset_catalog_visibility = 'ALL'
_p.display_type = 'THUMBNAIL'
_a.tag_redraw()
result = None"""
NONE = apc.ASSETS + """_r = [r for r in _a.regions if r.type == 'WINDOW'][0]
with bpy.context.temp_override(area=_a, region=_r, space_data=_s):
    bpy.ops.file.select_all(action='DESELECT')
result = None"""


def _look(b):
    """How far the grid is scrolled (Blender's view, pixels), the names selected, and its region on
    screen in points (x, y from the top, width, height)."""
    view, names, (x, y, w, h), win_h = b.py(LOOK)
    s = float(b.scale)
    return view, names, (x / s, (win_h - y - h) / s, w / s, h / s)


def _tiles(b, room):
    """The previews on screen, whole: Blender's square buttons in the grid, by row then column."""
    found = set()
    for block in b.blender_ui():
        if block.get("area") != "FILE_BROWSER" or block.get("region") != "WINDOW":
            continue
        for but in block.get("buttons", ()):
            f = but.get("f")
            if f and f[2] > 60 and f[3] > 60 and f[0] >= room[0] - 1 and \
                    f[0] + f[2] <= room[0] + room[2] + 1 and f[1] >= room[1] and \
                    f[1] + f[3] <= room[1] + room[3]:
                found.add(tuple(round(v, 1) for v in f))
    return sorted(found, key=lambda f: (round(f[1] / 10.0), f[0]))


def _start(b, how):
    ds._start(b)
    bar._open(b)
    b.py(SET)
    b.wait_until(lambda: len(b.py(apc.LISTED)) > 20, timeout=15.0, what="Essentials listed")
    b.work_with(how)
    assert b.py("import bpy\nresult = bpy.context.preferences.inputs.work_with") == how
    b.py(NONE)
    time.sleep(1.0)
    view, names, room = _look(b)
    assert not names, names
    tiles = _tiles(b, room)
    assert len(tiles) >= 2, "no two previews on screen: %r in %r" % (tiles, room)
    return room, tiles


def _end(b):
    ds._close_all(b)
    b.reset()


def _places(room, tiles):
    """Where a drag starts: on an asset, between two columns, between two rows."""
    first = tiles[0]
    row = [t for t in tiles if abs(t[1] - first[1]) < 10]
    assert len(row) >= 2, "one column only: %r" % tiles
    left, right = row[0], row[1]
    mid = (left[0] + left[2] + right[0]) / 2.0
    low = min(room[1] + room[3] * 0.85, room[1] + room[3] - 30.0)
    on = [t for t in tiles if t[1] + t[3] / 2.0 <= low][-1]
    return {"on an asset": (on[0] + on[2] / 2.0, on[1] + on[3] / 2.0),
            "between two columns": (mid, low),
            "between two rows": (left[0] + left[2] / 2.0, on[1] + on[3] + 2.0)}


def _scrolls(b, how):
    room, tiles = _start(b, how)
    wrong = []
    print("ROOM", how, [round(v) for v in room], "the first asset", tiles[0])
    try:
        up = min(room[3] * 0.4, 240.0)
        for name, (x, y) in _places(room, tiles).items():
            before = _look(b)[0]
            b.drag((x, y), (x, y - up), ms=500, settle=0.8)
            after, names, _ = _look(b)
            print("GRID", how, name, "from", (round(x), round(y)), "scrolled",
                  round(after - before), "selected", names)
            travel = up * float(b.scale)
            if not 0.7 * travel <= abs(after - before) <= 1.3 * travel:
                wrong.append("%s: scrolled %d px of the finger's %d" % (name, after - before, travel))
            if names:
                wrong.append("%s: selected %r" % (name, names))
            b.py(NONE)
            b.drag((x, y - up), (x, y), ms=500, settle=0.8)
            b.py(NONE)
        # The empty room after the last asset: scrolled to the end, then back from its foot.
        top = _look(b)[0]
        b.py(apc.ASSETS + "_r = [r for r in _a.regions if r.type == 'WINDOW'][0]\n"
             "with bpy.context.temp_override(area=_a, region=_r, space_data=_s):\n"
             "    bpy.ops.view2d.pan('EXEC_DEFAULT', deltax=0, deltay=-100000)\nresult = None")
        time.sleep(1.0)
        before = _look(b)[0]
        assert abs(before - top) > 500, "the grid is not at its end: %r, %r" % (top, before)
        shown = _tiles(b, room)
        last = [t for t in shown if t[1] > shown[-1][1] - 10]
        x, y = last[-1][0] + last[-1][2] * 1.5, last[-1][1] + 12.0
        assert x < room[0] + room[2] - 10, "no empty place after the last asset: %r" % last
        up = min(room[1] + room[3] - 10.0 - y, 110.0)
        assert up > 50.0, "too little room for a drag: %r" % up
        b.drag((x, y), (x, y + up), ms=500, settle=0.8)
        after, names, _ = _look(b)
        print("GRID", how, "at the end", "scrolled", round(after - before), "selected", names)
        if abs(after - before) < up * b.scale * 0.7:
            wrong.append("after the last asset: scrolled %d px" % (after - before))
        if names:
            wrong.append("after the last asset: selected %r" % names)
    finally:
        _end(b)
    assert not wrong, "; ".join(wrong)


def test_a_fingers_drag_scrolls_the_drawers_asset_browser_in_pencil_mode(b):
    _scrolls(b, "PENCIL")


def test_a_fingers_drag_scrolls_the_drawers_asset_browser_in_touch_mode(b):
    _scrolls(b, "FINGERS")


def test_a_flick_scrolls_on_after_the_finger_lifts(b):
    room, tiles = _start(b, "FINGERS")
    try:
        x, y = _places(room, tiles)["on an asset"]
        before = _look(b)[0]
        b.drag((x, y), (x, y - 160.0), ms=160, end_hold_ms=0, settle=2.5)
        after, names, _ = _look(b)
        time.sleep(0.6)
        later = _look(b)[0]
    finally:
        _end(b)
    print("FLICK", round(after - before), round(later - after), names)
    assert abs(after - before) > 1.5 * 160.0 * b.scale, "it stopped with the finger: %d px" % (after - before)
    assert abs(later - after) < 2.0, "it still moves 2.5 s after the lift"
    assert not names, names


def test_a_fingers_tap_still_selects_the_asset(b):
    room, tiles = _start(b, "FINGERS")
    try:
        x, y = _places(room, tiles)["on an asset"]
        before = _look(b)[0]
        b.tap((x, y), settle=0.8)
        after, names, _ = _look(b)
    finally:
        _end(b)
    print("TAP", names, round(after - before))
    assert len(names) == 1, "the tap selected %r" % names
    assert abs(after - before) < 2.0, "the tap scrolled the grid"


def _boxes(b, drag, how):
    room, tiles = _start(b, how)
    try:
        # From between two columns down and to the left, over the asset there.
        x, _y = _places(room, tiles)["between two columns"]
        t = tiles[0]
        drag((x, t[1] + 8.0), (t[0] + 10.0, t[1] + t[3] - 8.0))
        view, names, _ = _look(b)
        print("BOX", how, names)
    finally:
        _end(b)
    assert names, "the drag selected nothing"


def test_a_mouses_left_drag_still_box_selects(b):
    _boxes(b, lambda p, q: b.mouse_drag(p, q, ms=600, settle=0.6), "FINGERS")


def test_the_pencils_drag_still_box_selects(b):
    def drag(p, q):
        line = [(i * 20, 1, "m" if i else "b", p[0] + (q[0] - p[0]) * i / 30.0,
                 p[1] + (q[1] - p[1]) * i / 30.0, 0.5) for i in range(31)]
        b.touch(line + [(640, 1, "e", q[0], q[1], 0.0)])
        time.sleep(0.6)
    _boxes(b, drag, "PENCIL")


OBJECTS = "import bpy\nresult = len(bpy.context.scene.objects)"


def _held_from_the_drawer(b, name, kind):
    """The drawer's Asset Browser with one asset of this file, held and dragged up into the view."""
    ds._start(b)
    bar._open(b)  # (It loads Blender's own file: the asset is made after it.)
    b.py("import bpy\n%s\nresult = None" % kind)
    b.py(SET.replace("'ESSENTIALS'", "'LOCAL'"))
    b.wait_until(lambda: len(b.py(apc.LISTED)) == 1, timeout=10.0, what="%s listed" % name)
    b.work_with("FINGERS")
    time.sleep(1.0)
    tile = _tiles(b, _look(b)[2])[0]
    return tile[0] + tile[2] / 2.0, tile[1] + tile[3] / 2.0


def test_an_object_held_in_the_drawer_and_dragged_goes_into_the_3d_view(b):
    try:
        p = _held_from_the_drawer(b, "the Cube", "bpy.data.objects['Cube'].asset_mark()")
        before = b.py(OBJECTS)
        b.drag(p, b.view3d_point(0.5, 0.5), ms=900, hold_ms=900, settle=1.0)
        after = b.py(OBJECTS)
    finally:
        _end(b)
    assert after == before + 1, "the held object was not dropped: %d, %d" % (before, after)


SLOT = "import bpy\nresult = [s.material.name for s in bpy.data.objects['Cube'].material_slots if s.material]"


def test_a_material_held_in_the_drawer_and_dragged_goes_onto_the_object(b):
    """Onto the Cube, framed in the middle of the view."""
    try:
        p = _held_from_the_drawer(
            b, "the material",
            "m = bpy.data.materials.new('Held')\nm.asset_mark()\n"
            "a = [a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D'][0]\n"
            "r = [r for r in a.regions if r.type == 'WINDOW'][0]\n"
            "bpy.context.view_layer.objects.active = bpy.data.objects['Cube']\n"
            "bpy.data.objects['Cube'].select_set(True)\n"
            "with bpy.context.temp_override(area=a, region=r):\n"
            "    bpy.ops.view3d.view_selected()")
        before = b.py(SLOT)
        b.picture("held_material_before")
        b.drag(p, b.view3d_point(0.5, 0.5), ms=900, hold_ms=900, settle=1.0)
        after = b.py(SLOT)
        print("MATERIAL", before, after)
    finally:
        _end(b)
    assert "Held" not in before and after == ["Held"], "the material was not dropped: %r" % after


# ---------------------------------------------------------------------------- the input table's rows

def test_row_finger_drag_asset_grid(b):
    """The finger sends the trackpad's pan alone: no left press, which would start a box select."""
    for how in ("PENCIL", "FINGERS"):
        room, tiles = _start(b, how)
        try:
            x, y = _places(room, tiles)["on an asset"]
            table._record(b)
            b.drag((x, y), (x, y - 120.0), ms=500)
            kinds = table._kinds(table._events(b))
        finally:
            _end(b)
        assert "TRACKPADPAN/NOTHING" in kinds, (how, kinds)
        assert not [k for k in kinds if k.startswith("LEFTMOUSE")], (how, kinds)


def test_row_finger_flick_asset_grid(b):
    """Lifted fast the pans go on; after a slow drag that rests before it lifts there are none."""
    room, tiles = _start(b, "FINGERS")
    try:
        x, y = _places(room, tiles)["on an asset"]
        table._record(b)
        b.drag((x, y), (x, y - 120.0), ms=90, end_hold_ms=0, settle=0.0)
        table._clear(b)
        fast = table._types(table._events(b, settle=0.6))
        b.tap((x, y))  # (Stops it.)
        time.sleep(0.5)
        b.drag((x, y), (x, y - 120.0), ms=700, end_hold_ms=400, settle=0.0)
        table._clear(b)
        slow = table._types(table._events(b, settle=0.6))
    finally:
        _end(b)
    assert "TRACKPADPAN" in fast, "no pan after the lift: %r" % fast
    assert "TRACKPADPAN" not in slow, "a rested finger's lift went on scrolling: %r" % slow


def test_the_first_drag_after_typing_in_the_drawers_search_scrolls(b):
    """-=S=- (sculpt, 12-24; editors' keyboard fix, A40) The first drag in the grid with the search
    field still open scrolls it (it must not only take the keyboard away)."""
    room, tiles = _start(b, "FINGERS")
    try:
        # The grid's own field: the one nearest above it, over its width.
        fields = [f for f in b.find(cls="SHHeaderSearchField")
                  if room[0] - 5 <= f.frame[0] + f.frame[2] / 2.0 <= room[0] + room[2] + 5]
        assert fields, "no search field at the grid"
        b.tap(max(fields, key=lambda f: f.frame[1]), settle=0.6)
        during = keys_after._holder(b)
        search.keys(b, "e")
        read = apc.ASSETS + "result = _s.params.filter_search"
        b.wait_until(lambda: b.py(read) == "e", timeout=5.0, what="the search typed")
        time.sleep(0.8)
        _view, _names, room = _look(b)
        tiles = _tiles(b, room)
        x, y = _places(room, tiles)["on an asset"]
        up = min(room[3] * 0.4, 200.0, y - room[1] + 60.0)
        before = _look(b)[0]
        b.drag((x, y), (x, y - up), ms=500, settle=0.8)
        after, names, _ = _look(b)
        holder = keys_after._holder(b)
        print("TYPED", "typing", during, "scrolled", round(after - before), "of",
              round(up * b.scale), "then", holder, names, "search", b.py(read))
    finally:
        b.py(apc.ASSETS + "_s.params.filter_search = ''")
        _end(b)
    assert during[1] != "GHOST_IOSViewController", "the field was not open: %r" % (during,)
    assert abs(after - before) > 0.7 * up * b.scale, "the first drag scrolled %d px of the finger's %d" % (
        after - before, up * b.scale)
    assert not names, "the drag selected %r" % names
