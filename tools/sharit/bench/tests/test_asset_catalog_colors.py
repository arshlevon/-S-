# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-23, rules 33b to 33d) The Asset Browser's assets are coloured by their catalog.

The user: "I wanted all the icons ... the background behind them to be color coded ... the color
coordination should tell me which one is part of which group", then "all of the categories and
subcategories", then "a gradient of the whole color wheel from top to bottom, from warm to cool."
Behind each asset the colour of the catalog it is directly in (`file_draw_catalog_color`,
file_draw.cc), the same colour as a dot in the catalog lists, on until "Catalog Colors" in the View
menu is turned off (`preferences.view.show_asset_catalog_colors`).

The colours are read from the picture, beside each asset's preview, as hues and distances in OKLab
(times 100: about 2 is the least one sees)."""

import colorsys
import math
import time

import test_asset_browser_bar as bar
import test_asset_catalogs as apc
import test_asset_list_no_holes as holes
import test_drawer_name_picks as picks

ON = "bpy.context.preferences.view.show_asset_catalog_colors"
TOP = ["Brushes", "Compositing", "Geometry Nodes", "Hair", "Shading"]


def _lab(rgb):
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
           for c in (v / 255.0 for v in rgb[:3])]
    l, m, s = [sum(k * c for k, c in zip(row, lin)) ** (1 / 3.0) for row in (
        (0.41222147, 0.53633254, 0.05144599), (0.21190350, 0.68069955, 0.10739696),
        (0.08830246, 0.28171884, 0.62997870))]
    return [100.0 * sum(k * c for k, c in zip(row, (l, m, s))) for row in (
        (0.21045426, 0.79361779, -0.00407205), (1.97799850, -2.42859221, 0.45059371),
        (0.02590404, 0.78277177, -0.80867577))]


def _far(a, b):
    return sum((p - q) ** 2 for p, q in zip(_lab(a), _lab(b))) ** 0.5


def _wheel(rgb):
    """The hue as the eye sees it, in degrees: red about 27, green 145, blue 260, violet 308."""
    _l, a, bb = _lab(rgb)
    return math.degrees(math.atan2(bb, a)) % 360.0


def _one_way(rows, what):
    """The hues of `rows` (a name and a colour each, in the list's order) only go up the wheel."""
    hues = [(name, _wheel(rgb)) for name, rgb in rows]
    back = [(p, q) for p, q in zip(hues, hues[1:]) if q[1] <= p[1]]
    assert not back, "%s: a step back or none: %r" % (what, back)
    return hues


def _hue(rgb):
    h, s, v = colorsys.rgb_to_hsv(*[c / 255.0 for c in rgb])
    return h * 360.0, s


def _grounds(b, name):
    """Of each asset on screen, in the list's order: the colour just right of its preview."""
    cells = holes._cells(b)
    picture = b.picture(name)
    scale = b.picture_scale(picture, b.one(cls="GHOSTUIWindow", shown=False).frame[2])
    return [b.picture_rgb(picture, int((x + w + 5.0) * scale), int((y + h * 0.12) * scale))
            for x, y, w, h in cells]


def _edges(b, name):
    """Of each asset on screen, in the list's order: the pixels left of its preview, where the
    strip in the very colour of the catalog's dot is."""
    cells = holes._cells(b)
    picture = b.picture(name)
    scale = b.picture_scale(picture, b.one(cls="GHOSTUIWindow", shown=False).frame[2])
    return [[b.picture_rgb(picture, int((x - d) * scale), int((y + h * 0.5) * scale))
             for d in (2.0, 3.0, 4.0, 5.0, 6.0)] for x, y, w, h in cells]


def _listed_paths(b):
    """The catalog's path of each asset, in the list's order (by catalog, as it sorts)."""
    paths = b.py(apc.ESSENTIALS_PATHS)
    return [paths[c] for _n, c in b.py(apc.LISTED)]


def _dot(b, name):
    """The colour of the dot before a catalog's name in the drawer's list, scrolled to it."""
    table = b.wait_for(cls="UITableView", timeout=5.0)
    x, y, w, h = b.scroll_to(table, step=120.0, text=name, cls="UILabel").frame
    picture = b.picture("asset_catalog_dot")
    scale = b.picture_scale(picture, b.one(cls="GHOSTUIWindow", shown=False).frame[2])
    line = [b.picture_rgb(picture, int((x - d) * scale), int((y + h / 2.0) * scale))
            for d in range(4, 30)]
    return max(line, key=lambda c: _hue(c)[1])


def _wide(b):
    holes._open(b)
    b.py(holes.SIZES % (23, 40))
    b.wait_until(lambda: len(holes._cells(b)) >= 120, timeout=25.0, what="the assets listed")
    time.sleep(1.0)


def _end(b):
    b.py("%s = True\nresult = None" % ON)
    holes._close(b)


def _unfold_brushes(b):
    row = b.wait_for(text="Brushes", cls="UILabel", timeout=10.0)
    arrows = [v for v in b.find(text="Expand") if abs(v.center[1] - row.center[1]) < 22.0]
    if arrows:
        b.tap(arrows[0], settle=0.8)


def test_each_asset_has_the_colour_of_the_catalog_it_is_in_until_turned_off(b):
    try:
        _wide(b)
        listed = _listed_paths(b)
        first = _grounds(b, "asset_catalog_colors")
        holes._to_end(b, True)
        last = _grounds(b, "asset_catalog_colors_last")
        holes._to_end(b, False)
        assert len(first) + len(last) >= len(listed), "%d assets, %d and %d cells" % (
            len(listed), len(first), len(last))
        seen = {}
        for path, rgb in list(zip(listed, first)) + list(zip(listed[-len(last):], last)):
            seen.setdefault(path, []).append(rgb)
        assert len(seen) > 30, "assets in %d catalogs only" % len(seen)
        usual, off = {}, []
        for path, all_of_it in seen.items():
            usual[path] = sorted(all_of_it)[len(all_of_it) // 2]
            off += [(path, c, usual[path]) for c in all_of_it if _far(c, usual[path]) >= 1.5]
        assert not off, "assets not of their catalog's color: %r" % (off,)
        order = sorted(seen, key=lambda p: p.split("/"))
        hues = _one_way([(p, usual[p]) for p in order], "the assets")
        print("COLOURS %d catalogs, from %r to %r" % (len(hues), hues[0], hues[-1]))
        assert hues[0][1] < 50.0, "the first is not warm: %r" % (hues[0],)
        assert 290.0 < hues[-1][1] < 325.0, "the last is not violet: %r" % (hues[-1],)
        b.py("%s = False\nresult = None" % ON)
        time.sleep(1.0)
        off = [_hue(rgb)[1] for rgb in _grounds(b, "asset_catalog_colors_off")]
        assert max(off) < 0.15, "still coloured when turned off"
    finally:
        _end(b)


def test_the_drawers_catalog_list_has_the_dots_and_whole_names(b):
    """The drawer's Asset Browser has its catalogs beside the assets (`sharit_file_tools.mm`)."""
    picks._drawer_open(b, "Layout")
    try:
        picks._pick(b, b.wait_for(ident=picks.NAME, timeout=6.0), "Asset Browser")
        b.py(holes.SIZES % (32, 220))
        dots = []
        for name in TOP[:3]:
            b.wait_for(text=name, cls="UILabel", timeout=10.0)
            dots.append((name, _dot(b, name)))
            assert _hue(dots[-1][1])[1] > 0.3, "no dot: %r" % (dots[-1],)
            high = b.one(text=name, cls="UILabel").frame[3]
            assert high >= 20.0, "%s has %.0f points of height: its foot is cut" % (name, high)
        _one_way(dots, "the drawer's dots")
    finally:
        b.reset()


def _check_brushes_dots(b):
    """Brushes unfolded: each catalog in it has its dot, further along the wheel row by row."""
    kids = sorted({p.split("/")[1] for p in b.py(apc.ESSENTIALS_PATHS).values()
                   if p.startswith("Brushes/")})
    dots = {name: _dot(b, name) for name in ["Brushes"] + kids}
    for name, rgb in dots.items():
        assert _hue(rgb)[1] > 0.3, "%s has no dot: %r" % (name, rgb)
    _one_way(list(dots.items()), "Brushes' dots")
    return dots


def test_each_sub_catalog_has_its_own_dot_and_its_assets_that_colour(b):
    try:
        _wide(b)
        listed = _listed_paths(b)
        tile = dict(zip(listed, _grounds(b, "asset_catalog_colors_tiles")))
        edge = dict(zip(listed, _edges(b, "asset_catalog_colors_edges")))
        _unfold_brushes(b)
        dots = _check_brushes_dots(b)
        checked = 0
        for name, dot in dots.items():
            path = "Brushes/" + name
            if path in tile:
                turn = abs((_wheel(dot) - _wheel(tile[path]) + 180.0) % 360.0 - 180.0)
                assert turn < 9.0, "%s: its dot %r, its assets %r" % (name, dot, tile[path])
                near = min(_far(dot, c) for c in edge[path])
                assert near < 5.0, "%s: its dot %r, its assets' strip %r" % (name, dot, edge[path])
                checked += 1
        assert checked >= 3, "only %d catalogs compared" % checked
    finally:
        _end(b)


def test_the_drawers_sub_catalogs_have_their_dots(b):
    picks._drawer_open(b, "Layout")
    try:
        picks._pick(b, b.wait_for(ident=picks.NAME, timeout=6.0), "Asset Browser")
        b.py(holes.SIZES % (32, 220))
        _unfold_brushes(b)
        _check_brushes_dots(b)
    finally:
        b.reset()


LIBRARY = """import os, shutil, uuid
_d = os.path.expanduser('~/Documents/bench_catalog_colors')
_libs = bpy.context.preferences.filepaths.asset_libraries
for _l in [l for l in _libs if l.name == 'Bench Colors']:
    _libs.remove(_l)
shutil.rmtree(_d, ignore_errors=True)
if %r:
    os.makedirs(_d)
    with open(os.path.join(_d, 'blender_assets.cats.txt'), 'w') as _f:
        _f.write('VERSION 1\\n\\n')
        for _n in %r:
            _f.write('%%s:%%s:%%s\\n' %% (uuid.uuid5(uuid.NAMESPACE_DNS, _n), _n, _n))
    _libs.new(name='Bench Colors', directory=_d)
result = None
"""
OWN = ["Bolts", "Cars", "Doors", "Plants", "Props", "Rocks", "Trees", "Walls"]


def test_catalogs_of_ones_own_go_over_the_whole_wheel(b):
    bar._open(b)
    try:
        b.py(LIBRARY % (True, OWN))
        b.py(apc.ASSETS + "_s.params.asset_library_reference = 'Bench Colors'\n_a.tag_redraw()\n"
             "result = None")
        b.wait_for(text=OWN[0], timeout=10.0)
        hues = _one_way([(name, _dot(b, name)) for name in OWN], "eight catalogs' dots")
        assert hues[0][1] < 40.0 and 290.0 < hues[-1][1] < 325.0, hues
    finally:
        b.py(LIBRARY % (False, []))
        b.reset()


def _rims(b, name):
    """Of each asset on screen: the brightest its cell's top edge is, above its preview."""
    cells = holes._cells(b)
    picture = b.picture(name)
    scale = b.picture_scale(picture, b.one(cls="GHOSTUIWindow", shown=False).frame[2])
    return [max(min(b.picture_rgb(picture, int((x + w * 0.5) * scale), int((y - d) * scale))[:3])
                for d in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0)) for x, y, w, h in cells]


def test_a_selected_asset_has_a_white_outline_on_red_green_and_blue(b):
    try:
        _wide(b)
        for what, low, high in (("red", 20, 50), ("green", 130, 160), ("blue", 245, 275)):
            holes._to_end(b, what == "blue")  # (Blue is among the last.)
            grounds = _grounds(b, "asset_catalog_colors_before")
            cells = holes._cells(b)
            found = [i for i, rgb in enumerate(grounds) if low < _wheel(rgb) < high]
            assert found, "no %s asset on screen" % what
            at = found[0]
            x, y, w, h = cells[at]
            b.tap((x + w / 2.0, y + h / 2.0), settle=0.8)
            rims = _rims(b, "asset_catalog_colors_selected_" + what)
            assert rims[at] > 220, "the selected %s asset has no white outline: %r" % (
                what, rims[at])
            others = max(v for i, v in enumerate(rims) if i != at)
            assert others < 170, "another asset looks selected beside the %s one: %r" % (
                what, others)
            now = _grounds(b, "asset_catalog_colors_selected")[at]
            assert _far(now, grounds[at]) < 4.0, "the selected asset lost its colour: %r" % (now,)
    finally:
        _end(b)
