# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- UX rule 43 (sculpt, 12-24). The user, of Touch mode: "Can you make orbit 3-finger drag?
Right now 3-finger drag kind of zooms ... I can already zoom with 2-finger pinch".

Working with fingers, three fingers that land together and move turn the 3D view, exactly as one
finger does in Pencil mode. Three fingers never zoom, in either mode; a third finger landing during
a pinch or a two-finger pan changes nothing; three fingers down and up are still Redo; over a flat
editor, in Pencil mode and with the setting off they do nothing; a stroke is not turned into an
orbit. The table's rows have their tests in `test_input_table.py`."""

import time

import prefs_steps as prefs
import test_canvas_touches as canvas
import test_canvas_touches_anim as anim
import test_canvas_touches_node as node
import test_canvas_touches_seq as seq
import test_input_table as table
from test_geometry_nodes import open_node_editor

SPREAD = 60.0


def _three(b, start, by, spread_to=SPREAD, land=(0, 0, 0), ms=500):
    """Three fingers side by side from `start`, moved `by`, their spread going to `spread_to`;
    `land`: when each lands."""
    samples = []
    for i in range(3):
        p0 = (start[0] + (i - 1) * SPREAD, start[1])
        p1 = (start[0] + by[0] + (i - 1) * spread_to, start[1] + by[1])
        samples += b._line(p0, p1, ms, land[i], i + 1, 0)
        samples.append((ms + 120, i + 1, "e", p1[0], p1[1]))
    b.touch(sorted(samples, key=lambda s: s[0]))
    time.sleep(0.5)


def _far(p, q):
    return max(abs(x - y) for x, y in zip(p, q))


def _set(b, on):
    b.py("import bpy\nbpy.context.preferences.inputs.use_three_finger_orbit = %r" % on, window=False)


def _set_default(b):
    """On, as it is by default. (An app from before the setting has none: these tests then fail by
    what the fingers do.)"""
    b.py("import bpy\ninputs = bpy.context.preferences.inputs\n"
         "if hasattr(inputs, 'use_three_finger_orbit'):\n"
         "    inputs.use_three_finger_orbit = True", window=False)


def _still(b, before, what, keys=("rotation", "distance", "location")):
    after = b.view3d()
    for key in keys:
        p, q = before[key], after[key]
        moved = abs(p - q) if key == "distance" else _far(p, q)
        assert moved < 1e-3, "%s: the view's %s changed: %r, %r" % (what, key, p, q)


def _start(b, how="FINGERS"):
    b.work_with(how)
    _set_default(b)
    return table._free_point(b)


def test_three_fingers_turn_the_view_as_one_finger_does_in_pencil_mode(b):
    p = _start(b, "PENCIL")
    home = b.view3d()
    b.drag((p[0], p[1]), (p[0] + 120.0, p[1] - 50.0), ms=500)
    time.sleep(0.5)
    one = b.view3d()
    assert _far(home["rotation"], one["rotation"]) > 0.05, "one finger does not turn it"
    b.reset()
    p = _start(b)
    home = b.view3d()
    _three(b, p, (120.0, -50.0))
    three = b.view3d()
    _still(b, home, "three fingers", keys=("distance",))
    # (Within a point or two of travel: where UIKit knows each drag is not quite the same.)
    assert _far(one["rotation"], three["rotation"]) < 0.02, (one["rotation"], three["rotation"])


def test_three_fingers_that_spread_as_they_move_do_not_zoom(b):
    p = _start(b)
    home = b.view3d()
    _three(b, p, (100.0, 0.0), spread_to=SPREAD * 1.6)
    assert _far(home["rotation"], b.view3d()["rotation"]) > 0.05, "the view did not turn"
    _still(b, home, "three fingers spreading", keys=("distance",))


# When each of the three lands, as real fingers do, and how their spread ends: the first two have
# begun a pinch or a pan by the time the third is down. (Before rule 43, 0.6 to 1.9 times the zoom.)
LANDINGS = [(land, to) for land in ((0, 16, 32), (0, 30, 60), (60, 0, 30)) for to in (96.0, 30.0)]


def test_three_fingers_that_land_one_after_another_turn_and_do_not_zoom_or_pan(b):
    wrong = []
    for land, to in LANDINGS:
        b.reset()
        p = _start(b)
        home = b.view3d()
        _three(b, p, (120.0, -20.0), spread_to=to, land=land)
        now = b.view3d()
        zoom = now["distance"] / home["distance"]
        turn, pan = _far(home["rotation"], now["rotation"]), _far(home["location"], now["location"])
        print("LANDED", land, "spread to", to, "zoom %.3f turn %.3f pan %.3f" % (zoom, turn, pan))
        if turn < 0.3 or abs(zoom - 1.0) > 0.01 or pan > 0.05:
            wrong.append((land, to, round(zoom, 3), round(turn, 3), round(pan, 3)))
    assert not wrong, "(landing, spread, zoom, turn, pan): %r" % wrong


def test_in_pencil_mode_three_fingers_that_land_one_after_another_do_nothing(b):
    wrong = []
    for land, to in LANDINGS:
        b.reset()
        p = _start(b, "PENCIL")
        home = b.view3d()
        _three(b, p, (120.0, -20.0), spread_to=to, land=land)
        now = b.view3d()
        zoom = now["distance"] / home["distance"]
        turn, pan = _far(home["rotation"], now["rotation"]), _far(home["location"], now["location"])
        print("LANDED", land, "spread to", to, "zoom %.3f turn %.3f pan %.3f" % (zoom, turn, pan))
        if turn > 1e-3 or abs(zoom - 1.0) > 0.01 or pan > 0.05:
            wrong.append((land, to, round(zoom, 3), round(turn, 3), round(pan, 3)))
    assert not wrong, "(landing, spread, zoom, turn, pan): %r" % wrong


def test_in_pencil_mode_three_fingers_do_nothing(b):
    p = _start(b, "PENCIL")
    home = b.view3d()
    _three(b, p, (100.0, 0.0), spread_to=SPREAD * 1.6)
    _still(b, home, "Pencil mode")


def test_turned_off_three_fingers_do_nothing(b):
    p = _start(b)
    _set(b, False)
    try:
        home = b.view3d()
        _three(b, p, (100.0, 0.0), spread_to=SPREAD * 1.6)
        _still(b, home, "turned off")
    finally:
        _set(b, True)


def test_the_switch_in_preferences_turns_it_off(b):
    """Preferences > Input > Touch, by a finger's tap."""
    p = _start(b)
    b.py("bpy.context.preferences.active_section = 'INPUT'")
    get = "result = bpy.context.preferences.inputs.use_three_finger_orbit"
    try:
        assert b.py(get) is True, "not on by default"
        prefs.open_native(b)
        try:
            detail = b.first(cls="SKScrollView", inside=b.one(ident=prefs.DETAIL))
            b.tap(b.scroll_to(detail, text="Three-Finger Orbit", cls="SKSwitch"), settle=0.6)
            b.picture("three_finger_orbit_row")
        finally:
            prefs.close_native(b)
        b.wait_until(lambda: b.py(get) is False, what="the switch turned it off")
        home = b.view3d()
        _three(b, p, (100.0, 0.0))
        _still(b, home, "turned off in Preferences")
    finally:
        _set_default(b)
        b.py("bpy.context.preferences.active_section = 'INTERFACE'")


def test_two_fingers_still_pinch_and_pan(b):
    p = _start(b)
    home = b.view3d()
    b.pinch(p, 80, 200)
    pinched = b.view3d()
    assert pinched["distance"] < home["distance"] * 0.8, "two fingers do not zoom"
    assert _far(home["rotation"], pinched["rotation"]) < 1e-3, "a pinch turned the view"
    b.two_finger_drag(p, (p[0] + 100.0, p[1]))
    panned = b.view3d()
    assert _far(pinched["location"], panned["location"]) > 0.01, "two fingers do not pan"
    assert _far(home["rotation"], panned["rotation"]) < 1e-3, "a two-finger pan turned the view"


def _pinch_with(b, p, third):
    """A pinch from 80 to 240 points; `third`: another finger lands half way and follows."""
    a = b._line((p[0] - 40.0, p[1]), (p[0] - 120.0, p[1]), 800, 0, 1, 0)
    c = b._line((p[0] + 40.0, p[1]), (p[0] + 120.0, p[1]), 800, 0, 2, 0)
    samples = a + c + [(900, 1, "e", p[0] - 120.0, p[1]), (900, 2, "e", p[0] + 120.0, p[1])]
    if third:
        q = (p[0], p[1] + 60.0)
        samples += b._line(q, (q[0] + 30.0, q[1] + 30.0), 380, 400, 3, 0)
        samples.append((900, 3, "e", q[0] + 30.0, q[1] + 30.0))
    b.touch(sorted(samples, key=lambda s: s[0]))
    time.sleep(0.5)
    return b.view3d()


def test_a_third_finger_during_a_pinch_changes_nothing(b):
    p = _start(b)
    home = b.view3d()
    two = _pinch_with(b, p, False)
    assert two["distance"] < home["distance"] * 0.7, "two fingers do not zoom"
    b.reset()
    three = _pinch_with(b, _start(b), True)
    assert _far(home["rotation"], three["rotation"]) < 1e-3, "the third finger turned the view"
    ratio = three["distance"] / two["distance"]
    assert 0.9 < ratio < 1.1, "with a third finger the pinch came to %.2f of itself" % ratio


def test_a_third_finger_during_a_two_finger_pan_does_not_turn_the_view(b):
    p = _start(b)
    home = b.view3d()
    samples = []
    for i, x in enumerate((-35.0, 35.0)):
        samples += b._line((p[0] + x, p[1]), (p[0] + x + 120.0, p[1]), 800, 0, i + 1, 0)
        samples.append((900, i + 1, "e", p[0] + x + 120.0, p[1]))
    samples += b._line((p[0] + 60.0, p[1] + 60.0), (p[0] + 120.0, p[1] + 60.0), 380, 400, 3, 0)
    samples.append((900, 3, "e", p[0] + 120.0, p[1] + 60.0))
    b.touch(sorted(samples, key=lambda s: s[0]))
    time.sleep(0.5)
    assert _far(home["location"], b.view3d()["location"]) > 0.01, "the pan stopped"
    _still(b, home, "a third finger in a pan", keys=("rotation",))


def test_a_three_finger_tap_is_still_redo(b):
    p = _start(b)
    b.py("import bpy\nbpy.context.object.location.x = 2.0\n"
         "bpy.ops.ed.undo_push(message='Moved')\nbpy.ops.ed.undo()")
    x = "result = round(bpy.context.object.location.x, 3)"
    b.wait_until(lambda: b.py(x) == 0.0, what="the move undone")
    home = b.view3d()
    table._finger_taps(b, 3, p)
    b.wait_until(lambda: b.py(x) == 2.0, what="the move redone by a three-finger tap")
    _still(b, home, "a three-finger tap")


def test_over_the_node_editor_three_fingers_do_nothing(b):
    b.work_with("FINGERS")
    _set_default(b)
    open_node_editor(b, node.SETUP)
    time.sleep(0.8)
    view, places = b.py(node.VIEW), b.py(node.PLACES)
    _three(b, node._empty_place(b), (100.0, 30.0), spread_to=SPREAD * 1.6)
    assert node._same(b.py(node.VIEW), view), "the node editor's view moved or zoomed"
    assert b.py(node.PLACES) == places, "a node moved"


def test_over_the_node_editor_three_that_land_one_after_another_do_nothing(b):
    b.work_with("FINGERS")
    _set_default(b)
    open_node_editor(b, node.SETUP)
    time.sleep(0.8)
    wrong = []
    for land, to in LANDINGS:
        view, places = b.py(node.VIEW), b.py(node.PLACES)
        _three(b, node._empty_place(b), (100.0, 30.0), spread_to=to, land=land)
        now = b.py(node.VIEW)
        print("LANDED over nodes", land, "spread to", to, view, now)
        if not node._same(now, view, by=2.0) or b.py(node.PLACES) != places:
            wrong.append((land, to, view, now))
    assert not wrong, "(landing, spread, before, after): %r" % wrong


# The largest editor of a kind, and its main region.
WINDOW_OF = ("a = max([a for a in bpy.context.screen.areas if a.ui_type == %r],"
             " key=lambda a: a.width * a.height)\n"
             "r = [r for r in a.regions if r.type == 'WINDOW'][0]\n")


def _nothing_over(b, where, content):
    """Three fingers that land one after another in the middle of the region `where` finds: its
    view stays (to 0.5 percent of what it shows), and so does `content`. Two fingers move it."""
    view = where + ("result = list(r.view2d.region_to_view(0.0, 0.0))"
                                  " + list(r.view2d.region_to_view(r.width, r.height))")
    x, y = b.py(where + "result = [r.x + r.width * 0.45, r.y + r.height * 0.4]")
    p = b.region_point(x, y)
    was, wrong = b.py(content), []

    def moved(v, now):
        return max(abs(now[i] - v[i]) / max(abs(v[i % 2 + 2] - v[i % 2]), 1e-6) for i in range(4))

    v = b.py(view)
    b.two_finger_drag(p, (p[0] + 60.0, p[1]), settle=0.6)
    assert moved(v, b.py(view)) > 0.02, "two fingers did not move this view: the place is wrong"
    for land, to in LANDINGS:
        v = b.py(view)
        _three(b, p, (100.0, 30.0), spread_to=to, land=land)
        by = moved(v, b.py(view))
        print("LANDED", land, "spread to", to, "moved by %.4f" % by)
        if by > 0.005:
            wrong.append((land, to, round(by, 4)))
    assert b.py(content) == was, "the fingers changed the content"
    assert not wrong, "(landing, spread, part of the view it moved): %r" % wrong


def test_over_the_uv_editor_three_that_land_one_after_another_do_nothing(b):
    b.work_with("FINGERS")
    canvas._uv_editor(b)
    _nothing_over(b, WINDOW_OF % "UV", canvas.UVS)


def test_over_the_image_editor_three_that_land_one_after_another_do_nothing(b):
    b.work_with("FINGERS")
    canvas._paint_canvas(b)
    _nothing_over(b, WINDOW_OF % "IMAGE_EDITOR", canvas.PIXELS)


def test_over_the_timeline_three_that_land_one_after_another_do_nothing(b):
    b.work_with("FINGERS")
    anim._editor(b, "TIMELINE", "action.view_all")
    _nothing_over(b, WINDOW_OF % "TIMELINE", anim.KEYS)


def test_over_the_sequencer_three_that_land_one_after_another_do_nothing(b):
    b.work_with("FINGERS")
    seq._video_editing(b)
    _nothing_over(b, seq.AREA % seq.TIMELINE, seq.START)


def test_two_more_fingers_do_not_turn_a_stroke_into_an_orbit(b):
    _start(b)
    table._sculpt(b)
    home = b.view3d()
    p = b.view3d_point(0.45, 0.5)
    samples = b._line(p, (p[0] + 120.0, p[1]), 900, 0, 1, 0) + [(1000, 1, "e", p[0] + 120.0, p[1])]
    for i, x in enumerate((60.0, 120.0)):
        q = (p[0] + x, p[1] + 80.0)
        samples += b._line(q, (q[0] + 80.0, q[1]), 400, 450, i + 2, 0)
        samples.append((1000, i + 2, "e", q[0] + 80.0, q[1]))
    b.touch(sorted(samples, key=lambda s: s[0]))
    time.sleep(0.6)
    _still(b, home, "two fingers joining a stroke", keys=("rotation",))
    assert not b.py("result = [o.bl_idname for o in bpy.context.window.modal_operators "
                    "if 'brush_stroke' in o.bl_idname]"), "the stroke is still running"
