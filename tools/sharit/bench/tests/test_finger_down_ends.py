# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-24, A77) Blender's controls look pressed while a finger presses them
(`WM_ios_touch_finger_down`). A landing finger set that, and only a mouse button's release took it
back: after a scroll, a pan, a pinch, a three-finger drag or a cancelled touch it stayed, until the
next tap.

It ends with the window's last finger, however that one goes, and at once when a gesture takes the
touch (as iPadOS drops a button's highlight when a scroll begins). A left drag keeps it until its
release. A hover never sets it; the Pencil's press and lift do as a finger's."""

import os
import re
import time

import test_canvas_touches_node as node
import test_input_table as table
from test_geometry_nodes import open_node_editor

MODES = ("FINGERS", "PENCIL")


def _start(b, how):
    b.work_with(how)
    return table._free_point(b)


def _log_of(b, samples):
    """The touch script `samples`, and what `Documents/touch.log` has of it, in order: "press on" and
    "press off" (the flag's changes), "fingers lifted: <how many are left>", "drag ended". (The bench
    answers nothing while a touch script runs.) `b.pressed_for`: the seconds between the two."""
    path = os.path.join(b.docs, "touch.log")
    begun = os.path.getsize(path) if os.path.exists(path) else 0
    if begun > 200 * 1024:
        # (The app starts the log again past 256 KB: in the middle of a script the lines before
        # that are lost. It opens the log for each line, so it can be emptied here.)
        os.truncate(path, 0)
        begun = 0
    b.touch(samples)
    time.sleep(0.5)
    with open(path, errors="replace") as f:
        f.seek(begun)
        lines_at = [line.strip().split(" ", 1) for line in f if " " in line.strip()]
    lines = [line[1] for line in lines_at]
    kept = [re.sub(r" own left.*", "", line) if line.startswith("fingers lifted") else line[:10]
            for line in lines if line.startswith(("press o", "fingers lifted", "drag ended"))]
    print("LOG", " | ".join(kept))
    times = {}
    for line in lines_at:
        if line[1].startswith("press o"):
            times.setdefault(line[1][:9].strip(), float(line[0]))
    b.pressed_for = times.get("press off", 0.0) - times.get("press on", 0.0)
    return kept


def _moved(p, x, y):
    return (p[0] + x, p[1] + y)


def _line_and_lift(b, p, q, ms, finger=1, land=0):
    return b._line(p, q, ms, land, finger, 0) + [(land + ms + 60, finger, "e", q[0], q[1])]


def _clear_after(b, how, what, act):
    p = _start(b, how)
    b.tap(p)
    assert b.finger_down() is False, "%s: on before anything touched" % how
    act(p)
    time.sleep(0.4)
    assert b.finger_down() is False, "%s: still on after %s" % (how, what)


def test_it_is_off_after_a_one_finger_drag(b):
    for how in MODES:
        _clear_after(b, how, "a one-finger drag", lambda p: b.drag(p, _moved(p, 120.0, 0.0)))


def test_it_is_off_after_a_two_finger_pan(b):
    for how in MODES:
        _clear_after(b, how, "a two-finger pan",
                     lambda p: b.two_finger_drag(p, _moved(p, 100.0, 0.0)))


def test_it_is_off_after_a_pinch(b):
    for how in MODES:
        _clear_after(b, how, "a pinch", lambda p: b.pinch(p, 80.0, 200.0))


def test_it_is_off_after_a_three_finger_drag(b):
    def three(p):
        samples = []
        for i in range(3):
            q = _moved(p, (i - 1) * 60.0, 0.0)
            samples += _line_and_lift(b, q, _moved(q, 100.0, 0.0), 500, i + 1)
        b.touch(sorted(samples, key=lambda s: s[0]))

    for how in MODES:
        _clear_after(b, how, "a three-finger drag", three)


def test_it_is_off_after_a_cancelled_touch(b):
    for how in MODES:
        _clear_after(b, how, "a cancelled touch",
                     lambda p: b.touch([(0, 1, "b") + tuple(p), (200, 1, "c") + tuple(p)]))


def test_it_is_off_after_a_scroll_over_a_flat_editor(b):
    for how in MODES:
        b.reset()
        b.work_with(how)
        open_node_editor(b, node.SETUP)
        time.sleep(0.8)
        p = node._empty_place(b)
        b.drag(p, _moved(p, 60.0, 20.0))
        time.sleep(0.4)
        assert b.finger_down() is False, "%s: still on after a finger's drag over nodes" % how
        b.two_finger_drag(p, _moved(p, 60.0, 0.0))
        time.sleep(0.4)
        assert b.finger_down() is False, "%s: still on after two fingers over nodes" % how


def test_it_is_on_while_a_finger_rests_and_off_during_a_drag_that_turns_the_view(b):
    p = _start(b, "PENCIL")
    q = _moved(p, 120.0, 0.0)
    log = _log_of(b, [(0, 1, "b") + tuple(p), (400, 1, "e") + tuple(p)])
    assert log[:3] == ["press on", "fingers lifted: 0", "press off"], log
    # (It turns the view for 0.3 s, then stays down for one more.)
    log = _log_of(b, b._line(p, q, 300, 0, 1, 0) + [(1300, 1, "e") + tuple(q)])
    assert log[:2] == ["press on", "press off"] and log.count("press on") == 1, log
    assert b.finger_down() is False, "on after it"


def test_it_stays_until_the_last_of_two_resting_fingers_lifts(b):
    for how in MODES:
        p = _start(b, how)
        q = _moved(p, 90.0, 0.0)
        log = _log_of(b, [(0, 1, "b") + tuple(p), (150, 2, "b") + tuple(q),
                          (300, 1, "e") + tuple(p), (700, 2, "e") + tuple(q)])
        print("PRESSED", how, "for %.3f s" % b.pressed_for)
        assert sorted(line for line in log if line.startswith("press")) == ["press off", "press on"], (
            how, log)
        # (Lifted at 0.3 and 0.7 s. The view hears of both lifts at once: the log cannot tell them.)
        assert b.pressed_for > 0.55, "%s: off after %.2f s, with a finger down" % (how, b.pressed_for)


def test_a_left_drag_keeps_it_until_its_release(b):
    """A finger's working with fingers, and the Pencil's."""
    for how, pencil in (("FINGERS", False), ("PENCIL", True)):
        b.reset()
        p = _start(b, how)
        q = _moved(p, 120.0, 60.0)
        samples = b._line(p, q, 300, 0, 1, 0) + [(1300, 1, "e") + tuple(q)]
        if pencil:
            samples = [s + (0.6,) for s in samples]
        log = _log_of(b, samples)
        assert sorted(log) == ["fingers lifted: 0", "press off", "press on"], (how, log)
        assert log[0] == "press on", (how, log)
        assert b.finger_down() is False, "%s: still on after the release" % how


def test_a_hover_does_not_set_it_and_the_pencils_tap_ends_it(b):
    for how in MODES:
        p = _start(b, how)
        b.mouse_move(p)
        assert b.finger_down() is False, "%s: a hovering pointer set it" % how
        b.pencil_tap(p)
        assert b.finger_down() is False, "%s: still on after the Pencil's tap" % how
        b.mouse_move(_moved(p, 30.0, 0.0))
        assert b.finger_down() is False, "%s: a hover after the tap set it" % how
