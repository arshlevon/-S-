# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (interface, 12-24, A71) A swipe on a narrow bar scrolls it and changes no number.

The Timeline's bar has three number fields: the current frame, Start and End. At 320 pt the bar is
longer than the drawer, and a finger's swipe that began on a field changed the number and did not
scroll: End went from 250 to 166, which shortens the animation. The master's rule: in a bar that
does not fit, a swipe scrolls; a finger that rests on the field about 0.25 s and then drags changes
the number; a tap types. A mouse, a trackpad and the Pencil drag as before, and where the bar fits
nothing is different."""

import time

import test_drawer_bar_never_cut as bar
import test_drawer_name_picks as picks
import test_drawer_tabs_add as add

FIELDS = ("Current Frame", "Start", "End")
FRAMES = "_s = bpy.context.scene\nresult = [_s.frame_current, _s.frame_start, _s.frame_end]"
SET = ("_s = bpy.context.scene\n_s.frame_start = 1\n_s.frame_end = 250\n_s.frame_current = 100\n"
       "result = 1")
WANT = [100, 1, 250]


def _fields(b):
    return {f.text: f for f in b.find(cls="SKNumberField", inside=b.one(ident=bar.BAR))}


def _narrow_timeline(b):
    """UV Editing, the drawer 320 pt wide with the Timeline: a bar that does not fit."""
    add._start(b, "UV Editing")
    if "Timeline" not in add._tabs(b)[0]:
        add._add(b, "Timeline")
    bar._narrow(b)
    b.py(SET)
    time.sleep(0.5)
    lane = bar._lane(b)
    assert lane["scroll"][2] > lane.frame[2] + 200.0, "the bar fits: %r" % (lane["scroll"],)


def _bring(b, name):
    """The row dragged on, from a place without a number field where there is one, until the middle
    of the field `name` has 95 pt of the row to its left. Returns the field."""
    for _ in range(30):
        x, y, w, h = bar._lane(b).visible
        fields = _fields(b)
        field = fields.get(name)
        if field and x + 95.0 <= field.center[0] <= x + w - 5.0:
            return field
        taken = [f.frame for f in fields.values()]
        free = [p for p in range(int(x + w - 12), int(x + 70), -6)
                if not any(f[0] - 4 <= p <= f[0] + f[2] + 4 for f in taken)]
        start = free[0] if free else x + 30.0
        b.drag((start, y + h / 2.0), (max(start - 70.0, 2.0), y + h / 2.0), ms=600,
               end_hold_ms=250, settle=0.4)
    raise AssertionError("%s never came into the bar" % name)


def _rest_then_drag(b, where, by, rest_ms=350):
    """A finger that rests at `where`, then moves `by` points sideways in 300 ms and lifts."""
    x, y = where
    samples = [(0, 1, "b", x, y)] + [(t, 1, "m", x, y) for t in range(16, rest_ms, 16)]
    samples += [(rest_ms + 15 * i, 1, "m", x + by * i / 20.0, y) for i in range(1, 21)]
    samples += [(rest_ms + 300 + t, 1, "m", x + by, y) for t in range(16, 120, 16)]
    b.touch(samples + [(rest_ms + 420, 1, "e", x + by, y)])
    time.sleep(0.6)


def _only_this_changed(now, name):
    return [i for i in range(3) if now[i] != WANT[i]] == [FIELDS.index(name)]


def test_a_swipe_on_a_number_field_scrolls_the_bar_and_changes_no_number(b):
    """Quick, usual and slow, on each of the three fields."""
    wrong = []
    try:
        _narrow_timeline(b)
        for name in FIELDS:
            for ms in (120, 350, 700):
                x, y = _bring(b, name).center
                at = bar._lane(b)["scroll"][0]
                b.drag((x, y), (x - 90.0, y), ms=ms, settle=0.6)
                b.wait_still(bar._lane(b))
                now, moved = b.py(FRAMES), bar._lane(b)["scroll"][0] - at
                print("SWIPE", name, ms, "ms: frames", now, "the bar moved %.0f" % moved)
                if now != WANT:
                    wrong.append("%s, %d ms: the numbers are %r" % (name, ms, now))
                if moved < 30.0:
                    wrong.append("%s, %d ms: the bar moved %.0f pt" % (name, ms, moved))
                assert not b.find(cls="SKNumberPad"), "the swipe opened the number pad"
                b.py(SET)
                bar._drag(b, -200.0)
        assert not wrong, "; ".join(wrong)
    finally:
        b.reset()


def test_the_dope_sheets_bar_in_a_wide_drawer_scrolls_and_its_frame_takes_a_rested_drag(b):
    """The drawer as wide as the window: the Dope Sheet's bar does not fit there either."""
    try:
        picks._drawer_open(b, "Animation")
        if b.one(ident=picks.NAME).text != "Dope Sheet":
            picks._pick(b, b.one(ident=picks.NAME), "Dope Sheet")
        b.wait_until(lambda: bar._lane(b)["scroll"][2] > bar._lane(b).frame[2] + 200.0, timeout=6.0,
                     what="a bar that does not fit")
        b.py(SET)
        time.sleep(0.5)
        for ms in (120, 700):
            (x, y), at = _bring(b, "Current Frame").center, bar._lane(b)["scroll"][0]
            b.drag((x, y), (x - 90.0, y), ms=ms, settle=0.6)
            b.wait_still(bar._lane(b))
            now, moved = b.py(FRAMES), bar._lane(b)["scroll"][0] - at
            print("DOPE SHEET", ms, "ms: frames", now, "the bar moved %.0f" % moved)
            assert now == WANT, "%d ms: the numbers are %r" % (ms, now)
            assert moved >= 30.0, "%d ms: the bar moved %.0f pt" % (ms, moved)
            bar._drag(b, -200.0)
        where, at = _bring(b, "Current Frame").center, bar._lane(b)["scroll"][0]
        _rest_then_drag(b, where, -60.0)
        now = b.py(FRAMES)
        assert _only_this_changed(now, "Current Frame"), "rested: the numbers are %r" % now
        assert abs(bar._lane(b)["scroll"][0] - at) < 1.0, "the bar moved too"
    finally:
        b.reset()


def test_a_finger_that_rests_on_the_field_and_then_drags_changes_the_number(b):
    try:
        _narrow_timeline(b)
        for name in FIELDS:
            where, at = _bring(b, name).center, bar._lane(b)["scroll"][0]
            _rest_then_drag(b, where, -60.0)
            now = b.py(FRAMES)
            assert _only_this_changed(now, name), "%s: the numbers are %r" % (name, now)
            assert abs(bar._lane(b)["scroll"][0] - at) < 1.0, "%s: the bar moved too" % name
            b.py(SET)
            time.sleep(0.3)
    finally:
        b.reset()


def test_a_tap_on_the_field_types(b):
    try:
        _narrow_timeline(b)
        b.tap(_bring(b, "End"))
        b.wait_for(cls="SKNumberPad", timeout=4.0)
        assert b.py(FRAMES) == WANT, "the tap changed %r" % b.py(FRAMES)
    finally:
        b.reset()


def test_a_mouse_and_the_pencil_drag_the_number_at_once_as_before(b):
    try:
        _narrow_timeline(b)
        for how in ("mouse", "Pencil"):
            (x, y), at = _bring(b, "End").center, bar._lane(b)["scroll"][0]
            if how == "mouse":
                b.mouse_drag((x, y), (x - 60.0, y), ms=350, settle=0.6)
            else:
                b.pencil_path([(x, y), (x - 60.0, y)], ms=350, settle=0.6)
            now = b.py(FRAMES)
            assert _only_this_changed(now, "End"), "%s: the numbers are %r" % (how, now)
            assert abs(bar._lane(b)["scroll"][0] - at) < 1.0, "%s: the bar moved too" % how
            b.py(SET)
            time.sleep(0.3)
    finally:
        b.reset()


def test_where_the_bar_fits_a_quick_swipe_still_changes_the_number(b):
    """Animation: the drawer along the foot of the window, the whole bar in it."""
    try:
        picks._drawer_open(b, "Animation")
        if b.one(ident=picks.NAME).text != "Timeline":
            picks._pick(b, b.one(ident=picks.NAME), "Timeline")
        b.wait_until(lambda: set(FIELDS) <= set(_fields(b)), timeout=6.0, what="the three fields")
        b.py(SET)
        time.sleep(0.5)
        lane = bar._lane(b)
        hidden = lane["scroll"][2] - lane.frame[2]
        # (Less than half a button hidden counts as a bar that fits: 3.5 pt here.)
        assert hidden <= 20.0, "%.1f pt of the bar are hidden" % hidden
        x, y = _fields(b)["End"].center
        b.drag((x, y), (x - 60.0, y), ms=200, settle=0.6)
        now = b.py(FRAMES)
        assert _only_this_changed(now, "End"), "the numbers are %r" % now
    finally:
        b.reset()
