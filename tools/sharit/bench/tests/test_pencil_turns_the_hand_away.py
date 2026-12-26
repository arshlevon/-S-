# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- UX rule 49 (render, 12-25). The user, drawing with the Pencil in Touch mode: "my knuckle and
sometimes the side of my hand would cause thick black strokes ... just switches the mode from touch
to pencil, so my hand gets completely rejected".

The Pencil's first touch on content switches Touch mode to Pencil mode, that touch included. What a
finger began about half a second before it, or still does, is taken back; until the Pencil lifts no
finger does anything, and one that rests on stays nothing until it lifts. The Pencil on a button
switches nothing; a finger without a Pencil works as ever; with the Preferences switch off all is
as it was.

"Nothing of the hand's" is measured against the Pencil alone: the same Pencil script on the same
fresh scene, with and without the hand, leaves the same thing and the same number of undo steps."""

import os
import time

import prefs_steps
import sculpt_steps as s
import test_canvas_touches_node as node
import test_gpencil_strokes as gps
import test_input_table as table
import test_work_mode_button as button
import test_work_with as ww
from test_geometry_nodes import open_node_editor

INPUTS = "bpy.context.preferences.inputs"
SWITCH = INPUTS + ".use_pencil_mode_switch = %r"
MODE = "result = " + INPUTS + ".work_with"
PENCIL, HAND, HAND2 = 9, 1, 2
# A scene made by a script pushes no undo step; made by a person it does. Without it the step before
# the hand's stroke is the empty file, and taking the stroke back would take the scene with it.
PUSHED = "import bpy\nbpy.ops.ed.undo_push(message='The scene')\n"


def _line(finger, p0, p1, t0, ms, lift=True, pressure=None):
    """`finger` from p0 to p1 (screen points), landing at `t0`; it lifts 30 ms after, or rests."""
    more = () if pressure is None else (pressure,)
    out = [(t0, finger, "b", p0[0], p0[1]) + more]
    steps = max(4, ms // 16)
    for i in range(1, steps + 1):
        t = i / steps
        out.append((t0 + int(ms * t), finger, "m", p0[0] + (p1[0] - p0[0]) * t,
                    p0[1] + (p1[1] - p0[1]) * t) + more)
    if lift:
        out.append((t0 + ms + 30, finger, "e", p1[0], p1[1]) + (() if pressure is None else (0.0,)))
    return out


def _up(finger, p, t):
    return [(t, finger, "e", p[0], p[1])]


def _hands(h0, h1):
    """What the hand does around a Pencil's stroke that lands at 400 ms and lifts at 930."""
    beside = (h1[0] + 60.0, h1[1] + 10.0)
    return {
        "dragging as the Pencil lands": _line(HAND, h0, h1, 0, 700),
        "a stroke lifted just before": _line(HAND, h0, h1, 50, 200),
        "a dot just before": _line(HAND, h0, h0, 200, 70),
        "landing with the Pencil": _line(HAND, h0, h1, 400, 300),
        "resting during and after, then moving": (
            _line(HAND, h0, h0, 300, 900, lift=False) + _line(HAND, h0, h1, 1210, 200)[1:]),
        "two contacts, down and up": _line(HAND, h0, h0, 500, 70) + _line(HAND2, beside, beside, 500, 70),
    }


def _play(b, stroke, hand):
    b.touch(sorted(hand + stroke, key=lambda x: x[0]))
    time.sleep(1.0)


def _check(b, fresh, measure, same, where):
    """Each hand of `_hands` beside the Pencil's stroke, on a fresh scene in Touch mode, against
    the Pencil alone in Pencil mode."""
    p0, p1, h0, h1 = where(b, fresh)
    stroke = _line(PENCIL, p0, p1, 400, 500, pressure=0.6)
    b.work_with("PENCIL")
    before = measure(b), len(s.undo_steps(b))
    _play(b, stroke, [])
    alone, steps = measure(b), len(s.undo_steps(b)) - before[1]
    assert not same(alone, before[0]), "the Pencil alone did nothing"
    failed = []
    for name, hand in _hands(h0, h1).items():
        fresh(b)
        b.work_with("FINGERS")
        rotation, had = table._rotation(b), len(s.undo_steps(b))
        _play(b, stroke, hand)
        got, made = measure(b), len(s.undo_steps(b)) - had
        if not same(got, alone):
            failed.append("%s: %r, the Pencil alone %r" % (name, got, alone))
        if made != steps:
            failed.append("%s: %d undo steps, the Pencil alone %d (%r)" % (
                name, made, steps, s.undo_steps(b)[-4:]))
        if table._rotation(b) != rotation:
            failed.append("%s: the view turned" % name)
        if b.py(MODE) != "PENCIL":
            failed.append("%s: still Touch mode" % name)
    assert not failed, "\n".join(failed)


def _ball_places(b, fresh):
    fresh(b)
    return (b.world_point((-0.5, 0.0, 0.5)), b.world_point((0.5, 0.0, 0.5)),
            b.world_point((0.1, 0.0, -0.6)), b.world_point((0.7, 0.0, -0.6)))


def test_in_sculpt_mode_only_the_pencil_marks(b):
    def fresh(b):
        b.reset()
        b.py(ww.SPHERE)
        ww._mode(b, "SCULPT", "SCULPT")
        b.py(PUSHED)
    # How far the surface has moved off the sphere, all vertices together.
    moved = ("import bpy\nresult = sum(abs(v.co.length - 1.5)"
             " for v in bpy.context.object.data.vertices)\n")
    _check(b, fresh, lambda b: b.py(moved), lambda p, q: abs(p - q) <= 0.02 * max(p, q, 0.01),
           _ball_places)


def test_in_texture_paint_only_the_pencil_marks(b):
    def fresh(b):
        b.reset()
        b.py(ww.SPHERE)
        ww._mode(b, "TEXTURE_PAINT", "PAINT_TEXTURE")
        b.py("bpy.ops.paint.add_texture_paint_slot(type='BASE_COLOR', slot_type='IMAGE', "
             "name='sharit_hand', color=(0.5, 0.5, 0.5, 1.0), width=256, height=256)\n")
        b.py(PUSHED)
        time.sleep(0.5)
    measure = ("result = sum(sum(abs(v - 0.5) for v in i.pixels[:]) for i in bpy.data.images"
               " if i.name.startswith('sharit_hand'))\n")
    _check(b, fresh, lambda b: b.py(measure), lambda p, q: abs(p - q) <= 0.02 * max(1.0, abs(p)),
           _ball_places)


def test_in_grease_pencils_draw_mode_only_the_pencil_marks(b):
    def where(b, fresh):
        fresh(b)
        return (b.view3d_point(0.35, 0.4), b.view3d_point(0.55, 0.45),
                b.view3d_point(0.5, 0.65), b.view3d_point(0.62, 0.68))

    def same(p, q):
        """The same strokes, in the same places, with (within a few) as many points."""
        return len(p) == len(q) and all(
            abs(x[0] - y[0]) <= 3 and all(abs(i - j) <= 4.0 for i, j in zip(x[1:], y[1:]))
            for x, y in zip(p, q))
    try:
        _check(b, gps._open, lambda b: b.py(gps.STROKES), same, where)
    finally:
        gps._close(b)


def test_in_the_node_canvas_a_hand_moves_no_node(b):
    """A native canvas: a finger drags a node as the Pencil draws a box over the other one."""
    failed = []
    for name in ("dragging as the Pencil lands", "a stroke lifted just before"):
        b.reset()
        open_node_editor(b, node.SETUP)
        time.sleep(0.8)
        b.work_with("FINGERS")
        places, view = b.py(node.PLACES), b.py(node.VIEW)
        head = node._item(b, "Node Group Output")
        h0 = (head["frame"][0] + 40.0, head["center"][1])
        frame = node._item(b, "Node Group Input")["frame"]
        stroke = _line(PENCIL, (frame[0] - 40.0, frame[1] - 40.0),
                       (frame[0] + 30.0, frame[1] + 12.0), 400, 500, pressure=0.6)
        _play(b, stroke, _hands(h0, (h0[0] + 50.0, h0[1] + 60.0))[name])
        if b.py(node.PLACES) != places:
            failed.append("%s: a node moved: %r, was %r" % (name, b.py(node.PLACES), places))
        if b.py(node.SELECTED) != ["Group Input"]:
            failed.append("%s: the Pencil's box selected %r" % (name, b.py(node.SELECTED)))
        if not node._same(b.py(node.VIEW), view):
            failed.append("%s: the view moved" % name)
        if b.py(MODE) != "PENCIL":
            failed.append("%s: still Touch mode" % name)
    assert not failed, "\n".join(failed)


def test_in_the_node_canvas_the_pencil_works_beside_a_panning_hand(b):
    """The hand rests on the empty canvas and pans or pinches it as the Pencil lands: the view stops
    there, and the Pencil's drag is a box select at once, not only with its next touch."""
    failed = []
    for name in ("one finger pans", "two fingers pinch"):
        b.reset()
        open_node_editor(b, node.SETUP)
        time.sleep(0.8)
        b.work_with("FINGERS")
        e, frame = node._empty_place(b), node._item(b, "Node Group Input")["frame"]
        if name == "one finger pans":
            hand = _line(HAND, e, (e[0] + 80.0, e[1] + 30.0), 0, 700)
        else:
            hand = (_line(HAND, e, (e[0] - 40.0, e[1]), 0, 700) +
                    _line(HAND + 1, (e[0] + 90.0, e[1]), (e[0] + 150.0, e[1]), 0, 700))
        ran = len(b.py(node.RAN))
        _play(b, _line(PENCIL, (frame[0] - 40.0, frame[1] - 40.0),
                       (frame[0] + 30.0, frame[1] + 12.0), 400, 500, pressure=0.6), hand)
        if b.py(node.RAN)[ran:] != ["NODE_OT_select_box"]:
            failed.append("%s: ran %r" % (name, b.py(node.RAN)[ran:]))
        if b.py(MODE) != "PENCIL":
            failed.append("%s: still Touch mode" % name)
    assert not failed, "\n".join(failed)


def test_an_earlier_finger_stroke_stays(b):
    """A finger's stroke lifted well before the Pencil lands is the person's own."""
    gps._open(b)
    try:
        b.work_with("FINGERS")
        b.path([b.view3d_point(0.5, 0.65), b.view3d_point(0.62, 0.68)], ms=400, settle=1.2)
        assert len(b.py(gps.STROKES)) == 1, "the finger drew nothing"
        b.pencil_path([b.view3d_point(0.35, 0.4), b.view3d_point(0.55, 0.45)], ms=400, settle=1.0)
        assert len(b.py(gps.STROKES)) == 2, "strokes: %r" % (b.py(gps.STROKES),)
        assert b.py(MODE) == "PENCIL"
    finally:
        gps._close(b)


def test_a_finger_stroke_that_ended_before_stays(b):
    """A wanted stroke that ended just before the Pencil lands (it began more than half a second
    earlier, so it is no knuckle's) stays, and so do the strokes before it."""
    gps._open(b)
    try:
        for n in (1, 2):
            b.work_with("FINGERS")
            y = 0.3 + 0.1 * n
            _play(b, _line(PENCIL, b.view3d_point(0.35, y), b.view3d_point(0.55, y + 0.02), 900,
                           400, pressure=0.6),
                  _line(HAND, b.view3d_point(0.45, y + 0.3), b.view3d_point(0.6, y + 0.31), 0, 770))
            assert len(b.py(gps.STROKES)) == 2 * n, "strokes: %r" % (b.py(gps.STROKES),)
            assert b.py(MODE) == "PENCIL"
    finally:
        gps._close(b)


# As soon as the drawing has a stroke, a step of someone else's.
OTHERS_STEP = """
import bpy
def _push():
    if not any(f.drawing.strokes for l in bpy.context.object.data.layers for f in l.frames):
        return 0.01
    with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
        bpy.ops.ed.undo_push(message="Not the hand's")
    return None
bpy.app.timers.register(_push)
"""


def test_another_step_in_between_and_nothing_is_undone(b):
    """The hand's dot, then a step that is not the hand's, then the Pencil: the count does not
    fit, so the dot stays and no step goes."""
    gps._open(b)
    try:
        b.work_with("FINGERS")
        b.py(OTHERS_STEP)
        _play(b, _line(PENCIL, b.view3d_point(0.35, 0.4), b.view3d_point(0.55, 0.45), 450, 400,
                       pressure=0.6),
              _line(HAND, b.view3d_point(0.5, 0.65), b.view3d_point(0.62, 0.68), 30, 120))
        names = s.undo_steps(b)
        assert "Not the hand's" in names, "the other step never came, or was undone: %r" % names
        assert len(b.py(gps.STROKES)) == 2, "strokes: %r" % (b.py(gps.STROKES),)
    finally:
        gps._close(b)


def test_two_contacts_of_a_hand_undo_no_earlier_stroke(b):
    """Two fingers down and up are Undo in either mode; two contacts of a hand while the Pencil
    draws are not: with strokes there to lose, each new stroke adds one and none goes. (Before
    rule 49 they undid one: found 12-25.)"""
    gps._open(b)
    try:
        for how in ("FINGERS", "PENCIL"):
            b.work_with(how)
            b.pencil_path([b.view3d_point(0.3, 0.35), b.view3d_point(0.5, 0.36)], ms=300,
                          settle=0.8)
            b.work_with(how)
            had = len(b.py(gps.STROKES))
            h = b.view3d_point(0.6, 0.7)
            h2 = (h[0] + 60.0, h[1] + 10.0)
            for lands in (400, 500, 850):
                _play(b, _line(PENCIL, b.view3d_point(0.3, 0.5), b.view3d_point(0.5, 0.52), 400,
                               500, pressure=0.6),
                      _line(HAND, h, h, lands, 70) + _line(HAND2, h2, h2, lands, 70))
                had += 1
                got = len(b.py(gps.STROKES))
                assert got == had, "%s, contacts at %d ms: %d strokes, not %d" % (
                    how, lands, got, had)
                b.work_with(how)
    finally:
        gps._close(b)


def test_a_resting_hand_marks_nothing_between_two_strokes(b):
    """One hand down through two strokes and the time between them: two strokes, and the finger
    that lands after it all still works (turns the view, in Pencil mode)."""
    gps._open(b)
    try:
        b.work_with("FINGERS")
        h = b.view3d_point(0.6, 0.7)
        first = _line(PENCIL, b.view3d_point(0.3, 0.4), b.view3d_point(0.45, 0.42), 200, 300,
                      pressure=0.6)
        second = _line(PENCIL, b.view3d_point(0.3, 0.55), b.view3d_point(0.45, 0.57), 1000, 300,
                       pressure=0.6)
        hand = (_line(HAND, h, h, 0, 600, lift=False) +
                _line(HAND, h, (h[0] + 40.0, h[1]), 620, 200, lift=False)[1:] +
                _up(HAND, (h[0] + 40.0, h[1]), 1600))
        _play(b, first + second, hand)
        assert len(b.py(gps.STROKES)) == 2, "strokes: %r" % (b.py(gps.STROKES),)
    finally:
        gps._close(b)
    b.reset()
    table._sculpt(b)
    b.work_with("PENCIL")
    p = b.view3d_point(0.5, 0.5)
    _play(b, _line(PENCIL, p, (p[0] + 60.0, p[1]), 200, 300, pressure=0.6),
          _line(HAND, (p[0], p[1] + 150.0), (p[0], p[1] + 150.0), 0, 700))
    table._drag_orbits(b)


def test_the_pencil_on_a_button_switches_nothing(b):
    b.work_with("FINGERS")
    try:
        # (A press goes by what the button shows, which follows a script's change a moment later.)
        button._shows(b, True, "Touch mode")
        b.pencil_tap(b.one(ident="main.bar.work_with"), settle=0.6)
        assert b.py(MODE) == "PENCIL", "the mode button itself"
        b.pencil_tap(b.one(ident="main.bar.work_with"), settle=0.6)
        assert b.py(MODE) == "FINGERS", "the Pencil on the mode button did not go back"
        prefs = b.find(text="Preferences", cls="SKButton")
        assert prefs, "no Preferences button"
        b.pencil_tap(prefs[0], settle=0.8)
        assert b.py(MODE) == "FINGERS", "the Pencil on a button switched the mode"
        prefs_steps.close_native(b)
    finally:
        b.reset()
        b.py(button.PUT_BACK)


def test_the_button_follows_and_a_tip_says_so(b):
    b.work_with("FINGERS")
    table._sculpt(b)
    button._shows(b, True, "Touch mode")
    p = b.view3d_point(0.5, 0.5)
    b.pencil_path([p, (p[0] + 80.0, p[1])], ms=300, settle=0.2)
    assert b.find(text="Pencil mode", shown=False), "no tip"
    button._shows(b, False, "the Pencil drew")
    b.picture("pencil_mode_began")
    b.wait_until(lambda: not b.find(text="Pencil mode"), timeout=5.0, what="the tip goes by itself")


def test_with_the_switch_off_all_is_as_before(b):
    """Touch mode stays, and a finger's stroke before the Pencil's is kept."""
    assert b.py("result = %s.bl_rna.properties['use_pencil_mode_switch'].default" % INPUTS) is True
    gps._open(b)
    try:
        b.work_with("FINGERS")
        b.py(SWITCH % False)
        stroke = _line(PENCIL, b.view3d_point(0.35, 0.4), b.view3d_point(0.55, 0.45), 400, 500,
                       pressure=0.6)
        _play(b, stroke, _line(HAND, b.view3d_point(0.5, 0.65), b.view3d_point(0.62, 0.68), 50, 200))
        assert b.py(MODE) == "FINGERS", "the mode switched"
        assert len(b.py(gps.STROKES)) == 2, "strokes: %r" % (b.py(gps.STROKES),)
    finally:
        b.py(SWITCH % True)
        gps._close(b)


def test_each_turned_away_touch_has_a_line_in_the_log(b):
    """When, why, how large the contact was; nothing of what was drawn or named. The log stays
    under 200 KB: its oldest lines go."""
    path = os.path.join(b.docs, "hand_touches.txt")
    kept = open(path).read() if os.path.exists(path) else ""
    line = "00-00 00:00:00.000 resting radius 1.0 landed +0.00 s lasted %d.00 s\n"
    try:
        with open(path, "w") as f:
            f.write("".join(line % n for n in range(3500)))
        _a_line_for_each_touch(b, path)
        text = open(path).read()
        assert 90 * 1024 < len(text) < 110 * 1024, len(text)
        lasted = [int(w.split()[-2].split(".")[0]) for w in text.splitlines() if w.startswith("00-00")]
        assert lasted == list(range(lasted[0], 3500)), (lasted[0], lasted[-1], len(lasted))
        _a_line_for_each_touch(b, path)
        assert open(path).read().startswith(text), "written anew though it was small"
    finally:
        with open(path, "w") as f:
            f.write(kept)


def _a_line_for_each_touch(b, path):
    table._sculpt(b)
    b.work_with("FINGERS")
    p = b.view3d_point(0.5, 0.5)
    q = (p[0], p[1] + 150.0)
    _play(b, _line(PENCIL, p, (p[0] + 80.0, p[1]), 400, 400, pressure=0.6),
          _line(HAND, q, q, 200, 70) + _line(HAND2, q, q, 500, 100))
    time.sleep(0.5)  # (Written off the main thread, after the stroke.)
    lines = [w for w in open(path).read().splitlines() if not w.startswith("00-00 ")][-2:]
    assert [w.split()[2] for w in lines] == ["taken_back", "refused"], lines
    for w in lines:
        words = w.split()
        assert words[3] == "radius" and float(words[4]) >= 0.0 and len(words) == 11, w
