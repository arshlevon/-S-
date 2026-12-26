# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-24, rule 45) The pie's second row by touch.

The user: "When I'm using the pie menu with on touch only ... with my finger it's almost impossible
... if you click it once, it'll open up the second ones if they have it ... and then you can click
again on anything that you want." A slot with others behind it has a small mark. A finger down on it
opens its fan at once: slid to an entry and lifted it picks that one; just tapped, the fan stays and
the next tap picks. A slot with nothing behind it is picked by one tap. The hold that asks to remove
an entry is not the touch that opens a fan. The Pencil and a mouse pick at once, as before.

The sheet a hold shows is the system's and takes every touch until it is gone: the tests have the
app count the holds instead (`SHARIT_pie_holds`), one looks at the sheet itself, and each closes
what is left of it at its end. A real hover is out of the bench's reach."""

import time

import test_pie as tp
import test_pie_centre_swipe as sw

s = tp.s
MAIN, FAN = "Grab", ["Elastic Grab", "Grab 2D", "Grab Silhouette"]
OTHER, OTHER_FAN = "Pose", ["Boundary"]
ALONE = "Smear Multires Displacement"  # (Nothing behind it.)
MOVE = sorted([MAIN, "Snake Hook", "Thumb", OTHER, ALONE, "Add"])  # ("Add": the empty slot.)


def _holds(b, value=None):
    b_set = "" if value is None else "_v.value = %d\n" % value
    return b.py("import ctypes\n_v = ctypes.c_int.in_dll(ctypes.CDLL(None), 'SHARIT_pie_holds')\n" +
                b_set + "result = _v.value\n")


def _sheets(b, dismiss=False):
    """The class names of what the app's own windows present; `dismiss`: told to go."""
    found = b.py("DISMISS = %r\n" % dismiss + b._OVERLAY_PRESENTED, window=False) or []
    return [name for _, _, chain, _ in found for name in chain]


def _open(b, style=s.TOUCH, where=None):
    """The pie open on its Move palette, no fan open."""
    try:
        return _opened(b, style, where)
    except BaseException:
        _end(b, where)
        raise


def _opened(b, style, where):
    # (Once a test: the ball is the cube subdivided, a second time would be 100 million faces.)
    middle = s.at(b, 0.0, 0.0) if b.py("result = bpy.context.mode") == "SCULPT" else (
        tp._scene(b, style))
    _holds(b, 0)
    where = where or middle
    tp._open_by_squeeze(b, where)
    for _ in range(8):
        if sw._name(b) == "Move":
            break
        name = sw._name(b)
        b.tap(tp._centre(b))
        b.wait_until(lambda: sw._name(b) != name, timeout=3.0, what="the next palette")
    time.sleep(0.6)
    assert _names(b) == MOVE, _names(b)
    return where


def _end(b, where):
    """No sheet, no pie, the holds as in use: the next test may be another module's. (A sheet still
    on its way in does not go at the first word.)"""
    try:
        b.wait_until(lambda: not _sheets(b, dismiss=True), timeout=8.0, what="no sheet")
    finally:
        _holds(b, -1)
        if tp._pie(b) is not None:
            sw._close(b, where or tp._centre(b).center)


def _names(b):
    return sorted(tp._names(b))


def _brush(b):
    return b.py(tp.BRUSH)


def _picked(b, name):
    b.wait_gone(cls=tp.PIE)
    b.wait_until(lambda: _brush(b) == name, what="%s to be the active brush" % name)


def _tapped_open(b, name=MAIN, fan=FAN):
    before = _brush(b)
    b.tap(tp._entry(b, name))
    assert tp._pie(b) is not None, "one tap on %s closed the pie" % name
    assert _names(b) == sorted(MOVE + fan), "after a tap on %s: %r" % (name, _names(b))
    assert _brush(b) == before, "the tap that opened the fan picked %r" % _brush(b)


def _slide(b, start, to, rest=0):
    """A finger down at `start`, resting there `rest` ms, slid to `to` and lifted."""
    b.drag(start, to, ms=250, hold_ms=rest, end_hold_ms=100)


def test_slots_with_others_behind_them_have_a_mark(b):
    where = _open(b)
    try:
        for name, view in tp._elements(b):
            marks = len(b.find(ident="pie.more", inside=view))
            assert marks == (0 if name in (ALONE, "Add") else 1), "%s has %d marks" % (name, marks)
    finally:
        _end(b, where)


def _tap_then_tap(b, style):
    where = _open(b, style)
    try:
        _tapped_open(b)
        b.tap(tp._entry(b, "Grab Silhouette"))
        _picked(b, "Grab Silhouette")
    finally:
        _end(b, where)


def test_a_tap_opens_the_fan_and_the_next_picks_an_entry_touch(b):
    _tap_then_tap(b, s.TOUCH)


def test_a_tap_opens_the_fan_and_the_next_picks_an_entry_sharit(b):
    _tap_then_tap(b, s.SHARIT)


def test_the_next_tap_on_the_slot_itself_picks_it(b):
    where = _open(b)
    try:
        _tapped_open(b)
        b.tap(tp._entry(b, MAIN))
        _picked(b, MAIN)
    finally:
        _end(b, where)


def _one_touch(b, style):
    where = _open(b, style)
    try:
        _tapped_open(b)
        to = tp._entry(b, "Grab 2D").center
        sw._close(b, where)
        _open(b, style, where)
        _slide(b, tp._entry(b, MAIN).center, to)
        _picked(b, "Grab 2D")
    finally:
        _end(b, where)


def test_one_touch_slides_from_the_slot_to_an_entry_touch(b):
    _one_touch(b, s.TOUCH)


def test_one_touch_slides_from_the_slot_to_an_entry_sharit(b):
    _one_touch(b, s.SHARIT)


def test_a_finger_that_trembles_at_the_slots_edge_still_taps(b):
    """Down near the slot's outer rim, where the opened fan's entries are within reach too."""
    where = _open(b)
    try:
        x, y, w, h = tp._entry(b, MAIN).frame
        rim = (x + w / 2.0, y - 6.0)
        b.touch([(0, 1, "b", rim[0], rim[1]), (30, 1, "m", rim[0] + 3, rim[1] - 5),
                 (60, 1, "m", rim[0] - 2, rim[1] - 6), (90, 1, "e", rim[0] - 2, rim[1] - 6)])
        time.sleep(0.4)
        assert tp._pie(b) is not None and _names(b) == sorted(MOVE + FAN), _names(b)
    finally:
        _end(b, where)


def test_a_finger_that_rolls_within_the_slot_still_taps(b):
    """A thumb: farther than a tap's tremble, never off the slot (interface's review, 12-24)."""
    where = _open(b)
    try:
        before = _brush(b)
        x, y = tp._entry(b, MAIN).center
        _slide(b, (x - 7, y), (x + 7, y))
        assert tp._pie(b) is not None, "rolling within the slot closed the pie"
        assert _names(b) == sorted(MOVE + FAN) and _brush(b) == before, (_names(b), _brush(b))
        # Off the slot and back on it is a slide: its own entry is picked in one touch.
        b.tap((where[0], where[1] + 330.0))
        assert _names(b) == MOVE, _names(b)
        out = (x + 60, y - 20)
        b.touch([(0, 1, "b", x, y), (60, 1, "m", x + 30, y - 10), (120, 1, "m") + out,
                 (200, 1, "m") + out, (260, 1, "m", x + 30, y - 10), (320, 1, "m", x, y),
                 (400, 1, "e", x, y)])
        _picked(b, MAIN)
    finally:
        _end(b, where)


def test_a_tap_on_another_slot_moves_the_fan_there(b):
    where = _open(b)
    try:
        _tapped_open(b)
        _tapped_open(b, OTHER, OTHER_FAN)
        b.tap(tp._entry(b, ALONE))
        _picked(b, ALONE)
    finally:
        _end(b, where)


def test_a_slot_with_nothing_behind_it_is_picked_by_one_tap(b):
    where = _open(b)
    try:
        b.tap(tp._entry(b, ALONE))
        _picked(b, ALONE)
    finally:
        _end(b, where)


def test_a_tap_beside_an_open_fan_closes_the_fan_and_the_next_the_pie(b):
    where = _open(b)
    try:
        _tapped_open(b)
        x, y, w, h = tp._pie(b).frame
        beside = (x + w * 0.12, y + h * 0.5)
        b.tap(beside)
        assert tp._pie(b) is not None, "the tap beside the fan closed the pie"
        assert _names(b) == MOVE, _names(b)
        b.tap(beside)
        b.wait_gone(cls=tp.PIE)
    finally:
        _end(b, where)


def test_a_finger_resting_on_a_closed_slot_reads_the_fan_and_is_asked_nothing(b):
    where = _open(b)
    try:
        b.long_press(tp._entry(b, MAIN), ms=1100)
        assert _holds(b) == 0, "resting on the slot asked to remove it"
        assert _names(b) == sorted(MOVE + FAN), _names(b)
        # And from such a rest on to an entry, in the same touch.
        to = tp._entry(b, "Elastic Grab").center
        sw._close(b, where)
        _open(b, where=where)
        _slide(b, tp._entry(b, MAIN).center, to, rest=900)
        _picked(b, "Elastic Grab")
    finally:
        _end(b, where)


def test_a_hold_asks_in_an_open_fan_and_on_a_slot_with_nothing_behind_it(b):
    where = _open(b)
    try:
        b.long_press(tp._entry(b, ALONE), ms=800)
        assert _holds(b) == 1, "no hold on %s" % ALONE
        _tapped_open(b)
        b.long_press(tp._entry(b, "Grab 2D"), ms=800)
        assert _holds(b) == 2, "no hold on an entry of the open fan"
        b.long_press(tp._entry(b, MAIN), ms=800)
        assert _holds(b) == 3, "no hold on the open fan's own slot"
        assert tp._pie(b) is not None, "a hold closed the pie"
        # A slide within the entry ends it.
        x, y = tp._entry(b, "Grab 2D").center
        b.touch([(0, 1, "b", x - 7, y), (100, 1, "m", x + 7, y), (1000, 1, "m", x + 7, y),
                 (1050, 1, "e", x + 7, y)])
        assert _holds(b) == 3, "a finger that slid was taken for a hold"
    finally:
        _end(b, where)


def test_the_hold_in_use_shows_the_sheet_and_a_tests_end_closes_it(b):
    where = _open(b)
    try:
        _holds(b, -1)
        b.long_press(tp._entry(b, ALONE), ms=800)
        b.wait_until(lambda: _sheets(b) == ["UIAlertController"], timeout=4.0, what="the sheet")
    finally:
        _end(b, where)
    assert _sheets(b) == [] and tp._pie(b) is None, _sheets(b)


def test_the_pencil_and_a_mouse_pick_a_slot_at_once(b):
    for how in (b.pencil_tap, b.mouse_click):
        where = _open(b)
        try:
            how(tp._entry(b, MAIN))
            _picked(b, MAIN)
        finally:
            _end(b, where)
        s.brush(b, "Draw")


def test_every_fan_is_whole_near_the_displays_edges(b):
    x, y, w, h = b.one(cls="GHOSTUIWindow", shown=False).frame
    for fx, fy in ((0.01, 0.5), (0.99, 0.5), (0.5, 0.01), (0.5, 0.99), (0.01, 0.99), (0.99, 0.01)):
        where = _open(b, where=(x + w * fx, y + h * fy))
        try:
            for name in (MAIN, "Snake Hook", "Thumb", OTHER):
                b.tap(tp._entry(b, name))
                shown = tp._elements(b)
                assert len(shown) > len(MOVE), "%s opened no fan at %r" % (name, (fx, fy))
                for n, v in shown:
                    ex, ey, ew, eh = v.frame
                    assert ex >= x and ey >= y and ex + ew <= x + w and ey + eh <= y + h, (
                        "%s is cut at %r: %r" % (n, (fx, fy), v.frame))
                    assert min(ew, eh) >= 44.0, "%s is %.0f pt" % (n, min(ew, eh))
        finally:
            _end(b, where)
