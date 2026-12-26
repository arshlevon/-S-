# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-23, rule 33a) Every asset of the Asset Browser's list shows something.

The user, on the iPad, the pane wide and the icons small: "there's like giant pieces of space in
between like some of the categories, and I don't know if something's supposed to be there and I can't
see it". Something was: 42 of Essentials' 219 assets (helper nodes) come without a preview, and the
list drew an empty preview for them instead of the type's icon (`asset_preview_icon_id`,
asset_ui_utils.cc: a failed load is noted for the size asked for, another size was looked at).
In the picture each asset's icon cell (Blender's own buttons say where) is looked at for anything
that isn't the ground."""

import time

import test_asset_browser_bar as bar
import test_asset_catalogs as apc

SIZES = apc.ASSETS + ("_p = _s.params\n_p.asset_library_reference = 'ESSENTIALS'\n"
                     "_p.asset_catalog_visibility = 'ALL'\n_p.display_type = 'LIST_HORIZONTAL'\n"
                     "_p.list_display_size = %d\n_p.list_column_size = %d\n_a.tag_redraw()\nresult = None")


ROOM = apc.ASSETS + ("_r = [r for r in _a.regions if r.type == 'WINDOW'][0]\n"
                     "result = [_r.x, _r.y, _r.width, _r.height, bpy.context.window.height]")


def _open(b):
    """The drawer's Asset Browser, the drawer pulled up to its tallest."""
    bar._open(b)
    x, y = b.one(text="Drawer divider").center
    b.drag((x, y), (x, y - 420.0), ms=700, settle=0.8)


def _close(b):
    b.py(SIZES % (32, 220))
    x, y = b.one(text="Drawer divider").center
    b.drag((x, y), (x, y + 420.0), ms=700, settle=0.8)
    b.reset()


def _cells(b):
    """The icon cells of the assets on screen: Blender's label buttons as wide as high, in the
    Asset Browser's list, whole in its room."""
    x, y, w, h, win_h = [v / float(b.scale) for v in b.py(ROOM)]
    slot = (x, win_h - y - h, w, h)
    out = {}
    for block in b.blender_ui():
        if block.get("area") != "FILE_BROWSER" or block.get("region") != "WINDOW":
            continue
        for but in block.get("buttons", ()):
            f = but.get("f")
            if f and abs(f[2] - f[3]) < 1.5 and f[2] > 14 and f[0] >= slot[0] and \
                    f[0] + f[2] <= slot[0] + slot[2] and f[1] + f[3] <= slot[1] + slot[3]:
                out[(round(f[0]), round(f[1]))] = f
    return [out[k] for k in sorted(out)]


def _empty(b, cells, name):
    """The cells with nothing drawn in them: no pixel stands out from the cell's own ground."""
    picture = b.picture(name)
    scale = b.picture_scale(picture, b.one(cls="GHOSTUIWindow", shown=False).frame[2])
    empty = []
    for x, y, w, h in cells:
        lum = [sum(b.picture_rgb(picture, int((x + w * i / 24.0) * scale), int((y + h * j / 24.0) * scale)))
               for i in range(2, 23) for j in range(2, 23)]
        lum.sort()
        if lum[-4] - lum[len(lum) // 2] < 60 and lum[len(lum) // 2] - lum[3] < 60:
            empty.append((round(x), round(y)))
    return empty


def _to_end(b, end):
    """The list scrolled to its last assets, or back to its first (the drawer has room for about 144
    of Essentials' 219)."""
    b.py(apc.ASSETS + "_r = [r for r in _a.regions if r.type == 'WINDOW'][0]\n"
         "with bpy.context.temp_override(area=_a, region=_r, space_data=_s):\n"
         "    bpy.ops.view2d.pan('EXEC_DEFAULT', deltax=%d, deltay=0)\nresult = None" % (
             100000 if end else -100000))
    time.sleep(1.5)


def _all_drawn(b, want):
    """Every asset on screen draws something; how many there are, `want` at the least."""
    cells = []

    def drawn():
        cells[:] = _cells(b)
        return len(cells) >= want and not _empty(b, cells, "asset_list_no_holes")
    end = time.time() + 25.0
    while not drawn():
        if time.time() > end:
            empty = _empty(b, cells, "asset_list_no_holes")
            raise AssertionError("%d of the %d assets on screen draw nothing: %r" % (
                len(empty), len(cells), empty[:12]))
        time.sleep(1.0)
    return len(cells)


def test_every_asset_of_the_list_shows_a_preview_or_its_types_icon(b):
    """The user's picture: Essentials, All, much room, small icons in narrow columns.
    The drawer has no room for all 219 at once: the first screen, then the last, which overlap."""
    _open(b)
    try:
        b.py(SIZES % (23, 40))
        first = _all_drawn(b, 120)
        listed = len(b.py(apc.LISTED))
        _to_end(b, True)
        last = _all_drawn(b, 120)
        print("ASSETS", listed, "on the first screen", first, "on the last", last)
        assert listed > 200, "Essentials lists only %d assets" % listed
        assert first + last >= listed, "%d assets, %d and %d looked at" % (listed, first, last)
        _to_end(b, False)
    finally:
        _close(b)
