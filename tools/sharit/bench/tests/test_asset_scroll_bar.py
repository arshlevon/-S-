# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-24, A37) In Touch the Asset Browser's grid shows no scroll bar, at rest or
while it scrolls: not Blender's, nor iPadOS's (the user, rule 35). In its place a faint light at an
edge with more beyond it, stronger the more there is (rules 35b, 35c). By the picture: what a
person sees in the strip beside the assets."""

import threading
import time

import test_asset_grid_drag_scrolls as grid
import test_scroll_glow as glow


# What `SKTheme.scrollLight` (104, 186, 245) adds to red for each step of blue it adds beyond that,
# over the grid's dark ground (30, 30, 30): 74 to 141.
LIGHT_RED = 74.0 / 141.0


def _strip(b, name, room, tiles):
    """How bright the strip right of the assets is, from the grid's top to its foot (a sample every 4
    points down its middle columns): the brightest across the strip at each height. In red less the
    light's own part of it (which goes by the blue it adds, rule 44): a gray bar shows, the light at
    the edges does not. In the drawer Blender's bar was 40 points long, all within the light's reach."""
    pic = b.picture(name)
    s = b.picture_scale(pic, b.screen[2])
    x0 = max(t[0] + t[2] for t in tiles) + 4.0
    x1 = room[0] + room[2] - 3.0
    assert x1 - x0 > 5.0, "no strip beside the assets: %r to %r" % (x0, x1)
    out = []
    def gray(x, y):
        r, _g, blue = b.picture_rgb(pic, int((x - b.screen[0]) * s), int((y - b.screen[1]) * s))[:3]
        return r - LIGHT_RED * (blue - r)
    y = room[1] + 10.0
    while y < room[1] + room[3] - 10.0:
        out.append(max(gray(x, y) for x in [x0 + i * (x1 - x0) / 8.0 for i in range(9)]))
        y += 4.0
    return out


def _no_bar(b, where):
    room, tiles = grid._start(b, where, "FINGERS")
    try:
        name = "asset_bar_%s_" % where
        seen = {"at rest": _strip(b, name + "rest", room, tiles)}
        x = tiles[0][0] + tiles[0][2] / 2.0
        y0, y1 = room[1] + room[3] * 0.85, room[1] + room[3] * 0.25
        before = grid._look(b)[0]
        b.record_start(["~" + k for k in glow.BARS], ms=3500)
        finger = threading.Thread(target=lambda: b.drag((x, y0), (x, y1), ms=3000, settle=0.0))
        finger.start()
        time.sleep(1.4)
        seen["while it scrolls"] = _strip(b, name + "moving", room, tiles)
        finger.join(timeout=15.0)
        moved = abs(grid._look(b)[0] - before)
        bars = glow._bars(b.record_result(), room)
        seen["after"] = _strip(b, name + "after", room, tiles)
        print("STRIP", where, {k: (min(v), max(v)) for k, v in seen.items()}, "moved", moved)
    finally:
        grid._end(b)
    assert moved > 100, "the grid did not scroll: %r" % moved
    drawn = {k: (min(v), max(v)) for k, v in seen.items() if max(v) - min(v) >= 12}
    assert not drawn, "something is drawn beside the assets: %r" % drawn
    assert not bars, "an indicator of iPadOS's shows: %r" % bars[:3]


def test_the_pane_shows_no_bar_at_rest_or_while_it_scrolls(b):
    _no_bar(b, "pane")


def test_the_drawer_shows_no_bar_at_rest_or_while_it_scrolls(b):
    _no_bar(b, "drawer")


def _blue(b, name, room, tiles):
    """How much bluer the strip beside the assets is at the grid's top edge and at its foot than in
    its middle, where no light reaches: (top, foot), in steps of 255. (-=S=- sculpt, 12-24, rule 44:
    the light is the toolbar's blue.)"""
    pic = b.picture(name)
    s = b.picture_scale(pic, b.screen[2])
    x = (max(t[0] + t[2] for t in tiles) + room[0] + room[2]) / 2.0

    def blue(y):
        r, g, bl = b.picture_rgb(pic, int((x - b.screen[0]) * s), int((y - b.screen[1]) * s))[:3]
        return bl - (r + g) / 2.0
    rest = blue(room[1] + room[3] / 2.0)
    return (max(blue(room[1] + d) for d in (2.0, 3.0, 5.0)) - rest,
            max(blue(room[1] + room[3] - d) for d in (2.0, 3.0, 5.0)) - rest)


def _light(b, where):
    room, tiles = grid._start(b, where, "FINGERS")
    try:
        mid = (tiles[0][0] + 20.0, tiles[0][1] + 20.0)
        seen = [_blue(b, "asset_light_%s_top" % where, room, tiles)]
        for i in range(2):
            b.wheel(mid, -2, settle=1.0)
            seen.append(_blue(b, "asset_light_%s_%d" % (where, i), room, tiles))
        for _ in range(40):
            before = grid._look(b)[0]
            b.wheel(mid, -40, settle=0.3)
            if abs(grid._look(b)[0] - before) < 1.0:
                break
        time.sleep(0.6)
        end = _blue(b, "asset_light_%s_end" % where, room, tiles)
        print("LIGHT", where, seen, "end", end)
    finally:
        grid._end(b)
    assert abs(seen[0][0]) <= 4 and seen[0][1] >= 12, "at the top (top, foot): %r" % (seen[0],)
    assert seen[1][0] >= 5 and seen[1][1] >= 12, "a little down (top, foot): %r" % (seen[1],)
    assert seen[2][0] > seen[1][0], "the top's light does not grow: %r" % seen
    assert end[0] >= 12 and abs(end[1]) <= 4, "at the end (top, foot): %r" % (end,)


def test_the_panes_light_says_how_much_more_there_is(b):
    _light(b, "pane")


def test_the_drawers_light_says_how_much_more_there_is(b):
    _light(b, "drawer")


def test_the_wheel_still_scrolls_and_a_drag_from_the_strip_too(b):
    """Where Blender's bar was: a finger there scrolls the grid the finger's way."""
    room, tiles = grid._start(b, "pane", "FINGERS")
    try:
        start = grid._look(b)[0]
        b.wheel((tiles[0][0] + 20.0, tiles[0][1] + 20.0), -5)
        time.sleep(1.0)
        wheel = grid._look(b)[0]
        x = room[0] + room[2] - 8.0
        y = room[1] + room[3] * 0.7
        b.drag((x, y), (x, y - 200.0), ms=600, settle=1.0)
        after, names, _ = grid._look(b)
        print("WHEEL", start, wheel, "STRIP", after, names)
    finally:
        grid._end(b)
    assert abs(wheel - start) > 20, "the wheel does not scroll the grid"
    assert (after - wheel) < -0.7 * 200 * b.scale, "the finger moved it %r" % (after - wheel)
    assert not names, names
