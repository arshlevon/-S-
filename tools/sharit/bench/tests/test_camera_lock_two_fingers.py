# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-25, A72) Two fingers in the view of a camera with Lock Camera to View on. The
manual (3D Viewport, Camera View, Camera Navigation): "When this option is enabled, navigating the
viewport will move the camera instead of the view." A two-finger pan and a pinch left the camera's
view and the camera stayed where it was.

Working with fingers or with the Pencil: the pan moves the camera sideways, what lies at the
view's depth following the fingers; the pinch moves it along its own line of sight; neither turns
it, and one undo takes a gesture back. An orthographic camera is not moved by a pinch: its frame
zooms, as with Blender's own zoom. With the lock off both leave the camera's view, as before."""

import time

import test_three_finger_orbit as orbit
import test_three_finger_orbit_review as review
import test_view_lock as vl

BY = (90.0, -60.0)
MODES = ("FINGERS", "PENCIL")
ORTHO = "bpy.context.scene.camera.data.type = %r\nresult = None"
FRAME = ("for _a in bpy.context.screen.areas:\n"
         "    if _a.type == 'VIEW_3D':\n"
         "        result = _a.spaces.active.region_3d.view_camera_zoom\n")


def _camera(b):
    """The camera's place, and its right, up and backward axes."""
    m = b.py(review.CAMERA)
    column = lambda i: (m[i], m[4 + i], m[8 + i])
    return column(3), [column(i) for i in range(3)]


def _along(before, after):
    """How far the camera went along its own right, up and backward axes."""
    d = [q - p for p, q in zip(before[0], after[0])]
    return [sum(x * y for x, y in zip(d, axis)) for axis in before[1]]


def _not_turned(before, after):
    off = max(orbit._far(p, q) for p, q in zip(before[1], after[1]))
    assert off < 2e-3, "the camera turned by %.4f" % off


def _pan(b, p):
    vl._two_fingers(b, p, BY)


def _spread(b, p):
    b.pinch(p, 120.0, 240.0)
    time.sleep(0.4)


def _pan_moves_the_camera(b, how):
    try:
        p = review._look_through_the_camera(b, how, True)
        before = _camera(b)
        _pan(b, p)
        view, after = b.view3d(), _camera(b)
        assert view["perspective"] == "CAMERA", "the pan left the camera's view"
        _not_turned(before, after)
        right, up, back = _along(before, after)
        size = max(abs(right), abs(up))
        assert size > 0.05, "the camera did not move: %r" % ((right, up, back),)
        assert abs(back) < 0.02 * size, "the pan moved it along its line of sight: %.4f" % back
        # What was at the view's middle, at its depth, is now where the fingers took it.
        middle = b.world_point(view["location"])
        was = b.world_point([v - (q - o) for v, q, o in
                             zip(view["location"], after[0], before[0])])
        went = (was[0] - middle[0], was[1] - middle[1])
        print("PAN", how, "fingers", BY, "the scene", went)
        assert orbit._far(went, BY) < 4.0, "the scene went %r for the fingers' %r" % (went, BY)
    finally:
        b.py(review.LOCK % False)


def _pinch_moves_the_camera(b, how):
    try:
        p = review._look_through_the_camera(b, how, True)
        for spread, closer in (((120.0, 240.0), True), ((240.0, 120.0), False)):
            before = _camera(b)
            b.pinch(p, *spread)
            time.sleep(0.4)
            after = _camera(b)
            assert b.view3d()["perspective"] == "CAMERA", "the pinch left the camera's view"
            _not_turned(before, after)
            right, up, back = _along(before, after)
            print("PINCH", how, spread, (right, up, back))
            assert (-back if closer else back) > 0.2, "%r moved the camera back by %.3f" % (
                spread, back)
            assert max(abs(right), abs(up)) < 0.05 * abs(back), "it went sideways: %r" % (
                (right, up, back),)
    finally:
        b.py(review.LOCK % False)


def test_working_with_fingers_a_pan_moves_the_locked_camera(b):
    _pan_moves_the_camera(b, "FINGERS")


def test_working_with_the_pencil_a_pan_moves_the_locked_camera(b):
    _pan_moves_the_camera(b, "PENCIL")


def test_working_with_fingers_a_pinch_moves_the_locked_camera(b):
    _pinch_moves_the_camera(b, "FINGERS")


def test_working_with_the_pencil_a_pinch_moves_the_locked_camera(b):
    _pinch_moves_the_camera(b, "PENCIL")


def test_a_pinch_zooms_the_frame_of_a_locked_orthographic_camera(b):
    try:
        p = review._look_through_the_camera(b, "FINGERS", True)
        b.py(ORTHO % "ORTHO")
        time.sleep(0.4)
        before, zoom = _camera(b), b.py(FRAME)
        _spread(b, p)
        after = _camera(b)
        assert b.view3d()["perspective"] == "CAMERA", "the pinch left the camera's view"
        assert orbit._far(before[0], after[0]) < 1e-3, "the camera moved"
        assert b.py(FRAME) > zoom + 1.0, "the frame did not zoom: %r, %r" % (zoom, b.py(FRAME))
    finally:
        b.py(ORTHO % "PERSP")
        b.py(review.LOCK % False)


def test_one_undo_takes_back_one_gesture_of_the_locked_camera(b):
    try:
        p = review._look_through_the_camera(b, "FINGERS", True)
        at = [b.py(review.CAMERA)]
        for act in (_pan, _spread):
            act(b, p)
            at.append(b.py(review.CAMERA))
        assert min(orbit._far(at[0], at[1]), orbit._far(at[1], at[2])) > 0.05, "it did not move"
        for back in (at[1], at[0]):
            b.py("bpy.ops.ed.undo()\nresult = None")
            time.sleep(0.5)
            off = orbit._far(back, b.py(review.CAMERA))
            assert off < 1e-3, "one undo does not undo one gesture: off by %.3f" % off
    finally:
        b.py(review.LOCK % False)


def test_with_the_lock_off_both_leave_the_cameras_view_as_before(b):
    for how in MODES:
        for what, act in (("the pan", _pan), ("the pinch", _spread)):
            b.reset()
            p = review._look_through_the_camera(b, how, False)
            camera = b.py(review.CAMERA)
            act(b, p)
            assert b.view3d()["perspective"] != "CAMERA", "%s: %s stayed in the camera's view" % (
                how, what)
            assert b.py(review.CAMERA) == camera, "%s: %s moved the camera" % (how, what)
