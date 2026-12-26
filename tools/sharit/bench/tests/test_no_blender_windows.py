# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-15: "Fix them first") Preferences and the Info log never open one of
Blender's windows in Touch.

Blender's `screen.userpref_show` (Edit > Preferences..., a panel's "Open Preferences...",
Ctrl-Comma) and `screen.info_log_show` (a click on a report in the status bar) each open a
temporary window; on the iPad that was a floating panel with Blender's own editor inside. In Touch
they show Touch's own: the Preferences sheet the gear opens, at the section asked for, and the
Reports list (Menus > Reports...).

Preferences by touch through Touch's Menus > Edit. The Info log's operator has no control in Touch
(Touch has no status bar), so it is called as its click calls it."""

import time

import prefs_steps as prefs
import test_usd as usd
from workspace_steps import MENU_ROW

WINDOWS = ("result = [[w.screen.name, [a.type for a in w.screen.areas if a.width > 1]] "
           "for w in bpy.context.window_manager.windows]")
IN_MAIN = """
w = bpy.context.window_manager.windows[0]
a = max(w.screen.areas, key=lambda a: a.width * a.height)
r = next(r for r in a.regions if r.type == 'WINDOW')
with bpy.context.temp_override(window=w, area=a, region=r):
    %s
"""


def _one_window(b):
    windows = b.py(WINDOWS, window=False)
    assert len(windows) == 1, "a second Blender window opened: %r" % (windows,)
    assert not b.find(ident="SHARiTPanelDone", shown=False), "a Blender window's panel is up"
    other = [r for r in b.blender_drawn() if r.get("window")]
    assert not other, "another window's regions in the ledger: %r" % (other,)


def test_edit_preferences_is_touchs_own_sheet(b):
    b.reset()
    try:
        b.tap(usd._top_button(b, "Menus"))
        b.tap(b.wait_for(text="Edit", cls=MENU_ROW, timeout=4.0))
        b.tap(b.wait_for(text="Preferences...", cls=MENU_ROW, timeout=4.0))
        b.wait_for(ident=prefs.SIDEBAR, timeout=8.0)
        b.wait_still(b.one(ident=prefs.SIDEBAR))
        time.sleep(0.6)  # (UIKit takes no touch while a sheet is still presenting.)
        _one_window(b)
        prefs.close_native(b)
        b.wait_gone(ident=prefs.SIDEBAR, timeout=6.0)
        _one_window(b)
    finally:
        b.reset()


SECTION = "result = bpy.context.preferences.active_section"
SET_SECTION = "bpy.context.preferences.active_section = %r\nresult = 1"


def _sheet_comes_and_goes(b):
    b.wait_for(ident=prefs.SIDEBAR, timeout=8.0)
    b.wait_still(b.one(ident=prefs.SIDEBAR))
    time.sleep(0.6)  # (UIKit takes no touch while a sheet is still presenting.)
    _one_window(b)
    prefs.close_native(b)
    b.wait_gone(ident=prefs.SIDEBAR, timeout=6.0)
    _one_window(b)


def _edit_preferences(b):
    b.tap(usd._top_button(b, "Menus"))
    b.tap(b.wait_for(text="Edit", cls=MENU_ROW, timeout=4.0))
    b.tap(b.wait_for(text="Preferences...", cls=MENU_ROW, timeout=4.0))
    _sheet_comes_and_goes(b)


def test_preferences_open_after_a_section_touch_has_not(b):
    """-=S=- (interface, 12-25) The section last used is Keymap (seen in Classic Desktop), which
    Touch's Preferences leaves out: Edit > Preferences... gave no sheet then. The same for an
    operator that asks for Keymap by name (an add-on's button)."""
    b.reset()
    # (Read as "" when the section kept is one Blender hides now.)
    section = b.py(SECTION, window=False) or "INTERFACE"
    try:
        b.py(SET_SECTION % "KEYMAP", window=False)
        _edit_preferences(b)
        b.py(IN_MAIN % "bpy.ops.screen.userpref_show('INVOKE_DEFAULT', section='KEYMAP')",
             window=False)
        _sheet_comes_and_goes(b)
    finally:
        b.py(SET_SECTION % section, window=False)
        b.reset()


def test_preferences_open_from_a_file_with_keymap_last(b):
    """-=S=- (interface, 12-25) The same with Keymap kept in the preferences file the app starts
    with (one saved by an earlier version)."""
    b.reset()
    section = b.py(SECTION, window=False) or "INTERFACE"
    save = "\nbpy.ops.wm.save_userpref()"
    try:
        b.py(SET_SECTION % "KEYMAP" + save, window=False)
        b.quit()
        b.launch()
        b.reset()
        assert b.py(SECTION, window=False) == "KEYMAP"
        _edit_preferences(b)
    finally:
        b.launch()
        b.py(SET_SECTION % section + save, window=False)
        b.reset()


def test_a_panels_open_preferences_goes_to_that_section_of_the_sheet(b):
    """The operator with a section (the 3D view's shading popover's "Open Preferences..." asks
    for Lights): the sheet at that section, no window."""
    b.reset()
    section = b.py("result = bpy.context.preferences.active_section", window=False)
    try:
        b.py(IN_MAIN % "bpy.ops.screen.userpref_show('INVOKE_DEFAULT', section='LIGHTS')",
             window=False)
        b.wait_for(ident=prefs.SIDEBAR, timeout=8.0)
        b.wait_still(b.one(ident=prefs.SIDEBAR))
        time.sleep(0.6)  # (UIKit takes no touch while a sheet is still presenting.)
        _one_window(b)
        assert b.py("result = bpy.context.preferences.active_section", window=False) == "LIGHTS"
        prefs.close_native(b)
    finally:
        # (The section is kept with the preferences: the next test that opens Blender's own
        # Preferences without naming one would open at Lights.)
        b.py("bpy.context.preferences.active_section = %r\nresult = 1" % section, window=False)
        b.reset()


def test_the_info_log_is_the_reports_list(b):
    b.reset()
    try:
        before = len([v for v in b.views() if v.cls in b.POPUP_CLASSES])
        b.py(IN_MAIN % "bpy.ops.screen.info_log_show('INVOKE_DEFAULT')", window=False)
        b.wait_until(lambda: len([v for v in b.views() if v.cls in b.POPUP_CLASSES]) > before,
                     timeout=6.0, what="the native Reports list")
        _one_window(b)
        time.sleep(0.3)
    finally:
        b.reset()
