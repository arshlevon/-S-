# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- UX rule 28 (interface, 12-24): the gap between two open panes of the dock is a handle; a
drag up or down gives one pane more height and its neighbor less.

What is checked, by the plan's rule and the master's answers: the heights follow a finger, a mouse
and the Pencil, in the same frame; no pane goes under 240 pt; a double tap puts the default shares
back (Outliner 35, Properties 65); the heights are kept when a pane is closed and opened again, for
that set of panes, and over a new file; with three panes each handle moves only its two neighbors;
the lower pane's bar is the handle's too, its buttons are not, and a drag in a pane's list stays a
scroll; the light shows under a touch and never at rest; nothing is left on the windows once
Touch is left (`sharit_dock_heights.mm`)."""

import time

import test_dock_width_drag as dock
import test_dock_width_follows as follows

LEAST = 240.0
CALL = ("import ctypes\n_f = ctypes.CDLL(None).%s\n_f.argtypes = [ctypes.c_int]\n"
        "_f.restype = ctypes.c_char_p\nresult = _f(%d).decode()")
ON_WINDOW = ("import ctypes\n_f = ctypes.CDLL(None).SHARIT_benchDockHeightsOnWindow\n"
             "_f.argtypes = []\n_f.restype = ctypes.c_int\nresult = _f()")
SLOT = ("import ctypes\n_f = ctypes.CDLL(None).SHARIT_benchDockSlot\n"
        "_f.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_float)]\n"
        "_f.restype = ctypes.c_int\n"
        "_o = (ctypes.c_float * 4)()\nresult = list(_o) if _f(%r.encode(), _o) else None")


class Handle:
    def __init__(self, words):
        upper, y, above, below, alpha, lit = words.split(":")
        self.upper, self.y = int(upper), float(y)
        self.above, self.below = float(above), float(below)
        self.alpha, self.lit = float(alpha), lit == "1"

    def __repr__(self):
        return "<gap y %.0f: %.0f over %.0f pt, light %.2f>" % (
            self.y, self.above, self.below, self.alpha)


def _handles(b, forget=False):
    words = b.py(CALL % ("SHARIT_benchDockHeights", int(forget))).split()
    assert words and words[0].startswith("n="), "no handles in this layout: %r" % words
    return [Handle(w) for w in words[1:]]


def _slot(b, name):
    got = b.py(SLOT % name)
    assert got, "%s has no place in the dock" % name
    return got


def _open(b, names=("Outliner", "Properties")):
    """The panes open at their default heights; the handles between them."""
    follows._panes(b, names)
    _handles(b, forget=True)
    time.sleep(0.6)
    handles = _handles(b)
    assert len(handles) == len(names) - 1, "%d panes and %r" % (len(names), handles)
    return handles


def _close(b):
    b.py(CALL % ("SHARIT_benchDockHeights", 1))
    for name in follows.PANES:
        b.py(follows.SET_PANE % (name, 0))
    dock._close_both(b)


def _middle(b, name="Outliner"):
    x, _, w, _ = _slot(b, name)
    return x + w * 0.6


def _drag(b, handle, dy, how="finger", ms=500):
    x = _middle(b)
    start, end = (x, handle.y), (x, handle.y + dy)
    if how == "mouse":
        b.mouse_drag(start, end, ms=ms)
    elif how == "pencil":
        b.pencil_path([start, end], ms=ms)
    else:
        b.drag(start, end, ms=ms)
    time.sleep(0.6)
    return _handles(b)


def _moves_both(b, how):
    try:
        first = _open(b)[0]
        down = _drag(b, first, 90.0, how)[0]
        back = _drag(b, down, -90.0, how)[0]
    finally:
        _close(b)
    assert abs(down.above - (first.above + 90.0)) <= 4.0, (
        "a 90 pt drag down by the %s took the upper pane from %.0f to %.0f pt" % (
            how, first.above, down.above))
    assert abs(down.above + down.below - first.above - first.below) <= 1.5, (
        "the two panes' height together changed: %r, %r" % (first, down))
    assert abs(back.above - first.above) <= 4.0, "dragged back: %r, first %r" % (back, first)


def test_a_finger_drag_moves_height_between_the_panes(b):
    _moves_both(b, "finger")


def test_a_mouse_drag_moves_height_between_the_panes(b):
    _moves_both(b, "mouse")


def test_a_pencil_drag_moves_height_between_the_panes(b):
    _moves_both(b, "pencil")


def _follows(b, mouse):
    try:
        first = _open(b)[0]
        x = _middle(b)
        b.py(CALL % ("SHARIT_benchDockHeightsWatch", 1))
        for a, z in ((first.y, first.y + 150.0), (first.y + 150.0, first.y)):
            if mouse:
                b.mouse_drag((x, a), (x, z), ms=900, settle=0.2)
            else:
                b.drag((x, a), (x, z), ms=900, settle=0.2)
        said = b.py(CALL % ("SHARIT_benchDockHeightsWatch", 0)).split("\n")
    finally:
        _close(b)
    print("timing heights", "mouse" if mouse else "finger", said)
    moves = int(said[0].split("moves=")[1])
    views = [line.split("|") for line in said[1:]]
    assert moves >= 20, "the gap moved in only %d frames" % moves
    assert {v[0] for v in views} == {"0", "1"}, "not both panes' views were watched: %r" % views
    late = [v for v in views if int(v[3])]
    assert not late, "behind the gap (pane, edge, view, frames, worst pt): %r" % late


def test_the_panes_follow_a_finger_in_the_same_frame(b):
    _follows(b, mouse=False)


def test_the_panes_follow_a_mouse_in_the_same_frame(b):
    _follows(b, mouse=True)


def test_no_pane_goes_under_240_points(b):
    try:
        first = _open(b)[0]
        low = _drag(b, first, 900.0)[0]
        high = _drag(b, low, -900.0)[0]
    finally:
        _close(b)
    assert abs(low.below - LEAST) <= 1.5, "dragged far down, the lower pane: %r" % low
    assert abs(high.above - LEAST) <= 1.5, "dragged far up, the upper pane: %r" % high


def test_a_double_tap_puts_the_default_shares_back(b):
    try:
        first = _open(b)[0]
        moved = _drag(b, first, 120.0)[0]
        b.double_tap((_middle(b), moved.y), settle=0.8)
        after = _handles(b)[0]
    finally:
        _close(b)
    assert moved.above > first.above + 100.0, "the drag moved nothing: %r" % moved
    assert abs(after.above - first.above) <= 1.0, "after a double tap %r, first %r" % (after, first)
    share = after.above / (after.above + after.below)
    assert 0.33 <= share <= 0.37, "the Outliner has %.2f of the two, not 0.35" % share


def test_the_heights_are_kept_when_a_pane_closes_and_opens(b):
    try:
        first = _open(b)[0]
        moved = _drag(b, first, 100.0)[0]
        for name in ("Properties", "Outliner"):
            for _ in range(2):
                b.tap(b.one(text=name, cls="SKToggleButton"), settle=0.9)
        after = _handles(b)
    finally:
        _close(b)
    assert len(after) == 1 and abs(after[0].above - moved.above) <= 1.0, (
        "closed and opened again: %r, was %r (first %r)" % (after, moved, first))


def test_the_heights_are_kept_over_a_new_file(b):
    try:
        first = _open(b)[0]
        moved = _drag(b, first, 100.0)[0]
        b.py("bpy.ops.wm.read_homefile(use_factory_startup=True)\nresult = 1", timeout=30.0)
        time.sleep(1.5)
        after = _handles(b)
    finally:
        _close(b)
    assert len(after) == 1 and abs(after[0].above - moved.above) <= 1.0, (
        "after a new file: %r, was %r (first %r)" % (after, moved, first))


def test_with_three_panes_a_handle_moves_only_its_neighbors(b):
    names = ("Outliner", "Properties", "NPanel")
    try:
        first = _open(b, names)
        before = [_slot(b, n) for n in names]
        one = _drag(b, first[0], 60.0)
        after_first = [_slot(b, n) for n in names]
        two = _drag(b, one[1], -40.0)
        after_second = [_slot(b, n) for n in names]
        b.double_tap((_middle(b), two[0].y), settle=0.8)
        reset = [_slot(b, n) for n in names]
    finally:
        _close(b)
    say = [[round(p[3]) for p in x] for x in (before, after_first, after_second, reset)]
    print("timing three panes", say)
    assert say[1][0] > say[0][0] + 20, "the first handle did not move: %r" % say
    assert abs(after_first[2][3] - before[2][3]) <= 1.5, "the third pane changed: %r" % say
    assert abs(after_first[2][1] - before[2][1]) <= 1.5, "the third pane moved: %r" % say
    assert say[2][2] > say[1][2] + 10, "the second handle did not move: %r" % say
    assert abs(after_second[0][3] - after_first[0][3]) <= 1.5, "the first pane changed: %r" % say
    assert abs(reset[2][3] - after_second[2][3]) <= 1.5, (
        "a double tap on the first handle changed the third pane: %r" % say)


def test_a_drag_in_the_upper_panes_list_moves_no_gap(b):
    try:
        first = _open(b)[0]
        x = _middle(b)
        b.drag((x, first.y - 40.0), (x, first.y - 140.0), ms=500)
        time.sleep(0.6)
        after = _handles(b)[0]
    finally:
        _close(b)
    assert abs(after.above - first.above) <= 1.0, "a scroll moved the gap: %r, %r" % (first, after)


def test_the_foot_of_the_outliner_is_the_handle_too(b):
    """The upper pane's last 8 pt, over the Outliner's own view (a window of its own)."""
    try:
        first = _open(b)[0]
        x, y, w, h = _slot(b, "Outliner")
        at = (x + w * 0.5, y + h - 4.0)
        b.dock_watch()
        b.drag(at, (at[0], at[1] + 70.0), ms=700)
        light = b.dock_seen()["glow_level"]
        after = _handles(b)[0]
    finally:
        _close(b)
    assert abs(after.above - first.above - 70.0) <= 4.0, (
        "a 70 pt drag from the Outliner's foot: %r, first %r" % (after, first))
    assert light >= 80, "the light under it was at %r of 100" % light


def test_the_top_of_properties_is_the_handle_too_but_not_its_field(b):
    """Properties has no bar: the margin over its first field (the pane's first 16 pt) is the
    handle's, a drag that begins on the field below it is not."""
    try:
        _open(b)
        x, y, w, _ = _slot(b, "Properties")
        field = [v for v in b.find(cls="SKSearchField") if v.frame[1] < y + 60.0]
        assert field and field[0].frame[1] > y + 12.0, "Properties' first field: %r" % field
        got = []
        for at_y in (y + 11.0, field[0].frame[1] + field[0].frame[3] / 2.0):
            _handles(b, forget=True)
            time.sleep(0.5)
            before = _handles(b)[0]
            b.drag((x + w * 0.4, at_y), (x + w * 0.4, at_y + 70.0), ms=500)
            time.sleep(0.6)
            got.append(round(_handles(b)[0].above - before.above))
            b.key("ESC", settle=0.3)
    finally:
        _close(b)
    assert abs(got[0] - 70) <= 4, "a 70 pt drag from Properties' top moved the gap by %r" % got[0]
    assert abs(got[1]) <= 1, "a drag that began on the field moved the gap by %r" % got[1]


def test_the_light_shows_under_a_drag_and_never_at_rest(b):
    """Rule 31: nothing at rest, the width edge's light while it is held."""
    try:
        first = _open(b)[0]
        b.dock_watch()
        time.sleep(0.4)
        rest = b.dock_seen()
        b.dock_watch()
        moved = _drag(b, first, 60.0, ms=900)[0]
        held = b.dock_seen()
        time.sleep(0.5)
        after = _handles(b)[0]
    finally:
        _close(b)
    assert first.alpha == 0.0 and rest["glow_level"] == 0, "a light at rest: %r, %r" % (first, rest)
    assert moved.above > first.above + 40.0, "the drag moved nothing: %r" % moved
    assert held["glow_level"] >= 80, "held, the light is at %r of 100" % held["glow_level"]
    assert after.alpha == 0.0 and not after.lit, "the light stays on after the drag: %r" % after


def test_nothing_is_left_on_the_window_when_touch_is_left(b):
    try:
        _open(b)
        in_touch = b.py(ON_WINDOW)
        b.reset("CLASSIC")
        time.sleep(1.0)
        in_desktop = b.py(ON_WINDOW)
    finally:
        _close(b)
    assert in_touch >= 10, "in Touch the windows hold %d of the handles' parts" % in_touch
    assert in_desktop == 0, "%d of the handles' parts are left on the windows" % in_desktop


def test_the_light_shows_while_a_finger_rests_and_goes_at_the_lift(b):
    """No drag: the finger down on the handle for a second, then lifted."""
    try:
        first = _open(b)[0]
        at = (_middle(b), first.y)
        b.dock_watch()
        b.drag(at, at, ms=1000, settle=0.1)
        held = b.dock_seen()
        time.sleep(0.8)
        after = _handles(b)[0]
    finally:
        _close(b)
    assert held["glow_level"] >= 80, "held, the light is at %r of 100" % held["glow_level"]
    assert after.alpha == 0.0 and not after.lit, "the light stays on after the lift: %r" % after
    assert abs(after.above - first.above) <= 1.0, "a still press moved the gap: %r" % after


def test_a_mouse_drag_of_the_handle_box_selects_nothing(b):
    """Rule 27b: the press on the handle is not Blender's too (Select Box deselected everything
    under the width edge's drag)."""
    try:
        first = _open(b)[0]
        b.py("bpy.ops.object.select_all(action='DESELECT')\n"
             "bpy.data.objects['Cube'].select_set(True)\nresult = 1")
        moved = _drag(b, first, 80.0, "mouse", ms=700)[0]
        selected = b.py(follows.SELECTED)
    finally:
        _close(b)
    assert moved.above > first.above + 60.0, "the drag moved nothing: %r" % moved
    assert selected == ["Cube"], "the handle's drag changed the selection to %r" % selected
