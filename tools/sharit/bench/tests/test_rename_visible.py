# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The name is the S mark (plan decision 35, 12-05; the red seal since 12-26): as text it is
-=S=-, exactly, and VoiceOver says "S". Design: notes/interface-rename-design-1205.md. Every place
a person sees or hears the name, read as the app shows it:

- Touch's window bar: the app button is the S mark (VoiceOver "S"), its menu holds
  "About -=S=-", and no native view's text or VoiceOver label says the old name, nor reads the
  dashes ("-=S=-" as a VoiceOver label);
- About: headed by the S mark (Blender's, and Touch's native sheet), the copyright line names
  -=S=- contributors;
- the welcome sheet: its title is the S mark (VoiceOver "S", a heading), no text title;
- Preferences, as Blender lays them out: Donate's heading and text, the Interface style row;
- the app's own Info.plist: the Home Screen name and the spoken name;
- the splash image: the S mark alone, no wordmark row;
- Desktop's app menu button: the S mark, drawn by Blender's own button.
"""

import glob
import os
import plistlib
import struct
import time
import zlib

import bench
import prefs_steps as prefs
from test_list_row_toggles import _reach

OLD = "SHARiT"
NAME = "-=S=-"
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))


def _popups(b):
    return [v for v in b.views() if v.cls in b.POPUP_CLASSES]


def _close_popups(b):
    b.tap(b.view3d_point(0.4, 0.85))
    b.wait_until(lambda: not _popups(b), what="the popup closing")


def _old_name_views(b):
    """Native views whose text or VoiceOver label says the old name, or whose label is the
    dashes."""
    bad = []
    for v in b.views():
        t, l = v.get("t") or "", v.get("l") or ""
        if OLD in t or OLD in l or NAME in l:
            bad.append((v["c"], t, l))
    return bad


def _buttons(b):
    return [but for block in b.blender_ui() for but in block.get("buttons", [])]


def _texts(b):
    return [but.get("text") or "" for but in _buttons(b)]


def _red(p):
    """The mark's red: Display P3 0.918 0.2 0.137, #FF0000 in sRGB (its edges are darker)."""
    return p[0] > 180 and p[1] < 80 and p[2] < 80


def _shows_the_mark(b, view, name):
    """The S mark's red is drawn inside `view`'s frame (not the kit's stand-in, a "?" in the
    tint colour): read from the app's own picture of its window (2 pixels a point)."""
    return _marked(b, view.frame, name) > 20


def _marked(b, frame, name):
    """How many pixels in `frame` (screen points) have the mark's red."""
    return len(_red_pixels(b, frame, name))


def _red_pixels(b, frame, name):
    """The pixels in `frame` (screen points) that have the mark's red, as (x, y)."""
    x, y, w, h = frame
    path = b.shot(name)
    _, _, rows = _png_rgb(path, max_rows=int((y + h) * 2) + 2)
    return [(px, py) for py in range(int(y * 2), int((y + h) * 2))
            for px in range(int(x * 2), int((x + w) * 2)) if _red(rows[py][px])]


def test_the_app_button_is_the_s_mark_and_its_menu_names_about(b):
    """Touch's window bar: one button named "S" (the S mark; no "SHARiT" anywhere natively), and
    its menu shows "About -=S=-" (`WM_OT_splash_about`)."""
    b.reset()
    assert not _old_name_views(b), _old_name_views(b)
    app = b.one(text="S", cls="SKButton")
    assert _shows_the_mark(b, app, "rename_app_button"), "the app button doesn't draw the S mark"
    b.tap(app)
    b.wait_for(text="About " + NAME)
    assert not _old_name_views(b), _old_name_views(b)
    _close_popups(b)


def _about_lines(b):
    for block in b.blender_ui():
        if block.get("region") == "TEMPORARY" and block.get("name") == "about":
            return [but.get("text") or "" for but in block.get("buttons", [])]
    return None


def test_about_is_headed_by_the_s_mark_and_names_the_contributors(b):
    """About: Blender's About is headed by the S mark (an image; no text line says the name
    alone), its copyright line says "-=S=- contributors", nothing says the old name; Touch shows
    it as a native sheet whose title is the S mark (VoiceOver "S").

    Opened by its operator in the 3D view, not from the app button's menu: a tap on that menu's
    "About" (or "Splash Screen") row runs nothing, in main's build too (12-05, an open fault in
    the native menus' pick of an operator that opens a popup; its own job)."""
    b.reset()
    b.py("w = bpy.context.window_manager.windows[0]\n"
         "a = max([a for a in w.screen.areas if a.type == 'VIEW_3D'], key=lambda a: a.width * a.height)\n"
         "r = [r for r in a.regions if r.type == 'WINDOW'][0]\n"
         "with bpy.context.temp_override(window=w, area=a, region=r):\n"
         "    bpy.ops.wm.splash_about('INVOKE_DEFAULT')\n")
    b.wait_until(lambda: _about_lines(b), timeout=8.0, what="Blender's About")
    lines = _about_lines(b)
    assert not [t for t in lines if OLD in t], lines
    assert NAME not in lines, "a text line with the name alone: %r" % lines
    assert "Copyright \u00a9 Blender Authors and -=S=- contributors" in lines, lines
    mark = b.wait_for(ident="SHARiTInfoMark", timeout=6.0)
    assert mark.get("l") == "S", mark
    time.sleep(0.6)  # (The sheet's arrival.)
    mark = b.one(ident="SHARiTInfoMark")
    assert _shows_the_mark(b, mark, "rename_about"), "About's title doesn't draw the S mark"
    assert not _old_name_views(b), _old_name_views(b)
    close = [v for v in b.find(cls="_UIButtonBarButton") if abs(v.frame[1] - mark.frame[1]) < 40]
    assert close, "the About sheet has no close button beside its title"
    b.tap(close[-1])
    b.wait_gone(ident="SHARiTInfoMark", timeout=6.0)


def test_the_welcome_sheets_title_is_the_s_mark(b):
    """The welcome sheet (`sharit_welcome.mm`), opened as the S menu's Splash Screen does
    (`WM_OT_splash`): its title is the S mark, VoiceOver "S", a heading; nothing in it says the
    old name or reads the dashes."""
    b.reset()
    b.py("bpy.ops.wm.splash('INVOKE_DEFAULT')\n")
    mark = b.wait_for(ident="SHARiTWelcomeMark", timeout=8.0)
    assert mark.get("l") == "S", mark
    time.sleep(0.6)  # (The sheet's arrival.)
    mark = b.one(ident="SHARiTWelcomeMark")
    assert _shows_the_mark(b, mark, "rename_welcome"), "the welcome sheet's title doesn't draw the S mark"
    assert not _old_name_views(b), _old_name_views(b)
    assert not b.find(text=OLD), "a text title with the old name"
    # The sheet's close button (the bar's button, as test_panel_lifetime.py closes it).
    close = [v for v in b.find(cls="_UIButtonBarButton")
             if abs(v.frame[1] - mark.frame[1]) < 40]
    assert close, "the welcome sheet has no close button beside its title"
    b.tap(close[-1])
    b.wait_gone(ident="SHARiTWelcomeMark", timeout=6.0)


def test_preferences_say_the_name_as_text(b):
    """Preferences in Touch, as Blender lays them out: Donate's heading "Support -=S=-" and its
    text; the Interface section's style row offers "-=S=-" beside Desktop and Touch."""
    b.reset()
    section = b.py("result = bpy.context.preferences.active_section")
    try:
        # (Blender's own Preferences at Buy Me Coffee, opened by script: the sheet's is native.)
        prefs.open_blender_by_script(b, "DONATE")
        b.wait_until(lambda: any(t.startswith(NAME + " is free") for t in _texts(b)), timeout=6.0,
                     what="the Donate panel's text")
        texts = _texts(b)
        assert not [t for t in texts if OLD in t], texts
        # The panel's heading is its label (drawn by the panel, not a button).
        assert b.py("result = bpy.types.USERPREF_PT_donate.bl_label") == "Support " + NAME
        b.py("bpy.context.preferences.active_section = 'INTERFACE'\n")
        b.wait_until(lambda: {"Desktop", "Touch", NAME} <= set(_texts(b)), timeout=6.0,
                     what="the style row with -=S=-")
        assert not [t for t in _texts(b) if OLD in t], _texts(b)
        assert not _old_name_views(b), _old_name_views(b)
        prefs.close_blender(b)
    finally:
        b.py("bpy.context.preferences.active_section = %r\n" % section)


def test_the_menus_and_operators_say_the_name_as_text(b):
    """What Blender shows as menu items and tooltips, read from Blender: Quit, About, the style
    switch's names and question, the Website link."""
    b.reset()
    got = b.py(
        "import bpy\n"
        "style = bpy.types.PreferencesView.bl_rna.properties['interface_style'].enum_items['NATIVE_IOS']\n"
        "result = [bpy.ops.wm.quit_blender.get_rna_type().name,\n"
        "          bpy.ops.wm.splash_about.get_rna_type().name,\n"
        "          bpy.ops.wm.splash_about.get_rna_type().description,\n"
        "          style.name, style.description,\n"
        "          bpy.types.TOPBAR_MT_blender.bl_label]\n")
    assert got == ["Quit " + NAME, "About " + NAME, "Open a window with information about this app",
                   NAME, "The app's own interface: native iPadOS controls over the 3D Viewport",
                   NAME], got


def test_the_apps_name_and_spoken_name(b):
    """Info.plist: the Home Screen name -=S=- (read from the plist the build ships: the bench's
    packaging names each copy "SHARiT bench N"), and in the packaged app VoiceOver and Siri say
    "S", and the Bluetooth question doesn't name it (iPadOS shows the name above it)."""
    with open(os.path.join(REPO, "release", "ios", "Blender.app", "Info.plist"), "rb") as f:
        shipped = plistlib.load(f)
    assert shipped["CFBundleDisplayName"] == NAME, shipped["CFBundleDisplayName"]
    plists = glob.glob(os.path.join(bench.APP, "Wrapper", "*.app", "Info.plist"))
    assert len(plists) == 1, plists
    with open(plists[0], "rb") as f:
        info = plistlib.load(f)
    assert info["CFBundleSpokenName"] == "S", info.get("CFBundleSpokenName")
    assert OLD not in info["NSBluetoothAlwaysUsageDescription"]


def _png_rgb(path, max_rows=None):
    """A non-interlaced 8- or 16-bit RGB or RGBA PNG's pixels: (width, height, rows of (r, g, b),
    8 bits each); only the first `max_rows` rows when given. (The app's pictures are 16-bit.)"""
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat, width = 8, b"", 0
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            width, height, depth, color = struct.unpack(">IIBB", body[:10])
            assert depth in (8, 16) and color in (2, 6) and body[12] == 0, \
                "not 8/16-bit RGB(A), or interlaced"
            channels = (3 if color == 2 else 4) * (depth // 8)
            step = depth // 8
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    raw = zlib.decompress(idat)
    stride = width * channels
    rows, prev = [], bytearray(stride)
    for y in range(height if max_rows is None else min(height, max_rows)):
        f = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - channels] if i >= channels else 0
            c = prev[i - channels] if i >= channels else 0
            up = prev[i]
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + up) & 255
            elif f == 3:
                line[i] = (line[i] + (a + up) // 2) & 255
            elif f == 4:
                p = a + up - c
                pa, pb, pc = abs(p - a), abs(p - up), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else up if pb <= pc else c)) & 255
        rows.append([tuple(line[x * channels + c * step] for c in range(3)) for x in range(width)])
        prev = line
    return width, height, rows


def test_the_splash_is_the_s_mark_alone(b):
    """`release/datafiles/splash.png` (made by `release/ios/tools/make_splash.swift`): black with
    the S mark's red in the middle, and nothing below the mark (the old wordmark's row)."""
    w, h, rows = _png_rgb(os.path.join(REPO, "release", "datafiles", "splash.png"))
    assert (w, h) == (1000, 500)

    lit_rows = [y for y in range(h) if any(_red(rows[y][x]) for x in range(0, w, 2))]
    assert lit_rows, "no red in the splash"
    top, bottom = min(lit_rows), max(lit_rows)
    assert 40 < top and bottom < 460, "the mark is not centred: rows %d-%d" % (top, bottom)
    assert abs((top + bottom) / 2.0 - h / 2.0) < 12, "rows %d-%d" % (top, bottom)
    # One shape, top to bottom: the old splash's wordmark sat under the mark with black between.
    gaps = [y for y in range(top, bottom + 1) if y not in set(lit_rows)]
    assert not gaps, "black rows between red ones (a second row of drawing): %d" % len(gaps)
    below = [rows[y][x] for y in range(bottom + 6, h) for x in range(0, w, 4)]
    assert all(max(p) < 24 for p in below), "something is drawn below the mark"


def test_desktops_app_menu_button_draws_the_mark(b):
    """Desktop's top bar: its first button (`TOPBAR_MT_blender`) draws the S mark from vectors
    (`sharit_app_mark.cc`): red strokes, thin ones, not an empty button nor a filled one."""
    b.reset("CLASSIC")
    try:
        def button():
            return [but["f"] for but in _buttons(b) if but.get("menu") == "TOPBAR_MT_blender"]
        b.wait_until(button, what="the app menu's button")
        time.sleep(0.6)
        frame = button()[0]
        red = _marked(b, frame, "mark_desktop_button")
        share = red / (frame[2] * frame[3] * 4.0)
        print("DESKTOP BUTTON %s: %d red pixels, %.3f of it" % (frame, red, share), flush=True)
        assert red > 60, "Desktop's app menu button doesn't draw the mark: %d red pixels" % red
        assert share < 0.4, "Desktop's app menu button is filled with red: %.2f" % share
    finally:
        b.reset("TOUCH")


def test_the_mark_in_touchs_bar_is_as_tall_as_its_neighbors(b):
    """Touch's window bar: the seal's strokes are narrow and thin, so the mark is drawn in the same
    square as the icons beside it, 24 pt tall with its faint ends (12-26). Its button is as large
    as New's beside it, and a finger reaches it as far."""
    b.reset()
    app, new = b.one(text="S", cls="SKButton"), b.one(text="New", cls="SKButton")
    ys = [y for _x, y in _red_pixels(b, app.frame, "mark_touch_button")]
    assert ys, "no red in the app button"
    tall = (max(ys) - min(ys) + 1) / 2.0
    reach = _reach(b, [app, new])
    print("TOUCH MARK %.1f pt tall in %s, New %s, a finger reaches %s" % (
        tall, app.frame, new.frame, reach), flush=True)
    assert 21.5 <= tall <= 25.0, "the mark is %.1f pt tall" % tall
    assert tuple(app.frame[2:]) == tuple(new.frame[2:]), (app.frame, new.frame)
    assert min(reach[0]) >= min(reach[1]), "S and New: a finger reaches %s" % reach
