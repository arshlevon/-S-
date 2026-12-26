# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-25) Project Settings is left out of Touch for now; Desktop keeps it.

Blender's `screen.project_settings_show` opens a temporary window with Blender's own Project
editor. A person reached it with a project open: File > Project > New... opened it by itself once
the project was made, Menu Search had Project > Settings..., and a project's asset library had
"Open Project Settings" on its card in Preferences. In Touch the operator refuses, with a sentence
that says where it opens, New... ends with the project made, and the row and the button are not
there. In Desktop style all of it is Blender's.

Set Stereo 3D's Time Sequential (Window menu, with Stereoscopy on) made a second main window: in
Touch it refuses too, and the window's display stays as it was. The other modes work.

Blender's manual: Files > Projects; Interface > Window System > Topbar (Window menu)."""

import time

import prefs_steps as prefs
import test_core as core
import test_no_blender_windows as nbw
import test_operator_dialogs_native as dialogs
import test_search as search

SAYS = "Project Settings opens in Desktop mode only for now"
FOLDER = ("import os, shutil\n_d = os.path.expanduser('~/Documents/bench_project_settings')\n"
          "shutil.rmtree(_d, ignore_errors=True)\n")
CLOSE = ("if bpy.ops.project.close.poll():\n"
         "    bpy.ops.project.close()\n")
# A project made by script (no question, no window), with an asset library of its own.
OPEN = (CLOSE + FOLDER +
        "bpy.ops.project.new(name='Bench Settings', directory=_d)\n"
        "os.makedirs(os.path.join(_d, 'bench_shared'), exist_ok=True)\n"
        "bpy.ops.project.asset_library_add(name='bench_shared', type='LOCAL',\n"
        "                                  directory=os.path.join(_d, 'bench_shared'))\n"
        "result = bpy.data.project is not None")
CALL = nbw.IN_MAIN % """
    entry = {'poll': bpy.ops.screen.project_settings_show.poll()}
    try:
        entry['ran'] = sorted(bpy.ops.screen.project_settings_show('INVOKE_DEFAULT'))
    except RuntimeError as error:
        entry['refused'] = str(error).strip().splitlines()[-1]
    result = entry
"""
# The menus Blender's menu bar (and so Menu Search) goes through, as its own script lists them.
MENUS = """
class _Rows:
    def __init__(self):
        self.menus = []
    def menu(self, name, **_):
        self.menus.append(name)
class _Bar:
    layout = _Rows()
bpy.types.TOPBAR_MT_editor_menus.draw(_Bar, bpy.context)
result = _Bar.layout.menus
"""
WINDOWS = "result = len(bpy.context.window_manager.windows)"


def _with_project(b, style="TOUCH"):
    b.reset(style)
    assert b.py(OPEN, window=False), "no project was opened"
    time.sleep(0.8)


def _without(b):
    b.py("for _w in list(bpy.context.window_manager.windows)[1:]:\n"
         "    with bpy.context.temp_override(window=_w):\n"
         "        bpy.ops.wm.window_close()\n"
         "result = 1", window=False)
    b.py(CLOSE + FOLDER + "result = 1", window=False)
    b.reset()


def test_the_operator_refuses_in_touch_and_says_where_it_opens(b):
    _with_project(b)
    try:
        got = b.py(CALL, window=False)
        time.sleep(1.5)
        nbw._one_window(b)
        assert not got["poll"] and "ran" not in got, got
        assert SAYS in got["refused"], got
    finally:
        _without(b)


def test_new_project_ends_with_the_project_and_no_window(b):
    """File > Project > New..., answered in its native sheet."""
    b.reset()
    folder = b.py(CLOSE + FOLDER + "result = _d", window=False)
    try:
        dialogs._call(b, "VIEW_3D", "project.new")
        dialogs._sheet_opens(b, "New Project")
        dialogs._set(b, "name", "Bench Settings")
        dialogs._set(b, "existing_directory" if "existing_directory" in dialogs._sheet(b)
                     else "directory", folder)
        assert core._header_step(b, "settings:ok") == "pressed"
        b.wait_until(lambda: b.py("result = bpy.data.project is not None", window=False),
                     timeout=8.0, what="the project made and open")
        time.sleep(1.5)
        nbw._one_window(b)
    finally:
        _without(b)


def test_menu_search_has_no_project_settings_in_touch(b):
    _with_project(b)
    try:
        menus = b.py(MENUS)
        assert "TOPBAR_MT_file" in menus, menus
        assert "TOPBAR_MT_project" not in menus, menus
        search.open_search(b)
        search.keys(b, "Settings...")
        time.sleep(0.8)
        names = [name for _, name in search.rows(b)] if b.find(cls="SHSearchListView") else []
        assert "Settings..." not in names, names
    finally:
        b.key("ESC", settle=0.6)
        _without(b)


def test_a_projects_library_has_no_project_settings_button_in_touch(b):
    _with_project(b)
    try:
        prefs.open_native(b)
        prefs.show_section(b, "Asset Libraries")
        scroller = b.first(cls="SKScrollView", inside=b.one(ident=prefs.DETAIL))
        b.tap(b.scroll_to(scroller, text="bench_shared", cls="SKSectionHeader"), settle=0.8)
        # (The card's own words for a project's library: its rows are there.)
        b.scroll_to(scroller, text="Edit Project asset libraries in Project Settings.")
        there = b.find(text="Open Project Settings", shown=False)
        assert not there, "left out of Touch, but on the library's card: %r" % (there,)
    finally:
        if b.find(ident=prefs.SIDEBAR):
            prefs.close_native(b)
        _without(b)


def test_desktop_keeps_it(b):
    _with_project(b, "CLASSIC")
    try:
        assert "TOPBAR_MT_project" in b.py(MENUS)
        got = b.py(CALL, window=False)
        assert got["poll"] and got.get("ran") == ["FINISHED"], got
        b.wait_until(lambda: b.py(WINDOWS, window=False) == 2, timeout=6.0,
                     what="Project Settings in a window of its own")
        types = b.py(nbw.WINDOWS, window=False)[-1][1]
        assert types == ["PROJECT"], types
    finally:
        _without(b)


STEREO = nbw.IN_MAIN % """
    _w = bpy.context.window
    entry = {'before': [_w.as_pointer(), _w.stereo_3d_display.display_mode]}
    try:
        entry['ran'] = sorted(bpy.ops.wm.set_stereo_3d(display_mode='TIMESEQUENTIAL'))
    except RuntimeError as error:
        entry['refused'] = str(error).strip().splitlines()[-1]
    _w = bpy.context.window_manager.windows[0]
    entry['after'] = [_w.as_pointer(), _w.stereo_3d_display.display_mode]
    result = entry
"""


def test_time_sequential_makes_no_second_window_in_touch(b):
    b.reset()
    try:
        got = b.py(STEREO, window=False)
        time.sleep(1.0)
        nbw._one_window(b)
        assert "Time Sequential works in Desktop mode only for now" in got.get("refused", ""), got
        assert got["after"] == got["before"], got
    finally:
        b.reset()
