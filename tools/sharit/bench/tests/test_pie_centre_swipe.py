# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-20; interface, 12-23, rule 29) A flick on the pie's centre is one palette.

The user (12-20): "if I click on that center and I drag, it stretches the icon out. I like that."
And 12-23: "if I hold it, the thing starts to stretch, but it goes real fast through all of them. I
don't want that ... like you're turning the page ... a quick swipe, flick, and then it goes to the
next one, and then a flick to the other direction goes to the next one."

One gesture is at most one step: right to the next palette, left to the one before, in the order a
tap on the centre goes (wrapping). The step comes when the drag passes half the centre's width
(never under 44 pt), or at the lift of a shorter fast flick (300 pt a second, 12 pt). Then nothing
until the lift: held, dragged further or back. The pie stays open; finger and Pencil alike.

The palettes' order is read as a person learns it: tapping the centre round once. Opened as in
`test_pie.py`: the Pencil's squeeze in Sculpt Mode (`GHOST_NativeUIIOS.mm`, `GHOSTSculptPieView`:
`handleCentreSwipe:`)."""

import time

import test_pie as tp

PIE = tp.PIE


def _name(b):
    return tp._centre(b).text


def _palettes(b):
    """The palettes in a tap's order, starting with the one shown: tapping the centre round once
    (the pie ends where it began)."""
    first = _name(b)
    names = [first]
    for _ in range(12):
        b.tap(tp._centre(b))
        b.wait_until(lambda: _name(b) != names[-1], timeout=3.0, what="the next palette")
        if _name(b) == first:
            return names
        names.append(_name(b))
    raise AssertionError("the centre's taps never came back to %r: %r" % (first, names))


def _step(b):
    x, y, w, h = tp._centre(b).frame
    return (x + w / 2.0, y + h / 2.0), max(w / 2.0, 44.0)


def _open(b):
    where = tp._scene(b, tp.s.TOUCH)
    tp._open_by_squeeze(b, where)
    return where


def _close(b, where):
    if tp._pie(b) is not None:
        b.pencil_squeeze(where, phases=(0, 2))
        b.wait_gone(cls=PIE)


def _swiped_to(b, names, expect, what):
    b.wait_until(lambda: _name(b) == expect, timeout=3.0,
                 what="%s: %r (it shows %r; palettes %r)" % (what, expect, _name(b), names))
    time.sleep(0.5)  # (The lift: no tap after it.)
    assert _name(b) == expect, "the lift after the swipe changed the palette: %r" % _name(b)
    assert tp._pie(b) is not None, "the pie closed after the swipe"


def test_a_swipe_of_one_step_right_on_the_pies_centre_goes_to_the_next_palette(b):
    where = _open(b)
    try:
        names = _palettes(b)
        assert len(names) >= 3, names
        (cx, cy), step = _step(b)
        b.drag((cx, cy), (cx + step * 1.5, cy), ms=500)
        _swiped_to(b, names, names[1], "one step right")
    finally:
        _close(b, where)


def test_a_swipe_of_one_step_left_goes_to_the_palette_before_and_wraps(b):
    where = _open(b)
    try:
        names = _palettes(b)
        (cx, cy), step = _step(b)
        b.drag((cx, cy), (cx - step * 1.5, cy), ms=500)
        _swiped_to(b, names, names[-1], "one step left from the first, wrapped")
    finally:
        _close(b, where)


def _gesture(b, legs, pencil=False):
    """One gesture from the centre: `legs` are (sideways offset, ms, ms held there), in turn."""
    (cx, cy), _step_pt = _step(b)
    extra = (0.5,) if pencil else ()
    samples, now, at = [(0, 1, "b", cx, cy) + extra], 0, 0.0
    for offset, ms, held in legs:
        n = max(2, int(ms / 16))
        for i in range(1, n + 1):
            samples.append((now + ms * i / n, 1, "m", cx + at + (offset - at) * i / n, cy) + extra)
        now, at = now + ms, offset
        for i in range(1, int(held / 50) + 1):  # (A resting finger is never quite still.)
            samples.append((now + 50 * i, 1, "m", cx + at + (0.5 if i % 2 else 0.0), cy) + extra)
        now += held
    samples.append((now + 8, 1, "e", cx + at, cy) + extra)
    b.touch([(round(t[0]),) + t[1:] for t in samples], timeout=15.0)


def _ends(b, legs, index, what, pencil=False):
    where = _open(b)
    try:
        names = _palettes(b)
        assert len(names) >= 4, names
        for one in legs:
            _gesture(b, one(_step(b)[1]), pencil)
            time.sleep(0.5)
        _swiped_to(b, names, names[index % len(names)], what)
    finally:
        _close(b, where)


HELD = (lambda step: [(step * 5, 400, 2000)],)
HELD_LEFT = (lambda step: [(-step * 5, 400, 2000)],)
BACK = (lambda step: [(step * 1.5, 250, 100), (-step * 1.5, 400, 200)],)
FLICK, FLICK_LEFT = (lambda step: [(30, 60, 0)]), (lambda step: [(-30, 60, 0)])


def test_a_long_drag_held_two_seconds_passes_one_palette(b):
    _ends(b, HELD, 1, "five steps right, held two seconds")


def test_a_long_drag_left_held_two_seconds_passes_one_palette(b):
    _ends(b, HELD_LEFT, -1, "five steps left, held two seconds")


def test_a_pencils_long_drag_held_two_seconds_passes_one_palette(b):
    _ends(b, HELD, 1, "five steps right by the Pencil, held", pencil=True)


def test_coming_back_in_the_same_gesture_passes_none(b):
    _ends(b, BACK, 1, "right, then back past the start: the first step only")


def test_two_flicks_pass_two_palettes(b):
    _ends(b, (FLICK, FLICK), 2, "two short flicks right")


def test_two_pencil_flicks_pass_two_palettes(b):
    _ends(b, (FLICK, FLICK), 2, "two short flicks right by the Pencil", pencil=True)


def test_a_flick_right_then_left_ends_where_it_began(b):
    """(The middle is read too: two flicks that did nothing would end there as well.)"""
    where = _open(b)
    try:
        names = _palettes(b)
        for one, index in ((FLICK, 1), (FLICK_LEFT, 0), (FLICK_LEFT, -1), (FLICK, 0)):
            _gesture(b, one(_step(b)[1]))
            _swiped_to(b, names, names[index], "after a flick")
    finally:
        _close(b, where)


def test_a_slow_short_drag_passes_none(b):
    _ends(b, (lambda step: [(30, 700, 300)],), 0, "30 pt in 0.7 s, then a rest")
