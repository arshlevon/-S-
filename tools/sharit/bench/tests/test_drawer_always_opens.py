# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-22, the user's rule 17) The Drawer icon always opens a drawer, also in a
workspace that has no editor for one (Sculpting: a 3D view, the Outliner and Properties, which the
dock takes). It opens with the editor last shown in a drawer this session, else the Timeline; the
drawer bar's name button changes it after.

Rule 17 (notes/ux-1221-toolbar/PLAN.md, the user on the interim build of 12-21: "when you click
it, you get a drawer, and you can change what's in the drawer"). The strip's icon calls the
frame's `touch_drawer_open` (sculpt wires it); here the call is reached from the bench
(`SHARIT_benchDrawerOpen`, `sharit_touch_layout.mm`), so this test is the frame's alone."""

import time

import workspace_steps as steps
from workspace_steps import READ_SCREEN

OPEN = ("import ctypes\n"
        "_f = ctypes.CDLL(None).SHARIT_benchDrawerOpen\n"
        "_f.argtypes = [ctypes.c_int]\n"
        "_f(%d)\n"
        "result = 1")

# The screen's areas as saved: a file written now, read back (its screens, not the session's).
SAVED = r"""
import bpy, os
path = os.path.join(bpy.app.tempdir, 'sharit_drawer_always_opens.blend')
bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
result = path
"""
READ_SAVED = r"""
import bpy
screen = bpy.data.workspaces['Sculpting'].screens[0]
result = sorted([a.ui_type, a.height] for a in screen.areas)
"""


def _on_screen(area, window):
    x, y, w, h = area["rect"]
    return x >= 0 and y >= 0 and x + w <= window[0] + 1 and y + h <= window[1] + 1 and \
        w >= 64 and h >= 64


def _types(screen):
    return sorted(a["ui_type"] for a in screen["areas"])


def _drawer_shows(b, ui_type):
    """Waits for the drawer to show `ui_type` on screen, under its bar with that editor's name."""
    def shown():
        now = b.py(READ_SCREEN)
        return any(a["ui_type"] == ui_type and _on_screen(a, now["window"]) and
                   a["type"] not in ("VIEW_3D", "OUTLINER", "PROPERTIES") for a in now["areas"])
    try:
        b.wait_until(shown, timeout=8.0, what="the drawer shows " + ui_type)
    except AssertionError:
        now = b.py(READ_SCREEN)
        raise AssertionError("in %s the drawer does not show %s: %r" % (
            now["workspace"], ui_type,
            [(a["ui_type"], a["rect"]) for a in now["areas"]]))
    b.wait_for(ident="drawer.bar", timeout=8.0)
    return b.one(ident="drawer.bar.name").text


def test_the_drawer_opens_in_sculpting_with_the_timeline_and_a_saved_file_keeps_it(b):
    b.reset()
    try:
        steps.switch_workspace(b, "Sculpting")
        before = b.py(READ_SCREEN)
        assert _types(before) == ["OUTLINER", "PROPERTIES", "VIEW_3D"], \
            "Sculpting's editors are not Blender's own three: %r" % _types(before)
        b.py(OPEN % 1)
        name = _drawer_shows(b, "TIMELINE")
        assert name == "Timeline", "the drawer's bar names %r" % name
        after = b.py(READ_SCREEN)
        assert _types(after) == ["OUTLINER", "PROPERTIES", "TIMELINE", "VIEW_3D"], \
            "one Timeline was not added to Sculpting's screen: %r" % _types(after)
        # A second open (closed, then the icon again) makes no second area.
        steps.toggle(b, "Drawer")
        b.py(OPEN % 0)
        _drawer_shows(b, "TIMELINE")
        assert _types(b.py(READ_SCREEN)) == _types(after), "a second open added an area"
        # A file saved now keeps the Timeline in Sculpting's screen (the split is Blender's own).
        path = b.py(SAVED)
        b.py("import bpy\nbpy.ops.wm.open_mainfile(filepath=%r)\nresult = 1" % path)
        time.sleep(2.0)
        saved = b.py(READ_SAVED)
        print("saved Sculpting screen (ui_type, height px):", saved)
        assert [t for t, _ in saved] == ["OUTLINER", "PROPERTIES", "TIMELINE", "VIEW_3D"], saved
    finally:
        b.reset()


def test_the_drawer_opens_with_the_editor_last_shown_in_a_drawer(b):
    b.reset()
    try:
        b.py(OPEN % 1)  # (Layout: its own Timeline; forgotten first, then shown.)
        _drawer_shows(b, "TIMELINE")
        steps.switch_workspace(b, "Animation")
        b.py(OPEN % 0)
        _drawer_shows(b, "DOPESHEET")
        b.reset()  # (A new file: Sculpting has no drawer editor again; the session goes on.)
        steps.switch_workspace(b, "Sculpting")
        b.py(OPEN % 0)
        name = _drawer_shows(b, "DOPESHEET")
        assert name == "Dope Sheet", "the drawer's bar names %r" % name
    finally:
        b.reset()
