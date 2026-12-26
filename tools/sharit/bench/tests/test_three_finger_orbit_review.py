# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-24, A69; UX rule 43) What interface's review of the three-finger orbit found: a
finger lifted and set down again makes no jump; the three may lift one by one; a camera's view
stays the camera's; the switch is offered only where fingers work, in the Touch style; and a finger
that rests beside a pinch opens no menu. And (A76) the two that land beside a resting finger pinch,
each time, as two alone do."""

import time

import test_canvas_touches_node as node
import test_dock_pane_heights as heights
import test_mouse_middle_and_menus as menus
import test_resize_reach_lets_holds_through as holds
import test_three_finger_orbit as orbit
from test_geometry_nodes import open_node_editor


def _pinch_beside_a_resting_finger(b, rest, p, to=170.0, rests=900):
    """One finger rests at `rest` for `rests` ms; 0.3 s after it two land around `p` and spread to
    `to` points."""
    s = [(t, 1, "m" if t else "b", rest[0], rest[1]) for t in range(0, rests, 16)]
    for i, side in ((2, -1.0), (3, 1.0)):
        s += b._line((p[0] + side * 30.0, p[1]), (p[0] + side * to / 2.0, p[1]), 300, 300, i, 0)
        s.append((720, i, "e", p[0] + side * to / 2.0, p[1]))
    s.append((rests, 1, "e", rest[0], rest[1]))
    b.touch(sorted(s, key=lambda v: v[0]))
    time.sleep(0.5)


def _pinches(b, how):
    p = orbit._start(b, how)
    home = b.view3d()
    _pinch_beside_a_resting_finger(b, (p[0] - 40.0, p[1] + 170.0), p)
    now = b.view3d()
    zoom, turn = now["distance"] / home["distance"], orbit._far(home["rotation"], now["rotation"])
    print("PINCH", how, "zoom %.3f turn %.3f" % (zoom, turn))
    assert turn < 1e-3, "the pinch turned the view by %.3f" % turn
    assert zoom < 0.9, "the pinch did not zoom: %.3f times the distance" % zoom


def test_a_pinch_beside_a_resting_finger_zooms(b):
    _pinches(b, "FINGERS")


def test_in_pencil_mode_a_pinch_beside_a_resting_finger_zooms(b):
    _pinches(b, "PENCIL")


def _five(b, how, pinch):
    """The same pinch five times from the same view: what each made of the view's distance."""
    p = orbit._start(b, how)
    zooms = []
    for _ in range(5):
        home = b.view3d()
        pinch(p)
        now = b.view3d()
        zooms.append(now["distance"] / home["distance"])
        assert orbit._far(home["rotation"], now["rotation"]) < 1e-3, "a pinch turned the view"
        b.py(b._VIEW3D + "_v.view_distance = %r\nresult = None" % home["distance"])
        time.sleep(0.2)
    print("FIVE", how, " ".join("%.3f" % z for z in zooms))
    return zooms


def test_five_pinches_in_a_row_all_zoom(b):
    zooms = _five(b, "FINGERS", lambda p: b.pinch(p, 60.0, 170.0))
    assert all(abs(z - 60.0 / 170.0) < 0.02 for z in zooms), zooms


def test_five_pinches_beside_a_resting_finger_all_zoom(b):
    for how in ("FINGERS", "PENCIL"):
        zooms = _five(b, how, lambda p: _pinch_beside_a_resting_finger(
            b, (p[0] - 40.0, p[1] + 170.0), p))
        assert all(abs(z - 60.0 / 170.0) < 0.02 for z in zooms), (how, zooms)
        # (And two fingers alone afterward.)
        zooms = _five(b, how, lambda p: b.pinch(p, 60.0, 170.0))
        assert all(abs(z - 60.0 / 170.0) < 0.02 for z in zooms), (how, "alone after", zooms)


def test_a_resting_finger_that_lifts_during_the_pinch_makes_no_jump(b):
    p = orbit._start(b, "FINGERS")
    home = b.view3d()
    _pinch_beside_a_resting_finger(b, (p[0] - 40.0, p[1] + 170.0), p, rests=450)
    now = b.view3d()
    zoom = now["distance"] / home["distance"]
    moved = orbit._far(home["location"], now["location"])
    turn = orbit._far(home["rotation"], now["rotation"])
    print("LIFTS zoom %.3f moved %.4f turn %.3f" % (zoom, moved, turn))
    assert abs(zoom - 60.0 / 170.0) < 0.02, "zoomed %.3f, not %.3f" % (zoom, 60.0 / 170.0)
    assert moved < 1e-3 and turn < 1e-3, "the view moved %.4f, turned %.3f" % (moved, turn)


def test_a_finger_resting_beside_a_pinch_opens_no_menu(b):
    """Alone, a finger held there opens the context menu (after 0.45 s); with two others pinching
    from 0.3 s on it does not, neither then nor as they lift; nor does the view turn."""
    p = orbit._start(b, "FINGERS")
    rest = (p[0] - 40.0, p[1] + 170.0)
    b.long_press(rest, ms=900, settle=0.8)
    alone = menus._menu_rows(b)
    menus.mc._close_menus(b)
    assert alone, "a finger held there alone opened no menu"
    home = b.view3d()
    _pinch_beside_a_resting_finger(b, rest, p)
    time.sleep(0.5)
    now = b.view3d()
    beside = menus._menu_rows(b)
    menus.mc._close_menus(b)
    turn = orbit._far(home["rotation"], now["rotation"])
    print("HOLD alone %d rows, beside a pinch %d; zoom %.3f turn %.3f" % (
        len(alone), len(beside), now["distance"] / home["distance"], turn))
    assert turn < 1e-3, "the pinch turned the view by %.3f" % turn
    assert not beside, "the resting finger opened its menu during the pinch: %r" % beside[:3]


def _dock(b):
    return b.dock_edge()["width"], heights._handles(b)[0].above


def test_two_pinch_beside_a_finger_that_rests_on_the_docks_gap_or_edge(b):
    """The panes stay as they are, the view does not turn, and no menu opens."""
    try:
        e = holds._outliner(b)
        gap = heights._handles(b)[0]
        p = b.view3d_point(0.4, 0.55)
        for name, rest in (("gap", (heights._middle(b), gap.y)),
                           ("edge", (e["x"] - 3.0, e["top"] + (e["bottom"] - e["top"]) * 0.7))):
            home, dock = b.view3d(), _dock(b)
            _pinch_beside_a_resting_finger(b, rest, p)
            now = b.view3d()
            print("DOCK rests on the %s: zoom %.3f, panes %r to %r" % (
                name, now["distance"] / home["distance"], dock, _dock(b)))
            assert _dock(b) == dock, "the pinch moved the panes (%s)" % name
            assert orbit._far(home["rotation"], now["rotation"]) < 1e-3, "it turned the view"
            assert not menus._menu_rows(b), "a menu opened (%s)" % name
    finally:
        holds._end(b)


def test_two_that_pinch_during_a_resize_do_not_disturb_it(b):
    try:
        holds._outliner(b)
        gap, p, home = heights._handles(b)[0], b.view3d_point(0.4, 0.55), b.view3d()
        x = heights._middle(b)
        s = [(t, 1, "m" if t else "b", x, gap.y + min(60.0, t / 5.0)) for t in range(0, 900, 16)]
        s.append((900, 1, "e", x, gap.y + 60.0))
        for i, side in ((2, -1.0), (3, 1.0)):
            s += b._line((p[0] + side * 30.0, p[1]), (p[0] + side * 85.0, p[1]), 300, 400, i, 0)
            s.append((760, i, "e", p[0] + side * 85.0, p[1]))
        b.touch(sorted(s, key=lambda v: v[0]))
        time.sleep(0.8)
        moved, now = heights._handles(b)[0].above - gap.above, b.view3d()
        print("DOCK resized %.0f of 60 pt, zoom %.3f" % (moved, now["distance"] / home["distance"]))
        assert abs(moved - 60.0) <= 4.0, "the gap went %.0f of 60 pt" % moved
        assert orbit._far(home["rotation"], now["rotation"]) < 1e-3, "it turned the view"
    finally:
        holds._end(b)


def test_over_the_node_editor_a_pinch_beside_a_resting_finger_zooms(b):
    b.work_with("FINGERS")
    open_node_editor(b, node.SETUP)
    time.sleep(0.8)
    v = b.py(node.VIEW)
    p = node._empty_place(b)
    _pinch_beside_a_resting_finger(b, (p[0] - 20.0, p[1] - 110.0), p)
    now = b.py(node.VIEW)
    zoom = (now[2] - now[0]) / (v[2] - v[0])
    assert zoom < 0.9, "the pinch did not zoom: it shows %.3f times as much" % zoom


def _sixty(b, p, lift=False):
    """Three fingers dragged 60 points to the right. With `lift` the third then lifts, the others go
    on 60 points, and it is set down again beside them and rests."""
    s = []
    for i in range(3):
        x = p[0] + (i - 1) * orbit.SPREAD
        s += b._line((x, p[1]), (x + 60.0, p[1]), 300, 0, i + 1, 0)
        if not lift:
            s.append((420, i + 1, "e", x + 60.0, p[1]))
        elif i < 2:
            s += [(400 + t, i + 1, "m", x + 60.0 + 60.0 * t / 288.0, p[1]) for t in range(0, 289, 16)]
            s += [(700 + t, i + 1, "m", x + 120.0 + t / 100.0, p[1]) for t in range(0, 300, 16)]
            s.append((1010, i + 1, "e", x + 123.0, p[1]))
        else:
            s.append((380, 3, "e", x + 60.0, p[1]))
            s.append((760, 4, "b", x + 120.0, p[1]))
            s += [(776 + t, 4, "m", x + 120.0 + t / 100.0, p[1]) for t in range(0, 220, 16)]
            s.append((1010, 4, "e", x + 122.0, p[1]))
    b.touch(sorted(s, key=lambda v: v[0]))
    time.sleep(0.5)


def test_a_finger_lifted_and_set_down_again_makes_no_jump(b):
    p = orbit._start(b)
    _sixty(b, p)
    plain = b.view3d()
    b.reset()
    p = orbit._start(b)
    home = b.view3d()
    _sixty(b, p, lift=True)
    now = b.view3d()
    assert orbit._far(home["rotation"], plain["rotation"]) > 0.05, "three fingers do not turn it"
    off = orbit._far(plain["rotation"], now["rotation"])
    print("LIFT", "turned", orbit._far(home["rotation"], plain["rotation"]), "off by", off)
    assert off < 0.05, "the view jumped by %.3f as the finger came back" % off
    orbit._still(b, home, "a finger lifted and set down", keys=("distance",))


def test_three_fingers_that_lift_one_by_one_neither_zoom_nor_pan(b):
    """The first lifts, then the second; those left go on moving a little, as fingers do."""
    p = orbit._start(b)
    home = b.view3d()
    s = []
    for i, up in enumerate((420, 500, 600)):
        x = p[0] + (i - 1) * orbit.SPREAD
        s += b._line((x, p[1]), (x + 100.0, p[1]), 400, 0, i + 1, 0)
        s += [(t, i + 1, "m", x + 100.0 + (t - 400) / 8.0, p[1] + (t - 400) / 10.0)
              for t in range(410, up, 16)]
        s.append((up, i + 1, "e", x + 100.0 + (up - 400) / 8.0, p[1] + (up - 400) / 10.0))
    b.touch(sorted(s, key=lambda v: v[0]))
    time.sleep(0.5)
    assert orbit._far(home["rotation"], b.view3d()["rotation"]) > 0.05, "the view did not turn"
    orbit._still(b, home, "lifting one by one", keys=("distance", "location"))


CAMERA = ("result = [round(v, 4) for row in bpy.context.scene.camera.matrix_world for v in row]")
LOCK = ("for _a in bpy.context.screen.areas:\n"
        "    if _a.type == 'VIEW_3D':\n"
        "        _a.spaces.active.lock_camera = %r\nresult = None")


def _look_through_the_camera(b, how, lock):
    """The camera's view, entered by Blender's own command; the place to drag from."""
    p = orbit._start(b, how)
    b.py("if bpy.context.scene.camera is None:\n"
         "    c = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))\n"
         "    bpy.context.scene.collection.objects.link(c)\n"
         "    c.location, c.rotation_euler = (7.0, -7.0, 5.0), (1.1, 0.0, 0.8)\n"
         "    bpy.context.scene.camera = c\n")
    b.py(b._VIEW3D + "with bpy.context.temp_override(area=_a, region=_r):\n"
         "    bpy.ops.view3d.view_camera()\n" + LOCK % lock)
    b.py("bpy.ops.ed.undo_push(message='Through the camera')\nresult = None")
    time.sleep(0.8)
    assert b.view3d()["perspective"] == "CAMERA", "not through the camera"
    return p


def _one(b, p):
    b.drag(p, (p[0] + 100.0, p[1] - 20.0), ms=500)
    time.sleep(0.5)


def _three(b, p):
    orbit._three(b, p, (100.0, -20.0))


def _turns_the_camera(b, how, drag):
    try:
        p = _look_through_the_camera(b, how, True)
        camera = b.py(CAMERA)
        drag(b, p)
        assert b.view3d()["perspective"] == "CAMERA", "the drag left the camera's view"
        assert orbit._far(camera, b.py(CAMERA)) > 0.02, "the camera did not turn"
    finally:
        b.py(LOCK % False)


def test_through_the_camera_three_fingers_do_nothing(b):
    p = _look_through_the_camera(b, "FINGERS", False)
    before, camera = b.view3d(), b.py(CAMERA)
    _three(b, p)
    after = b.view3d()
    assert after["perspective"] == "CAMERA", "three fingers left the camera's view"
    assert orbit._far(before["rotation"], after["rotation"]) < 1e-3 and b.py(CAMERA) == camera


def test_with_the_camera_locked_to_the_view_three_fingers_turn_it(b):
    _turns_the_camera(b, "FINGERS", _three)


def test_in_pencil_mode_one_finger_turns_a_camera_locked_to_the_view(b):
    _turns_the_camera(b, "PENCIL", _one)


def test_in_pencil_mode_one_finger_leaves_the_view_of_a_camera_not_locked(b):
    """As it was before: the view turns, the camera stays where it is."""
    p = _look_through_the_camera(b, "PENCIL", False)
    before, camera = b.view3d(), b.py(CAMERA)
    _one(b, p)
    after = b.view3d()
    assert after["perspective"] != "CAMERA", "one finger stayed in the camera's view"
    assert orbit._far(before["rotation"], after["rotation"]) > 0.02, "the view did not turn"
    assert b.py(CAMERA) == camera, "the camera moved"


def test_turning_the_camera_is_one_undo_step_for_each_drag(b):
    try:
        p = _look_through_the_camera(b, "FINGERS", True)
        at = [b.py(CAMERA)]
        for _ in range(2):
            _three(b, p)
            at.append(b.py(CAMERA))
        assert min(orbit._far(at[0], at[1]), orbit._far(at[1], at[2])) > 0.02, "it did not turn"
        for back in (at[1], at[0]):
            b.py("bpy.ops.ed.undo()\nresult = None")
            time.sleep(0.5)
            off = orbit._far(back, b.py(CAMERA))
            assert off < 1e-3, "one undo does not undo one drag: off by %.3f" % off
    finally:
        b.py(LOCK % False)


# Blender's own Preferences panel (Desktop), drawn on a layout that only notes what it is given.
OFFERS = """
import types
class _Note:
    def __init__(self): self.props = []
    def row(self, **_k): return self
    def prop(self, _data, name, **_k): self.props.append(name)
_view = types.SimpleNamespace(interface_style=%r)
_c = types.SimpleNamespace(preferences=types.SimpleNamespace(
    inputs=bpy.context.preferences.inputs, view=_view))
_n = _Note()
bpy.types.USERPREF_PT_input_touch.draw_centered(None, _c, _n)
result = _n.props
"""


def test_the_switch_is_offered_only_in_the_touch_style(b):
    """The native Preferences ask the same question; `test_three_finger_orbit` taps its row. (Rule 49's
    switch stands between them, in the Touch style alone too.)"""
    assert b.py(OFFERS % "TOUCH") == ["work_with", "use_pencil_mode_switch", "use_three_finger_orbit"]
    assert b.py(OFFERS % "CLASSIC") == ["work_with"]
