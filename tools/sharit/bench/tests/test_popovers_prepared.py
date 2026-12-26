"""-=S=- (interface, 12-23, A8's follow-up) A popover's rows are made while the finger is down.

The 3D view row's popovers that open on a hold (Snapping, Gizmos, Overlays, Shading) are built
0.2 s into the press, and Selectability & Visibility's, on a tap, as the finger lands
(`sk_prepares:` in `sharit_touch_layout.mm`), so their first frame does not wait
(test_popovers_open_fast has the times). Here, what must not follow from it: a press lifted before
the hold is still a tap and opens nothing; what a popover shows is Blender's as it is when it opens;
a finger that slides off opens nothing.
"""
import time

import test_header_hold as hh
import test_popovers_open_fast as pof

SNAP = "bpy.context.scene.tool_settings.use_snap"
V3D = "next(a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D').spaces.active"


def _popover(b):
    return b.find(cls="SKPopoverContainer")


def test_a_press_lifted_before_the_hold_is_a_tap_and_opens_nothing(b):
    """0.35 s: the popover is built by then, and the hold (0.5 s) not yet there."""
    b.reset()
    try:
        before = b.py("result = " + SNAP)
        b.long_press(hh._button(b, "Snap"), ms=350, settle=1.0)
        assert not _popover(b), "a popover from a press of 0.35 s"
        assert b.py("result = " + SNAP) != before, "the press did not switch Snap as a tap does"
        b.long_press(hh._button(b, "Snap"), ms=800, settle=0.6)
        b.wait_for(ident="VIEW3D_PT_snapping", timeout=5.0)
        assert b.py("result = " + SNAP) != before, "the hold switched Snap too"
    finally:
        pof._gone(b)
        b.reset()


def test_a_prepared_popover_shows_blenders_values_as_they_are(b):
    """Overlays opened, closed, its Grid Floor turned off in Blender, opened again: off."""
    b.reset()
    try:
        for want in (True, False, True):
            b.py("%s.overlay.show_floor = %r\nresult = 1" % (V3D, want))
            b.long_press(hh._button(b, "Show Overlays"), ms=800, settle=0.8)
            b.wait_for(ident="VIEW3D_PT_overlay", timeout=5.0)
            floor = [v for v in b.find(text="Floor") if v.get("ctl")]
            assert floor, "no Floor in the Overlays popover"
            assert (floor[0].get("v") == "1") == want, ("Floor shown", floor[0].get("v"), want)
            pof._gone(b)
    finally:
        pof._gone(b)
        b.reset()


def test_a_finger_that_slides_off_the_eye_opens_nothing(b):
    b.reset()
    try:
        eye = b.one(text="Selectability & Visibility", cls="SKButton")
        x, y, w, h = eye.frame
        b.drag((x + w / 2, y + h / 2), (x + w / 2, y + 260), ms=250, settle=1.0)
        assert not _popover(b), "a popover from a finger that slid off its button"
        b.tap(eye, settle=1.0)
        assert b.wait_for(text="Mesh", timeout=5.0), "the eye's popover after that"
        time.sleep(0.2)
    finally:
        pof._gone(b)
        b.reset()
