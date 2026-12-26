# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (usd, 12-25, rule 50) Show Input (Preferences > Input): every touch, Pencil stroke, mouse
button, scroll and key drawn on the screen, for tutorial videos (`sharit_show_input.mm`).

It only looks: the same touches, buttons and keys do the same with it on as with it off; its window
takes no touch and is never key; what a text field takes is never shown. The bench cannot make
UIKit's hover and scroll events: `b.pointer("move"/"wheel"/"scroll")` hands them to Show Input by a
door of its own, so that a real mouse's hover and wheel reach it is for a person's hands."""

import base64
import io
import math
import struct
import time
import wave

import prefs_steps
import test_drawer_file_browser_system as files
import test_header_popovers_by_touch as popovers
import test_keyboard as kb
import test_menu_invoke as menus
import test_sound as sound
import test_typing_gives_the_keyboard_back as typing

SET = "bpy.context.preferences.inputs.%s = %r\nresult = 1"
WINDOW = "SHShowInputWindow"
VIEW = ("_a = max([a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D'],"
        " key=lambda a: a.width * a.height)\n_v = _a.spaces.active.region_3d\n"
        "result = [round(_v.view_distance, 3)] + [round(v, 3) for v in _v.view_location]"
        " + [round(v, 3) for v in _v.view_rotation]")


def _on(b, on=True, sounds=False):
    b.SHOW_INPUT = on  # (What `reset` puts it to: a test borrowed here resets in its middle.)
    b.py(SET % ("show_input", on), window=False)
    b.py(SET % ("use_show_input_sounds", sounds), window=False)
    b.wait_until(lambda: (b.show_input() is not None) == on, timeout=5.0,
                 what="Show Input %s" % ("on" if on else "off"))


def _shown(test):
    """The test with Show Input on, off again at its end whatever happens."""
    def run(b):
        b.reset("TOUCH")
        try:
            _on(b)
            test(b)
        finally:
            _on(b, False)
    run.__name__ = test.__name__
    run.__doc__ = test.__doc__
    return run


# Show Input's state, sampled inside the app by a timer of Blender's while a touch script plays: the
# bench's own requests are not answered before the script's end. (`show_input_dev` returns a
# `std::string`: 24 bytes, its last one the length, or with its top bit set a pointer and a length.)
SAMPLE = r"""
import ctypes
_ns = bpy.app.driver_namespace
_ns['sharit_shown'] = []
_ns['sharit_showing'] = True
class _Str(ctypes.Structure):
    _fields_ = [('p', ctypes.c_uint64), ('n', ctypes.c_uint64), ('cap', ctypes.c_uint64)]
_f = getattr(ctypes.CDLL(None),
             '_ZN7blender2ed6sharit14show_input_devERKNSt3__112basic_stringIcNS2_'
             '11char_traitsIcEENS2_9allocatorIcEEEEffffl')
_f.restype = _Str
_f.argtypes = [ctypes.POINTER(_Str)] + [ctypes.c_float] * 4 + [ctypes.c_long]
_free = ctypes.CDLL(None).free
_free.argtypes = [ctypes.c_void_p]
def _state():
    r = _f(ctypes.byref(_Str()), 0, 0, 0, 0, 0)
    if r.cap >> 63:
        text = ctypes.string_at(r.p, r.n)
        _free(r.p)
        return text.decode()
    return ctypes.string_at(ctypes.byref(r), r.cap >> 56).decode()
def _sample():
    ns = bpy.app.driver_namespace
    if not ns.get('sharit_showing'):
        return None
    ns['sharit_shown'].append(_state())
    return 0.02
bpy.app.timers.register(_sample, first_interval=0.0)
"""


def seen(b, samples):
    """What Show Input showed at every fiftieth of a second while the touch script `samples`
    plays: no single moment is counted on, on a busy Mac."""
    b.py(SAMPLE)
    try:
        b.touch(samples)
    finally:
        said = b.py("_ns = bpy.app.driver_namespace\n_ns['sharit_showing'] = False\n"
                    "result = _ns.pop('sharit_shown')")
    out = [dict(p.split(":", 1) for p in t.split(";")[1:]) for t in said if t != "off"]
    words = ("keys", "mods", "keys_at", "sign_at")
    out = [{k: v if k in words else int(v) for k, v in s.items()} for s in out]
    assert len(out) > 3, "the sampling saw too little: %r" % (said,)
    return out


def _held(p, ms, *kind):
    return [(0, 1, "b", p[0], p[1]) + kind, (ms, 1, "e", p[0], p[1]) + kind]


def test_off_there_is_nothing(b):
    """Off, as it comes: no window of its own; on, one, not key; off again, gone."""
    b.reset("TOUCH")
    assert b.py("p = bpy.types.PreferencesInput.bl_rna.properties\n"
                "result = [p[n].default for n in ('show_input', 'use_show_input_sounds')]"
                ) == [False] * 2
    assert b.show_input() is None
    try:
        _on(b)
        s = b.show_input()
        assert s["key"] == 0 and s["above"] == 0 and s["looks"] >= 3, s
    finally:
        _on(b, False)
    assert b.show_input() is None


LOOK = r"""
import ctypes
def _text(o):
    return (_msg(o, b'UTF8String', restype=ctypes.c_char_p) or b'').decode() if o else ''
def _each(a):
    return [_msg(a, b'objectAtIndex:', i, argtypes=(ctypes.c_ulong,))
            for i in range(_msg(a, b'count', restype=ctypes.c_ulong) if a else 0)]
_names, _looks = [], 0
for _w in _each(_msg(_scene, b'windows')):
    _names.append(_text(_msg(_w, b'description')).split(':')[0].strip('<'))
    _looks += sum(_text(_msg(_g, b'name')) == 'sharit.show_input'
                  for _g in _each(_msg(_w, b'gestureRecognizers')))
_session = _msg(_objc.objc_getClass(b'AVAudioSession'), b'sharedInstance')
result = [_names, _looks, _text(_msg(_session, b'category'))]
"""


def _look(b):
    """The app's windows, Show Input's recognizers on them, and the audio session's category, asked
    of UIKit itself."""
    return b.py(b._OBJC + LOOK, window=False)


def test_off_no_window_recognizer_or_sound_session(b):
    """Off is the default, and then nothing of it exists: asked of UIKit itself, not of Show
    Input. Also with Input Sounds left on under it, after taps, and after it was on."""
    b.reset("TOUCH")
    at = b.view3d_point(0.2, 0.3)
    names, looks, category = _look(b)
    assert WINDOW not in names and looks == 0, (names, looks)
    try:
        b.py(SET % ("use_show_input_sounds", True), window=False)
        b.tap(at)
        b.key("F5")
        assert _look(b) == [names, 0, category], _look(b)
        _on(b, sounds=True)
        b.tap(at)
        now = _look(b)
        assert WINDOW in now[0] and now[1] >= 3, "the test does not see it when on: %r" % (now,)
    finally:
        _on(b, False)
    after = _look(b)
    assert after[:2] == [names, 0], after


@_shown
def test_fingers_and_taps(b):
    """Two fingers: two marks; lifted, none; a tap counts as one, a hold as a hold."""
    p, q = b.view3d_point(0.35, 0.3), b.view3d_point(0.6, 0.3)
    s = seen(b, [(0, 1, "b") + p, (0, 2, "b") + q, (2000, 1, "e") + p, (2000, 2, "e") + q])
    assert max(v["fingers"] for v in s) == 2, s
    assert b.show_input()["fingers"] == 0
    was = b.show_input()["taps"]
    b.tap(p, settle=0.4)
    assert b.show_input()["taps"] == was + 1
    was = b.show_input()["holds"]
    seen(b, _held(p, 1500))
    assert b.show_input()["holds"] == was + 1


@_shown
def test_the_pencil(b):
    """The Pencil's tip has its own mark, also above the glass; its double tap is a word."""
    p = b.view3d_point(0.4, 0.3)
    s = seen(b, _held(p, 2000, 0.5))
    assert max(v["pencil"] for v in s) == 1 and not any(v["fingers"] for v in s), s
    assert b.show_input(pencil=p)["hover"] == 1


@_shown
def test_a_resting_hand_shows_nothing(b):
    """Pencil mode: a finger on the canvas while the Pencil is down is a resting hand: no mark."""
    b.work_with("PENCIL")
    p, q = b.view3d_point(0.35, 0.3), b.view3d_point(0.6, 0.45)
    s = seen(b, [(0, 1, "b") + p + (0.5,), (150, 2, "b") + q, (2000, 2, "e") + q,
                 (2050, 1, "e") + p + (0.0,)])
    assert max(v["pencil"] for v in s) == 1 and not any(v["fingers"] for v in s), s


@_shown
def test_the_mouse_and_its_buttons(b):
    """The drawn mouse comes with the pointer; the button held is lit; the wheel turns."""
    p = b.view3d_point(0.4, 0.3)
    b.mouse_move(p)
    s = b.show_input()
    assert (s["mouse"], s["buttons"]) == (1, 0), s
    for button, mask in (("LEFT", 1), ("RIGHT", 2), ("MIDDLE", 4)):
        s = seen(b, _held(p, 2000, "p%d" % mask))
        # (That button alone, though UIKit's mask has the primary with it: `pointer_buttons_for`.)
        lit = {v["buttons"] for v in s} - {0}
        if button != "RIGHT" or lit:  # (Its menu may end the press before it is asked.)
            assert lit == {mask}, (button, s)
        assert b.show_input()["buttons"] == 0
        b.key("ESC")
    b.wheel(p, 2)
    assert b.show_input()["scroll"] == 1
    b.wait_until(lambda: b.show_input()["mouse"] == 0, timeout=8.0, what="the mouse's sign gone")


@_shown
def test_keys(b):
    """The keys Blender gets are shown, with their modifiers, and go again."""
    kb._touch_the_view(b)
    b.key("g", settle=0.05)
    b.key("x", settle=0.05)
    assert b.show_input()["keys"] == "G|X"
    b.key("ESC", settle=0.0)
    b.wait_until(lambda: b.show_input()["keys"] == "", timeout=5.0, what="the keys gone")
    b.key("z", ctrl=True, settle=0.0)
    assert b.show_input()["keys"] == "Ctrl+Z"


@_shown
def test_typing_is_never_shown(b):
    """Typed text shows nowhere: a field of ours, Blender's Text Editor, a text object."""
    b.wait_until(lambda: b.show_input()["keys"] == "", timeout=4.0, what="no key shown")
    typing._outliner_search(b)
    b.type_keys("Secret")
    assert b.show_input()["keys"] == "", b.show_input()
    b.reset("TOUCH")
    b.py("bpy.ops.object.text_add()\nbpy.ops.object.mode_set(mode='EDIT')\nresult = 1")
    b.mouse_move(b.view3d_point(0.4, 0.3))
    b.type_keys("secret")
    assert b.show_input()["keys"] == "", b.show_input()
    # (Blender keeps the text when Edit Mode ends.)
    body = b.py("bpy.ops.object.mode_set(mode='OBJECT')\nresult = bpy.context.object.data.body")
    assert body.endswith("secret"), body


def _acts(b):
    """What the same input does: a tap, a drag, two and three fingers, buttons, the wheel, keys."""
    b.reset("TOUCH")
    out = []
    kb._touch_the_view(b)
    out.append(b.py(kb.LOCATION))
    kb._move_by_keys(b)
    out.append(b.py(kb.LOCATION))
    p, q = b.view3d_point(0.3, 0.3), b.view3d_point(0.5, 0.45)
    b.two_finger_drag(p, q)
    out.append(b.py(VIEW))
    b.mouse_drag(p, q, "MIDDLE")
    out.append(b.py(VIEW))
    b.wheel(p, 2)
    out.append(b.py(VIEW))
    b.mouse_click(b.view3d_point(0.1, 0.2))
    out.append(b.py("result = sorted(o.name for o in bpy.context.selected_objects)"))
    b.mouse_click(p, "RIGHT", settle=0.8)
    out.append(sorted({v.cls for v in b.views()} & set(b.POPUP_CLASSES)))
    return out


def test_input_does_the_same_with_it_on(b):
    """It changes no input: the same acts end the same, with it off and with it on."""
    off = _acts(b)
    try:
        _on(b, sounds=True)
        on = _acts(b)
        s = b.show_input()
        assert s["key"] == 0 and s["sounds"] > 0, s
    finally:
        _on(b, False)
    assert on == off, "off %r\non %r" % (off, on)


@_shown
def test_above_the_preferences(b):
    """Above a window that opens over the app, which opens as it does without it, and is key."""
    b.py("bpy.ops.screen.userpref_show('INVOKE_DEFAULT')", window=True)
    time.sleep(1.5)
    s = b.show_input()
    assert s["above"] == 0 and s["key"] == 0, s
    # Closed as a person does; its window goes too (the bench's reset takes the sheet only, and a
    # window left behind took every later touch), and a tap reaches the app again.
    prefs_steps.close_native(b)
    b.wait_until(lambda: not b.find(cls="SHPreferencesWindow"), what="the window out of the way")
    assert b.one(text="Outliner", cls="SKToggleButton").reachable


@_shown
def test_the_mouse_shows_in_a_drag_with_modifiers(b):
    """While a button is held in a drag the drawn mouse stays, its button lit, and says which
    modifiers are held (Shift, Ctrl, Alt)."""
    p, q = b.view3d_point(0.35, 0.3), b.view3d_point(0.55, 0.4)
    line = [s + ("p4",) for s in b._line(p, q, 2000, 0, 1, 0)] + [(2200, 1, "e") + q + ("p4",)]
    s = seen(b, line)
    assert any((v["mouse"], v["buttons"]) == (1, 4) for v in s), s
    for mods, said in ((("shift",), "Shift"), (("ctrl",), "Ctrl"), (("ctrl", "alt"), "Ctrl+Alt")):
        b.pointer("move", p, mods=mods)
        assert b.show_input()["mods"] == said, (mods, b.show_input())
    b.pointer("move", p)
    assert b.show_input()["mods"] == "", b.show_input()


def _with_it_on(act):
    """An existing test of an opening and closing, whole, with Show Input on."""
    def run(b):
        try:
            b.reset("TOUCH")
            _on(b, sounds=True)
            act(b)
            s = b.show_input()
            assert s is not None and s["key"] == 0 and s["above"] == 0, s
        finally:
            _on(b, False)
    return run


test_a_sheet_opens_and_closes_with_it_on = _with_it_on(
    menus.test_splash_screen_in_the_app_menu_shows_the_welcome_sheet)
test_a_menu_opens_and_closes_with_it_on = _with_it_on(menus.test_about_in_the_app_menu_shows_about)
test_a_popover_opens_and_closes_with_it_on = _with_it_on(
    popovers.test_shading_shadow_settings_are_native_by_touch)
test_the_file_browser_opens_with_it_on = _with_it_on(
    files.test_the_drawers_file_browser_is_ipados_own_with_the_apps_accent)


def _z_pie(b):
    kb._touch_the_view(b)
    assert typing._z_acts(b), "Z opened nothing"


test_a_pie_opens_and_closes_with_it_on = _with_it_on(_z_pie)


def test_playback_goes_on_under_input_sounds(b):
    """Blender's own sound keeps its audio session: taps with sounds on while the timeline plays
    leave the playback running at the scene's rate; and it starts again after a sound of ours."""
    b.reset("TOUCH")
    try:
        _on(b, sounds=True)
        # A sound of ours first: the session is ours, then Blender's.
        b.tap(b.view3d_point(0.2, 0.3))
        # (Before Play: Blender starts the clock it follows with the playback. Set while it plays,
        # the frame stands, with Show Input off too.)
        b.py("bpy.context.scene.sync_mode = 'AUDIO_SYNC'\nresult = 1")
        sound._playing_from(b, 20)
        was = b.show_input()["sounds"]
        f0, t0 = b.py("import time\nresult = [bpy.context.scene.frame_current, time.monotonic()]")
        for i in range(4):
            b.tap(b.view3d_point(0.2, 0.3), settle=0.3)
            state = sound._sound(b)
            assert state["playback"] == "playing" and state["session_active"], (i, state)
            assert b.show_input()["ambient"] == 0, b.show_input()
        f1, t1 = b.py("import time\nresult = [bpy.context.scene.frame_current, time.monotonic()]")
        assert b.show_input()["sounds"] == was + 4
        fps = b.py("r = bpy.context.scene.render\nresult = r.fps / r.fps_base")
        rate = (f1 - f0) / (t1 - t0)
        assert abs(rate - fps) < fps * 0.15, (rate, fps)
    finally:
        sound._stop_if_playing(b)
        sound._drop_notes(b)
        _on(b, False)


def _sound_made(b, kind, version):
    """One of Show Input's sounds as the app makes it: its samples, -1 to 1, and its rate."""
    words = b._answered("sharit_pointer_request", "sharit_pointer.txt",
                        ["show_input sound %d %d" % (kind, version)], "a sound of Show Input's")
    data = base64.b64decode([w[5:] for w in words if w.startswith("took=")][0])
    with wave.open(io.BytesIO(data)) as w:
        assert w.getnchannels() == 1 and w.getsampwidth() == 2
        n, rate = w.getnframes(), w.getframerate()
        return [v / 32768.0 for v in struct.unpack("<%dh" % n, w.readframes(n))], rate


def _share_above(samples, rate, hz):
    """The part of the sound's energy above `hz` (every 40 Hz from 20 Hz to 16 kHz)."""
    low = high = 0.0
    for f in range(20, 16000, 40):
        k = 2.0 * math.cos(2.0 * math.pi * f / rate)
        a = c = 0.0
        for v in samples:  # (Goertzel: the energy at one pitch.)
            a, c = v + k * a - c, a
        power = a * a + c * c - k * a * c
        if f > hz:
            high += power
        else:
            low += power
    return high / (low + high)


@_shown
def test_the_input_sounds_are_soft(b):
    """The user, 12-25, of the first ones: "very abrasive and harsh". So: quiet, nothing sharp in
    them, a soft beginning, an end without a step, and the Pencil's, which comes with every
    stroke, the quietest."""
    peaks = {}
    for kind, name in enumerate(("finger", "Pencil", "mouse")):
        made = [_sound_made(b, kind, version) for version in range(4)]
        assert len(set(tuple(s) for s, _ in made)) == 4, "%s: the same sound twice" % name
        for samples, rate in made:
            peak = max(abs(v) for v in samples)
            assert 0.03 < peak < 0.2, "%s: its peak is %.3f" % (name, peak)
            start = max(abs(v) for v in samples[:int(rate * 0.0005)])
            assert start < 0.1 * peak, "%s begins at once: %.3f of its peak in the first half " \
                                       "millisecond" % (name, start / peak)
            assert abs(samples[-1]) < 0.001, "%s ends with a step: %.4f" % (name, samples[-1])
            assert len(samples) < 0.3 * rate, "%s lasts %.2f s" % (name, len(samples) / rate)
            peaks[name] = max(peaks.get(name, 0.0), peak)
        sharp = _share_above(made[0][0], rate, 2000)
        assert sharp < 0.001, "%s: %.2f%% of it is above 2 kHz" % (name, 100 * sharp)
        assert _share_above(made[0][0], rate, 900) < 0.05, "%s is high" % name
    assert peaks["Pencil"] < min(peaks["finger"], peaks["mouse"]), peaks


def _box(text):
    x, y, w, h = [float(v) for v in text.split(",")]
    return x, y, x + w, y + h


@_shown
def test_the_drawn_mouse_stays_whole_on_the_screen(b):
    """Left of the pointer (menus open to its right); at the left edge on its other side; whole at
    every edge and corner, with modifiers under it too."""
    w, h = [v for v in b.views() if v.cls == "GHOSTUIWindow"][0].frame[2:]
    for x in (3, 40, w / 2, w - 3):
        for y in (3, h / 2, h - 3):
            for mods in ((), ("ctrl", "alt", "shift")):
                b.pointer("move", (x, y), mods=mods, settle=0.02)
                l, t, r, u = _box(b.show_input()["sign_at"])
                assert l >= 0 and t >= 0 and r <= w and u <= h, ((x, y), mods, (l, t, r, u))
                assert not (l <= x <= r and t <= y <= u), "under the mouse: %s" % ((x, y),)
                if x == w / 2:
                    assert r < x, (l, r, x)


@_shown
def test_the_keys_never_cover_a_bar_or_the_drawer(b):
    """The badge stands above the drawer, and above whatever row of buttons is low on the
    screen (a tool's bar that the key itself opened too)."""
    def clear():
        l, t, r, u = _box(b.show_input()["keys_at"])
        for v in b.views():
            x, y, w, h = v.frame
            over = x < r and x + w > l and y < u and y + h > t
            if over and v.cls.startswith("SK") and "Button" in v.cls:
                raise AssertionError("over %r at %s: %s" % (v.text, v.frame, (l, t, r, u)))
        return u
    b.key("F5", settle=0.05)
    low = clear()
    b.tap(b.one(text="Drawer", cls="SKToggleButton"))
    bar = b.wait_for(ident="drawer.bar")
    b.key("F5", settle=0.05)
    assert clear() <= bar.frame[1] < low + 200, bar.frame
    b.tap(b.one(text="Drawer", cls="SKToggleButton"))
    b.wait_until(lambda: not b.find(ident="drawer.bar"), what="the drawer closed")
    kb._touch_the_view(b)
    b.tap(b.world_point((0, 0, 0)))
    b.key("g", settle=0.4)
    try:
        clear()
    finally:
        b.key("ESC")


@_shown
def test_a_trail_never_covers_a_brush_stroke(b):
    """The Pencil's trail shows in Object Mode; in a mode of brushes (Sculpt, Grease Pencil Draw)
    the stroke itself is the trail, and none of ours lies over it. A finger that turns the view
    there keeps its own."""
    def drag(p, *force):
        was = b.show_input()["trails"]
        q = (p[0] + 160, p[1] + 60)
        b.touch([s + force for s in b._line(p, q, 400, 0, 1, 100)])
        return b.show_input()["trails"] - was
    p = b.view3d_point(0.35, 0.4)
    assert drag(p, 0.6) > 5
    b.py("bpy.ops.object.mode_set(mode='SCULPT')\nresult = 1")
    time.sleep(1.0)
    assert drag(p, 0.6) == 0
    assert drag(p) > 5, "the finger's (Pencil mode: it turns the view)"
    b.py("bpy.ops.object.mode_set(mode='OBJECT')\n"
         "bpy.ops.object.grease_pencil_add(type='EMPTY')\n"
         "bpy.ops.object.mode_set(mode='PAINT_GREASE_PENCIL')\nresult = 1")
    time.sleep(1.0)
    assert drag(p, 0.6) == 0
