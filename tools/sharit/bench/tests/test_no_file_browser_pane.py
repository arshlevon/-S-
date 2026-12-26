# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""-=S=- (editors, 12-22, the user's rule 18) No File Browser in the toolbar: its icon and its dock
pane are gone; Blender's File Browser is an editor for the drawer (the drawer bar's name button,
its Data group) and nothing else.

The user, on the interim build of 12-21: "I don't need the file browser or its icon in the
sidebar, we can just use the one in the drawer if needed." That build saved files with a File
Browser pane: an area of its own, made by Touch's split of the main editor along its foot (a
quarter of it). Such a file opens without trouble: that area stays hidden. It is not the main
editor, not the drawer's own choice (in Layout it is larger than the Timeline, which the drawer
shows), and no pane; it is one of the drawer's tabs, as Shading's own File Browser is, shown when
its tab is tapped."""

import time

import workspace_steps as steps
from workspace_steps import READ_SCREEN

# The interim build's pane, made as it made it (`data_pane_set`, 12-21): the main 3D view split
# along its foot at 0.25, the new area a File Browser; then the file saved and opened again.
INTERIM_FILE = r"""
import bpy, os
_win = bpy.context.window
_main = max((a for a in _win.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height)
_region = next(r for r in _main.regions if r.type == 'WINDOW')
_before = set(a.as_pointer() for a in _win.screen.areas)
import ctypes
ctypes.CDLL(None).SHARIT_benchTouchLeftOut(1)  # (Touch's own split, as the interim build's.)
try:
    with bpy.context.temp_override(window=_win, area=_main, region=_region):
        bpy.ops.screen.area_split(direction='HORIZONTAL', factor=0.25)
finally:
    ctypes.CDLL(None).SHARIT_benchTouchLeftOut(0)
_made = [a for a in _win.screen.areas if a.as_pointer() not in _before]
assert len(_made) == 1, 'the split made %d areas' % len(_made)
_made[0].ui_type = 'FILES'
path = os.path.join(bpy.app.tempdir, 'sharit_interim_file_browser_pane.blend')
bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
result = path
"""


def _on_screen(area, window):
    x, y, w, h = area["rect"]
    return x >= 0 and y >= 0 and x + w <= window[0] + 1 and y + h <= window[1] + 1 and \
        w >= 64 and h >= 64


def _shown(b):
    now = b.py(READ_SCREEN)
    return [a["ui_type"] for a in now["areas"] if _on_screen(a, now["window"])]


def _open_interim_file(b):
    b.reset()
    path = b.py(INTERIM_FILE)
    b.py("import bpy\nbpy.ops.wm.open_mainfile(filepath=%r)\nresult = 1" % path)
    time.sleep(2.0)
    files = [a for a in b.py(READ_SCREEN)["areas"] if a["ui_type"] == "FILES"]
    assert len(files) == 1, "the file opened has no File Browser area: %r" % files


def _open_drawer(b):
    """The Drawer icon to open (its state is kept per workspace for the session: open already,
    it is left so), then its bar."""
    if b.one(text="Drawer", cls="SKToggleButton").get("v") != "1":
        steps.toggle(b, "Drawer")
    b.wait_for(ident="drawer.bar", timeout=8.0)
    time.sleep(0.8)


def test_the_toolbar_has_no_file_browser_icon(b):
    b.reset()
    assert not b.find(text="File Browser", cls="SKToggleButton"), "a File Browser icon is there"
    # (The same search finds the icons that are there.)
    for name in ("Outliner", "Properties", "Drawer"):
        assert b.find(text=name, cls="SKToggleButton"), "no %s icon found: the search is off" % name
    # (-=S=- rules 26 and 41: the Spreadsheet's and the Asset Browser's are gone too;
    # `test_no_spreadsheet_icon`, `test_no_asset_library_icon`.)
    # (The frame offers no such pane: the bench's entry knows no "Files".)
    known = b.py("import ctypes\n_f = ctypes.CDLL(None).SHARIT_benchDockPane\n"
                 "_f.argtypes = [ctypes.c_char_p, ctypes.c_int]\n"
                 "result = _f(b'Files', -1)")
    assert known == -1, "the frame still has a Files pane (%r)" % known


def test_a_file_saved_with_a_file_browser_pane_opens_with_it_hidden(b):
    _open_interim_file(b)
    try:
        shown = _shown(b)
        assert shown == ["VIEW_3D"], "on screen in the file opened: %r" % shown
        assert not b.find(ident="dock.files.card"), "a File Browser pane shows"
        # The drawer (Layout's: the Timeline) is not the File Browser, larger as it is.
        _open_drawer(b)
        shown = _shown(b)
        assert "FILES" not in shown and "TIMELINE" in shown, "the drawer shows %r" % shown
        steps.toggle(b, "Drawer")
    finally:
        b.reset()


def test_the_file_browser_is_one_of_the_drawers_tabs_shown_on_request(b):
    """The interim area is one of Layout's drawer editors, as Shading's own File Browser is one
    of Shading's (its tab in the drawer's bar): shown only when its tab is tapped."""
    _open_interim_file(b)
    try:
        _open_drawer(b)
        tabs = b.one(ident="drawer.bar.tabs")
        segments = {v.text: v for v in b.find(cls="SKSegmentView", inside=tabs)}
        assert "File Browser" in segments and "Timeline" in segments, sorted(segments)
        b.tap(segments["File Browser"])
        b.wait_until(lambda: "FILES" in _shown(b), timeout=8.0,
                     what="the drawer shows the File Browser")
        files = [a for a in b.py(READ_SCREEN)["areas"] if a["ui_type"] == "FILES"]
        assert len(files) == 1, "a second File Browser was made: %d" % len(files)
    finally:
        b.reset()
