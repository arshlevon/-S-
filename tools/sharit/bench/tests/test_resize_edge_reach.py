# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-24, UX rules 39 and 40) The dock's width edge and the height handles between
its panes take a drag, and light up under a pointer, from 22 pt to either side, whatever pane is
there, by finger, Pencil and mouse; a tap there stays the row's and a scroll the list's. The
resize lights keep their colour, the light at a list's edge with more beyond it is green."""

import time

import test_dock_pane_heights as heights
import test_no_scroll_indicators as lists

OFFSETS = (-21, -16, -10, -4, 4, 10, 16, 21)
HOVER = ("import ctypes\n_f = ctypes.CDLL(None).SHARIT_benchDockHover\n"
         "_f.argtypes = [ctypes.c_float, ctypes.c_float]\n_f.restype = ctypes.c_int\n"
         "result = _f(%f, %f)")


def _go(b, how, p, q):
    if how == "mouse":
        b.mouse_drag(p, q, ms=350, settle=0.4)
    elif how == "pencil":
        b.pencil_path([p, q], ms=350, settle=0.4)
    else:
        b.drag(p, q, ms=350, settle=0.4)


def _hover(b, x, y):
    return b.py(HOVER % (x, y))


def _hover_end(b):
    _hover(b, -500.0, -500.0)


def _places(b, names):
    """Down the width edge: a row, the middle and the bar or first rows of each pane."""
    out = []
    for name in names:
        _, y, _, h = heights._slot(b, name)
        out += [(name + " bar", y + 40.0), (name + " middle", y + h * 0.5)]
    return out


def _width_from_everywhere(b, how):
    wrong = []
    for names in (("Outliner", "Properties"), ("Outliner", "NPanel")):
        try:
            heights._open(b, names)
            for place, y in _places(b, names):
                for off in OFFSETS:
                    b.dock_edge(default=True)
                    time.sleep(0.25)
                    e = b.dock_edge()
                    x = e["x"] + off
                    _go(b, how, (x, y), (x - 60.0, y + 30.0))
                    moved = b.dock_edge()["width"] - e["width"]
                    if abs(moved - 60.0) > 8.0:
                        wrong.append((names[1], place, off, round(moved)))
        finally:
            heights._close(b)
    assert not wrong, "a 60 pt drag by the %s from (pane, off the edge) moved it: %r" % (how, wrong)


def test_a_finger_widens_the_panes_from_22_points_to_either_side(b):
    _width_from_everywhere(b, "finger")


def test_a_pencil_widens_the_panes_from_22_points_to_either_side(b):
    _width_from_everywhere(b, "pencil")


def test_a_mouse_widens_the_panes_from_22_points_to_either_side(b):
    _width_from_everywhere(b, "mouse")


def _height_from_everywhere(b, how):
    wrong = []
    for names in (("Outliner", "Properties"), ("Outliner", "NPanel")):
        try:
            heights._open(b, names)
            left, _, w, _ = heights._slot(b, names[0])
            for part in (0.3, 0.6, 0.9):
                x = left + w * part
                for off in OFFSETS:
                    heights._handles(b, forget=True)
                    time.sleep(0.3)
                    gap = heights._handles(b)[0]
                    dy = 60.0 if off < 0 else -60.0
                    _go(b, how, (x, gap.y + off), (x - 30.0, gap.y + off + dy))
                    moved = heights._handles(b)[0].above - gap.above
                    if abs(moved - dy) > 8.0:
                        wrong.append((names[1], part, off, round(moved)))
        finally:
            heights._close(b)
    assert not wrong, "a 60 pt drag by the %s from (below, across, off the gap) moved it: %r" % (
        how, wrong)


def test_a_finger_moves_the_gap_from_22_points_to_either_side(b):
    _height_from_everywhere(b, "finger")


def test_a_pencil_moves_the_gap_from_22_points_to_either_side(b):
    _height_from_everywhere(b, "pencil")


def test_a_mouse_moves_the_gap_from_22_points_to_either_side(b):
    _height_from_everywhere(b, "mouse")


def test_a_pointer_lights_both_edges_in_the_whole_band_and_not_beyond(b):
    wrong = []
    try:
        for names in (("Outliner", "Properties"), ("Outliner", "NPanel")):
            gap = heights._open(b, names)[0]
            e = b.dock_edge()
            left, _, w, _ = heights._slot(b, names[0])
            for off in OFFSETS + (-40, 60):
                want = 1 if abs(off) <= 22 else 0
                for place, y in _places(b, names):
                    got = _hover(b, e["x"] + off, y)
                    if got & 1 != want:
                        wrong.append(("width", place, off, got))
                got = _hover(b, left + w * 0.6, gap.y + off)
                if got >> 1 != want:
                    wrong.append(("height", names[1], off, got))
            _hover_end(b)
            assert not b.dock_edge()["lit"], "lit with the pointer gone"
            heights._close(b)
    finally:
        _hover_end(b)
        heights._close(b)
    assert not wrong, "(edge, place, points off, what is lit): %r" % wrong


def test_a_tap_beside_the_width_edge_is_still_the_rows(b):
    """A tap at a row's left end opens or closes it: each one within the edge's band does."""
    def row():
        return b.one(text="Collection", cls="SHOutlinerRowView")
    got = []
    try:
        heights._open(b)
        e = b.dock_edge()
        for off in (4, 10, 16, 21):
            x, y, w, h = row().frame
            before = row().get("v")
            b.tap((e["x"] + off, y + h / 2.0), settle=1.0)
            got.append((off, before, row().get("v")))
        after = b.dock_edge()
    finally:
        heights._close(b)
    assert all({p, q} == {"Expanded", "Collapsed"} for _, p, q in got), (
        "(points in from the edge, the row before, after the tap): %r" % got)
    assert after["width"] == e["width"], "a tap moved the edge: %r, %r" % (e, after)


def test_a_scroll_along_the_width_edge_still_scrolls(b):
    try:
        heights._open(b)
        e = b.dock_edge()
        v = lists._long(b, "Properties")
        x, y, w, h = v.frame
        b.drag((e["x"] + 10.0, y + h * 0.8), (e["x"] + 18.0, y + h * 0.4), ms=400)
        b.wait_still(v)
        hidden = lists._long(b, "Properties")["hidden"][0]
        after = b.dock_edge()
    finally:
        heights._close(b)
    assert hidden > 40.0, "a scroll 10 pt in from the edge scrolled %.0f pt" % hidden
    assert after["width"] == e["width"], "the scroll moved the edge: %r, %r" % (e, after)


def _change(b, before, after, x, y):
    """(r, g, b) that the light added at (x, y), in steps of 255."""
    s = b.picture_scale(after, b.screen[2])
    at = int((x - b.screen[0]) * s), int((y - b.screen[1]) * s)
    return [p - q for p, q in zip(b.picture_rgb(after, *at), b.picture_rgb(before, *at))]


def test_the_width_edges_light_is_as_plain_as_the_height_handles(b):
    """Both by a pointer's hover, in the picture: what the light adds 2 pt off each edge."""
    try:
        gap = heights._open(b, ("Outliner", "NPanel"))[0]
        e = b.dock_edge()
        x, _, w, _ = heights._slot(b, "Outliner")
        at = x + w * 0.6
        y = e["top"] + (e["bottom"] - e["top"]) * 0.3
        rest = b.picture("resize_light_rest")
        _hover(b, e["x"] - 4.0, y)
        time.sleep(0.6)
        width = _change(b, rest, b.picture("resize_light_width"), e["x"] - 2.0, y)
        _hover(b, at, gap.y)
        time.sleep(0.6)
        height = _change(b, rest, b.picture("resize_light_height"), at, gap.y)
    finally:
        _hover_end(b)
        heights._close(b)
    print("RESIZE LIGHT width", width, "height", height)
    assert height[0] >= 10, "the height handle's light was not seen: %r" % height
    assert width[0] >= height[0], "the width edge adds %r, the height handle %r" % (width, height)
    assert width[0] > width[1] > width[2], "not the resize colour (red, green, blue): %r" % width


def test_the_light_at_a_lists_edge_is_the_toolbars_blue(b):
    """Properties a little down: the light at its top and at its foot has the hue of the toolbar's
    lit tool, 205 degrees. (-=S=- sculpt, 12-24, rule 44.)"""
    try:
        heights._open(b, ("Outliner", "Properties"))
        lists._swipe(b, lists._long(b, "Properties"), -0.5)
        v = lists._long(b, "Properties")
        assert v["light"][0] > 0.05 and v["light"][2] > 0.05, "no light to see: %r" % v["light"]
        pic = b.picture("edge_light_blue")
    finally:
        heights._close(b)
    x, y, w, h = v.frame
    s = b.picture_scale(pic, b.screen[2])
    got = []
    for at in (y + 3.0, y + h - 3.0):
        r, g, blue = b.picture_rgb(pic, int((x + w / 2.0 - b.screen[0]) * s),
                                   int((at - b.screen[1]) * s))
        got.append((r, g, blue))
    print("SCROLL LIGHT", got)
    assert all(blue >= r + 10 and blue >= g + 4 and g >= r + 4 for r, g, blue in got), (
        "(red, green, blue) at the top and the foot: %r" % got)
