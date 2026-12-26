# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-23, 1.06 M8) A mouse resting on one of our controls shows its tooltip.

As Blender's own: after 0.5 s, the name and Blender's description (the setting's or the operator's
own text); it goes at a press, a scroll or a move away, and Preferences > Interface > User Tooltips
(`preferences.view.show_tooltips`) turns it off. Never for the Pencil or a finger: a hovering Pencil
once raised Blender's tooltips in Touch (`test_blender_tooltips_left_out`).

The bench can't make UIKit's hover, so the pointer's place, its kind and its height are given to the
method the system's hover calls (`SKTooltip.pointerAt`). That a real mouse arrives there, and that a
real hovering Pencil doesn't, is for a hand."""

import time

import test_outliner as ol

TIP = ("import ctypes\n"
       "_f = ctypes.CDLL(None).SHARIT_benchTooltip\n"
       "_f.restype = ctypes.c_char_p\n"
       "_f.argtypes = [ctypes.c_float, ctypes.c_float, ctypes.c_int, ctypes.c_float]\n"
       "result = _f(%r, %r, %d, %r).decode('utf-8')")
MOUSE, PENCIL, FINGER, GONE, ASK = 3, 2, 0, -1, -2


def _tip(b, at=(0.0, 0.0), kind=ASK, height=0.0):
    return b.py(TIP % (float(at[0]), float(at[1]), kind, float(height)))


def _rest(b, view, kind=MOUSE, height=0.0, wait=1.0):
    _tip(b, view.center, kind, height)
    time.sleep(wait)
    return _tip(b)


def _properties(b):
    """Properties on the Object tab: its Location X field."""
    ol._open(b)
    b.tap(b.one(text="Properties", cls="SKToggleButton"), settle=0.8)
    _tip(b, kind=GONE)
    return b.wait_for(text="Location X", cls="SKNumberField", timeout=5.0)


def test_a_mouse_resting_on_a_setting_shows_its_name_and_blenders_description(b):
    field = _properties(b)
    want = b.py("result = bpy.types.Object.bl_rna.properties['location'].description")
    try:
        assert _rest(b, field, wait=0.15) == "", "the tooltip came at once"
        time.sleep(0.8)
        text = _tip(b)
        assert "Location" in text and want in text, "it says %r, Blender's text is %r" % (text, want)
        tip = b.find(cls="SKTooltipView")
        assert len(tip) == 1, "tooltips on screen: %r" % tip
        x, y, w, h = tip[0].frame
        fx, fy, fw, fh = field.frame
        assert y >= fy + fh or y + h <= fy, "the tooltip covers its control: %r over %r" % (tip[0], field)
        assert x >= 0 and x + w <= b.screen[2] + 0.5, tip[0]
    finally:
        _tip(b, kind=GONE)


def test_a_toolbar_icon_without_a_name_on_it_shows_its_name(b):
    b.reset("TOUCH")
    drawer = b.one(text="Drawer", cls="SKToggleButton")
    try:
        assert "Drawer" in _rest(b, drawer)
    finally:
        _tip(b, kind=GONE)


def test_never_for_the_pencil_or_a_finger(b):
    field = _properties(b)
    for what, kind, height in (("a Pencil", PENCIL, 0.0), ("a finger", FINGER, 0.0),
                               ("a pointer in the air (a Pencil's height)", MOUSE, 0.4)):
        assert _rest(b, field, kind, height) == "", "%s got a tooltip" % what
    try:
        assert _rest(b, field), "the mouse gets none either: this proves nothing"
    finally:
        _tip(b, kind=GONE)


def test_a_press_and_a_move_away_end_it_and_the_next_control_shows_its_own(b):
    field = _properties(b)
    try:
        first = _rest(b, field)
        assert first
        other = b.one(text="Drawer", cls="SKToggleButton")
        _tip(b, other.center, MOUSE)
        time.sleep(0.45)
        second = _tip(b)
        assert "Drawer" in second and second != first, "the next control shows %r" % second
        assert len(b.find(cls="SKTooltipView")) == 1, b.find(cls="SKTooltipView")
        _tip(b, b.view3d_point(0.4, 0.5), MOUSE)
        time.sleep(0.4)
        assert _tip(b) == "", "it stays with the pointer over the 3D view"
        assert _rest(b, field)
        b.mouse_click(b.one(text="Properties", cls="SKToggleButton"), settle=0.5)
        assert _tip(b) == "", "it stays after a press"
    finally:
        _tip(b, kind=GONE)


def test_blenders_preference_turns_them_off(b):
    field = _properties(b)
    pref = "bpy.context.preferences.view.show_tooltips = %r"
    try:
        assert _rest(b, field)
        b.py(pref % False)
        b.wait_until(lambda: _tip(b) == "", timeout=4.0, what="the shown tooltip gone with the choice")
        assert _rest(b, field) == "", "a tooltip with User Tooltips off"
    finally:
        b.py(pref % True + "\nbpy.context.preferences.is_dirty = False")
        _tip(b, kind=GONE)


def test_the_number_pad_opening_takes_the_tooltip_away(b):
    """The pointer rests on the field and a finger opens its number pad: no tooltip stays."""
    field = _properties(b)
    try:
        assert _rest(b, field)
        x, y = field.center
        b.tap((x, y), settle=0.8)  # (A finger's tap opens the field's number pad.)
        assert _tip(b) == "", "the tooltip stands over what opened"
    finally:
        _tip(b, kind=GONE)
        b.key("ESC", settle=0.4)


def test_icons_without_a_text_say_their_name_and_named_buttons_nothing_twice(b):
    _properties(b)
    try:
        for cls, name in (("SKToggleButton", "Temporarily hide in viewport"),
                          ("SKToggleButton", "Lock Location X"), ("SKDecorator", "Keyframe Location"),
                          ("SKButton", "Eyedropper")):
            view = [v for v in b.find(cls=cls, text=name) if v.reachable]
            assert view, "no %s on screen" % name
            assert _rest(b, view[0], wait=0.8) == name, "%s says %r" % (name, _tip(b))
        for cls, name in (("SKButton", "Layout"), ("SKSectionHeader", "Transform")):
            view = [v for v in b.find(cls=cls, text=name) if v.reachable][0]
            assert _rest(b, view, wait=0.8) == "", "%s shows its name already" % name
        assert _rest(b, b.one(text="S", cls="SKButton")) in ("", "S")
    finally:
        _tip(b, kind=GONE)


def test_a_key_press_takes_the_tooltip_away(b):
    """Any key of a hardware keyboard, a modifier alone too, as Blender's own tooltips go; the
    pointer still rests there, and none comes back until it moves."""
    field = _properties(b)
    try:
        assert _rest(b, field)
        b.key("F5", settle=0.4)  # (Bound to nothing here.)
        assert _tip(b) == "", "the tooltip stays after a key"
        time.sleep(0.9)
        assert _tip(b) == "", "it came back by itself"
        assert _rest(b, field), "none any more after a key"
        b._keyboard(["down 225 131072 - -"])
        time.sleep(0.3)
        shown = _tip(b)
        b._keyboard(["up 225 0 - -"])
        assert shown == "", "the tooltip stays with Shift pressed"
    finally:
        _tip(b, kind=GONE)
