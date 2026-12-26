# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-24, A62) The Asset Browser in a narrow side drawer, and the asset left lit.

At 320 pt the catalog list beside the assets cut its names to one letter. Where the list and the
assets have no room beside each other the list is not shown; the Catalogs button stays and opens
it over the assets, as wide as the drawer, until a catalog is picked or the button is tapped again.
What the person chose for a wide drawer, shown or hidden, is there again when it is wide.

The asset last under the pointer stayed lit after the pointer had gone to the 3D view: Blender
clears that only on a mouse move inside the list."""

import threading
import time

import test_catalogs_shown_and_hidden as shown
import test_drawer_headers_anim as anim
import test_drawer_name_picks as picks

BAR = "drawer.bar"
TABLE = dict(text="Catalogs", cls="UITableView")


def _divider(b, x):
    cx, cy = b.one(text="Drawer divider").center
    b.drag((cx, cy), (x, cy), ms=800)
    time.sleep(1.0)
    return b.one(ident=BAR).frame[2]


def _beside(b):
    """UV Editing's drawer, beside the 3D view, with the Asset Browser; the divider's place."""
    picks._drawer_open(b, "UV Editing")
    shown._pick(b, "Asset Browser")
    b.wait_for(ident="drawer.bar.catalogs", timeout=6.0)
    shown._list_shown(b, "half the window wide")
    return b.one(text="Drawer divider").center[0]


def _narrow(b):
    width = _divider(b, 150.0)
    assert width < 340.0, "the drawer did not get narrow: %r" % width
    return width


def _open_over(b, width):
    """The button tapped in a narrow drawer; the list, over the assets."""
    b.tap(shown._button(b))
    table = b.wait_for(timeout=6.0, **TABLE)
    time.sleep(0.8)
    table = b.one(**TABLE)
    assert table.frame[2] > width - 20.0, "the list has %r of %r pt" % (table.frame[2], width)
    assert shown._button(b).get("v") == "shown", shown._button(b).get("v")
    return table


def _closed(b, what):
    b.wait_until(lambda: not b.find(**TABLE), timeout=6.0, what=what)
    assert shown._button(b).get("v") == "hidden", shown._button(b).get("v")


def test_a_narrow_drawer_has_no_list_and_the_button_opens_it_over_the_assets(b):
    wide = _beside(b)
    try:
        width = _narrow(b)
        assert not b.find(**TABLE), "the list shows in %r pt" % width
        button = shown._button(b)
        assert button.reachable and min(button.frame[2:]) >= 44.0, "%r" % (button.frame,)
        grid = b.py(shown.GRID % b.one(cls="GHOSTUIWindow", shown=False).frame[2])
        assert grid > width - 20.0, "the assets have %r of %r pt" % (grid, width)
        _open_over(b, width)
        b.tap(shown._button(b))
        _closed(b, "the button tapped again")
        table = _open_over(b, width)
        b.shot("narrow_catalogs_over")
        b.tap([v for v in b.find(inside=table) if v.text == "Brushes" and v.reachable][0],
              settle=0.8)
        _closed(b, "a catalog picked")
        got = b.py(anim.SPACE % "ASSETS" + "result = _s.params.asset_catalog_visibility")
        assert got == "CATALOG", "Brushes picked: %r" % got
    finally:
        _divider(b, wide)
        b.reset()


def test_the_choice_of_shown_or_hidden_is_there_again_in_a_wide_drawer(b):
    wide = _beside(b)
    try:
        width = _narrow(b)
        _divider(b, wide)
        shown._list_shown(b, "wide again, never hidden")
        b.tap(shown._button(b))
        _closed(b, "the list hidden")
        width = _narrow(b)
        _open_over(b, width)
        _divider(b, wide)
        assert not b.find(**TABLE), "opened while narrow, the list the person had hidden shows"
        assert shown._button(b).get("v") == "hidden", shown._button(b).get("v")
        _narrow(b)
        assert not b.find(**TABLE), "narrow again, the list is still over the assets"
    finally:
        _divider(b, wide)
        b.reset()


def test_wherever_the_list_shows_its_names_of_eight_letters_are_whole(b):
    """The divider in steps: a name of up to 8 letters is never cut."""
    wide = _beside(b)
    cut, listed, least = [], 0, []
    try:
        for x in (520.0, 430.0, 400.0, 390.0, 380.0, 350.0, 150.0):
            width = _divider(b, x)
            table = b.find(**TABLE)
            if not table:
                continue
            listed += 1
            least.append((round(width), round(table[0].frame[2])))
            for v in b.find(cls="UILabel", inside=table[0]):
                if v.text and len(v.text) <= 8 and v.frame[2] < _needs(b, v.text):
                    cut.append((round(width), v.text, round(v.frame[2])))
        print("(drawer, list) pt: %r" % least)
        assert listed >= 2, "the list showed at %d widths" % listed
        assert not cut, "(drawer, name, its width) cut: %r" % cut[:8]
    finally:
        _divider(b, wide)
        b.reset()


def _needs(b, text):
    """Less than a name of the list's size (17 pt) takes whole: 6 pt a letter ("Fill" has 6.7)."""
    return 6.0 * len(text)


def _points(b):
    """Places over the assets of Layout's drawer, a grid 24 pt apart."""
    x, y, w, h = b.one(**TABLE).frame
    return [(x + w + 30.0 + 24.0 * i, y + 20.0 + 24.0 * j) for i in range(12) for j in range(7)]


def _colors(b, name):
    picture = b.picture(name)
    scale = b.picture_scale(picture, b.one(cls="GHOSTUIWindow", shown=False).frame[2])
    return [b.picture_rgb(picture, int(x * scale), int(y * scale)) for x, y in _points(b)]


def _changed(one, two):
    return sum(max(abs(p - q) for p, q in zip(c, d)) > 6 for c, d in zip(one, two))


def test_an_asset_is_not_lit_once_the_pointer_is_over_the_3d_view(b):
    anim._layout_with(b, "Asset Browser", "ASSETS")
    shown._list_shown(b, "Layout")
    away = (b.one(cls="GHOSTUIWindow", shown=False).frame[2] / 2.0, 300.0)
    over = _points(b)[10]
    b.mouse_move(away, settle=3.0)
    before = _colors(b, "lit_before")
    b.mouse_move((over[0] + 3.0, over[1]))
    b.mouse_move(over, settle=0.8)
    lit = _changed(before, _colors(b, "lit_over"))
    assert lit >= 3, "no asset lit under the pointer (%d places changed)" % lit
    b.mouse_move(away, settle=0.8)
    left = _changed(before, _colors(b, "lit_left"))
    assert left == 0, "%d of the %d lit places are still lit" % (left, lit)


def test_an_asset_is_not_lit_once_a_finger_that_dragged_the_list_has_lifted(b):
    """-=S=- (A75) A finger leaves nothing under it; a mouse after it lights an asset as before."""
    anim._layout_with(b, "Asset Browser", "ASSETS")
    shown._list_shown(b, "Layout")
    away = (b.one(cls="GHOSTUIWindow", shown=False).frame[2] / 2.0, 300.0)
    b.mouse_move(away, settle=3.0)
    first = _colors(b, "finger_first")
    x, y = _points(b)[60]
    b.drag((x, y), (x, y - 80.0), ms=600, end_hold_ms=300, settle=1.5)
    lifted = _colors(b, "finger_lifted")
    assert _changed(first, lifted) >= 10, "the drag did not move the list"
    b.mouse_move(away, settle=0.8)
    none = _colors(b, "finger_none")
    b.mouse_move((x + 3.0, y - 80.0))
    b.mouse_move((x, y - 80.0), settle=0.8)
    lit = _changed(none, _colors(b, "finger_then_mouse"))
    b.mouse_move(away, settle=0.8)
    assert lit >= 3, "no asset lit under the mouse after a finger (%d places changed)" % lit
    left = _changed(none, lifted)
    assert left == 0, "%d places are lit with the finger lifted" % left


def _darker(one, two):
    """How many places are darker in the first than in the second."""
    return sum(sum(d) - sum(c) > 12 for c, d in zip(one, two))


def _while_down(b, name, samples, at):
    """The places' colors `at` seconds into the touch script `samples`, its touch still down."""
    failed = []

    def touch():
        try:
            b.touch(samples)
        except Exception as e:
            failed.append(e)
    finger = threading.Thread(target=touch)
    finger.start()
    time.sleep(at)
    colors = _colors_there(b, name)
    was_down = finger.is_alive()
    finger.join(timeout=15.0)
    assert not failed, failed
    assert was_down, "the picture came after the lift"
    return colors


def _colors_there(b, name):
    """As `_colors`, at the places found before the touch (the view list waits for its end)."""
    picture = b.picture(name)
    scale = b.picture_scale(picture, b.lit_width)
    return [b.picture_rgb(picture, int(x * scale), int(y * scale)) for x, y in b.lit_points]


def _ready(b):
    anim._layout_with(b, "Asset Browser", "ASSETS")
    shown._list_shown(b, "Layout")
    b.lit_width = b.one(cls="GHOSTUIWindow", shown=False).frame[2]
    b.lit_points = _points(b)
    away = (b.lit_width / 2.0, 300.0)
    b.mouse_move(away, settle=3.0)
    return away


def test_an_asset_is_darker_while_a_finger_presses_it(b):
    """-=S=- (A80) And not after: twice, the same one. (Held this long the asset's menu opens: it
    is closed before the picture with nothing lit.)"""
    away = _ready(b)
    x, y = b.lit_points[60]
    for turn in ("first", "second"):
        name = "press_%s_" % turn
        before = _colors_there(b, name + "before")
        still = [(ms, 1, "m" if ms else "b", x, y) for ms in range(0, 1200, 16)]
        down = _while_down(b, name + "down", still + [(1200, 1, "e", x, y)], 0.1)
        time.sleep(1.0)
        lifted = _colors_there(b, name + "lifted")
        b.mouse_move(away, settle=0.8)
        moved = _changed(lifted, _colors_there(b, name + "lifted_mouse_away"))
        b.tap((away[0], 200.0), settle=1.0)
        b.mouse_move(away, settle=0.8)
        none = _colors_there(b, name + "none")
        print("PRESS", turn, _darker(down, before), _darker(down, none), moved)
        assert _darker(down, before) >= 3 and _darker(down, none) >= 3, \
            "%s press: the asset under it is not darker (%d, %d places)" % (
                turn, _darker(down, before), _darker(down, none))
        assert moved == 0, "%s press: %d places are lit after the lift" % (turn, moved)


def _pencil_hovers(b, x, y):
    """Blender's pointer at the point (x, y) as the hovering Pencil puts it, then a pixel on."""
    height, pixels = b.py("_w = bpy.context.window_manager.windows[0]\n"
                          "result = [_w.height, _w.width]")
    scale = pixels / b.lit_width
    for step in (0, 1):
        b._answered("sharit_pointer_request", "sharit_pointer.txt",
                    ["hover %d %d" % (x * scale + step, height - y * scale)], "the pointer")
        time.sleep(0.2)


def test_an_asset_under_the_hovering_pencil_stays_darker_while_it_presses_and_not_after(b):
    """-=S=- (A80) The Pencil hovers, lands and rests, lifts. (Without a hover Blender hears
    nothing of a Pencil that rests on a list until it moves or lifts.)"""
    away = _ready(b)
    x, y = b.lit_points[60]
    before = _colors_there(b, "pencil_before")
    _pencil_hovers(b, x, y)
    time.sleep(0.8)
    hover = _colors_there(b, "pencil_hover")
    still = [(ms, 1, "m" if ms else "b", x, y, 0.5) for ms in range(0, 1200, 16)]
    down = _while_down(b, "pencil_down", still + [(1200, 1, "e", x, y, 0.0)], 0.1)
    time.sleep(1.0)
    lifted = _colors_there(b, "pencil_lifted")
    b.mouse_move(away, settle=0.8)
    none = _colors_there(b, "pencil_none")
    print("PENCIL", _darker(hover, before), _darker(down, before), _changed(lifted, none))
    assert _darker(hover, before) >= 3, "the hovering Pencil lights no asset"
    assert _darker(down, before) >= 3, "the asset under the pressing Pencil is not darker"
    assert _changed(lifted, none) == 0, "%d places are lit after the lift" % (
        _changed(lifted, none))


def test_an_asset_is_not_lit_during_a_scroll(b):
    """-=S=- (A80) A finger that has scrolled the list rests on it, still down: nothing is lit."""
    away = _ready(b)
    first = _colors_there(b, "scroll_first")
    x, y = b.lit_points[60]
    samples = [(t, 1, "m" if t else "b", x, y - 80.0 * t / 480.0) for t in range(0, 481, 16)]
    samples += [(t, 1, "m", x, y - 80.0) for t in range(496, 2000, 16)]
    down = _while_down(b, "scroll_down", samples + [(2000, 1, "e", x, y - 80.0)], 1.0)
    time.sleep(1.0)
    b.mouse_move(away, settle=0.8)
    none = _colors_there(b, "scroll_none")
    assert _changed(first, none) >= 10, "the drag did not move the list"
    assert _changed(down, none) == 0, "%d places are lit during the scroll" % _changed(down, none)
