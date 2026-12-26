"""-=S=- (interface, 12-23) A mouse after Touch turns to Desktop ends the app no more.

Sculpt and usd, on the bench, in Desktop style: "The preview target must have a valid container."
The raise is UIKit's own (`-[UIPointerInteraction _pointerStyleForRegion:]` makes the preview; no
method of ours is on the stack). The dock's width edge put its pointer interaction on Blender's
window and left it there when Touch's layout went: with its delegate gone, UIKit previews the
window itself for a default style, and a window has no superview. The edge now takes it off.

The second raise of that kind: UIKit's own effect on a UIButton in no window
(`UIButton.pointerInteractionEnabled`). The kit's and GHOST's buttons answer nil there
(`SKPointerButton`).

The bench cannot make a pointer's hover, so the app counts what would raise
(`sharit_pointer_style_request`: `orphans`, the pointer interactions with no delegate on the app's
windows), one test a switch of style; and asks a button as UIKit does. One test clicks with the
bench's mouse, sculpt's own steps for the raise (12-23): it came at the first click.
"""
import time

import prefs_steps as prefs
import test_dock_width_drag as dwd
import test_pointer_style_no_window as ps

STYLE = "bpy.context.preferences.view.interface_style = %r\nresult = 1\n"
DESKTOP, TOUCH, SHARIT = "CLASSIC", "TOUCH", "NATIVE_IOS"


def _none_left(b, *styles):
    """From Touch, each style in turn: no pointer interaction without its delegate."""
    for style in styles:
        b.py(STYLE % style)
        time.sleep(2.0)
        got = ps._styles(b)
        assert got.get("orphans") == "0", "%s: %r" % (style, got)


def _from_touch(b, *styles):
    b.reset()
    try:
        assert ps._styles(b).get("orphans") == "0", "in Touch, before any change"
        _none_left(b, *styles)
    finally:
        b.reset()


def test_touch_to_desktop_leaves_none(b):
    _from_touch(b, DESKTOP)


def test_mouse_clicks_in_desktop_after_touch_with_panes_open_raise_nothing(b):
    """Touch with the Outliner and Properties open, then Desktop, then five mouse clicks on the
    3D view: the bench's touch script reports any exception UIKit raises in them."""
    b.reset()
    try:
        dwd._open_both(b)
        b.reset("CLASSIC")
        for i in range(5):
            b.mouse_click(b.view3d_point(0.3 + 0.1 * i, 0.5))
            time.sleep(0.4)
        assert b.alive(), "the app went away"
    finally:
        b.reset()


def test_save_and_restart_to_desktop_leaves_none(b):
    """A person's way: the switch's own operator, as Save and Restart runs it. It reopens the file
    in the same process, so Blender's window may outlive Touch's layout."""
    b.reset()
    try:
        b.py("bpy.ops.wm.ios_switch_interface('EXEC_DEFAULT', style=%r)\n" % DESKTOP,
             timeout=60.0, window=False)
        style = "result = bpy.context.preferences.view.interface_style"
        b.wait_until(lambda: b.py(style) == DESKTOP, timeout=15.0,
                     what="Desktop after Save and Restart")
        time.sleep(2.0)
        got = ps._styles(b)
        assert got.get("orphans") == "0", "after Save and Restart: %r" % got
    finally:
        b.reset()


def test_desktop_to_touch_to_desktop_leaves_none(b):
    _from_touch(b, DESKTOP, TOUCH, DESKTOP)


def test_the_sharit_style_leaves_none(b):
    _from_touch(b, SHARIT, TOUCH, SHARIT, DESKTOP)


def test_desktop_picked_with_preferences_open_leaves_none(b):
    b.reset()
    try:
        prefs.open_native(b)
        _none_left(b, DESKTOP)
    finally:
        # (By its Done: the reset takes the sheet down but leaves its window over everything.)
        if b.find(ident=prefs.SIDEBAR):
            prefs.close_native(b)
        b.reset()


def test_a_buttons_pointer_effect_is_nil_in_no_window(b):
    got = ps._styles(b)
    assert got.get("button") == "style", "a button in the key window: %r" % got
    for name in ("button_alone", "button_removed"):
        assert got.get(name) == "nil", "%s: %r" % (name, got)
