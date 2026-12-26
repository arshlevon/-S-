# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-24, rule 38) The pie turns from one palette to the next.

The user: "I want the swipe to feel nice when going from one pie to the next, it kind of switches
before any animation plays right now." Under the finger the ring of discs follows a little; at the
step the old discs go on that way and fade while the new ones come in from the other side on a
spring. The new ones take touches at once. Reduce Motion: a cross-fade, nothing moves.

The app's `sharit_pie_trace_request` reads the rings as drawn, frame by frame. How it feels is the
hand test's."""

import json
import os
import time

import test_pie as tp
import test_pie_centre_swipe as sw

FOLLOW_MOST, TRAVEL = 14.0, 36.0  # (`k_pie_follow_most`, `k_pie_turn_travel`.)


def _ask(b, *lines):
    token = b._token()
    out = os.path.join(b.run, "sharit_pie_trace.json")
    b._remove(out)
    b._write(os.path.join(b.docs, "sharit_pie_trace_request"),
             "\n".join(("id " + token,) + lines) + "\n")
    b._wait_file(out, 10.0, "the pie's trace")
    with open(out) as f:
        got = json.load(f)
    assert got["token"] == token, got["token"]
    return got["frames"]


def _reduce_motion(b, on):
    b.py("import ctypes\n"
         "ctypes.c_int.in_dll(ctypes.CDLL(None), 'SHARIT_pie_reduce_motion').value = %d\n" % on)


def _traced(b, legs, pencil=False):
    """The frames of one gesture on the centre, each (ms, the shown ring, the leaving rings)."""
    _ask(b, "arm 4.0")
    sw._gesture(b, legs, pencil)
    time.sleep(0.8)
    return [(ms, [r for r in rings if not r[0]][0], [r for r in rings if r[0]])
            for ms, rings in _ask(b, "result")]


def _discs(b):
    """The discs shown, by name and place, as a person sees them."""
    return sorted((n, round(v.center[0]), round(v.center[1])) for n, v in tp._elements(b))


def _step_at(frames):
    at = [i for i, f in enumerate(frames) if f[2]]
    assert at, "no palette ever left: %r" % frames[-3:]
    return at[0]


def _open(b):
    """The pie open, with Reduce Motion off whatever the Mac is set to."""
    _reduce_motion(b, 0)
    return sw._open(b)


def _turns(b, legs, side, pencil=False):
    where = _open(b)
    try:
        frames = _traced(b, legs(sw._step(b)[1]), pencil)
        i = _step_at(frames)
        t0 = frames[i][0]
        turn = [(ms - t0, new, old) for ms, new, old in frames[i:]]
        early = [f for f in turn if f[0] <= 120]
        assert len(early) >= 3, "too few frames to judge: %r" % turn[:4]
        # Both show at once: the old still there and fading, the new not yet at rest.
        both = [f for f in early if f[2] and f[2][0][3] < 0.98 and abs(f[1][1]) > 1.0]
        assert both, "no moment with the old fading and the new on its way: %r" % early
        assert early[0][1][1] * side < -TRAVEL * 0.4, (
            "the new ring does not come from the other side: %r" % early[0][1])
        assert early[0][1][2] < 0.95, "the new ring starts at full size: %r" % early[0][1]
        went = [f[2][0][1] * side for f in turn if f[2]]
        assert went == sorted(went) or max(went) > 10.0, "the old ring's way: %r" % went
        assert max(went) > 10.0, "the old ring does not go on: %r" % went
        # No moment with an empty ring.
        for ms, new, old in turn:
            shown = max([new[3]] + [r[3] for r in old])
            assert shown > 0.25, "at %d ms hardly anything shows: %r" % (ms, (new, old))
        # At rest by 600 ms.
        late = [f for f in turn if f[0] >= 600]
        assert late, "the trace ended at %r ms" % turn[-1][0]
        for ms, new, old in late:
            assert not old and abs(new[1]) < 0.5 and abs(new[2] - 1.0) < 0.01 and new[3] > 0.99, (
                "not at rest at %d ms: %r %r" % (ms, new, old))
        _as_opened(b, where)
    finally:
        sw._close(b, where)


def _as_opened(b, where):
    """The discs stand as in a pie opened on that palette."""
    name, turned = sw._name(b), _discs(b)
    sw._close(b, where)
    tp._open_by_squeeze(b, where)
    time.sleep(0.6)
    assert sw._name(b) == name, (sw._name(b), name)
    assert _discs(b) == turned, "turned %r, opened %r" % (turned, _discs(b))


def test_a_swipe_right_turns_the_ring_to_the_right(b):
    _turns(b, lambda step: [(step * 1.5, 250, 0)], 1)


def test_a_swipe_left_turns_the_ring_to_the_left(b):
    _turns(b, lambda step: [(-step * 1.5, 250, 0)], -1)


def test_a_pencils_flick_turns_the_ring_too(b):
    _turns(b, lambda step: [(30, 60, 0)], 1, pencil=True)


def test_a_drag_short_of_the_step_moves_the_ring_and_it_comes_back(b):
    where = _open(b)
    try:
        before, name = _discs(b), sw._name(b)
        frames = _traced(b, [(36, 600, 400)])
        far = max(f[1][1] for f in frames)
        assert 4.0 < far <= FOLLOW_MOST + 0.5, "the ring went %.1f pt" % far
        assert min(f[1][3] for f in frames) < 0.95, "the discs did not thin"
        assert not any(f[2] for f in frames), "a palette left"
        assert abs(frames[-1][1][1]) < 0.5 and frames[-1][1][3] > 0.99, frames[-1]
        assert (sw._name(b), _discs(b)) == (name, before)
    finally:
        sw._close(b, where)


def test_a_tap_on_a_new_disc_just_after_the_step_picks_the_new_palettes(b):
    """60 ms after a flick's lift, while the turn runs, a tap where a new disc will stand picks
    that disc's brush, not the old palette's."""
    where = _open(b)
    try:
        names = sw._palettes(b)
        old = {v.center: n for n, v in tp._elements(b)}
        b.tap(tp._centre(b))
        b.wait_until(lambda: sw._name(b) == names[1], what="the next palette")
        time.sleep(0.6)
        brushes = b.py("result = [a.name for a in bpy.data.brushes]")
        # (One with nothing behind it: a finger's tap on another opens its fan, rule 45.)
        new = [(n, v.center) for n, v in tp._elements(b)
               if n and n != "Add" and n not in old.values() and
               not b.find(ident="pie.more", inside=v)]
        assert new, "the next palette has no such disc of its own: %r" % tp._elements(b)
        name, at = new[0]
        for _ in range(len(names) - 1):
            now = sw._name(b)
            b.tap(tp._centre(b))
            b.wait_until(lambda: sw._name(b) != now, what="the palettes round")
        time.sleep(0.6)
        assert sw._name(b) == names[0]
        cx, cy = tp._centre(b).center
        s = [(0, 1, "b", cx, cy), (16, 1, "m", cx + 10, cy), (32, 1, "m", cx + 20, cy),
             (48, 1, "m", cx + 30, cy), (60, 1, "e", cx + 30, cy),
             (120, 2, "b") + tuple(at), (160, 2, "e") + tuple(at)]
        b.touch(s, timeout=15.0)
        b.wait_gone(cls=tp.PIE)
        b.wait_until(lambda: b.py(tp.BRUSH) == name, timeout=5.0,
                     what="%r picked (the brush is %r; brushes %r)" % (
                         name, b.py(tp.BRUSH), brushes))
    finally:
        sw._close(b, where)


def test_two_fast_flicks_leave_one_palettes_discs(b):
    where = _open(b)
    try:
        names = sw._palettes(b)
        time.sleep(0.6)
        cx, cy = tp._centre(b).center
        s = []
        for k in range(2):
            t = k * 130  # (The second lands in the first's turn.)
            s += [(t, k + 1, "b", cx, cy), (t + 16, k + 1, "m", cx + 10, cy),
                  (t + 32, k + 1, "m", cx + 20, cy), (t + 48, k + 1, "m", cx + 30, cy),
                  (t + 60, k + 1, "e", cx + 30, cy)]
        _ask(b, "arm 3.0")
        b.touch(s, timeout=15.0)
        time.sleep(0.8)
        frames = _ask(b, "result")
        assert max(len(f[1]) for f in frames) >= 3, "the second did not come during the first"
        assert sw._name(b) == names[2 % len(names)], (sw._name(b), names)
        assert len(frames[-1][1]) == 1, "rings left over: %r" % frames[-1]
        _as_opened(b, where)
    finally:
        sw._close(b, where)


def test_with_reduce_motion_the_palettes_cross_fade_and_nothing_moves(b):
    where = sw._open(b)
    _reduce_motion(b, 1)
    try:
        frames = _traced(b, [(sw._step(b)[1] * 1.5, 250, 0)])
        i = _step_at(frames)
        for ms, new, old in frames:
            for ring in [new] + old:
                assert abs(ring[1]) < 0.1 and abs(ring[2] - 1.0) < 0.001, "moved: %r" % ring
        assert any(f[2] and 0.02 < f[2][0][3] < 0.98 for f in frames[i:]), "no cross-fade"
        assert not frames[-1][2] and frames[-1][1][3] > 0.99, frames[-1]
    finally:
        _reduce_motion(b, 0)
        sw._close(b, where)
