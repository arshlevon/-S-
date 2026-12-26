# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (sculpt, 12-24, beta 1.06 Track M: M5) A trackpad is Blender's trackpad at the pointer, in
both styles (the user, 12-24: "Took on trackpad support ... Add the code and I will test on iPad
later").

Blender's keymap (`blender_default.py`) and manual ("Supported multi-touch gestures"): in the 3D
view a two-finger scroll orbits, with Shift pans, with Ctrl zooms; a pinch zooms (at the pointer:
Preferences' Zoom to Mouse Position); a rotation orbits sideways. In a 2D editor a scroll pans, with
Ctrl zooms, a pinch zooms. A native list or panel scrolls itself (UIKit's) and Blender gets nothing.

How the bench gives a trackpad: `GHOST_iosBenchPointer("scroll" / "pinch" / "rotate", ...)`, the
method UIKit's recognizers' action calls. It does NOT show that UIKit calls that action for a real
trackpad: that takes a hand on one (checklist lines 14 to 17 and 27)."""

import time

import test_canvas_touches as canvas
import test_drawer_headers_anim as anim
import test_drawer_name_picks as names
import test_mouse_buttons as mb
import test_mouse_wheel as mw
import test_mouse_wheel_modifiers as wm


def _view(b):
    return b.py(mw.VIEW)


def _far(p, q):
    return max(abs(a - c) for a, c in zip(p, q))


def _turned(p, q):
    """The angle in radians between two rotations."""
    import math
    return 2.0 * math.acos(min(1.0, abs(sum(a * c for a, c in zip(p, q)))))


def _still(b, read, what="the view"):
    """What `read` gives once it has stopped changing."""
    last = read()
    end = time.time() + 8.0
    while time.time() < end:
        time.sleep(0.3)
        now = read()
        if now == last:
            return now
        last = now
    raise AssertionError("%s did not come to rest" % what)


def _setup(b, style):
    """The 3D view, a point of it beside its middle, and how it looks."""
    x, y = mw._middle(mb._setup(b, style))
    return (x, y), _still(b, lambda: _view(b))


def _scroll(b, at, dx, dy):
    took = b.trackpad_scroll(at, dx, dy)
    assert all(took), "Blender's window did not take the scroll: %r" % (took,)


def _orbits(b, style):
    at, before = _setup(b, style)
    _scroll(b, at, 60.0, 0.0)
    after = _still(b, lambda: _view(b))
    assert _turned(before["rotation"], after["rotation"]) > 0.1, "the scroll did not orbit"
    assert abs(after["distance"] - before["distance"]) < 1e-3, "the scroll zoomed"


def test_a_scroll_orbits_the_3d_view_in_touch(b):
    _orbits(b, "TOUCH")


def test_a_scroll_orbits_the_3d_view_in_desktop(b):
    _orbits(b, "CLASSIC")


def test_a_scroll_orbits_the_way_a_middle_drag_does(b):
    """Blender's own reference: the content follows the fingers as it follows a middle drag."""
    at, before = _setup(b, "TOUCH")
    _scroll(b, at, 80.0, 30.0)
    scrolled = _still(b, lambda: _view(b))["rotation"]
    b.py("_a = max([a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D'],"
         " key=lambda a: a.width * a.height)\n"
         "_a.spaces.active.region_3d.view_rotation = %r" % (before["rotation"],))
    b.mouse_drag(at, (at[0] + 80.0, at[1] + 30.0), button="MIDDLE", ms=500, settle=0.6)
    dragged = _still(b, lambda: _view(b))["rotation"]
    turn = _turned(before["rotation"], dragged)
    assert turn > 0.1, "the middle drag did not orbit"
    assert _turned(scrolled, dragged) < 0.25 * turn, \
        "the scroll and the middle drag turned the view differently: %r, %r (from %r)" % (
            scrolled, dragged, before["rotation"])


def _shift_pans(b, style):
    at, before = _setup(b, style)
    mw._with_key(b, mw.SHIFT, lambda _bit: _scroll(b, at, 60.0, 0.0))
    after = _still(b, lambda: _view(b))
    assert _far(before["location"], after["location"]) > 0.05, "Shift and the scroll did not pan"
    assert _turned(before["rotation"], after["rotation"]) < 1e-3, "Shift and the scroll orbited"


def test_shift_and_a_scroll_pan_the_3d_view_in_touch(b):
    _shift_pans(b, "TOUCH")


def test_shift_and_a_scroll_pan_the_3d_view_in_desktop(b):
    _shift_pans(b, "CLASSIC")


def test_ctrl_and_a_scroll_zoom_the_3d_view(b):
    at, before = _setup(b, "TOUCH")
    mw._with_key(b, mw.CTRL, lambda _bit: _scroll(b, at, 0.0, 60.0))
    after = _still(b, lambda: _view(b))
    assert abs(after["distance"] / before["distance"] - 1.0) > 0.05, "Ctrl and the scroll did not zoom"
    assert _turned(before["rotation"], after["rotation"]) < 1e-3, "Ctrl and the scroll orbited"


# What lies under a point of the window at the depth of the view's center, and back.
UNDER = ("from bpy_extras import view3d_utils as _u\n"
         "_s, _x, _y = %r, %r, %r\n"
         "_w = bpy.context.window\n"
         "_a = max([a for a in _w.screen.areas if a.type == 'VIEW_3D'], key=lambda a: a.width * a.height)\n"
         "_r = [r for r in _a.regions if r.type == 'WINDOW'][0]\n"
         "_v = _a.spaces.active.region_3d\n"
         "_p = (_x * _s - _r.x, _w.height - _y * _s - _r.y)\n")


def _pinch_zooms(b, style):
    (x, y), before = _setup(b, style)
    at = (x + 150.0, y - 60.0)
    was = b.py("result = bpy.context.preferences.inputs.use_zoom_to_mouse")
    b.py("bpy.context.preferences.inputs.use_zoom_to_mouse = True\n"
         "bpy.context.preferences.inputs.use_auto_perspective = False")
    try:
        under = b.py(UNDER % (b.scale, at[0], at[1]) +
                     "result = list(_u.region_2d_to_location_3d(_r, _v, _p, _v.view_location))")
        took = b.trackpad_pinch(at, 1.6)
        assert all(took), "Blender's window did not take the pinch: %r" % (took,)
        after = _still(b, lambda: _view(b))
        assert after["distance"] < before["distance"] * 0.95, \
            "spreading the fingers did not zoom in: %r -> %r" % (before["distance"], after["distance"])
        assert _turned(before["rotation"], after["rotation"]) < 1e-3, "the pinch orbited"
        off = b.py(UNDER % (b.scale, at[0], at[1]) +
                   "_q = _u.location_3d_to_region_2d(_r, _v, %r)\n"
                   "result = [(_q.x - _p[0]) / _s, (_q.y - _p[1]) / _s]" % (under,))
        assert max(abs(v) for v in off) < 12.0, "the pinch did not zoom at the pointer: off by %r pt" % (off,)
        b.trackpad_pinch(at, 0.5)
        back = _still(b, lambda: _view(b))
        assert back["distance"] > after["distance"], "closing the fingers did not zoom out"
    finally:
        b.py("bpy.context.preferences.inputs.use_zoom_to_mouse = %r" % (was,))


def test_a_pinch_zooms_the_3d_view_at_the_pointer_in_touch(b):
    _pinch_zooms(b, "TOUCH")


def test_a_pinch_zooms_the_3d_view_at_the_pointer_in_desktop(b):
    _pinch_zooms(b, "CLASSIC")


def test_a_rotation_orbits_the_3d_view(b):
    at, before = _setup(b, "TOUCH")
    took = b.trackpad_rotate(at, 0.5)
    assert all(took), "Blender's window did not take the rotation: %r" % (took,)
    after = _still(b, lambda: _view(b))
    assert _turned(before["rotation"], after["rotation"]) > 0.1, "the rotation did not orbit"
    assert abs(after["distance"] - before["distance"]) < 1e-3, "the rotation zoomed"


def _animation(b):
    """Layout's drawer in Touch, its Timeline (a native canvas)."""
    names._drawer_open(b, "Layout")
    read = lambda: b.py(wm.ANIM % (b.scale,))
    _still(b, read, "the Timeline")
    return read


def _width(t):
    return t["shows"][1] - t["shows"][0]


def test_a_scroll_pans_the_timeline_in_touch(b):
    read = _animation(b)
    before = read()
    _scroll(b, before["at"], 80.0, 0.0)
    after = _still(b, read, "the Timeline")
    assert after["shows"][0] < before["shows"][0] - 0.5, "scrolling right did not pan: %r -> %r" % (
        before["shows"], after["shows"])
    assert abs(_width(after) / _width(before) - 1.0) < 0.01, "the scroll zoomed"


def test_ctrl_and_a_scroll_and_a_pinch_zoom_the_timeline_in_touch(b):
    read = _animation(b)
    before = read()
    mw._with_key(b, mw.CTRL, lambda _bit: _scroll(b, before["at"], 60.0, 60.0))
    scrolled = _still(b, read, "the Timeline")
    assert abs(_width(scrolled) / _width(before) - 1.0) > 0.03, "Ctrl and the scroll did not zoom"
    assert all(b.trackpad_pinch(before["at"], 1.6)), "Blender did not take the pinch"
    pinched = _still(b, read, "the Timeline")
    assert _width(pinched) < _width(scrolled) * 0.97, "the pinch did not zoom in: %r -> %r" % (
        scrolled["shows"], pinched["shows"])


def test_a_scroll_pans_the_uv_editor_and_a_pinch_zooms_it(b):
    import test_mouse_2d_editors as m2
    at = m2._uv(b)
    view, zoom = b.py(canvas.VIEW), b.py(m2.UV_ZOOM)
    _scroll(b, at, 60.0, 40.0)
    time.sleep(0.5)
    assert canvas._moved(b.py(canvas.VIEW), view), "the scroll did not pan"
    assert abs(b.py(m2.UV_ZOOM) / zoom - 1.0) < 0.01, "the scroll zoomed"
    assert all(b.trackpad_pinch(at, 1.6)), "Blender did not take the pinch"
    time.sleep(0.5)
    assert b.py(m2.UV_ZOOM) > zoom * 1.03, "the pinch did not zoom in"


def test_a_scroll_over_a_native_list_or_control_is_left_to_it(b):
    """Nothing is handled twice: the drawer's catalogs, and a button over the 3D view."""
    anim._layout_with(b, "Asset Browser", "ASSETS")
    x, y, w, h = b.wait_for(text="Catalogs", cls="UITableView", timeout=8.0).frame
    took = b.trackpad_scroll((x + w / 2.0, y + h / 2.0), 0.0, -30.0)
    assert not any(took), "Blender took the list's scroll: %r" % (took,)
    before = _still(b, lambda: _view(b))
    x, y, w, h = b.one(text="Drawer", cls="SKToggleButton").frame
    took = b.trackpad_scroll((x + w / 2.0, y + h / 2.0), 30.0, 0.0)
    assert not any(took), "Blender took the button's scroll: %r" % (took,)
    assert _still(b, lambda: _view(b)) == before, "the 3D view moved"


# Preferences > Input > Touchpad > Scroll Direction (sculpt, 12-24): an app can't read iPadOS's
# Natural Scrolling, so the person says it. As Blender on a Mac: the system reverses the scroll it
# hands over while Natural Scrolling is off (so a pan follows that by itself), and the setting keeps
# an orbit following the fingers. The bench gives the scroll as the system would.
DIRECTION = "bpy.context.preferences.inputs.touchpad_scroll_direction"


def _with_direction(b, direction, fn):
    b.py("%s = %r" % (DIRECTION, direction))
    try:
        return fn()
    finally:
        b.py("%s = 'NATURAL'" % DIRECTION)


def _turn_back(b, before):
    b.py("_a = max([a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D'],"
         " key=lambda a: a.width * a.height)\n"
         "_r = _a.spaces.active.region_3d\n"
         "_r.view_rotation = %r\n_r.view_location = %r\n_r.view_distance = %r"
         % (before["rotation"], before["location"], before["distance"]))
    return _still(b, lambda: _view(b))


def test_natural_is_the_default_scroll_direction(b):
    got = b.py("result = [%s, bpy.types.PreferencesInput.bl_rna.properties["
               "'touchpad_scroll_direction'].default]" % DIRECTION)
    assert got == ["NATURAL", "NATURAL"], got


def _orbit_follows_the_fingers(b, style):
    at, before = _setup(b, style)
    _scroll(b, at, 80.0, 30.0)
    natural = _still(b, lambda: _view(b))["rotation"]
    turn = _turned(before["rotation"], natural)
    assert turn > 0.1, "the scroll did not orbit"

    def off():
        _turn_back(b, before)
        _scroll(b, at, -80.0, -30.0)  # The same fingers, as the system says it with the setting off.
        same = _still(b, lambda: _view(b))["rotation"]
        _turn_back(b, before)
        _scroll(b, at, 80.0, 30.0)
        return same, _still(b, lambda: _view(b))["rotation"]
    same, other = _with_direction(b, "TRADITIONAL", off)
    assert _turned(natural, same) < 0.02 * turn + 1e-3, \
        "the same fingers turned the view differently with Traditional: %r, %r" % (natural, same)
    assert _turned(natural, other) > turn, "Traditional did not turn the orbit round"


def test_traditional_keeps_the_orbit_with_the_fingers_in_touch(b):
    _orbit_follows_the_fingers(b, "TOUCH")


def test_traditional_keeps_the_orbit_with_the_fingers_in_desktop(b):
    _orbit_follows_the_fingers(b, "CLASSIC")


def test_a_pan_goes_as_the_system_gives_it_in_either_direction(b):
    """The system has reversed it already: reversed again here, it would go the wrong way."""
    at, before = _setup(b, "TOUCH")

    def pan():
        _turn_back(b, before)
        mw._with_key(b, mw.SHIFT, lambda _bit: _scroll(b, at, 60.0, 0.0))
        return _still(b, lambda: _view(b))["location"]
    natural = pan()
    assert _far(before["location"], natural) > 0.05, "Shift and the scroll did not pan"
    traditional = _with_direction(b, "TRADITIONAL", pan)
    assert _far(natural, traditional) < 1e-3, "the 3D view: %r, %r" % (natural, traditional)
    read = _animation(b)

    def timeline():
        t = read()
        _scroll(b, t["at"], 80.0, 0.0)
        return _still(b, read, "the Timeline")["shows"][0] - t["shows"][0]
    natural = timeline()
    assert natural < -0.5, "scrolling right did not pan the Timeline: %r" % natural
    traditional = _with_direction(b, "TRADITIONAL", timeline)
    assert abs(natural - traditional) < 0.05 * abs(natural), "the Timeline: %r, %r" % (
        natural, traditional)


def test_the_scroll_direction_leaves_the_wheel_alone(b):
    at, before = _setup(b, "TOUCH")

    def wheel():
        _turn_back(b, before)
        assert mw._wheel(b, at[0], at[1], 2) == 1, "Blender's window did not take the wheel"
        time.sleep(0.3)
        return _still(b, lambda: _view(b))["distance"]
    natural = wheel()
    assert natural < before["distance"], "the wheel did not zoom in"
    assert abs(_with_direction(b, "TRADITIONAL", wheel) - natural) < 1e-3


def test_the_preferences_sheet_sets_the_scroll_direction(b):
    import prefs_steps as prefs
    prefs.open_native(b)
    try:
        prefs.show_section(b, "Input")
        scroller = b.first(cls="SKScrollView", inside=b.one(ident=prefs.DETAIL))
        for name in ("Traditional", "Natural"):
            b.tap(b.scroll_to(scroller, text=name, cls="SKSegmentView"), settle=0.6)
            b.wait_until(lambda: b.py("result = " + DIRECTION) == name.upper(), timeout=4.0,
                         what="%s set by a tap" % name)
        b.scroll_to(scroller, contains="iPadOS Settings > General > Trackpad")
    finally:
        if b.find(ident=prefs.SIDEBAR):
            prefs.close_native(b)
        b.py("%s = 'NATURAL'\nbpy.ops.wm.save_userpref()" % DIRECTION)


def test_blenders_own_preferences_show_the_scroll_direction_in_desktop(b):
    import prefs_steps as prefs
    # (Blender ships the panel folded, and the bench unfolds the main window's panels only.)
    folded = ("_c = bpy.types.USERPREF_PT_input_touchpad\n"
              "bpy.utils.unregister_class(_c)\n_c.bl_options = %s\nbpy.utils.register_class(_c)")
    b.reset("CLASSIC")
    b.py(folded % "set()")
    prefs.open_blender_by_script(b, "INPUT")
    try:
        time.sleep(1.0)
        rows = [but for blk in b.blender_ui() if blk.get("panel") == "USERPREF_PT_input_touchpad"
                for but in blk.get("buttons", ())]
        print("TOUCHPAD", [(r.get("text"), r.get("prop")) for r in rows])
        texts = [r.get("text") for r in rows if r.get("prop") == "touchpad_scroll_direction"]
        assert sorted(texts) == ["Natural", "Traditional"], rows
        assert any("iPadOS Settings" in str(r.get("text")) for r in rows), rows
    finally:
        prefs.close_blender(b)
        b.py(folded % "{'DEFAULT_CLOSED'}")
